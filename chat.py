from flask import Blueprint, flash, g, jsonify, redirect, render_template, request, url_for
from werkzeug.exceptions import abort

from auth import login_required
from db import get_db

bp = Blueprint("chat", __name__)

MESSAGE_LIMIT = 200


@bp.route("/")
@login_required
def index():
    """Landing page listing all other users to chat with."""
    users = get_db().execute(
        """
        SELECT id, username FROM users
        WHERE id != ? AND is_banned = 0
        ORDER BY username
        """,
        (g.user["id"],),
    ).fetchall()
    return render_template("chat.html", users=users)


@bp.route("/api/conversation")
@login_required
def conversation():
    """Return the message history between the current user and another user."""
    other = require_user(request.args.get("user"))
    after = parse_message_id(request.args.get("after"))

    messages = get_db().execute(
        """
        SELECT m.id, m.body, m.created_at,
               u.username AS sender
        FROM messages m
        JOIN users u ON u.id = m.sender_id
        WHERE ((m.sender_id = ? AND m.recipient_id = ?)
               OR (m.sender_id = ? AND m.recipient_id = ?))
          AND m.id > ?
        ORDER BY m.id
        """,
        (g.user["id"], other["id"], other["id"], g.user["id"], after),
    ).fetchall()

    return jsonify(
        [
            {
                "id": row["id"],
                "body": row["body"],
                "sender": row["sender"],
                "created_at": row["created_at"],
                "mine": row["sender"] == g.user["username"],
            }
            for row in messages
        ]
    )


@bp.route("/api/send", methods=("POST",))
@login_required
def send():
    """Create a new message to another user."""
    data = request.get_json(silent=True) or {}
    body = str(data.get("body", "")).strip()

    if not body:
        return jsonify({"error": "Message cannot be empty."}), 400
    if len(body) > 1000:
        return jsonify({"error": "Message is too long."}), 400

    other = require_user(data.get("to"))

    db = get_db()
    cur = db.execute(
        "INSERT INTO messages (sender_id, recipient_id, body) VALUES (?, ?, ?)",
        (g.user["id"], other["id"], body),
    )
    db.commit()

    return jsonify({"id": cur.lastrowid})


def require_user(username):
    """Fetch a user by username, aborting with 404 if missing."""
    if not username:
        abort(400, description="Missing user parameter.")
    user = get_db().execute(
        "SELECT id, username FROM users WHERE username = ? COLLATE NOCASE",
        (username,),
    ).fetchone()
    if user is None or user["id"] == g.user["id"]:
        abort(404, description="User not found.")
    return user


def parse_message_id(value) -> int:
    """Parse the `after` query parameter, defaulting to 0."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
