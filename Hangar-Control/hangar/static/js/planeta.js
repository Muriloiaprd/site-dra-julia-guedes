// Cena da ficha do planeta: anéis = recursos (arco preenchido = % usado), luas = rotas.
(function () {
  const C = window.HangarCores;
  const p = window.PLANETA;
  const svg = document.getElementById("cena");
  const reduzido = C.movimentoReduzido();
  const INCLINACAO = -14;
  const R = 40 + p.raio; // planeta grande, ainda proporcional ao banco

  const defs = C.el("defs", {}, svg);
  C.gradienteEsfera(defs, "esf", p.cor);
  C.estrelas(svg, 50, 160);

  // metades dos anéis: atrás (y < 0 no plano inclinado) e na frente (y >= 0)
  const clipAtras = C.el("clipPath", { id: "atras" }, defs);
  C.el("rect", { x: -400, y: -400, width: 800, height: 400 }, clipAtras);
  const clipFrente = C.el("clipPath", { id: "frente" }, defs);
  C.el("rect", { x: -400, y: 0, width: 800, height: 400 }, clipFrente);

  function corAnel(pct) {
    if (pct >= 95) return "#E2392C";
    if (pct >= 80) return "#D9B66A";
    return C.misturar(p.cor, "#ffffff", 0.35);
  }

  function aneis(clip) {
    const g = C.el("g", { transform: `rotate(${INCLINACAO})`, "clip-path": `url(#${clip})`, "aria-hidden": "true" }, svg);
    p.recursos.forEach((r, i) => {
      const rx = R + 20 + i * 15;
      const ry = rx * 0.28;
      C.el("ellipse", { rx, ry, fill: "none", stroke: "rgba(255,255,255,0.12)", "stroke-width": 4 }, g);
      if (r.pct != null) {
        C.el("ellipse", {
          rx, ry, fill: "none", stroke: corAnel(r.pct), "stroke-width": 4, "stroke-linecap": "round",
          pathLength: 100, "stroke-dasharray": `${Math.max(0.8, r.pct)} 100`,
        }, g);
      }
    });
    return g;
  }

  // luas também passam por trás e pela frente do planeta
  const luasAtras = C.el("g", { "aria-hidden": "true" }, svg);
  aneis("atras");

  if (p.halo) C.el("circle", { class: "halo " + p.halo, r: R + 2 }, svg);
  const camadas = Math.min(5, (p.composicao || []).length);
  for (let k = camadas; k >= 1; k--) {
    C.el("circle", {
      r: R + 2 + k * 3, fill: "none", stroke: p.cor, "stroke-opacity": (0.3 - k * 0.045).toFixed(3),
      "stroke-width": 2.2, "aria-hidden": "true",
    }, svg);
  }
  C.el("circle", { r: R, fill: "url(#esf)" }, svg);

  aneis("frente");
  const luasFrente = C.el("g", { "aria-hidden": "true" }, svg);

  const rxLua = R + 20 + p.recursos.length * 15 + 8;
  const ryLua = rxLua * 0.34;
  const luas = (p.rotas || []).slice(0, 6).map((r, i, todas) => {
    const g = C.el("g", {}, luasFrente);
    if (r.ok) C.el("circle", { r: 7, fill: "#fff2b8", opacity: 0.22 }, g);
    C.el("circle", { r: 3.6, fill: r.ok ? "#fff6d8" : "#3a3760", stroke: r.ok ? "none" : "#5b5790", "stroke-width": 0.8 }, g);
    return { g, angulo: (360 / todas.length) * i + 20, vel: 9 + i * 2, frente: true };
  });

  const inc = (INCLINACAO * Math.PI) / 180;
  function posicionar() {
    for (const l of luas) {
      const a = (l.angulo * Math.PI) / 180;
      const x0 = Math.cos(a) * rxLua, y0 = Math.sin(a) * ryLua;
      const x = x0 * Math.cos(inc) - y0 * Math.sin(inc);
      const y = x0 * Math.sin(inc) + y0 * Math.cos(inc);
      const naFrente = Math.sin(a) >= 0;
      if (naFrente !== l.frente) { (naFrente ? luasFrente : luasAtras).appendChild(l.g); l.frente = naFrente; }
      l.g.setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)})`);
    }
  }

  let ultimo = null, raf = 0;
  function quadro(t) {
    if (ultimo == null) ultimo = t;
    const dt = Math.min(0.05, (t - ultimo) / 1000);
    ultimo = t;
    for (const l of luas) l.angulo = (l.angulo + l.vel * dt) % 360;
    posicionar();
    raf = requestAnimationFrame(quadro);
  }
  posicionar();
  if (!reduzido && luas.length) {
    raf = requestAnimationFrame(quadro);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) cancelAnimationFrame(raf);
      else { ultimo = null; raf = requestAnimationFrame(quadro); }
    });
  }
})();
