"""Instâncias compartilhadas entre os blueprints: o serviço de domínio e o hub WebSocket."""

import os

from streaming.Models import ServicoStreaming

from .ws_server import hub

CAMINHO_BANCO = os.path.join(os.path.dirname(os.path.dirname(__file__)), "streamflix.db")

servico = ServicoStreaming("StreamFlix", caminho_banco=CAMINHO_BANCO)
servico.carregar_dados_persistidos()

__all__ = ["servico", "hub"]
