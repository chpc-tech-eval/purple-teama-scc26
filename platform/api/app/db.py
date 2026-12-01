"""PostgreSQL access: pool, idempotent schema, small queries."""
import logging
from contextlib import contextmanager

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .settings import Settings

log = logging.getLogger("platform.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS teams (
    id    serial PRIMARY KEY,
    name  text NOT NULL,
    slug  text NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS users (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email         text NOT NULL UNIQUE,
    display_name  text NOT NULL,
    password_hash text NOT NULL,
    team_id       integer NOT NULL REFERENCES teams(id),
    created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash  text PRIMARY KEY,
    user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  timestamptz NOT NULL DEFAULT now(),
    expires_at  timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_expires_idx ON sessions (expires_at);
"""


class Database:
    def __init__(self, cfg: Settings):
        self.cfg = cfg
        self.pool = ConnectionPool(
            conninfo=(f"host={cfg.db_host} port={cfg.db_port} dbname={cfg.db_name} "
                      f"user={cfg.db_user} password={cfg.db_password} connect_timeout=5"),
            min_size=1, max_size=5, open=False, kwargs={"row_factory": dict_row},
        )

    def open(self, timeout: float = 60) -> None:
        self.pool.open(wait=True, timeout=timeout)
        self._migrate()

    def close(self) -> None:
        self.pool.close()

    @contextmanager
    def conn(self):
        with self.pool.connection() as c:
            yield c

    def _migrate(self) -> None:
        # Advisory lock so two starting replicas cannot race on the schema.
        with self.conn() as c:
            c.execute("SELECT pg_advisory_xact_lock(7340001)")
            c.execute(SCHEMA)
            c.execute(
                "INSERT INTO teams (name, slug) VALUES (%s, %s) ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name",
                (self.cfg.team_name, self.cfg.team_slug),
            )
        log.info("schema ready")

    # --- queries -----------------------------------------------------------------
    def ping(self) -> bool:
        try:
            with self.conn() as c:
                c.execute("SELECT 1")
            return True
        except Exception:  # noqa: BLE001 - health check must never raise
            return False

    def create_user(self, email: str, display_name: str, password_hash: str):
        with self.conn() as c:
            return c.execute(
                """INSERT INTO users (email, display_name, password_hash, team_id)
                   SELECT %s, %s, %s, id FROM teams WHERE slug = %s
                   ON CONFLICT (email) DO NOTHING RETURNING id""",
                (email, display_name, password_hash, self.cfg.team_slug),
            ).fetchone()

    def user_by_email(self, email: str):
        with self.conn() as c:
            return c.execute("SELECT id, password_hash FROM users WHERE email = %s", (email,)).fetchone()

    def create_session(self, user_id, token_hash: str, hours: int) -> None:
        with self.conn() as c:
            c.execute("DELETE FROM sessions WHERE expires_at < now()")
            c.execute(
                "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, now() + make_interval(hours => %s))",
                (token_hash, user_id, hours),
            )

    def delete_session(self, token_hash: str) -> None:
        with self.conn() as c:
            c.execute("DELETE FROM sessions WHERE token_hash = %s", (token_hash,))

    def user_for_session(self, token_hash: str):
        with self.conn() as c:
            return c.execute(
                """SELECT u.id, u.email, u.display_name, u.created_at,
                          t.name AS team_name, t.slug AS team_slug
                   FROM sessions s JOIN users u ON u.id = s.user_id JOIN teams t ON t.id = u.team_id
                   WHERE s.token_hash = %s AND s.expires_at > now()""",
                (token_hash,),
            ).fetchone()

    def update_display_name(self, user_id, display_name: str) -> None:
        with self.conn() as c:
            c.execute("UPDATE users SET display_name = %s WHERE id = %s", (display_name, user_id))

    def counts(self) -> dict:
        with self.conn() as c:
            row = c.execute(
                "SELECT (SELECT count(*) FROM users) AS users, "
                "(SELECT count(*) FROM sessions WHERE expires_at > now()) AS active_sessions"
            ).fetchone()
        return {"users": row["users"], "active_sessions": row["active_sessions"]}
