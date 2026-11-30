// Área 10 — Agentes: os agentes do Claude Code de cada projeto. O arquivo é a verdade.
HANGAR_MAPA.areas.push({
  id: "agentes",
  n: 10,
  titulo: "Agentes",
  resumo:
    "Aba da barra de baixo para ver os agentes do Claude Code. Eles são lidos dos arquivos <pasta>/.claude/agents/*.md (cabeçalho YAML + corpo), de cada planeta e de Todos os projetos (a raiz C:\\Cloude Code); agente escrito à mão também aparece, e não há tabela no banco do Hangar. O Claude Code procura agentes subindo da pasta onde a sessão abre até a raiz do repositório: os de um projeto só valem quando o Claude é aberto na pasta dele, e a tela avisa isso. Cada agente mostra nome, descrição (quando usar), tools, modelo e o corpo no modelo O que faz + Passo a passo.",
  rotas: ["/central/agentes", "/central/agentes/<slug|todos>", "/central/agentes/<slug>/ver?arquivo=..."],
  arquivos: ["hangar/agentes.py", "hangar/web.py", "hangar/templates/agentes.html", "hangar/templates/agentes_escopo.html", "hangar/templates/agente_ver.html"],
  diagramas: [
    {
      titulo: "Ver os agentes",
      mermaid: `
flowchart TD
  AB("Toca em Agentes"):::acao --> EX["O que é um agente e como chamar<br/>+ Todos os projetos + um cartão por planeta"]:::tela
  EX --> ES("Toca num cartão"):::acao --> LE[["Lê .claude/agents/*.md da pasta<br/>(cabeçalho YAML + corpo)"]]:::calc
  LE --> AV["Aviso: onde este agente vale"]:::estado
  LE --> LI["Cartões: nome, modelo, descrição, tools"]:::tela
  LE -->|arquivo sem name, sem description ou YAML quebrado| ERR["Atenção: o Claude ignora este arquivo"]:::erro
  LI --> VE("Toca num agente"):::acao --> CK{"Arquivo dentro de .claude/agents e .md?"}:::decisao
  CK -->|não| E404["404"]:::erro
  CK -->|sim| DET["Descrição · Tools com o que fazem · Modelo<br/>Corpo: O que faz + Passo a passo · outros campos"]:::tela
`,
    },
  ],
  inventario: [
    { tipo: "aba", nome: "Agentes", acao: "Item da barra de baixo, entre Arquivos e Registro.", onde: "hangar/templates/base.html:32", no: "AB" },
    { tipo: "tela", nome: "Visão geral", acao: "Explica o que é um agente e como chamar (use o agente X); cartão Todos os projetos (raiz) e um por planeta, com quantos agentes e os nomes.", onde: "hangar/web.py:421", no: "EX" },
    { tipo: "cálculo", nome: "Ler os agentes", acao: "Percorre .claude/agents (com subpastas); cabeçalho por PyYAML; tools em texto com vírgulas ou lista; corpo dividido em O que faz e Passo a passo quando tem essas seções.", onde: "hangar/agentes.py:130", no: "LE" },
    { tipo: "aviso", nome: "Onde vale", acao: "Todos os projetos: qualquer sessão aberta na raiz ou dentro dela. Projeto: só quando o Claude é aberto na pasta dele (o Claude Code sobe da pasta da sessão até a raiz, não desce).", onde: "hangar/templates/agentes_escopo.html:11", no: "AV" },
    { tipo: "card", nome: "Cartão do agente", acao: "Nome, modelo, descrição e as tools (ou todas as tools).", onde: "hangar/web.py:431", no: "LI" },
    { tipo: "erro", nome: "Arquivo que o Claude ignora", msg: "sem cabeçalho · cabeçalho YAML com erro · sem name: o Claude trata como documento · sem description: o Claude ignora", onde: "hangar/agentes.py:130", no: "ERR" },
    { tipo: "tela", nome: "Detalhe do agente", acao: "Descrição, tools com o que cada uma faz, modelo, corpo (O que faz + Passo a passo numerado), outros campos do arquivo e o caminho.", onde: "hangar/web.py:441", no: "VE,CK,E404,DET" },
  ],
});
