// Área 10 — Agentes: os agentes do Claude Code de cada projeto. O arquivo é a verdade.
HANGAR_MAPA.areas.push({
  id: "agentes",
  n: 10,
  titulo: "Agentes",
  resumo:
    "Aba da barra de baixo para ver os agentes do Claude Code. Eles são lidos dos arquivos <pasta>/.claude/agents/*.md (cabeçalho YAML + corpo), de cada planeta e de Todos os projetos (a raiz C:\\Cloude Code); agente escrito à mão também aparece, e não há tabela no banco do Hangar. O Claude Code procura agentes subindo da pasta onde a sessão abre até a raiz do repositório: os de um projeto só valem quando o Claude é aberto na pasta dele, e a tela avisa isso. Cada agente mostra nome, descrição (quando usar), tools, modelo e o corpo no modelo O que faz + Passo a passo. Criar, editar e apagar gravam o arquivo de verdade: o formulário segue o modelo Nome, Descrição, Tools (lista montada com Adicionar e Incluir), Modelo e Corpo, com modelos prontos e prévia exata do arquivo; editar recusa se o arquivo mudou fora do Hangar; apagar pede o nome e guarda uma cópia. Os agentes vão para o Git (.gitignore libera .claude/agents).",
  rotas: ["/central/agentes", "/central/agentes/<slug|todos>", "/central/agentes/<slug>/ver?arquivo=...", "/central/agentes/<slug>/novo", "/central/agentes/<slug>/editar", "POST /central/agentes/<slug>/apagar", "POST /central/agentes/previa"],
  arquivos: ["hangar/agentes.py", "hangar/web.py", "hangar/templates/agentes.html", "hangar/templates/agentes_escopo.html", "hangar/templates/agente_ver.html", "hangar/templates/agente_form.html", "hangar/static/js/agente_form.js"],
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
    {
      titulo: "Criar, editar e apagar",
      mermaid: `
flowchart TD
  NV("Novo agente"):::acao --> PR{"Começar de um modelo pronto?"}:::decisao
  PR -->|sim| PRE["Formulário preenchido:<br/>Editor de pauta, Revisor, Testador, Documentador, Explorador, Planejador"]:::estado
  PR -->|não| FO
  PRE --> FO["Nome · Descrição · Tools · Modelo · Corpo (O que faz + Passo a passo) · Onde vale"]:::tela
  FO --> TL("Adicionar tool da lista / Incluir outra"):::acao --> CH["Etiquetas com × , sem repetir"]:::estado
  FO --> PV[/"POST /agentes/previa"/]:::api --> TX["Prévia exata do arquivo"]:::tela
  FO --> SV("Criar / Salvar"):::acao --> VA{"Nome válido? descrição e o que faz?<br/>já existe? mudou fora do Hangar?"}:::decisao
  VA -->|não| ER["Mensagem do que ajustar"]:::erro
  VA -->|sim| GR[["Grava .claude/agents/nome.md<br/>(mantém campos extras) + registro de voo"]]:::calc --> OK["Agente criado / salvo"]:::ok
  AP("Apagar agente"):::acao --> CF{"Digitou o nome exato?"}:::decisao
  CF -->|não| E2["Para apagar, digite o nome exato"]:::erro
  CF -->|sim| CP[["Cópia em dados/agentes-apagados e apaga o arquivo"]]:::calc --> OK2["Agente apagado"]:::ok
`,
    },
  ],
  inventario: [
    { tipo: "aba", nome: "Agentes", acao: "Item da barra de baixo, entre Arquivos e Registro.", onde: "hangar/templates/base.html:32", no: "AB" },
    { tipo: "tela", nome: "Visão geral", acao: "Explica o que é um agente e como chamar (use o agente X); cartão Todos os projetos (raiz) e um por planeta, com quantos agentes e os nomes.", onde: "hangar/web.py:422", no: "EX" },
    { tipo: "cálculo", nome: "Ler os agentes", acao: "Percorre .claude/agents (com subpastas); cabeçalho por PyYAML; tools em texto com vírgulas ou lista; corpo dividido em O que faz e Passo a passo quando tem essas seções.", onde: "hangar/agentes.py:130", no: "LE" },
    { tipo: "aviso", nome: "Onde vale", acao: "Todos os projetos: qualquer sessão aberta na raiz ou dentro dela. Projeto: só quando o Claude é aberto na pasta dele (o Claude Code sobe da pasta da sessão até a raiz, não desce).", onde: "hangar/templates/agentes_escopo.html:11", no: "AV" },
    { tipo: "card", nome: "Cartão do agente", acao: "Nome, modelo, descrição e as tools (ou todas as tools).", onde: "hangar/web.py:432", no: "LI" },
    { tipo: "erro", nome: "Arquivo que o Claude ignora", msg: "sem cabeçalho · cabeçalho YAML com erro · sem name: o Claude trata como documento · sem description: o Claude ignora", onde: "hangar/agentes.py:130", no: "ERR" },
    { tipo: "tela", nome: "Detalhe do agente", acao: "Descrição, tools com o que cada uma faz, modelo, corpo (O que faz + Passo a passo numerado), outros campos do arquivo e o caminho.", onde: "hangar/web.py:442", no: "VE,CK,E404,DET" },
    { tipo: "botão", nome: "Novo agente", acao: "No topo da lista de um escopo; abre o formulário com Onde vale já escolhido.", onde: "hangar/web.py:482", no: "NV" },
    { tipo: "botão", nome: "Modelos prontos", acao: "Editor de pauta, Revisor de código, Testador, Documentador, Explorador do código e Planejador, com os 5 campos preenchidos.", onde: "hangar/agentes.py:32", no: "PR,PRE" },
    { tipo: "campo", nome: "Nome e Descrição", acao: "Nome em letras minúsculas, números e hífen (vira o arquivo); descrição obrigatória: quando o Claude deve usar.", msg: "Nome: use letras minúsculas, números e hífen... · Escreva a descrição: quando o Claude deve usar este agente.", onde: "hangar/agentes.py:171", no: "FO,VA" },
    { tipo: "campo", nome: "Tools", acao: "Escolhe na lista (cada uma com o que faz) e toca em Adicionar; ou digita outra (ex.: de um MCP) e toca em Incluir. Viram etiquetas com ×, sem repetir; lista vazia = todas.", msg: "Use só letras, números, _, -, . e *.", onde: "hangar/static/js/agente_form.js:1", no: "TL,CH" },
    { tipo: "campo", nome: "Modelo", acao: "Sonnet (sugerido), Opus, Haiku ou O mesmo da sessão (inherit).", onde: "hangar/templates/agente_form.html:1" },
    { tipo: "campo", nome: "Corpo", acao: "O que faz (texto) e Passo a passo (um por linha); no arquivo viram ## O que faz e ## Passo a passo numerado.", msg: "Escreva o que o agente faz.", onde: "hangar/agentes.py:198" },
    { tipo: "campo", nome: "Onde vale", acao: "Todos os projetos ou um planeta com pasta; ao editar, fica onde está.", onde: "hangar/templates/agente_form.html:1" },
    { tipo: "API", nome: "Prévia exata", acao: "A cada mudança, o servidor gera o texto que vai para o arquivo.", api: "POST /central/agentes/previa", msg: "Falta ajustar: ...", onde: "hangar/web.py:558", no: "PV,TX" },
    { tipo: "botão", nome: "Criar / Salvar agente", acao: "Grava o arquivo (mantém campos extras do cabeçalho); recusa nome repetido e arquivo alterado fora do Hangar; renomear guarda cópia do antigo; anota no registro de voo do planeta.", msg: "Já existe um agente chamado X aqui. · Este agente foi alterado fora do Hangar desde que você abriu. Recarregue a página e edite de novo. · Agente salvo.", onde: "hangar/agentes.py:209", no: "SV,ER,GR,OK" },
    { tipo: "botão", nome: "Apagar agente", acao: "Na página do agente; exige o nome exato e guarda uma cópia em dados/agentes-apagados.", msg: "Para apagar, digite o nome exato: X · Agente X apagado. Uma cópia ficou em ...", onde: "hangar/web.py:539", no: "AP,CF,E2,CP,OK2" },
  ],
});
