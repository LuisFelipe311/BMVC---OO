"""App factory do StreamFlix — versão Nível 2 (CRUD completo, sem login)."""

import os

from flask import Flask

from .blueprints.catalogo import bp as catalogo_bp
from .blueprints.home import bp as home_bp
from .blueprints.usuarios import bp as usuarios_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ.get("STREAMFLIX_SECRET_KEY", "chave-de-desenvolvimento-streamflix")

    app.register_blueprint(home_bp)
    app.register_blueprint(catalogo_bp)
    app.register_blueprint(usuarios_bp)

    return app
