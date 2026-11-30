/* Pop-up das peças da Composição: tocar numa peça (ou numa das outras opções) abre a folha com a explicação. */
(function () {
  "use strict";
  const pop = document.getElementById("pop-peca");
  if (!pop || typeof pop.showModal !== "function") return;
  const el = (id) => document.getElementById(id);

  function abrir(botao) {
    const d = botao.dataset;
    const opcao = d.tipo === "opcao";
    pop.dataset.area = d.a || "";
    el("pop-area").textContent = d.rotulo || "";
    el("pop-nome-txt").textContent = d.nome || "";
    const versao = el("pop-versao");
    versao.textContent = d.versao ? "v" + d.versao : "";
    versao.hidden = !d.versao;
    el("pop-faz").textContent = d.faz || "";
    el("pop-sobre").textContent = d.sobre || "O Hangar ainda não conhece esta peça. Ela aparece aqui porque está no código do app.";
    el("pop-uso-t").textContent = opcao ? "Como ajudaria no seu app" : "Para que serve no seu app";
    el("pop-uso-t").hidden = !d.uso;
    el("pop-uso").hidden = !d.uso;
    el("pop-uso").textContent = d.uso || "";
    el("pop-fonte").textContent = opcao
      ? "Não está instalada neste app: é só uma ideia."
      : d.origem === "manual"
        ? "Cadastrada à mão em Editar ficha."
        : d.fonte ? "Aparece em " + d.fonte : "";
    pop.showModal();
  }

  document.addEventListener("click", (e) => {
    const botao = e.target.closest("[data-peca]");
    if (botao) return abrir(botao);
    if (e.target.closest("[data-fechar]")) pop.close();
  });
  // tocar fora da folha (no fundo escurecido) fecha
  pop.addEventListener("click", (e) => { if (e.target === pop) pop.close(); });
})();
