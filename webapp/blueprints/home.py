from flask import Blueprint, render_template

from ..extensions import servico

bp = Blueprint("home", __name__)


@bp.route("/")
def index():
    catalogo = servico.catalogo
    return render_template(
        "home.html",
        total_conteudo=len(catalogo),
        total_usuarios=len(servico.usuarios),
    )
