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
        document.querySelector("#en-agora .en-agora-txt").textContent = "Segure: " + d.verbo + " agora (em " + d.espera + " s)";
        document.getElementById("en-dica").textContent = "Segure o botão por 1,5 s para confirmar.";
        document.getElementById("en-aviso").textContent = d.enAcao === "suspender"
          ? "Suspenso, o Hangar para de responder no iPhone até o PC acordar."
          : "Os programas são fechados à força: salve o que estiver aberto.";
        pop.showModal();
      });
    });
    pop.addEventListener("click", (e) => { if (e.target === pop || e.target.closest("[data-fechar]")) pop.close(); });
  }

  /* segure para confirmar: o "agora" só vai depois de 1,5 s segurando */
  const botao = document.querySelector("[data-segurar]");
  if (botao) {
    const form = botao.form, dica = document.getElementById("en-dica"), DUR = 1500;
    let inicio = null, raf = 0, confirmado = false;
    const pintar = (p) => botao.style.setProperty("--p", p);
    const parar = (soltouCedo) => {
      cancelAnimationFrame(raf);
      if (inicio !== null && soltouCedo && !confirmado) dica.textContent = "Soltou antes: segure até a barra encher.";
      inicio = null; botao.classList.remove("segurando");
      if (!confirmado) pintar(0);
    };
    const passo = (agora) => {
      const p = Math.min(1, (agora - inicio) / DUR);
      pintar(p);
      if (p >= 1) { confirmado = true; botao.classList.add("confirmado"); dica.textContent = "Confirmado."; form.submit(); return; }
      raf = requestAnimationFrame(passo);
    };
    const comecar = (e) => {
      if (confirmado || inicio !== null) return;
      if (e.type === "pointerdown" && e.button !== 0) return;
      inicio = performance.now(); botao.classList.add("segurando");
      raf = requestAnimationFrame(passo);
    };
    botao.addEventListener("pointerdown", comecar);
    ["pointerup", "pointerleave", "pointercancel"].forEach((ev) => botao.addEventListener(ev, () => parar(true)));
    botao.addEventListener("keydown", (e) => { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); comecar(e); } });
    botao.addEventListener("keyup", (e) => { if (e.key === " " || e.key === "Enter") parar(true); });
    botao.addEventListener("contextmenu", (e) => e.preventDefault());
    form.addEventListener("submit", (e) => { if (!confirmado) e.preventDefault(); }); // toque rápido não desliga
  }

  /* anel da contagem regressiva */
  const anel = document.querySelector("[data-anel]");
  if (anel) {
    const C = 2 * Math.PI * 52, total = parseInt(anel.dataset.total, 10) || 30;
    let resta = parseInt(anel.dataset.restante, 10) || 0;
    anel.style.strokeDasharray = C;
    const pinta = () => { anel.style.strokeDashoffset = C * (1 - resta / total); };
    pinta();
    const t = setInterval(() => { resta = Math.max(0, resta - 1); pinta(); if (!resta) clearInterval(t); }, 1000);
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
