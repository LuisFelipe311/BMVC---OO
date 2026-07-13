// Cliente WebSocket: conecta ao servidor nativo (webapp/ws_server.py) e
// atualiza o painel "ao vivo" em tempo real (Nível 4 do rubric BMVC).

(function () {
  const listaEventos = document.getElementById("lista-eventos");
  const pontoStatus = document.getElementById("ponto-status");
  const contadorOnline = document.getElementById("contador-online");

  if (!listaEventos) {
    return; // página não tem painel ao vivo
  }

  const protocolo = window.location.protocol === "https:" ? "wss" : "ws";
  const wsPorta = window.STREAMFLIX_WS_PORTA || 8765;
  const url = `${protocolo}://${window.location.hostname}:${wsPorta}/`;

  const rotulos = {
    conectado: "Conectado ao painel ao vivo",
    novo_conteudo: (d) => `Novo conteúdo adicionado: "${d.titulo}"`,
    conteudo_atualizado: (d) => `Conteúdo atualizado: "${d.titulo}"`,
    conteudo_removido: (d) => `Conteúdo removido: "${d.titulo}"`,
    novo_usuario: (d) => `Novo usuário cadastrado: ${d.nome}`,
    usuario_atualizado: (d) => `Usuário atualizado: ${d.nome}`,
    usuario_removido: (d) => `Usuário removido: ${d.nome}`,
    login: (d) => `${d.nome} entrou na plataforma`,
    favorito_adicionado: (d) => `${d.usuario} favoritou "${d.titulo}"`,
    favorito_removido: (d) => `${d.usuario} removeu "${d.titulo}" dos favoritos`,
    reproducao: (d) => `${d.usuario} está assistindo "${d.titulo}"`,
  };

  function adicionarEvento(texto) {
    const item = document.createElement("li");
    const hora = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    item.textContent = `[${hora}] ${texto}`;
    listaEventos.prepend(item);
    while (listaEventos.children.length > 12) {
      listaEventos.removeChild(listaEventos.lastChild);
    }
  }

  function conectar() {
    const socket = new WebSocket(url);

    socket.addEventListener("open", () => {
      if (pontoStatus) pontoStatus.classList.add("online");
    });

    socket.addEventListener("message", (evento) => {
      let mensagem;
      try {
        mensagem = JSON.parse(evento.data);
      } catch (erro) {
        return;
      }
      const gerador = rotulos[mensagem.evento];
      if (typeof gerador === "function") {
        adicionarEvento(gerador(mensagem.dados || {}));
      } else if (typeof gerador === "string") {
        adicionarEvento(gerador);
      }
    });

    socket.addEventListener("close", () => {
      if (pontoStatus) pontoStatus.classList.remove("online");
      setTimeout(conectar, 2000); // tenta reconectar
    });

    socket.addEventListener("error", () => {
      socket.close();
    });
  }

  conectar();
})();
