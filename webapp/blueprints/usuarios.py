from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from streaming.Models import PlanoAssinatura

from ..extensions import servico

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")


@bp.route("/")
def listar():
    return render_template("usuarios/lista.html", usuarios=servico.usuarios)


@bp.route("/novo", methods=["GET", "POST"])
def novo():
    if request.method == "GET":
        return render_template("usuarios/form.html", usuario=None, planos=PlanoAssinatura)

    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    genero_favorito = request.form.get("genero_favorito", "").strip()

    erros = []
    if not nome:
        erros.append("Informe o nome.")
    if not email:
        erros.append("Informe o e-mail.")
    if not genero_favorito:
        erros.append("Informe o gênero favorito.")
    if email and servico.repositorio.buscar_usuario_por_email(email) is not None:
        erros.append("Já existe um usuário com esse e-mail.")

    if erros:
        for erro in erros:
            flash(erro, "erro")
        return render_template("usuarios/form.html", usuario=None, planos=PlanoAssinatura)

    # Nível 2 ainda não tem autenticação: usuário é cadastrado sem senha.
    usuario = servico.registrar_usuario(nome, email, genero_favorito, senha="alterar-no-nivel-3")
    flash(f'Usuário "{usuario.nome}" cadastrado.', "sucesso")
    return redirect(url_for("usuarios.listar"))


@bp.route("/<int:usuario_id>/editar", methods=["GET", "POST"])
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
    flash(f'Usuário "{usuario.nome}" atualizado.', "sucesso")
    return redirect(url_for("usuarios.listar"))


@bp.route("/<int:usuario_id>/excluir", methods=["POST"])
def excluir(usuario_id):
    usuario = servico.buscar_usuario_por_id(usuario_id)
    if usuario is None:
        abort(404)
    nome = usuario.nome
    servico.remover_usuario(usuario)
    flash(f'Usuário "{nome}" removido.', "sucesso")
    return redirect(url_for("usuarios.listar"))
