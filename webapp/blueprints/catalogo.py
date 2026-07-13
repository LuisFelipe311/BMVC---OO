from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from streaming.Models import Documentario, Episodio, Filme, Serie

from ..auth import login_required, usuario_atual
from ..extensions import hub, servico

bp = Blueprint("catalogo", __name__, url_prefix="/catalogo")

TIPOS_VALIDOS = ("Filme", "Serie", "Documentario")


@bp.route("/")
def listar():
    tipo_filtro = request.args.get("tipo", "")
    catalogo = servico.catalogo
    if tipo_filtro in TIPOS_VALIDOS:
        catalogo = [c for c in catalogo if type(c).__name__ == tipo_filtro]
    return render_template("catalogo/lista.html", catalogo=catalogo, tipo_filtro=tipo_filtro)


@bp.route("/<int:conteudo_id>")
def detalhe(conteudo_id):
    conteudo = servico.buscar_conteudo_por_id(conteudo_id)
    if conteudo is None:
        abort(404)
    usuario = usuario_atual()
    ja_favoritado = (
        usuario is not None and any(c.id == conteudo_id for c in usuario.favoritos.listar())
    )
    return render_template("catalogo/detalhe.html", conteudo=conteudo, ja_favoritado=ja_favoritado)


def _ler_dados_formulario():
    return {
        "tipo": request.form.get("tipo", "Filme"),
        "titulo": request.form.get("titulo", "").strip(),
        "ano": request.form.get("ano", "").strip(),
        "genero": request.form.get("genero", "").strip(),
        "avaliacao": request.form.get("avaliacao", "").strip(),
        "duracao_minutos": request.form.get("duracao_minutos", "").strip(),
        "diretor": request.form.get("diretor", "").strip(),
    }


def _validar_dados(dados):
    erros = []
    if dados["tipo"] not in TIPOS_VALIDOS:
        erros.append("Tipo de conteúdo inválido.")
    if not dados["titulo"]:
        erros.append("Informe o título.")
    if not dados["genero"]:
        erros.append("Informe o gênero.")
    try:
        dados["ano"] = int(dados["ano"])
    except ValueError:
        erros.append("O ano deve ser um número inteiro.")
    try:
        dados["avaliacao"] = float(dados["avaliacao"].replace(",", "."))
    except ValueError:
        erros.append("A avaliação deve ser um número (ex.: 8.5).")
    if dados["tipo"] == "Filme":
        try:
            dados["duracao_minutos"] = int(dados["duracao_minutos"])
        except ValueError:
            erros.append("A duração deve ser um número inteiro de minutos.")
    if dados["tipo"] == "Documentario" and not dados["diretor"]:
        erros.append("Informe o diretor do documentário.")
    return erros


@bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo():
    if request.method == "GET":
        return render_template("catalogo/form.html", conteudo=None, dados={})

    dados = _ler_dados_formulario()
    erros = _validar_dados(dados)
    if erros:
        for erro in erros:
            flash(erro, "erro")
        return render_template("catalogo/form.html", conteudo=None, dados=dados)

    if dados["tipo"] == "Filme":
        conteudo = Filme(dados["titulo"], dados["ano"], dados["genero"], dados["avaliacao"], dados["duracao_minutos"])
    elif dados["tipo"] == "Documentario":
        conteudo = Documentario(dados["titulo"], dados["ano"], dados["genero"], dados["avaliacao"], dados["diretor"])
    else:
        conteudo = Serie(dados["titulo"], dados["ano"], dados["genero"], dados["avaliacao"])

    servico.adicionar_conteudo(conteudo)
    hub.broadcast("novo_conteudo", {"titulo": conteudo.titulo})
    flash(f'"{conteudo.titulo}" adicionado ao catálogo.', "sucesso")
    return redirect(url_for("catalogo.listar"))


@bp.route("/<int:conteudo_id>/episodios", methods=["POST"])
@login_required
def adicionar_episodio(conteudo_id):
    conteudo = servico.buscar_conteudo_por_id(conteudo_id)
    if conteudo is None or not isinstance(conteudo, Serie):
        abort(404)
    numero = len(conteudo.episodios) + 1
    titulo = request.form.get("titulo_episodio", "").strip()
    duracao = request.form.get("duracao_episodio", "").strip()
    if not titulo:
        flash("Informe o título do episódio.", "erro")
        return redirect(url_for("catalogo.detalhe", conteudo_id=conteudo_id))
    try:
        duracao_int = int(duracao)
    except ValueError:
        flash("A duração do episódio deve ser um número inteiro.", "erro")
        return redirect(url_for("catalogo.detalhe", conteudo_id=conteudo_id))

    episodio = Episodio(numero, titulo, duracao_int)
    servico.adicionar_episodio(conteudo, episodio)
    flash(f'Episódio "{titulo}" adicionado a "{conteudo.titulo}".', "sucesso")
    return redirect(url_for("catalogo.detalhe", conteudo_id=conteudo_id))


@bp.route("/<int:conteudo_id>/editar", methods=["GET", "POST"])
@login_required
def editar(conteudo_id):
    conteudo = servico.buscar_conteudo_por_id(conteudo_id)
    if conteudo is None:
        abort(404)

    if request.method == "GET":
        return render_template("catalogo/form.html", conteudo=conteudo, dados={})

    dados = _ler_dados_formulario()
    dados["tipo"] = type(conteudo).__name__  # tipo não é editável após criação
    erros = _validar_dados(dados)
    if erros:
        for erro in erros:
            flash(erro, "erro")
        return render_template("catalogo/form.html", conteudo=conteudo, dados=dados)

    servico.atualizar_conteudo(conteudo, dados["titulo"], dados["ano"], dados["genero"], dados["avaliacao"])
    if isinstance(conteudo, Documentario):
        conteudo.diretor = dados["diretor"]
        servico.repositorio.atualizar_conteudo(conteudo)

    hub.broadcast("conteudo_atualizado", {"titulo": conteudo.titulo})
    flash(f'"{conteudo.titulo}" atualizado.', "sucesso")
    return redirect(url_for("catalogo.detalhe", conteudo_id=conteudo.id))


@bp.route("/<int:conteudo_id>/excluir", methods=["POST"])
@login_required
def excluir(conteudo_id):
    conteudo = servico.buscar_conteudo_por_id(conteudo_id)
    if conteudo is None:
        abort(404)
    titulo = conteudo.titulo
    servico.remover_conteudo(conteudo)
    hub.broadcast("conteudo_removido", {"titulo": titulo})
    flash(f'"{titulo}" removido do catálogo.', "sucesso")
    return redirect(url_for("catalogo.listar"))


@bp.route("/<int:conteudo_id>/favoritar", methods=["POST"])
@login_required
def favoritar(conteudo_id):
    conteudo = servico.buscar_conteudo_por_id(conteudo_id)
    if conteudo is None:
        abort(404)
    usuario = usuario_atual()
    servico.favoritar(usuario, conteudo)
    hub.broadcast("favorito_adicionado", {"usuario": usuario.nome, "titulo": conteudo.titulo})
    flash(f'"{conteudo.titulo}" adicionado aos favoritos.', "sucesso")
    return redirect(url_for("catalogo.detalhe", conteudo_id=conteudo_id))


@bp.route("/<int:conteudo_id>/desfavoritar", methods=["POST"])
@login_required
def desfavoritar(conteudo_id):
    conteudo = servico.buscar_conteudo_por_id(conteudo_id)
    if conteudo is None:
        abort(404)
    usuario = usuario_atual()
    servico.desfavoritar(usuario, conteudo)
    hub.broadcast("favorito_removido", {"usuario": usuario.nome, "titulo": conteudo.titulo})
    flash(f'"{conteudo.titulo}" removido dos favoritos.', "sucesso")
    return redirect(url_for("catalogo.detalhe", conteudo_id=conteudo_id))


@bp.route("/<int:conteudo_id>/reproduzir", methods=["POST"])
@login_required
def reproduzir(conteudo_id):
    conteudo = servico.buscar_conteudo_por_id(conteudo_id)
    if conteudo is None:
        abort(404)
    usuario = usuario_atual()
    resultado = servico.reproduzir_para(usuario, conteudo)
    hub.broadcast("reproducao", {"usuario": usuario.nome, "titulo": conteudo.titulo})
    flash(resultado, "sucesso")
    return redirect(url_for("catalogo.detalhe", conteudo_id=conteudo_id))
