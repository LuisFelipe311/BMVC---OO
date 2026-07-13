from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from streaming.Models import PlanoAssinatura

from ..auth import login_required, usuario_atual
from ..extensions import hub, servico

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")


@bp.route("/")
@login_required
def listar():
    return render_template("usuarios/lista.html", usuarios=servico.usuarios)


@bp.route("/<int:usuario_id>/editar", methods=["GET", "POST"])
@login_required
def editar(usuario_id):
    usuario = servico.buscar_usuario_por_id(usuario_id)
    if usuario is None:
        abort(404)

    if request.method == "GET":
        return render_template("usuarios/form.html", usuario=usuario, planos=PlanoAssinatura)

    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    genero_favorito = request.form.get("genero_favorito", "").strip()
    plano = request.form.get("plano", "Free")

    erros = []
    if not nome:
        erros.append("Informe o nome.")
    if not email:
        erros.append("Informe o e-mail.")
    if not genero_favorito:
        erros.append("Informe o gênero favorito.")

    if erros:
        for erro in erros:
            flash(erro, "erro")
        return render_template("usuarios/form.html", usuario=usuario, planos=PlanoAssinatura)

    servico.atualizar_usuario(usuario, nome, email, genero_favorito)
    servico.assinar_plano(usuario, PlanoAssinatura(plano))
    hub.broadcast("usuario_atualizado", {"nome": usuario.nome})
    flash(f'Usuário "{usuario.nome}" atualizado.', "sucesso")
    return redirect(url_for("usuarios.listar"))


@bp.route("/<int:usuario_id>/excluir", methods=["POST"])
@login_required
def excluir(usuario_id):
    usuario = servico.buscar_usuario_por_id(usuario_id)
    if usuario is None:
        abort(404)

    logado = usuario_atual()
    if logado is not None and logado.id == usuario_id:
        flash("Você não pode excluir a própria conta enquanto estiver logado.", "erro")
        return redirect(url_for("usuarios.listar"))

    nome = usuario.nome
    servico.remover_usuario(usuario)
    hub.broadcast("usuario_removido", {"nome": nome})
    flash(f'Usuário "{nome}" removido.', "sucesso")
    return redirect(url_for("usuarios.listar"))
