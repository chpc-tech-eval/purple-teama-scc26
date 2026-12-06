"""Configuration, read from the environment when Settings() is created. No defaults for secrets."""
import os
from dataclasses import dataclass, field


def _env(name: str, default: str = ""):
    return field(default_factory=lambda: os.environ.get(name, default))


def _env_int(name: str, default: int):
    return field(default_factory=lambda: int(os.environ.get(name, str(default))))


def _env_bool(name: str, default: bool):
    return field(default_factory=lambda: os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes"})


@dataclass(frozen=True)
class Settings:
    db_host: str = _env("DB_HOST", "postgres")
    db_port: int = _env_int("DB_PORT", 5432)
    db_name: str = _env("DB_NAME", "platform")
    db_user: str = _env("DB_USER", "platform")
    db_password: str = _env("DB_PASSWORD")
    team_name: str = _env("TEAM_NAME", "Purple Team A")
    team_slug: str = _env("TEAM_SLUG", "purple-teama-scc26")
    # Comma-separated browser origins allowed to make state-changing requests.
    # Empty means: accept only an Origin whose host matches the request's Host header.
    allowed_origins: tuple = field(
        default_factory=lambda: tuple(
            o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()
        )
    )
    cookie_secure: bool = _env_bool("COOKIE_SECURE", True)
    session_hours: int = _env_int("SESSION_HOURS", 8)
    registration_enabled: bool = _env_bool("REGISTRATION_ENABLED", True)
    # Optional shared invite code. If set, registering requires it.
    registration_code: str = _env("REGISTRATION_CODE")
    # Optional in-cluster Prometheus, used only for the safe status view.
    prometheus_url: str = _env("PROMETHEUS_URL")
    build_sha: str = _env("BUILD_SHA", "dev")
    version: str = "0.1.0"

    @property
    def cookie_name(self) -> str:
        # The __Host- prefix is only valid on Secure cookies.
        return "__Host-sid" if self.cookie_secure else "sid"
