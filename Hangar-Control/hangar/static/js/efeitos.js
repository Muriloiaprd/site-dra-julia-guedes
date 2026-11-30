/* Pequenos efeitos do Hangar (inspirados em 60fps.design e beui.dev, reescritos sem biblioteca):
   números que contam, mensagem "ilha" que desce e some, e a folha que segue o dedo. */
(function () {
  "use strict";
  const reduzido = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ── números que contam de 0 até o valor ── */
  function contar(el) {
    if (!el || el.dataset.contou) return;
    const no = [...el.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim());
    if (!no) return;
    const alvo = parseFloat(el.dataset.contar ?? no.textContent.replace(",", "."));
    if (Number.isNaN(alvo)) return;
    el.dataset.contou = "1";
    if (reduzido || alvo === 0) { no.textContent = String(Math.round(alvo)); return; }
    const inicio = performance.now(), dur = 900;
    const passo = (agora) => {
      const t = Math.min(1, (agora - inicio) / dur);
      no.textContent = String(Math.round(alvo * (1 - Math.pow(1 - t, 3))));
      if (t < 1) requestAnimationFrame(passo);
    };
    no.textContent = "0";
    requestAnimationFrame(passo);
  }
  document.querySelectorAll("[data-contar]").forEach(contar);

  /* ── mensagem "ilha": desce do topo e some sozinha; tocar fecha ── */
  function fechar(ilha) {
    if (ilha.classList.contains("saindo")) return;
    ilha.classList.add("saindo");
    setTimeout(() => ilha.remove(), reduzido ? 0 : 320);
  }
  document.querySelectorAll(".ilha").forEach((ilha) => {
    ilha.addEventListener("click", () => fechar(ilha));
    setTimeout(() => fechar(ilha), ilha.classList.contains("erro") ? 8000 : 4000);
  });

  /* ── folha que segue o dedo: arrastar para baixo fecha o pop-up ── */
  document.querySelectorAll("dialog.f-pop").forEach((pop) => {
    const corpo = pop.querySelector(".f-pop-corpo");
    if (!corpo) return;
    let y0 = null, dy = 0, t0 = 0, arrastando = false;
    corpo.addEventListener("touchstart", (e) => {
      // só a faixa de cima (alça e título) arrasta; botões, campos e o resto da folha ficam livres
      const topo = corpo.getBoundingClientRect().top + 64;
      if (corpo.scrollTop > 0 || e.touches.length !== 1 || e.touches[0].clientY > topo
          || e.target.closest("button, input, select, textarea, a")) { y0 = null; return; }
      y0 = e.touches[0].clientY; dy = 0; t0 = performance.now(); arrastando = false;
    }, { passive: true });
    corpo.addEventListener("touchmove", (e) => {
      if (y0 === null) return;
      dy = e.touches[0].clientY - y0;
      if (!arrastando && dy > 8 && corpo.scrollTop <= 0) { arrastando = true; corpo.classList.add("arrastando"); }
      if (arrastando) {
        if (e.cancelable) e.preventDefault();
        corpo.style.transform = `translateY(${Math.max(0, dy)}px)`;
      }
    }, { passive: false });
    const soltar = () => {
      if (y0 === null) return;
      const rapido = dy / Math.max(1, performance.now() - t0) > 0.6;
      corpo.classList.remove("arrastando");
      if (arrastando && (dy > 120 || (rapido && dy > 70))) {
        corpo.style.transform = "translateY(110%)";
        setTimeout(() => { pop.close(); corpo.style.transform = ""; }, reduzido ? 0 : 200);
      } else {
        corpo.style.transform = "";
      }
      y0 = null; arrastando = false;
    };
    corpo.addEventListener("touchend", soltar);
    corpo.addEventListener("touchcancel", soltar);
  });

  window.HangarEfeitos = { contar };
})();
