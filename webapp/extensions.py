"""Instância compartilhada do serviço de domínio, usada pelos blueprints."""

import os

from streaming.Models import ServicoStreaming

CAMINHO_BANCO = os.path.join(os.path.dirname(os.path.dirname(__file__)), "streamflix.db")

servico = ServicoStreaming("StreamFlix", caminho_banco=CAMINHO_BANCO)
servico.carregar_dados_persistidos()

__all__ = ["servico"]
