// Área 05 — Controle: alertas, regras e coletas.
HANGAR_MAPA.areas.push({
  id: "controle",
  n: 5,
  titulo: "Controle",
  resumo:
    "A aba dos bastidores visíveis. Alertas abertos (com desde quando) e os resolvidos há pouco; o painel Avisos no iPhone (área 07); as Regras, que valem para todos os planetas (amarelo e vermelho em %, dias sem commit para parado, falhas seguidas para a produção cair); e as Coletas automáticas, com o estado de cada uma e um botão Rodar. Os alertas ficam guardados com uma chave estável: abrem uma vez, fecham sozinhos e só avisam de novo se piorarem.",
  rotas: ["/central/controle", "POST /central/controle/regras", "POST /central/coletar/<nome>"],
  arquivos: ["hangar/templates/controle.html", "hangar/repositorio.py", "hangar/agenda.py", "hangar/orbita.py", "hangar/web.py"],
  diagramas: [
    {
      titulo: "Alertas, regras e coletas",
      mermaid: `
flowchart TD
  CT["Controle"]:::tela --> AB["Alertas abertos<br/>planeta · frase · aberto há X"]:::tela
  CT --> RS["Resolvidos há pouco"]:::tela
  CT --> RG("Salvar regras"):::acao --> VR{"Números dentro do limite?<br/>amarelo menor que vermelho?"}:::decisao
  VR -->|não| ER["Valor inválido em ...: use de A a B · O amarelo precisa ser menor que o vermelho."]:::erro
  VR -->|sim| GR[["Grava em config e sincroniza os alertas"]]:::calc --> OK1["Regras salvas."]:::ok
  CT --> COL["Coletas automáticas<br/>rotas, Git, varredura, Neon, backup"]:::tela --> RD("Rodar"):::acao --> RN[/"POST /central/coletar/nome"/]:::api --> OK2["Feito: ... · Problema: ..."]:::ok
  SYNC{{"Depois de cada coleta"}}:::ia --> CMP[["Compara alertas de agora com os guardados"]]:::calc
  CMP -->|novo| AP["Abre, anota alerta: ... e manda push"]:::ok
  CMP -->|amarelo virou vermelho| PI["Avisa de novo"]:::ok
  CMP -->|sumiu| FE["Fecha e anota resolvido: ..."]:::ok
  CMP -->|só mudou o número| NAD["Não avisa"]:::estado
  CT --> VEL["Última checagem de rotas há X min"]:::estado
`,
    },
  ],
  inventario: [
    { tipo: "tela", nome: "Controle", msg: "Alertas, regras e as coletas automáticas.", onde: "hangar/templates/controle.html:1", no: "CT" },
    { tipo: "seção", nome: "Alertas abertos", acao: "Toca e abre a ficha. Sem alerta, mostra a frase de tudo em ordem.", msg: "Nenhum alerta aberto. Tudo em órbita.", onde: "hangar/templates/controle.html:8", no: "AB" },
    { tipo: "seção", nome: "Resolvidos há pouco", acao: "Os 10 últimos, com quando fecharam.", onde: "hangar/templates/controle.html:22", no: "RS" },
    { tipo: "campo", nome: "Regras", acao: "Amarelo (10–99%), vermelho (11–100%), parado depois de (1–365 dias), produção cai depois de (1–10 falhas). Padrão: 80, 95, 30, 2.", api: "POST /central/controle/regras", msg: "Regras salvas. · Valor inválido em ...: use de A a B. · O amarelo (atenção) precisa ser menor que o vermelho (crítico).", onde: "hangar/repositorio.py:338", no: "RG,VR,ER,GR,OK1" },
    { tipo: "seção", nome: "Coletas automáticas", acao: "Cada tarefa com a frequência, quando rodou, o resultado e a bolinha verde/vermelha.", onde: "hangar/templates/controle.html:47", no: "COL" },
    { tipo: "botão", nome: "Rodar", api: "POST /central/coletar/<nome>", msg: "Feito: ... · Problema: ...", onde: "hangar/web.py:365", no: "RD,RN,OK2" },
    { tipo: "cálculo", nome: "Sincronizar alertas", acao: "Chave por tipo (rota:url, recurso:nome, parado): abre o novo, avisa de novo se piorou, fecha o que sumiu; mudança só no número não avisa.", onde: "hangar/repositorio.py:365", no: "SYNC,CMP,AP,PI,FE,NAD" },
    { tipo: "estado", nome: "Coleta velha", acao: "20 minutos ou mais sem checar rotas (a agenda roda só no servir.py e para com o PC dormindo).", onde: "hangar/agenda.py:81", no: "VEL" },
  ],
});
