import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "venv", "bin"))

# Ensure the app package dir is importable and venv flask available.
import flask  # noqa

import app as app_module
import db as dbm


@pytest.fixture
def app():
    db_fd, db_path = tempfile.mkstemp()
    app_module.app.config.update(
        TESTING=True,
        DATABASE=db_path,
        SECRET_KEY="test",
    )
    with app_module.app.app_context():
        app_module.db.ensure_schema()

    yield app_module.app

    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    return app.test_client()


def test_register_login_logout_flow(client):
    r = client.post("/register", data={"username": "alice", "password": "secret123"})
    assert r.status_code == 302

    r = client.post("/login", data={"username": "alice", "password": "wrong"})
    assert b"Invalid username or password." in r.data

    r = client.post("/login", data={"username": "alice", "password": "secret123"})
    assert r.status_code == 302

    r = client.get("/")
    assert r.status_code == 200

    r = client.get("/logout")
    assert r.status_code == 302


def test_duplicate_username_rejected(client):
    client.post("/register", data={"username": "bob", "password": "secret123"})
    r = client.post("/register", data={"username": "BOB", "password": "secret123"})
    assert r.status_code == 200
    assert b"already taken" in r.data


def test_chat_flow(client):
    client.post("/register", data={"username": "alice", "password": "secret123"})
    client.post("/register", data={"username": "bob", "password": "secret123"})

    client.post("/login", data={"username": "alice", "password": "secret123"})

    r = client.post(
        "/api/send",
        json={"to": "bob", "body": "hello bob"},
    )
    assert r.status_code == 200
    msg_id = r.get_json()["id"]

    r = client.get(f"/api/conversation?user=bob&after={msg_id - 1}")
    assert r.status_code == 200
    messages = r.get_json()
    assert len(messages) == 1
    assert messages[0]["body"] == "hello bob"
    assert messages[0]["mine"] is True

    # Bob sees the same message as theirs.
    client.get("/logout")
    client.post("/login", data={"username": "bob", "password": "secret123"})
    r = client.get("/api/conversation?user=alice&after=0")
    assert r.status_code == 200
    messages = r.get_json()
    assert messages[0]["sender"] == "alice"
    assert messages[0]["mine"] is False


def test_requires_login(client):
    assert client.get("/").status_code == 302
    assert client.get("/api/conversation?user=bob").status_code == 302
    assert client.post("/api/send", json={"to": "bob", "body": "hi"}).status_code == 302


def test_cannot_message_self(client):
    client.post("/register", data={"username": "alice", "password": "secret123"})
    client.post("/login", data={"username": "alice", "password": "secret123"})
    assert client.post("/api/send", json={"to": "alice", "body": "hi"}).status_code == 404


def test_empty_message_rejected(client):
    client.post("/register", data={"username": "alice", "password": "secret123"})
    client.post("/register", data={"username": "bob", "password": "secret123"})
    client.post("/login", data={"username": "alice", "password": "secret123"})

    r = client.post("/api/send", json={"to": "bob", "body": "   "})
    assert r.status_code == 400


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password})


def test_admin_account_exists(client):
    assert login(client, "admin", "admin@123").status_code == 302
    assert client.get("/admin/").status_code == 200


def test_non_admin_cannot_access_admin(client):
    client.post("/register", data={"username": "alice", "password": "secret123"})
    login(client, "alice", "secret123")
    assert client.get("/admin/").status_code == 302


def test_register_admin_username_blocked(client):
    r = client.post("/register", data={"username": "admin", "password": "secret123"})
    assert r.status_code == 200
    assert b"reserved" in r.data


def test_admin_add_user(client):
    login(client, "admin", "admin@123")
    r = client.post("/admin/add", data={"username": "carol", "password": "secret123"})
    assert r.status_code == 302

    client.get("/logout")
    assert login(client, "carol", "secret123").status_code == 302


def test_admin_ban_blocks_login(client):
    client.post("/register", data={"username": "dave", "password": "secret123"})
    admin_client = client
    login(admin_client, "admin", "admin@123")
    dave_id = db_query(admin_client, "SELECT id FROM users WHERE username = 'dave'")
    client.post(f"/admin/{dave_id}/ban")
    client.get("/logout")

    r = login(client, "dave", "secret123")
    assert b"banned" in r.data


def test_admin_delete_user(client):
    client.post("/register", data={"username": "erin", "password": "secret123"})
    login(client, "admin", "admin@123")
    erin_id = db_query(client, "SELECT id FROM users WHERE username = 'erin'")
    client.post(f"/admin/{erin_id}/delete")
    client.get("/logout")

    r = login(client, "erin", "secret123")
    assert b"Invalid username or password." in r.data


def db_query(client, sql):
    with client.application.app_context():
        return dbm.get_db().execute(sql).fetchone()["id"]