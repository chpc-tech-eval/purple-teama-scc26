"""Integration tests against a real PostgreSQL (set TEST_DB_* env; skipped otherwise)."""
import os

import pytest
from fastapi.testclient import TestClient

from app import security
from app.main import create_app
from app.settings import Settings

PW = "correct horse battery"


def test_password_hash_roundtrip():
    h = security.hash_password(PW)
    assert h.startswith("scrypt$") and PW not in h
    assert security.verify_password(PW, h)
    assert not security.verify_password("wrong password!!", h)
    assert not security.verify_password(PW, "garbage")


def test_throttle_blocks_after_limit():
    t = security.Throttle(limit=2, window=60)
    assert not t.blocked("k")
    t.fail("k"); t.fail("k")
    assert t.blocked("k")
    t.clear("k")
    assert not t.blocked("k")


pytestmark_db = pytest.mark.skipif(not os.environ.get("TEST_DB_HOST"), reason="no TEST_DB_HOST")


@pytest.fixture()
def client(monkeypatch):
    env = {"DB_HOST": os.environ["TEST_DB_HOST"], "DB_PORT": os.environ.get("TEST_DB_PORT", "5432"),
           "DB_NAME": os.environ.get("TEST_DB_NAME", "platform"), "DB_USER": os.environ.get("TEST_DB_USER", "platform"),
           "DB_PASSWORD": os.environ.get("TEST_DB_PASSWORD", ""), "COOKIE_SECURE": "false"}
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    with TestClient(create_app(Settings()), base_url="http://platform.test") as c:
        with c.app.state.db.conn() as conn:
            conn.execute("TRUNCATE users CASCADE")
        yield c


@pytestmark_db
def test_health_and_ready(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/ready").json() == {"status": "ready"}


@pytestmark_db
def test_register_login_profile_logout_flow(client):
    body = {"email": "Ada@Example.com", "display_name": "Ada", "password": PW}
    assert client.post("/api/register", json=body).status_code == 201
    me = client.get("/api/me").json()
    assert me["email"] == "ada@example.com" and me["team"]["slug"] == "purple-teama-scc26"
    assert client.patch("/api/me", json={"display_name": "Ada L."}).status_code == 200
    assert client.get("/api/me").json()["display_name"] == "Ada L."
    st = client.get("/api/status").json()
    assert st["database"]["ok"] and st["database"]["users"] == 1 and st["prometheus"] is None
    assert client.post("/api/logout").status_code == 204
    assert client.get("/api/me").status_code == 401
    # Log back in: the profile change must have been persisted in PostgreSQL.
    assert client.post("/api/login", json={"email": "ada@example.com", "password": PW}).status_code == 200
    assert client.get("/api/me").json()["display_name"] == "Ada L."


@pytestmark_db
def test_rejections(client):
    ok = {"email": "a@b.co", "display_name": "A", "password": PW}
    assert client.post("/api/register", json={**ok, "password": "short"}).status_code == 422
    assert client.post("/api/register", json={**ok, "email": "nope"}).status_code == 422
    assert client.post("/api/register", content="x=1", headers={"content-type": "text/plain"}).status_code == 422
    assert client.post("/api/register", json=ok).status_code == 201
    client.cookies.clear()
    assert client.post("/api/register", json=ok).status_code == 409
    assert client.post("/api/login", json={"email": "a@b.co", "password": "wrong password"}).status_code == 401
    assert client.post("/api/login", json={"email": "ghost@b.co", "password": "wrong password"}).status_code == 401
    assert client.get("/api/status").status_code == 401


@pytestmark_db
def test_cross_origin_post_is_refused(client):
    r = client.post("/api/login", json={"email": "a@b.co", "password": "x"}, headers={"origin": "https://evil.example"})
    assert r.status_code == 403
    r = client.post("/api/login", json={"email": "a@b.co", "password": "x"}, headers={"origin": "http://platform.test"})
    assert r.status_code == 401  # same origin is let through (then fails on credentials)


@pytestmark_db
def test_login_throttle(client):
    for _ in range(5):
        assert client.post("/api/login", json={"email": "t@b.co", "password": "bad password"}).status_code == 401
    assert client.post("/api/login", json={"email": "t@b.co", "password": "bad password"}).status_code == 429


@pytestmark_db
def test_metrics_exposed(client):
    client.get("/api/health")
    text = client.get("/metrics").text
    assert "platform_http_requests_total" in text and "platform_login_attempts_total" in text


@pytestmark_db
def test_invite_code_required_when_configured(monkeypatch):
    monkeypatch.setenv("DB_HOST", os.environ["TEST_DB_HOST"])
    monkeypatch.setenv("DB_PORT", os.environ.get("TEST_DB_PORT", "5432"))
    monkeypatch.setenv("DB_PASSWORD", os.environ.get("TEST_DB_PASSWORD", ""))
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("REGISTRATION_CODE", "team-code-123")
    with TestClient(create_app(Settings()), base_url="http://platform.test") as c:
        with c.app.state.db.conn() as conn:
            conn.execute("TRUNCATE users CASCADE")
        body = {"email": "i@b.co", "display_name": "I", "password": PW}
        assert c.post("/api/register", json=body).status_code == 403
        assert c.post("/api/register", json={**body, "invite_code": "wrong"}).status_code == 403
        assert c.post("/api/register", json={**body, "invite_code": "team-code-123"}).status_code == 201
