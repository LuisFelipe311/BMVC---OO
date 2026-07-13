"""App factory do StreamFlix (front-end web do projeto Streaming-OO)."""

import os

from flask import Flask

from .auth import usuario_atual
from .extensions import hub

WS_PORTA = hub.porta


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ.get("STREAMFLIX_SECRET_KEY", "chave-de-desenvolvimento-streamflix")

    from .blueprints.home import bp as home_bp
    from .blueprints.catalogo import bp as catalogo_bp
    from .blueprints.usuarios import bp as usuarios_bp
    from .blueprints.auth_bp import bp as auth_bp
    from .blueprints.conta import bp as conta_bp

    app.register_blueprint(home_bp)
    app.register_blueprint(catalogo_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(conta_bp)

    @app.context_processor
    def injetar_contexto():
        return {"usuario_logado": usuario_atual(), "ws_porta": WS_PORTA}

    return app
