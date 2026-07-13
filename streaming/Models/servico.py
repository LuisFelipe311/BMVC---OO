import random

from .conteudo import Conteudo, Episodio, Serie
from .repositorio import RepositorioStreaming
from .usuario import PlanoAssinatura, Usuario


class MotorDeRecomendacao:
    

    def recomendar(
        self, usuario: Usuario, catalogo: list[Conteudo], quantidade: int = 3
    ) -> list[Conteudo]:
        candidatos = [c for c in catalogo if c.genero == usuario.genero_favorito]
        if not candidatos:
            candidatos = list(catalogo)
        random.shuffle(candidatos)
        return candidatos[:quantidade]


class ServicoStreaming:
    def __init__(self, nome: str, caminho_banco: str = "streamflix.db"):
        self.nome = nome
        self._catalogo: list[Conteudo] = []
        self._usuarios: list[Usuario] = []
        self.repositorio = RepositorioStreaming(caminho_banco)

    def adicionar_conteudo(self, conteudo: Conteudo) -> None:
        self._catalogo.append(conteudo)
        self.repositorio.salvar_conteudo(conteudo)

    def atualizar_conteudo(self, conteudo: Conteudo, titulo: str, ano: int, genero: str, avaliacao: float) -> None:
        conteudo.atualizar_dados_basicos(titulo, ano, genero, avaliacao)
        self.repositorio.atualizar_conteudo(conteudo)

    def remover_conteudo(self, conteudo: Conteudo) -> None:
        self._catalogo = [c for c in self._catalogo if c.id != conteudo.id]
        for usuario in self._usuarios:
            usuario.favoritos.remover_por_id(conteudo.id)
        self.repositorio.deletar_conteudo(conteudo.id)

    def buscar_conteudo_por_id(self, conteudo_id: int) -> Conteudo | None:
        return next((c for c in self._catalogo if c.id == conteudo_id), None)

    def cadastrar_usuario(self, usuario: Usuario) -> None:
        self._usuarios.append(usuario)
        self.repositorio.salvar_usuario(usuario)

    def registrar_usuario(self, nome: str, email: str, genero_favorito: str, senha: str) -> Usuario:
        usuario = Usuario(nome, email, genero_favorito)
        usuario.definir_senha(senha)
        self.cadastrar_usuario(usuario)
        return usuario

    def autenticar(self, email: str, senha: str) -> Usuario | None:
        usuario = next((u for u in self._usuarios if u.email == email), None)
        if usuario is None:
            usuario = self.repositorio.buscar_usuario_por_email(email)
        if usuario is None or not usuario.verificar_senha(senha):
            return None
        return usuario

    def atualizar_usuario(self, usuario: Usuario, nome: str, email: str, genero_favorito: str) -> None:
        usuario.nome = nome
        usuario.email = email
        usuario.genero_favorito = genero_favorito
        self.repositorio.atualizar_usuario(usuario)

    def remover_usuario(self, usuario: Usuario) -> None:
        self._usuarios = [u for u in self._usuarios if u.id != usuario.id]
        self.repositorio.deletar_usuario(usuario.id)

    def buscar_usuario_por_id(self, usuario_id: int) -> Usuario | None:
        return next((u for u in self._usuarios if u.id == usuario_id), None)

    def adicionar_episodio(self, serie: Serie, episodio: Episodio) -> None:
        serie.adicionar_episodio(episodio)
        self.repositorio.salvar_episodio(serie.id, episodio)

    @property
    def catalogo(self) -> tuple:
        return tuple(self._catalogo)

    @property
    def usuarios(self) -> tuple:
        return tuple(self._usuarios)

    def assinar_plano(self, usuario: Usuario, plano: PlanoAssinatura) -> None:
        usuario.assinar(plano)
        self.repositorio.atualizar_plano(usuario)

    def favoritar(self, usuario: Usuario, conteudo: Conteudo) -> None:
        usuario.favoritos.adicionar(conteudo)
        self.repositorio.adicionar_favorito(usuario.id, conteudo.id)

    def desfavoritar(self, usuario: Usuario, conteudo: Conteudo) -> None:
        usuario.favoritos.remover(conteudo)
        self.repositorio.remover_favorito(usuario.id, conteudo.id)

    def recomendar_para(self, usuario: Usuario, quantidade: int = 3) -> list[Conteudo]:
        motor = MotorDeRecomendacao()
        return motor.recomendar(usuario, self._catalogo, quantidade)

    def reproduzir_para(self, usuario: Usuario, conteudo: Conteudo) -> str:
        resultado = conteudo.reproduzir()
        if isinstance(conteudo, Serie):
            for episodio in conteudo.episodios:
                if episodio.assistido:
                    self.repositorio.atualizar_episodio(episodio)
        return resultado

    def carregar_dados_persistidos(self) -> None:
       
        self._catalogo = self.repositorio.carregar_catalogo()
        self._usuarios = self.repositorio.carregar_usuarios()
        conteudo_por_id = {conteudo.id: conteudo for conteudo in self._catalogo}
        for usuario in self._usuarios:
            for conteudo_id in self.repositorio.carregar_favoritos_ids(usuario.id):
                conteudo = conteudo_por_id.get(conteudo_id)
                if conteudo is not None:
                    usuario.favoritos.adicionar(conteudo)
