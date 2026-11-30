/* Formulário do agente: lista de tools que vai sendo montada e prévia ao vivo do arquivo. */
(function () {
  "use strict";
  const form = document.getElementById("form-agente");
  if (!form) return;
  const lista = document.getElementById("tools-lista");
  const vazia = document.getElementById("tools-vazia");
  const erroTool = document.getElementById("tool-erro");
  const VALIDA = /^[A-Za-z0-9_.*-]{1,80}$/;

  function tools() { return [...lista.querySelectorAll('input[name="tools"]')].map((i) => i.value); }

  function adicionar(nome) {
    nome = (nome || "").trim();
    erroTool.hidden = true;
    if (!nome) return;
    if (!VALIDA.test(nome)) { erroTool.hidden = false; return; }
    if (tools().includes(nome)) return;
    const chip = document.createElement("span");
    chip.className = "ag-tool";
    const oculto = document.createElement("input");
    oculto.type = "hidden"; oculto.name = "tools"; oculto.value = nome;
    const tirar = document.createElement("button");
    tirar.type = "button"; tirar.textContent = "×"; tirar.dataset.tirar = ""; tirar.setAttribute("aria-label", "Tirar " + nome);
    chip.append(oculto, document.createTextNode(nome), tirar);
    lista.append(chip);
    atualizar();
  }

  document.getElementById("tool-adicionar").addEventListener("click", () => adicionar(document.getElementById("tool-escolha").value));
  const outra = document.getElementById("tool-outra");
  document.getElementById("tool-incluir").addEventListener("click", () => { adicionar(outra.value); if (erroTool.hidden) outra.value = ""; });
  outra.addEventListener("keydown", (ev) => { if (ev.key === "Enter") { ev.preventDefault(); document.getElementById("tool-incluir").click(); } });
  lista.addEventListener("click", (ev) => {
    if (ev.target.closest("[data-tirar]")) { ev.target.closest(".ag-tool").remove(); atualizar(); }
  });

  /* prévia: o servidor gera o texto exato que vai para o arquivo */
  const previa = document.getElementById("previa");
  const previaErro = document.getElementById("previa-erro");
  const csrf = form.querySelector('input[name="csrf_token"]').value;
  let espera;
  function atualizar() {
    vazia.hidden = tools().length > 0;
    clearTimeout(espera);
    espera = setTimeout(async () => {
      const corpo = {
        nome: form.nome.value, descricao: form.descricao.value, tools: tools(), modelo: form.modelo.value,
        o_que_faz: form.o_que_faz.value, passos: form.passos.value,
      };
      try {
        const r = await fetch(previa.dataset.url, {
          method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf }, body: JSON.stringify(corpo),
        });
        const d = await r.json();
        previaErro.hidden = d.ok;
        previaErro.textContent = d.ok ? "" : "Falta ajustar: " + d.erro;
        if (d.ok) previa.textContent = d.texto;
      } catch (e) {
        previaErro.hidden = false;
        previaErro.textContent = "Não consegui gerar a prévia agora.";
      }
    }, 300);
  }
  form.addEventListener("input", atualizar);
  atualizar();
})();
