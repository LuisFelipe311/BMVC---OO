from flask import Blueprint, flash, redirect, render_template, request, url_for

from streaming.Models import PlanoAssinatura

from ..auth import login_required, usuario_atual
from ..extensions import hub, servico

bp = Blueprint("conta", __name__, url_prefix="/conta")


@bp.route("/")
@login_required
def perfil():
    usuario = usuario_atual()
    recomendados = servico.recomendar_para(usuario, quantidade=4)
    return render_template(
        "conta.html",
        usuario=usuario,
        favoritos=usuario.favoritos.listar(),
        recomendados=recomendados,
        planos=PlanoAssinatura,
    )


@bp.route("/plano", methods=["POST"])
@login_required
def alterar_plano():
    usuario = usuario_atual()
    plano = request.form.get("plano", "Free")
    servico.assinar_plano(usuario, PlanoAssinatura(plano))
    hub.broadcast("usuario_atualizado", {"nome": usuario.nome})
    flash(f"Plano alterado para {usuario.assinatura.plano.value}.", "sucesso")
    return redirect(url_for("conta.perfil"))
