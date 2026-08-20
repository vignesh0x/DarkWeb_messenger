import functools

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db

bp = Blueprint("auth", __name__)

RESERVED_USERNAME = "admin"


@bp.before_app_request
def load_logged_in_user() -> None:
    """Attach the current user to the request globals, if logged in."""
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        return
    user = get_db().execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if user is None or user["is_banned"]:
        session.clear()
        g.user = None
        return
    g.user = user


def login_required(view):
    """Decorator that redirects anonymous visitors to the login page."""

    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(**kwargs)

    return wrapped_view


def admin_required(view):
    """Decorator that restricts a view to administrators."""

    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        if not g.user["is_admin"]:
            return redirect(url_for("chat.index"))
        return view(**kwargs)

    return wrapped_view


@bp.route("/register", methods=("GET", "POST"))
def register():
    if g.user is not None:
        return redirect(url_for("chat.index"))

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        error = validate_registration(username, password)

        if error is None:
            db = get_db()
            db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
            db.commit()
            return redirect(url_for("auth.login"))

        flash(error)

    return render_template("register.html")


@bp.route("/login", methods=("GET", "POST"))
def login():
    if g.user is not None:
        return redirect(url_for("chat.index"))

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (username,),
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.")
        elif user["is_banned"]:
            flash("Your account has been banned.")
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("chat.index"))

    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


def validate_registration(username: str, password: str) -> str | None:
    """Validate a new account, returning an error message or None."""
    if not username:
        return "Username is required."
    if len(username) < 3:
        return "Username must be at least 3 characters."
    if len(password) < 6:
        return "Password must be at least 6 characters."
    if username.lower() == RESERVED_USERNAME:
        return f"The username '{RESERVED_USERNAME}' is reserved."

    existing = get_db().execute(
        "SELECT id FROM users WHERE username = ? COLLATE NOCASE",
        (username,),
    ).fetchone()
    if existing is not None:
        return "That username is already taken."
    return None
