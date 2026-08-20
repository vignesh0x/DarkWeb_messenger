from pathlib import Path

from flask import Flask

import auth
import admin
import chat
import db

BASE_DIR = Path(__file__).parent


def create_app(test_config=None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="dev-change-me-in-production",
        DATABASE=str(BASE_DIR / "messenger.sqlite"),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(chat.bp)
    app.register_blueprint(admin.bp)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
