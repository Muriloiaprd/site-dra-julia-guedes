// Área 04 — Registro de voo geral.
HANGAR_MAPA.areas.push({
  id: "registro",
  n: 4,
  titulo: "Registro de voo",
  resumo:
    "A linha do tempo de todos os planetas, do mais novo para o mais antigo, agrupada por dia (Hoje, Ontem, 27 nov). Cada linha tem a hora, a bolinha da cor do planeta, o nome e o que aconteceu. Os eventos nascem sozinhos: cadastro, edições da ficha, mudança de status, composição que mudou, commits novos, rota que caiu ou voltou (ligou ou desligou), recurso que passou de 80%/95%, alerta aberto ou resolvido, missão cumprida e Neon desligado.",
  rotas: ["/central/registro"],
  arquivos: ["hangar/templates/registro.html", "hangar/repositorio.py"],
  diagramas: [
    {
      titulo: "De onde vêm os eventos",
      mermaid: `
flowchart LR
  CAD("Cadastro e edições"):::acao --> EV[("eventos")]:::calc
  MIS("Missão cumprida"):::acao --> EV
  GIT{{"Commits novos (Git)"}}:::ia --> EV
  ROT{{"Rota caiu ou voltou"}}:::ia --> EV
  NEO{{"Recurso passou de 80/95%"}}:::ia --> EV
  ALE{{"Alerta aberto ou resolvido"}}:::ia --> EV
  VAR{{"Composição mudou"}}:::ia --> EV
  EV --> TELA["Registro de voo<br/>agrupado por dia"]:::tela
  EV --> FICHA["Registro do planeta (últimos 30)"]:::tela
  TELA -->|tocar| PL["Ficha do planeta"]:::tela
`,
    },
  ],
  inventario: [
    { tipo: "tela", nome: "Registro de voo", acao: "Os últimos 150 eventos, por dia; tocar abre a ficha.", msg: "Nada registrado ainda. Os commits e as quedas aparecem aqui depois da primeira coleta.", onde: "hangar/templates/registro.html:1", no: "TELA,PL" },
    { tipo: "cálculo", nome: "Agrupar por dia", acao: "Hoje, Ontem ou dia e mês (com ano se for outro).", onde: "hangar/repositorio.py:512", no: "EV" },
    { tipo: "cálculo", nome: "Gravar evento", acao: "Todos os módulos usam a mesma função; commits entram com a hora do próprio commit.", onde: "hangar/repositorio.py:75", no: "CAD,MIS,GIT,ROT,NEO,ALE,VAR" },
  ],
});
