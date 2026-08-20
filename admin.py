import sqlite3

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from auth import admin_required
from db import get_db

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@admin_required
def panel():
    """Admin dashboard listing all users with management actions."""
    users = get_db().execute(
        """
        SELECT id, username, is_admin, is_banned, created_at
        FROM users
        ORDER BY is_admin DESC, username
        """
    ).fetchall()
    return render_template("admin.html", users=users)


@bp.route("/add", methods=("POST",))
@admin_required
def add_user():
    """Create a new user account."""
    username = request.form["username"].strip()
    password = request.form["password"]
    error = None

    if not username or len(username) < 3:
        error = "Username must be at least 3 characters."
    elif len(password) < 6:
        error = "Password must be at least 6 characters."
    else:
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
            db.commit()
        except sqlite3.IntegrityError:
            error = "That username is already taken."

    if error:
        flash(error)
    return redirect(url_for("admin.panel"))


@bp.route("/<int:user_id>/delete", methods=("POST",))
@admin_required
def delete_user(user_id):
    """Delete a user account and all of their messages."""
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    if user is None:
        flash("User not found.")
    elif user["id"] == g.user["id"]:
        flash("You cannot delete your own account.")
    else:
        db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.commit()
        flash(f"Deleted user '{user['username']}'.")

    return redirect(url_for("admin.panel"))


@bp.route("/<int:user_id>/ban", methods=("POST",))
@admin_required
def toggle_ban(user_id):
    """Ban or unban a user account."""
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    if user is None:
        flash("User not found.")
    elif user["id"] == g.user["id"]:
        flash("You cannot ban your own account.")
    else:
        db.execute(
            "UPDATE users SET is_banned = ? WHERE id = ?",
            (0 if user["is_banned"] else 1, user_id),
        )
        db.commit()
        flash(f"{'Unbanned' if user['is_banned'] else 'Banned'} user '{user['username']}'.")

    return redirect(url_for("admin.panel"))