import unittest

from streaming.Models import Filme, ServicoStreaming, Usuario


class TestAutenticacao(unittest.TestCase):
    def setUp(self):
        self.usuario = Usuario("Ana", "ana@example.com", "Drama")

    def test_definir_senha_gera_hash_com_salt(self):
        self.usuario.definir_senha("senha123")
        self.assertIsNotNone(self.usuario.senha_hash)
        self.assertIn("$", self.usuario.senha_hash)

    def test_verificar_senha_correta(self):
        self.usuario.definir_senha("senha123")
        self.assertTrue(self.usuario.verificar_senha("senha123"))

    def test_verificar_senha_incorreta(self):
        self.usuario.definir_senha("senha123")
        self.assertFalse(self.usuario.verificar_senha("errada"))

    def test_senhas_iguais_geram_hashes_diferentes_por_salt(self):
        outro = Usuario("Ana2", "ana2@example.com", "Drama")
        self.usuario.definir_senha("senha123")
        outro.definir_senha("senha123")
        self.assertNotEqual(self.usuario.senha_hash, outro.senha_hash)


class TestServicoAutenticacao(unittest.TestCase):
    def setUp(self):
        self.servico = ServicoStreaming("StreamFlix", caminho_banco=":memory:")

    def test_registrar_e_autenticar_usuario(self):
        usuario = self.servico.registrar_usuario("Ana", "ana@example.com", "Drama", "senha123")
        self.assertIsNotNone(usuario.id)
        autenticado = self.servico.autenticar("ana@example.com", "senha123")
        self.assertEqual(autenticado.id, usuario.id)

    def test_autenticar_senha_errada_retorna_none(self):
        self.servico.registrar_usuario("Ana", "ana@example.com", "Drama", "senha123")
        self.assertIsNone(self.servico.autenticar("ana@example.com", "errada"))

    def test_autenticar_email_inexistente_retorna_none(self):
        self.assertIsNone(self.servico.autenticar("naoexiste@example.com", "qualquer"))


class TestCrudCompletoConteudo(unittest.TestCase):
    def setUp(self):
        self.servico = ServicoStreaming("StreamFlix", caminho_banco=":memory:")
        self.filme = Filme("Matrix", 1999, "Ficção", 8.7, 136)
        self.servico.adicionar_conteudo(self.filme)

    def test_atualizar_conteudo_persiste_mudancas(self):
        self.servico.atualizar_conteudo(self.filme, "Matrix Reloaded", 2003, "Ficção", 7.5)
        recarregado = self.servico.repositorio.buscar_conteudo_por_id(self.filme.id)
        self.assertEqual(recarregado.titulo, "Matrix Reloaded")
        self.assertEqual(recarregado.ano, 2003)

    def test_remover_conteudo_apaga_do_catalogo_e_banco(self):
        conteudo_id = self.filme.id
        self.servico.remover_conteudo(self.filme)
        self.assertIsNone(self.servico.buscar_conteudo_por_id(conteudo_id))
        self.assertIsNone(self.servico.repositorio.buscar_conteudo_por_id(conteudo_id))

    def test_remover_conteudo_remove_dos_favoritos(self):
        usuario = self.servico.registrar_usuario("Ana", "ana@example.com", "Ficção", "123")
        self.servico.favoritar(usuario, self.filme)
        self.servico.remover_conteudo(self.filme)
        self.assertEqual(len(usuario.favoritos.listar()), 0)
        self.assertEqual(self.servico.repositorio.carregar_favoritos_ids(usuario.id), [])


class TestCrudCompletoUsuario(unittest.TestCase):
    def setUp(self):
        self.servico = ServicoStreaming("StreamFlix", caminho_banco=":memory:")
        self.usuario = self.servico.registrar_usuario("Ana", "ana@example.com", "Drama", "123")

    def test_atualizar_usuario_persiste_mudancas(self):
        self.servico.atualizar_usuario(self.usuario, "Ana Paula", "anapaula@example.com", "Comédia")
        recarregado = self.servico.repositorio.buscar_usuario_por_id(self.usuario.id)
        self.assertEqual(recarregado.nome, "Ana Paula")
        self.assertEqual(recarregado.email, "anapaula@example.com")

    def test_remover_usuario_apaga_do_banco(self):
        usuario_id = self.usuario.id
        self.servico.remover_usuario(self.usuario)
        self.assertIsNone(self.servico.repositorio.buscar_usuario_por_id(usuario_id))


if __name__ == "__main__":
    unittest.main()
