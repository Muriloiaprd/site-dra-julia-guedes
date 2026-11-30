/* Aba Energia: a folha de Desligar/Reiniciar/Suspender e a contagem regressiva. */
(function () {
  "use strict";
  const pop = document.getElementById("pop-energia");
  if (pop && typeof pop.showModal === "function") {
    document.querySelectorAll("[data-en-acao]").forEach((b) => {
      b.addEventListener("click", () => {
        const d = b.dataset;
        pop.dataset.acao = d.enAcao;
        pop.querySelectorAll("[data-en-campo]").forEach((i) => { i.value = d.enAcao; });
        document.getElementById("en-titulo").textContent = d.rotulo + " o PC";
        document.getElementById("en-agora").textContent = d.rotulo + " agora (em " + d.espera + " s)";
        document.getElementById("en-aviso").textContent = d.enAcao === "suspender"
          ? "Suspenso, o Hangar para de responder no iPhone até o PC acordar."
          : "Os programas são fechados à força: salve o que estiver aberto.";
        pop.showModal();
      });
    });
    pop.addEventListener("click", (e) => { if (e.target === pop || e.target.closest("[data-fechar]")) pop.close(); });
  }

  const contagem = document.querySelector("[data-contagem]");
  if (contagem) {
    let s = parseInt(contagem.dataset.contagem, 10);
    const passo = setInterval(() => {
      s = Math.max(0, s - 1);
      contagem.textContent = s;
      if (s === 0) clearInterval(passo);
    }, 1000);
  }
})();
