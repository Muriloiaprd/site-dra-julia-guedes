// Motor do sistema orbital (tela Sistema).
// Posições saem dos dados; a animação é só a rotação de cada planeta na sua órbita.
(function () {
  const C = window.HangarCores;
  const RAIOS = { 1: 78, 2: 128, 3: 178 };
  const ANGULO_INICIAL = { 1: -90, 2: -30, 3: 40 };
  const FATOR_TOQUE = 0.15; // dedo encostado = órbitas a 15% da velocidade

  const svg = document.getElementById("ceu");
  const lista = document.getElementById("lista");
  const orbital = document.getElementById("orbital");
  const reduzido = C.movimentoReduzido();

  let planetas = [];
  let fator = 1, alvoFator = 1, ultimo = null, rodando = false, rafId = 0;

  function urlPlaneta(slug) { return window.HANGAR.planeta.replace("__SLUG__", encodeURIComponent(slug)); }

  function classeEstado(p) {
    if (p.halo === "critico") return "critico";
    if (p.halo === "atencao") return "atencao";
    return p.estado === "no ar" ? "ok" : "";
  }

  function descricao(p) {
    const giro = p.velocidade > 0 ? `${p.commits_7d} commits na semana` : "sem commits na semana";
    return `${p.nome}, ${p.estado}, ${giro}. Abrir ficha.`;
  }

  function desenhar(dados) {
    const defs = C.el("defs", {}, svg);
    C.solDefs(defs);
    C.estrelas(svg, 90, 200);

    for (const n of [1, 2, 3]) {
      C.el("circle", {
        r: RAIOS[n], fill: "none", stroke: "rgba(160,150,255," + (n === 3 ? 0.16 : 0.22) + ")",
        "stroke-width": 0.8, "stroke-dasharray": n === 3 ? "3 5" : "none", "aria-hidden": "true",
      }, svg);
    }

    C.el("circle", { r: 64, fill: "url(#sol-brilho)", "aria-hidden": "true" }, svg);
    C.el("circle", { r: 22, fill: "url(#sol-nucleo)", "aria-hidden": "true" }, svg);
    const h = C.el("text", {
      y: 6, "text-anchor": "middle", "font-family": "Unbounded, sans-serif", "font-size": 16,
      "font-weight": 700, fill: "#4a1a00", "aria-hidden": "true",
    }, svg);
    h.textContent = "H";

    const porOrbita = { 1: [], 2: [], 3: [] };
    dados.planetas.forEach((p) => porOrbita[p.orbita].push(p));

    for (const n of [1, 2, 3]) {
      const grupo = porOrbita[n];
      grupo.forEach((p, i) => {
        C.gradienteEsfera(defs, "esf-" + p.slug, p.cor);
        const g = C.el("g", {
          class: "planeta", tabindex: 0, role: "link", "aria-label": descricao(p), "data-slug": p.slug,
        }, svg);
        if (p.halo) C.el("circle", { class: "halo " + p.halo, r: p.raio + 3 }, g);
        C.el("circle", { r: p.raio + 2.5, fill: "none", stroke: p.cor, "stroke-opacity": 0.35, "stroke-width": 1 }, g);
        C.el("circle", { r: p.raio, fill: "url(#esf-" + p.slug + ")" }, g);
        const nome = C.el("text", { class: "rotulo", y: p.raio + 13, "text-anchor": "middle" }, g);
        nome.textContent = p.nome;
        const est = C.el("text", { class: "rotulo-estado " + classeEstado(p), y: p.raio + 23, "text-anchor": "middle" }, g);
        est.textContent = p.estado;
        // alvo de toque de no mínimo 44 px (o SVG ocupa ~390 px para 400 unidades)
        C.el("circle", { class: "alvo", r: Math.max(24, p.raio + 8), fill: "transparent" }, g);

        g.addEventListener("click", () => abrir(p, g));
        g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); abrir(p, g); } });

        const pl = { p, g, raio: RAIOS[n], angulo: ANGULO_INICIAL[n] + (360 / grupo.length) * i, escala: 1 };
        // planeta recém-cadastrado nasce no sol e sai até a órbita dele
        if (p.slug === window.HANGAR.nasceu && !reduzido) { pl.nascer = 0; pl.escala = 0; }
        planetas.push(pl);
      });
    }
    posicionar();
  }

  function posicionar() {
    for (const pl of planetas) {
      const a = (pl.angulo * Math.PI) / 180;
      const r = pl.nascer != null ? pl.raio * pl.escala : pl.raio;
      pl.x = Math.cos(a) * r;
      pl.y = Math.sin(a) * r;
      const esc = pl.escala === 1 ? "" : ` scale(${pl.escala.toFixed(3)})`;
      pl.g.setAttribute("transform", `translate(${pl.x.toFixed(2)} ${pl.y.toFixed(2)})${esc}`);
    }
  }

  function quadro(t) {
    if (ultimo == null) ultimo = t;
    const dt = Math.min(0.05, (t - ultimo) / 1000);
    ultimo = t;
    fator += (alvoFator - fator) * Math.min(1, dt * 6);
    for (const pl of planetas) {
      pl.angulo = (pl.angulo + pl.p.velocidade * fator * dt) % 360;
      if (pl.nascer != null) {
        pl.nascer = Math.min(1, pl.nascer + dt / 1.6);
        pl.escala = 1 - Math.pow(1 - pl.nascer, 3); // sai rápido do sol e desacelera ao entrar em órbita
        if (pl.nascer >= 1) { pl.nascer = null; pl.escala = 1; }
      }
    }
    posicionar();
    rafId = requestAnimationFrame(quadro);
  }

  function iniciar() {
    if (reduzido || rodando || document.hidden) return;
    rodando = true; ultimo = null; rafId = requestAnimationFrame(quadro);
  }
  function parar() { rodando = false; cancelAnimationFrame(rafId); }

  function abrir(p, g) {
    const destino = urlPlaneta(p.slug);
    if (reduzido) { location.href = destino; return; }
    parar();
    const pl = planetas.find((x) => x.g === g);
    const caixa = svg.getBoundingClientRect();
    const px = ((pl.x + 200) / 400) * caixa.width;
    const py = ((pl.y + 200) / 400) * caixa.height;
    if ("CSSViewTransitionRule" in window) {
      // o navegador sabe animar entre páginas: um "planeta voador" no lugar do toque vira o planeta da ficha
      const r = (p.raio || 10) * (caixa.width / 400);
      const voo = document.createElement("div");
      voo.className = "planeta-voo";
      voo.style.cssText = `left:${caixa.left + px - r}px;top:${caixa.top + py - r}px;width:${2 * r}px;height:${2 * r}px;--c:${p.cor}`;
      document.body.append(voo);
      location.href = destino;
      return;
    }
    orbital.classList.add("zoom-saida");
    svg.style.transformOrigin = `${px}px ${py}px`;
    requestAnimationFrame(() => { svg.style.transform = "scale(5)"; svg.style.opacity = "0"; });
    setTimeout(() => { location.href = destino; }, 400);
  }

  // dedo encostado no céu: órbitas desaceleram para facilitar o toque
  svg.addEventListener("pointerdown", () => { alvoFator = FATOR_TOQUE; });
  ["pointerup", "pointercancel", "pointerleave"].forEach((ev) => svg.addEventListener(ev, () => { alvoFator = 1; }));

  document.addEventListener("visibilitychange", () => (document.hidden ? parar() : iniciar()));
  // voltar pelo gesto do iPhone traz a página do cache: desfaz o zoom
  window.addEventListener("pageshow", () => {
    svg.style.transform = ""; svg.style.opacity = ""; orbital.classList.remove("zoom-saida");
    document.querySelectorAll(".planeta-voo").forEach((v) => v.remove());
    iniciar();
  });

  function desenharLista(dados) {
    lista.innerHTML = "";
    const ordem = [...dados.planetas].sort((a, b) => (b.halo ? 1 : 0) - (a.halo ? 1 : 0) || a.orbita - b.orbita);
    for (const p of ordem) {
      const banco = p.recursos.find((r) => r.nome === "Armazenamento");
      const li = document.createElement("li");
      li.innerHTML = `
        <a class="vidro" href="${urlPlaneta(p.slug)}">
          <span class="esfera" style="background:radial-gradient(circle at 35% 32%, ${C.misturar(p.cor, "#ffffff", 0.6)}, ${p.cor} 55%, ${C.misturar(p.cor, "#05040f", 0.6)})"></span>
          <span><span class="nome"></span><br><span class="linha2 estado ${classeEstado(p)}"></span></span>
          <span class="dir">${banco && banco.pct != null ? "banco " + Math.round(banco.pct) + "%" : ""}<br>${p.commits_7d} commits/sem</span>
        </a>`;
      li.querySelector(".nome").textContent = p.nome;
      li.querySelector(".linha2").textContent = p.estado;
      lista.appendChild(li);
    }
  }

  function desenharPainel(dados) {
    ["girando", "caiu", "parado"].forEach((k) => {
      const el = document.getElementById("p-" + k);
      el.textContent = dados.placar[k];
      if (window.HangarEfeitos) window.HangarEfeitos.contar(el); // conta só na primeira carga
    });
    let coleta = "sem coleta ainda";
    if (dados.coletado_em) {
      const quando = new Date(dados.coletado_em);
      const hoje = new Date().toDateString() === quando.toDateString();
      coleta = "coleta " + (hoje ? "às " : "em " + quando.toLocaleDateString("pt-BR", { day: "numeric", month: "short" }) + " às ")
        + quando.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    }
    document.getElementById("sub-coleta").textContent = `${dados.planetas.length} planetas · ${coleta}`;
    document.getElementById("aviso-demo").hidden = !dados.demonstracao;
    const velho = document.getElementById("aviso-velho");
    if (dados.coleta_velha_min) {
      const m = dados.coleta_velha_min;
      const tempo = m >= 120 ? `${Math.floor(m / 60)} h` : `${m} min`;
      velho.textContent = `Última checagem há ${tempo}: os números podem estar velhos (o servidor pode ter dormido junto com o PC).`;
      velho.hidden = false;
    }

    const caixa = document.getElementById("atencao");
    const itens = document.getElementById("atencao-itens");
    itens.innerHTML = "";
    caixa.hidden = dados.alertas.length === 0;
    for (const a of dados.alertas) {
      const link = document.createElement("a");
      link.className = "alerta";
      link.href = urlPlaneta(a.slug);
      link.innerHTML = `<span class="bola" style="background:${a.cor}"></span><span><b></b> · <span class="txt"></span></span><span class="nivel ${a.nivel}">${a.nivel === "critico" ? "crítico" : "atenção"}</span>`;
      link.querySelector("b").textContent = a.nome;
      link.querySelector(".txt").textContent = a.texto;
      itens.appendChild(link);
    }
  }

  // órbita / lista (lembrado neste aparelho)
  const bOrbita = document.getElementById("modo-orbita");
  const bLista = document.getElementById("modo-lista");
  function modo(m) {
    const ehLista = m === "lista";
    bOrbita.setAttribute("aria-pressed", String(!ehLista));
    bLista.setAttribute("aria-pressed", String(ehLista));
    orbital.hidden = ehLista;
    lista.hidden = !ehLista;
    ehLista ? parar() : iniciar();
    try { localStorage.setItem("hangar-modo", m); } catch (e) { /* sem armazenamento: tudo bem */ }
  }
  bOrbita.addEventListener("click", () => modo("orbita"));
  bLista.addEventListener("click", () => modo("lista"));

  fetch(window.HANGAR.api)
    .then((r) => r.json())
    .then((dados) => {
      desenhar(dados);
      if (window.HANGAR.nasceu) history.replaceState(null, "", location.pathname);
      desenharLista(dados);
      desenharPainel(dados);
      let salvo = "orbita";
      try { salvo = localStorage.getItem("hangar-modo") || "orbita"; } catch (e) { /* ignora */ }
      modo(salvo);
    })
    .catch(() => { document.getElementById("sub-coleta").textContent = "não consegui carregar o sistema"; });
})();
