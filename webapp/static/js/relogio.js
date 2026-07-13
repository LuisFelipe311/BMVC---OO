// JavaScript simples e funcional para o Nível 1: mostra a hora local
// atualizada a cada segundo, provando que o script está carregado e ativo.

(function () {
  const elemento = document.getElementById("relogio");
  if (!elemento) return;

  function atualizar() {
    const agora = new Date();
    elemento.textContent = "Hora local do seu navegador: " + agora.toLocaleTimeString("pt-BR");
  }

  atualizar();
  setInterval(atualizar, 1000);
})();
