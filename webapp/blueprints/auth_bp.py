from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from ..auth import usuario_atual
from ..extensions import hub, servico

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "GET":
        return render_template("auth/registro.html")

    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    genero_favorito = request.form.get("genero_favorito", "").strip()
    senha = request.form.get("senha", "")
    confirmar_senha = request.form.get("confirmar_senha", "")

    erros = []
    if not nome:
        erros.append("Informe o nome.")
    if not email:
        erros.append("Informe o e-mail.")
    if not genero_favorito:
        erros.append("Informe o gênero favorito.")
    if len(senha) < 4:
        erros.append("A senha deve ter pelo menos 4 caracteres.")
    if senha != confirmar_senha:
        erros.append("As senhas não coincidem.")
    if email and servico.repositorio.buscar_usuario_por_email(email) is not None:
        erros.append("Já existe uma conta com esse e-mail.")

    if erros:
        for erro in erros:
            flash(erro, "erro")
        return render_template("auth/registro.html")

    usuario = servico.registrar_usuario(nome, email, genero_favorito, senha)
    session["usuario_id"] = usuario.id
    hub.broadcast("novo_usuario", {"nome": usuario.nome})
    flash(f"Bem-vindo(a), {usuario.nome}! Sua conta foi criada.", "sucesso")
    return redirect(url_for("home.index"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("auth/login.html")

    email = request.form.get("email", "").strip()
    senha = request.form.get("senha", "")

    usuario = servico.autenticar(email, senha)
    if usuario is None:
        flash("E-mail ou senha inválidos.", "erro")
        return render_template("auth/login.html")

    session["usuario_id"] = usuario.id
    hub.broadcast("login", {"nome": usuario.nome})
    flash(f"Bem-vindo(a) de volta, {usuario.nome}!", "sucesso")
    return redirect(url_for("home.index"))


@bp.route("/logout")
def logout():
    session.pop("usuario_id", None)
    flash("Você saiu da sua conta.", "sucesso")
    return redirect(url_for("home.index"))
