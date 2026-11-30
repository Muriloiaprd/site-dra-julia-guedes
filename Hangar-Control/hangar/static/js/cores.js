// Utilidades de cor e de SVG compartilhadas pelas telas do Hangar.
(function () {
  const NS = "http://www.w3.org/2000/svg";

  function hexParaRgb(hex) {
    const h = hex.replace("#", "");
    return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  }
  function rgbParaHex(rgb) {
    return "#" + rgb.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
  }
  function misturar(hex, alvo, t) {
    const a = hexParaRgb(hex), b = hexParaRgb(alvo);
    return rgbParaHex(a.map((v, i) => v + (b[i] - v) * t));
  }

  function el(nome, attrs, pai) {
    const n = document.createElementNS(NS, nome);
    for (const [k, v] of Object.entries(attrs || {})) n.setAttribute(k, v);
    if (pai) pai.appendChild(n);
    return n;
  }

  // gradiente de esfera: brilho em cima à esquerda, sombra embaixo à direita
  function gradienteEsfera(defs, id, cor) {
    const g = el("radialGradient", { id, cx: "35%", cy: "32%", r: "75%" }, defs);
    el("stop", { offset: "0", "stop-color": misturar(cor, "#ffffff", 0.65) }, g);
    el("stop", { offset: "0.55", "stop-color": cor }, g);
    el("stop", { offset: "1", "stop-color": misturar(cor, "#05040f", 0.6) }, g);
    return g;
  }

  function solDefs(defs) {
    const brilho = el("radialGradient", { id: "sol-brilho" }, defs);
    el("stop", { offset: "0", "stop-color": "#ff8a1f", "stop-opacity": "0.55" }, brilho);
    el("stop", { offset: "0.45", "stop-color": "#ff8a1f", "stop-opacity": "0.16" }, brilho);
    el("stop", { offset: "1", "stop-color": "#ff8a1f", "stop-opacity": "0" }, brilho);
    const nucleo = el("radialGradient", { id: "sol-nucleo", cx: "38%", cy: "35%", r: "70%" }, defs);
    el("stop", { offset: "0", "stop-color": "#fff4cf" }, nucleo);
    el("stop", { offset: "0.5", "stop-color": "#ffb04a" }, nucleo);
    el("stop", { offset: "1", "stop-color": "#c2410c" }, nucleo);
  }

  // estrelas sempre no mesmo lugar (semente fixa), para o céu não "pular" a cada visita
  function estrelas(pai, qtd, metade) {
    let s = 7;
    const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const g = el("g", { "aria-hidden": "true" }, pai);
    for (let i = 0; i < qtd; i++) {
      el("circle", {
        cx: (rnd() * 2 - 1) * metade, cy: (rnd() * 2 - 1) * metade,
        r: (0.35 + rnd() * 0.8).toFixed(2), fill: "#ffffff", opacity: (0.15 + rnd() * 0.55).toFixed(2),
      }, g);
    }
    return g;
  }

  function movimentoReduzido() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function fmtBytes(b) {
    if (b == null) return "–";
    const u = ["B", "KB", "MB", "GB", "TB"];
    let i = 0;
    while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
    return (b >= 100 || i === 0 ? Math.round(b) : b.toFixed(1)).toString().replace(".", ",") + " " + u[i];
  }

  window.HangarCores = { NS, misturar, el, gradienteEsfera, solDefs, estrelas, movimentoReduzido, fmtBytes };
})();
