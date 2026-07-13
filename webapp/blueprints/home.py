from flask import Blueprint, render_template

from ..extensions import servico

bp = Blueprint("home", __name__)


@bp.route("/")
def index():
    catalogo = servico.catalogo
    total_filmes = sum(1 for c in catalogo if type(c).__name__ == "Filme")
    total_series = sum(1 for c in catalogo if type(c).__name__ == "Serie")
    total_documentarios = sum(1 for c in catalogo if type(c).__name__ == "Documentario")
    return render_template(
        "home.html",
        total_conteudo=len(catalogo),
        total_usuarios=len(servico.usuarios),
        total_filmes=total_filmes,
        total_series=total_series,
        total_documentarios=total_documentarios,
        destaques=catalogo[:6],
    )
