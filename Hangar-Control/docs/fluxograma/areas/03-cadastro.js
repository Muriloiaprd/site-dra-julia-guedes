// Área 03 — Novo planeta, Editar ficha e excluir.
HANGAR_MAPA.areas.push({
  id: "cadastro",
  n: 3,
  titulo: "Novo planeta e Editar ficha",
  resumo:
    "Novo planeta cadastra um projeto com nome, propósito, pasta (com sugestões das pastas que ainda não viraram planeta) e cor; ao escolher a pasta, a composição detectada já aparece. Editar ficha muda identidade e status (ativo, pausado, arquivado), pasta e repositório, composição, rotas (produção cai e alerta; iPhone e local só ligam/desligam), banco no Neon, recursos medidos à mão e o manual de voo. Excluir exige digitar o nome exato. Toda mudança vai para o registro de voo.",
  rotas: ["/central/novo", "/central/planeta/<slug>/editar", "POST /central/planeta/<slug>/excluir", "GET /central/api/detectar"],
  arquivos: ["hangar/templates/novo.html", "hangar/templates/editar.html", "hangar/repositorio.py", "hangar/neon.py", "hangar/web.py"],
  diagramas: [
    {
      titulo: "Cadastrar, editar e excluir",
      mermaid: `
flowchart TD
  NV["Novo planeta"]:::tela --> PAS("Escolhe a pasta<br/>ou toca numa sugestão"):::acao --> DET[/"GET /central/api/detectar"/]:::api --> COMP["Composição preenchida"]:::estado
  NV --> OK("Colocar em órbita"):::acao --> VAL{"Nome preenchido?"}:::decisao
  VAL -->|não| E1["Dê um nome ao planeta."]:::erro
  VAL -->|sim| CR[["Cria o planeta, cor livre sugerida,<br/>varre a pasta, anota no registro"]]:::calc --> NASCE["Sistema com o planeta nascendo"]:::ok
  ED["Editar ficha"]:::tela --> SAL("Salvar ficha"):::acao --> V2{"Rotas com http(s)://?<br/>números válidos?"}:::decisao
  V2 -->|não| E2["A rota precisa começar com http:// ou https:// · não é um número"]:::erro
  V2 -->|sim| NEO{"Mudou o banco no Neon?"}:::decisao
  NEO -->|sim| MED[/"Liga e mede na hora (API do Neon)"/]:::ext
  NEO -->|Nenhum| SEM[["Marca sem Neon:<br/>a ligação automática não religa"]]:::calc
  MED --> REGS["Ficha salva. · ficha editada: ... no registro"]:::ok
  SEM --> REGS
  NEO -->|não| REGS
  ED --> EX("Excluir de vez"):::acao --> NOME{"Digitou o nome exato?"}:::decisao
  NOME -->|não| E3["Para excluir, digite o nome exato"]:::erro
  NOME -->|sim| APG[["Apaga ficha, missões e registro<br/>(não mexe na pasta)"]]:::calc --> SAI["X saiu do sistema."]:::ok
`,
    },
  ],
  inventario: [
    { tipo: "tela", nome: "Novo planeta", msg: "Cadastre um projeto. Depois dá para completar tudo em Editar ficha.", onde: "hangar/templates/novo.html:1", no: "NV" },
    { tipo: "campo", nome: "Pasta no PC", acao: "Lista e botões com as pastas da raiz que ainda não viraram planeta; tocar preenche pasta e nome e detecta a composição.", api: "GET /central/api/detectar", onde: "hangar/templates/novo.html:19", no: "PAS,DET,COMP" },
    { tipo: "campo", nome: "Cor do planeta", acao: "Oito cores; vem marcada a primeira ainda não usada.", onde: "hangar/templates/novo.html:28" },
    { tipo: "botão", nome: "Colocar em órbita", acao: "Cria, varre a pasta e volta ao Sistema com o planeta nascendo.", msg: "Dê um nome ao planeta. · Nome muito longo (até 60 letras).", onde: "hangar/web.py:82", no: "OK,VAL,E1,CR,NASCE" },
    { tipo: "tela", nome: "Editar ficha", onde: "hangar/templates/editar.html:1", no: "ED" },
    { tipo: "campo", nome: "Status", acao: "Ativo, Pausado (desligado de propósito: órbita de fora, sem alerta de parado) ou Arquivado.", onde: "hangar/templates/editar.html:19" },
    { tipo: "campo", nome: "Rotas", acao: "Nome, endereço, tipo (Produção, iPhone, Local, Repositório, Documentação) e monitorar; endereço vazio apaga a linha. Mantém o último estado das URLs que continuam.", msg: "A rota “...” precisa começar com http:// ou https://.", onde: "hangar/templates/editar.html:42", no: "V2,E2" },
    { tipo: "campo", nome: "Banco no Neon", acao: "Lista os projetos da conta Neon; Nenhum desliga e fica lembrado.", msg: "Para medir o banco sozinho, cole a NEON_API_KEY no arquivo Hangar-Control\\.env. · Ligado ao Neon, mas a primeira medição falhou: ...", onde: "hangar/templates/editar.html:60", no: "NEO,MED,SEM" },
    { tipo: "campo", nome: "Recursos medidos à mão", acao: "Nome, usado, limite e unidade (GB e MB viram bytes); um Armazenamento em GB/MB define o tamanho do planeta.", msg: "“...” não é um número (...).", onde: "hangar/templates/editar.html:78" },
    { tipo: "botão", nome: "Salvar ficha", acao: "Grava só o que mudou e anota ficha editada: campos no registro.", msg: "Ficha salva.", onde: "hangar/web.py:119", no: "SAL,REGS" },
    { tipo: "botão", nome: "Excluir de vez", acao: "Exige digitar o nome exato; apaga do Hangar, não a pasta.", msg: "Para excluir, digite o nome exato: X · X saiu do sistema.", onde: "hangar/web.py:170", no: "EX,NOME,E3,APG,SAI" },
  ],
});
