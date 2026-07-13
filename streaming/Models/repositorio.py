import sqlite3

from .conteudo import Conteudo, Documentario, Episodio, Filme, Serie
from .usuario import PlanoAssinatura, Usuario

_SCHEMA = """
CREATE TABLE IF NOT EXISTS conteudo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    titulo TEXT NOT NULL,
    ano INTEGER NOT NULL,
    genero TEXT NOT NULL,
    avaliacao REAL NOT NULL,
    duracao_minutos INTEGER,
    diretor TEXT
);

CREATE TABLE IF NOT EXISTS episodio (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conteudo_id INTEGER NOT NULL REFERENCES conteudo(id),
    numero INTEGER NOT NULL,
    titulo TEXT NOT NULL,
    duracao_minutos INTEGER NOT NULL,
    assistido INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS usuario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    genero_favorito TEXT NOT NULL,
    plano TEXT NOT NULL DEFAULT 'Free'
);

CREATE TABLE IF NOT EXISTS favorito (
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    conteudo_id INTEGER NOT NULL REFERENCES conteudo(id),
    PRIMARY KEY (usuario_id, conteudo_id)
);
"""


class RepositorioStreaming:
   

    def __init__(self, caminho_banco: str = "streamflix.db"):
        self.conexao = sqlite3.connect(caminho_banco, check_same_thread=False)
        self.conexao.row_factory = sqlite3.Row
        self.conexao.execute("PRAGMA foreign_keys = ON")
        self.conexao.executescript(_SCHEMA)
        self._migrar_schema()
        self.conexao.commit()

    def _migrar_schema(self) -> None:
        colunas = {
            linha["name"] for linha in self.conexao.execute("PRAGMA table_info(usuario)").fetchall()
        }
        if "senha_hash" not in colunas:
            self.conexao.execute("ALTER TABLE usuario ADD COLUMN senha_hash TEXT")

    def salvar_conteudo(self, conteudo: Conteudo) -> int:
        tipo = type(conteudo).__name__
        duracao = getattr(conteudo, "duracao_minutos", None)
        diretor = getattr(conteudo, "diretor", None)
        cursor = self.conexao.execute(
            "INSERT INTO conteudo (tipo, titulo, ano, genero, avaliacao, duracao_minutos, diretor) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tipo, conteudo.titulo, conteudo.ano, conteudo.genero, conteudo.avaliacao, duracao, diretor),
        )
        self.conexao.commit()
        conteudo.id = cursor.lastrowid
        if isinstance(conteudo, Serie):
            for episodio in conteudo.episodios:
                self.salvar_episodio(conteudo.id, episodio)
        return conteudo.id

    def salvar_episodio(self, conteudo_id: int, episodio: Episodio) -> int:
        cursor = self.conexao.execute(
            "INSERT INTO episodio (conteudo_id, numero, titulo, duracao_minutos, assistido) "
            "VALUES (?, ?, ?, ?, ?)",
            (conteudo_id, episodio.numero, episodio.titulo, episodio.duracao_minutos, int(episodio.assistido)),
        )
        self.conexao.commit()
        episodio.id = cursor.lastrowid
        return episodio.id

    def atualizar_episodio(self, episodio: Episodio) -> None:
        self.conexao.execute(
            "UPDATE episodio SET assistido = ? WHERE id = ?",
            (int(episodio.assistido), episodio.id),
        )
        self.conexao.commit()

    def atualizar_conteudo(self, conteudo: Conteudo) -> None:
        duracao = getattr(conteudo, "duracao_minutos", None)
        diretor = getattr(conteudo, "diretor", None)
        self.conexao.execute(
            "UPDATE conteudo SET titulo = ?, ano = ?, genero = ?, avaliacao = ?, "
            "duracao_minutos = ?, diretor = ? WHERE id = ?",
            (conteudo.titulo, conteudo.ano, conteudo.genero, conteudo.avaliacao, duracao, diretor, conteudo.id),
        )
        self.conexao.commit()

    def deletar_conteudo(self, conteudo_id: int) -> None:
        self.conexao.execute("DELETE FROM favorito WHERE conteudo_id = ?", (conteudo_id,))
        self.conexao.execute("DELETE FROM episodio WHERE conteudo_id = ?", (conteudo_id,))
        self.conexao.execute("DELETE FROM conteudo WHERE id = ?", (conteudo_id,))
        self.conexao.commit()

    def buscar_conteudo_por_id(self, conteudo_id: int) -> Conteudo | None:
        linha = self.conexao.execute("SELECT * FROM conteudo WHERE id = ?", (conteudo_id,)).fetchone()
        if linha is None:
            return None
        return self._linha_para_conteudo(linha)

    def _linha_para_conteudo(self, linha: sqlite3.Row) -> Conteudo:
        if linha["tipo"] == "Filme":
            conteudo = Filme(
                linha["titulo"], linha["ano"], linha["genero"], linha["avaliacao"], linha["duracao_minutos"]
            )
        elif linha["tipo"] == "Documentario":
            conteudo = Documentario(
                linha["titulo"], linha["ano"], linha["genero"], linha["avaliacao"], linha["diretor"]
            )
        else:
            conteudo = Serie(linha["titulo"], linha["ano"], linha["genero"], linha["avaliacao"])
            episodios = self.conexao.execute(
                "SELECT * FROM episodio WHERE conteudo_id = ? ORDER BY numero", (linha["id"],)
            ).fetchall()
            for ep in episodios:
                episodio = Episodio(ep["numero"], ep["titulo"], ep["duracao_minutos"])
                episodio.assistido = bool(ep["assistido"])
                episodio.id = ep["id"]
                conteudo.adicionar_episodio(episodio)
        conteudo.id = linha["id"]
        return conteudo

    def carregar_catalogo(self) -> list[Conteudo]:
        linhas = self.conexao.execute("SELECT * FROM conteudo ORDER BY id").fetchall()
        catalogo: list[Conteudo] = []
        for linha in linhas:
            if linha["tipo"] not in ("Filme", "Documentario", "Serie"):
                continue
            catalogo.append(self._linha_para_conteudo(linha))
        return catalogo

    def salvar_usuario(self, usuario: Usuario) -> int:
        cursor = self.conexao.execute(
            "INSERT INTO usuario (nome, email, genero_favorito, plano, senha_hash) VALUES (?, ?, ?, ?, ?)",
            (
                usuario.nome,
                usuario.email,
                usuario.genero_favorito,
                usuario.assinatura.plano.value,
                usuario.senha_hash,
            ),
        )
        self.conexao.commit()
        usuario.id = cursor.lastrowid
        return usuario.id

    def atualizar_plano(self, usuario: Usuario) -> None:
        self.conexao.execute(
            "UPDATE usuario SET plano = ? WHERE id = ?",
            (usuario.assinatura.plano.value, usuario.id),
        )
        self.conexao.commit()

    def atualizar_usuario(self, usuario: Usuario) -> None:
        self.conexao.execute(
            "UPDATE usuario SET nome = ?, email = ?, genero_favorito = ?, plano = ?, senha_hash = ? "
            "WHERE id = ?",
            (
                usuario.nome,
                usuario.email,
                usuario.genero_favorito,
                usuario.assinatura.plano.value,
                usuario.senha_hash,
                usuario.id,
            ),
        )
        self.conexao.commit()

    def deletar_usuario(self, usuario_id: int) -> None:
        self.conexao.execute("DELETE FROM favorito WHERE usuario_id = ?", (usuario_id,))
        self.conexao.execute("DELETE FROM usuario WHERE id = ?", (usuario_id,))
        self.conexao.commit()

    def _linha_para_usuario(self, linha: sqlite3.Row) -> Usuario:
        usuario = Usuario(linha["nome"], linha["email"], linha["genero_favorito"])
        usuario.assinar(PlanoAssinatura(linha["plano"]))
        usuario.id = linha["id"]
        usuario.senha_hash = linha["senha_hash"] if "senha_hash" in linha.keys() else None
        return usuario

    def carregar_usuarios(self) -> list[Usuario]:
        linhas = self.conexao.execute("SELECT * FROM usuario ORDER BY id").fetchall()
        return [self._linha_para_usuario(linha) for linha in linhas]

    def buscar_usuario_por_id(self, usuario_id: int) -> Usuario | None:
        linha = self.conexao.execute("SELECT * FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
        return self._linha_para_usuario(linha) if linha else None

    def buscar_usuario_por_email(self, email: str) -> Usuario | None:
        linha = self.conexao.execute("SELECT * FROM usuario WHERE email = ?", (email,)).fetchone()
        return self._linha_para_usuario(linha) if linha else None

    def adicionar_favorito(self, usuario_id: int, conteudo_id: int) -> None:
        self.conexao.execute(
            "INSERT OR IGNORE INTO favorito (usuario_id, conteudo_id) VALUES (?, ?)",
            (usuario_id, conteudo_id),
        )
        self.conexao.commit()

    def remover_favorito(self, usuario_id: int, conteudo_id: int) -> None:
        self.conexao.execute(
            "DELETE FROM favorito WHERE usuario_id = ? AND conteudo_id = ?",
            (usuario_id, conteudo_id),
        )
        self.conexao.commit()

    def carregar_favoritos_ids(self, usuario_id: int) -> list[int]:
        linhas = self.conexao.execute(
            "SELECT conteudo_id FROM favorito WHERE usuario_id = ?", (usuario_id,)
        ).fetchall()
        return [linha["conteudo_id"] for linha in linhas]

    def fechar(self) -> None:
        self.conexao.close()
