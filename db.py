import sqlite3
from pathlib import Path

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash

DATABASE_SCHEMA = Path(__file__).parent / "schema.sql"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin@123"


def get_db() -> sqlite3.Connection:
    """Return a database connection, stored on the request context."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_e=None) -> None:
    """Close the request-scoped database connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create all tables defined in schema.sql."""
    db = get_db()
    db.executescript(DATABASE_SCHEMA.read_text(encoding="utf-8"))
    db.commit()


def ensure_schema() -> None:
    """Create the schema if needed, migrate old databases, and seed the admin."""
    db = get_db()
    if db.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'users'"
    ).fetchone() is None:
        init_db()
    migrate(db)
    seed_admin(db)


def migrate(db: sqlite3.Connection) -> None:
    """Add columns that are missing from older databases."""
    columns = {
        row["name"]
        for row in db.execute("PRAGMA table_info(users)").fetchall()
    }
    for column in ("is_admin", "is_banned"):
        if column not in columns:
            db.execute(f"ALTER TABLE users ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0")
    db.commit()


def seed_admin(db: sqlite3.Connection) -> None:
    """Create the default admin account if it does not exist."""
    if db.execute(
        "SELECT id FROM users WHERE username = ? COLLATE NOCASE",
        (ADMIN_USERNAME,),
    ).fetchone() is None:
        db.execute(
            "INSERT INTO users (username, password_hash, is_admin) VALUES (?, ?, 1)",
            (ADMIN_USERNAME, generate_password_hash(ADMIN_PASSWORD)),
        )
        db.commit()


@click.command("init-db")
def init_db_command() -> None:
    """CLI command: create the database schema."""
    init_db()
    click.echo("Database initialized.")


def init_app(app) -> None:
    """Register database lifecycle hooks and CLI commands."""
    app.teardown_appcontext(close_db)
    with app.app_context():
        ensure_schema()
    app.cli.add_command(init_db_command)
