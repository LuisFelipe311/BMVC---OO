import hashlib
import hmac
import os
from enum import Enum

from .conteudo import Conteudo


class PlanoAssinatura(Enum):
    FREE = "Free"
    STANDARD = "Standard"
    PREMIUM = "Premium"


class Assinatura:
  

    _PRECOS = {
        PlanoAssinatura.FREE: 0.0,
        PlanoAssinatura.STANDARD: 29.90,
        PlanoAssinatura.PREMIUM: 49.90,
    }

    def __init__(self, plano: PlanoAssinatura = PlanoAssinatura.FREE):
        self.plano = plano

    @property
    def preco_mensal(self) -> float:
        return self._PRECOS[self.plano]

    def __repr__(self) -> str:
        return f"<Assinatura {self.plano.value} (R$ {self.preco_mensal:.2f})>"


class ListaFavoritos:
   

    def __init__(self):
        self._itens: list[Conteudo] = []

    def adicionar(self, conteudo: Conteudo) -> None:
        if conteudo not in self._itens:
            self._itens.append(conteudo)

    def remover(self, conteudo: Conteudo) -> None:
        if conteudo in self._itens:
            self._itens.remove(conteudo)

    def remover_por_id(self, conteudo_id: int) -> None:
        self._itens = [item for item in self._itens if item.id != conteudo_id]

    def listar(self) -> tuple:
        return tuple(self._itens)


class Usuario:
    def __init__(self, nome: str, email: str, genero_favorito: str):
        self.id: int | None = None
        self.nome = nome
        self.email = email
        self.genero_favorito = genero_favorito
        self.favoritos = ListaFavoritos()
        self.assinatura = Assinatura()
        self.senha_hash: str | None = None

    def assinar(self, plano: PlanoAssinatura) -> None:
        self.assinatura = Assinatura(plano)

    def definir_senha(self, senha: str) -> None:
        salt = os.urandom(16)
        derivado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, 200_000)
        self.senha_hash = f"{salt.hex()}${derivado.hex()}"

    def verificar_senha(self, senha: str) -> bool:
        if not self.senha_hash or "$" not in self.senha_hash:
            return False
        salt_hex, hash_hex = self.senha_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        derivado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, 200_000)
        return hmac.compare_digest(derivado.hex(), hash_hex)

    def __repr__(self) -> str:
        return f"<Usuario {self.nome}>"
