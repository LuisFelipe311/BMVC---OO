"""
Servidor WebSocket mínimo, implementado apenas com a biblioteca padrão do
Python (socket, hashlib, base64, threading, struct, json).

Cobre o requisito do Nível 4 do rubric BMVC: comunicação WebSocket para
atualização assíncrona de dados em página e em tempo real. Roda em uma porta
própria (separada do Flask), em uma thread daemon, e expõe um método
`broadcast(evento, dados)` usado pelo restante da aplicação para notificar
todos os clientes conectados sempre que algo relevante acontece (novo
conteúdo, novo usuário, favorito alterado, reprodução iniciada etc.).
"""

from __future__ import annotations

import base64
import hashlib
import json
import socket
import struct
import threading

_GUID_WEBSOCKET = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def _handshake_accept(chave_cliente: str) -> str:
    """Calcula o cabeçalho Sec-WebSocket-Accept a partir da chave do cliente."""
    digest = hashlib.sha1((chave_cliente + _GUID_WEBSOCKET).encode("utf-8")).digest()
    return base64.b64encode(digest).decode("utf-8")


def _extrair_cabecalho(requisicao: bytes, nome: str) -> str | None:
    for linha in requisicao.decode("utf-8", errors="ignore").split("\r\n"):
        if ":" not in linha:
            continue
        chave, _, valor = linha.partition(":")
        if chave.strip().lower() == nome.lower():
            return valor.strip()
    return None


def _codificar_frame_texto(mensagem: str) -> bytes:
    """Codifica uma mensagem de texto em um frame WebSocket (servidor->cliente, sem máscara)."""
    payload = mensagem.encode("utf-8")
    tamanho = len(payload)
    cabecalho = bytearray()
    cabecalho.append(0x81)  # FIN=1, opcode=0x1 (texto)

    if tamanho <= 125:
        cabecalho.append(tamanho)
    elif tamanho <= 0xFFFF:
        cabecalho.append(126)
        cabecalho.extend(struct.pack(">H", tamanho))
    else:
        cabecalho.append(127)
        cabecalho.extend(struct.pack(">Q", tamanho))

    return bytes(cabecalho) + payload


def _decodificar_frame_cliente(sock: socket.socket) -> tuple[int, bytes] | None:
    """Lê um frame enviado pelo cliente (sempre mascarado). Retorna (opcode, payload)."""
    cabecalho = sock.recv(2)
    if len(cabecalho) < 2:
        return None
    primeiro_byte, segundo_byte = cabecalho[0], cabecalho[1]
    opcode = primeiro_byte & 0x0F
    mascarado = segundo_byte & 0x80
    tamanho = segundo_byte & 0x7F

    if tamanho == 126:
        tamanho = struct.unpack(">H", sock.recv(2))[0]
    elif tamanho == 127:
        tamanho = struct.unpack(">Q", sock.recv(8))[0]

    mascara = sock.recv(4) if mascarado else b""
    payload_mascarado = sock.recv(tamanho) if tamanho else b""

    if mascarado and payload_mascarado:
        payload = bytes(b ^ mascara[i % 4] for i, b in enumerate(payload_mascarado))
    else:
        payload = payload_mascarado

    return opcode, payload


class ServidorWebSocket:
    """Servidor WebSocket simples: aceita conexões, mantém clientes e transmite eventos."""

    OPCODE_TEXTO = 0x1
    OPCODE_FECHAR = 0x8
    OPCODE_PING = 0x9
    OPCODE_PONG = 0xA

    def __init__(self, host: str = "0.0.0.0", porta: int = 8765):
        self.host = host
        self.porta = porta
        self._clientes: set[socket.socket] = set()
        self._lock = threading.Lock()
        self._socket_servidor: socket.socket | None = None
        self._rodando = False

    def iniciar_em_thread(self) -> None:
        thread = threading.Thread(target=self._executar, daemon=True, name="ws-server")
        thread.start()

    def _executar(self) -> None:
        self._socket_servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket_servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket_servidor.bind((self.host, self.porta))
        self._socket_servidor.listen(20)
        self._rodando = True
        while self._rodando:
            try:
                cliente, _ = self._socket_servidor.accept()
            except OSError:
                break
            threading.Thread(
                target=self._tratar_cliente, args=(cliente,), daemon=True
            ).start()

    def _tratar_cliente(self, cliente: socket.socket) -> None:
        try:
            if not self._realizar_handshake(cliente):
                cliente.close()
                return

            with self._lock:
                self._clientes.add(cliente)

            self._enviar_json(cliente, {"evento": "conectado", "dados": {}})

            while True:
                resultado = _decodificar_frame_cliente(cliente)
                if resultado is None:
                    break
                opcode, _payload = resultado
                if opcode == self.OPCODE_FECHAR:
                    break
                if opcode == self.OPCODE_PING:
                    cliente.sendall(bytes([0x8A, 0x00]))
        except OSError:
            pass
        finally:
            with self._lock:
                self._clientes.discard(cliente)
            try:
                cliente.close()
            except OSError:
                pass

    def _realizar_handshake(self, cliente: socket.socket) -> bool:
        requisicao = cliente.recv(4096)
        if not requisicao:
            return False
        chave = _extrair_cabecalho(requisicao, "Sec-WebSocket-Key")
        if not chave:
            return False
        aceite = _handshake_accept(chave)
        resposta = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {aceite}\r\n\r\n"
        )
        cliente.sendall(resposta.encode("utf-8"))
        return True

    def _enviar_json(self, cliente: socket.socket, dados: dict) -> bool:
        try:
            cliente.sendall(_codificar_frame_texto(json.dumps(dados, ensure_ascii=False)))
            return True
        except OSError:
            return False

    def broadcast(self, evento: str, dados: dict | None = None) -> None:
        """Envia um evento JSON para todos os clientes conectados no momento."""
        mensagem = {"evento": evento, "dados": dados or {}}
        with self._lock:
            clientes = list(self._clientes)
        for cliente in clientes:
            if not self._enviar_json(cliente, mensagem):
                with self._lock:
                    self._clientes.discard(cliente)

    def total_conectados(self) -> int:
        with self._lock:
            return len(self._clientes)

    def parar(self) -> None:
        self._rodando = False
        if self._socket_servidor:
            try:
                self._socket_servidor.close()
            except OSError:
                pass


hub = ServidorWebSocket()
