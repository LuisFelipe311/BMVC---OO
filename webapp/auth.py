"""Controle de acesso baseado em sessão (Nível 3/4 do rubric: login e página restrita)."""

from functools import wraps

from flask import g, redirect, session, url_for

from .extensions import servico


def usuario_atual():
    """Retorna o Usuario logado (via sessão) ou None."""
    if "usuario_id" not in session:
        return None
    if not hasattr(g, "_usuario_atual"):
        g._usuario_atual = servico.buscar_usuario_por_id(session["usuario_id"])
    return g._usuario_atual


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if usuario_atual() is None:
            return redirect(url_for("auth.login", proximo=None))
        return view(*args, **kwargs)

    return wrapper
