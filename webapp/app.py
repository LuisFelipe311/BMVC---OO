"""App factory do StreamFlix — versão Nível 1 (página HTML/TPL com CSS/JS)."""

import os

from flask import Flask

from .blueprints.home import bp as home_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ.get("STREAMFLIX_SECRET_KEY", "chave-de-desenvolvimento-streamflix")

    app.register_blueprint(home_bp)

    return app
