// Área 03 — Editar ficha e excluir. Projeto novo não tem tela: entra pela API (área 08).
HANGAR_MAPA.areas.push({
  id: "cadastro",
  n: 3,
  titulo: "Editar ficha",
  resumo:
    "Não existe mais tela de Novo planeta: projeto novo entra só pela API local, que o Claude chama ao criar um projeto (regra no CLAUDE.md da raiz; área 08). Editar ficha muda identidade e status (ativo, pausado, arquivado), pasta e repositório, composição, rotas (produção cai e alerta; iPhone e local só ligam/desligam), banco no Neon, recursos medidos à mão e o manual de voo. Excluir exige digitar o nome exato. Toda mudança vai para o registro de voo.",
  rotas: ["/central/planeta/<slug>/editar", "POST /central/planeta/<slug>/excluir"],
  arquivos: ["hangar/templates/editar.html", "hangar/repositorio.py", "hangar/neon.py", "hangar/web.py"],
  diagramas: [
    {
      titulo: "Editar e excluir",
      mermaid: `
flowchart TD
  API[/"Projeto novo: POST /central/api/planetas (área 08)"/]:::api --> ED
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
    { tipo: "API", nome: "Projeto novo só pela API", acao: "A tela Novo planeta saiu (2026-11-30). O cadastro é o POST /central/api/planetas com token, que o Claude chama ao criar um projeto, pela regra do CLAUDE.md da raiz.", onde: "hangar/web.py:242", no: "API" },
    { tipo: "tela", nome: "Editar ficha", onde: "hangar/templates/editar.html:1", no: "ED" },
    { tipo: "campo", nome: "Status", acao: "Ativo, Pausado (desligado de propósito: órbita de fora, sem alerta de parado) ou Arquivado.", onde: "hangar/templates/editar.html:19" },
    { tipo: "campo", nome: "Rotas", acao: "Nome, endereço, tipo (Produção, iPhone, Local, Repositório, Documentação) e monitorar; endereço vazio apaga a linha. Mantém o último estado das URLs que continuam.", msg: "A rota “...” precisa começar com http:// ou https://.", onde: "hangar/templates/editar.html:42", no: "V2,E2" },
    { tipo: "campo", nome: "Banco no Neon", acao: "Lista os projetos da conta Neon; Nenhum desliga e fica lembrado.", msg: "Para medir o banco sozinho, cole a NEON_API_KEY no arquivo Hangar-Control\\.env. · Ligado ao Neon, mas a primeira medição falhou: ...", onde: "hangar/templates/editar.html:60", no: "NEO,MED,SEM" },
    { tipo: "campo", nome: "Recursos medidos à mão", acao: "Nome, usado, limite e unidade (GB e MB viram bytes); um Armazenamento em GB/MB define o tamanho do planeta.", msg: "“...” não é um número (...).", onde: "hangar/templates/editar.html:78" },
    { tipo: "botão", nome: "Salvar ficha", acao: "Grava só o que mudou e anota ficha editada: campos no registro.", msg: "Ficha salva.", onde: "hangar/web.py:82", no: "SAL,REGS" },
    { tipo: "botão", nome: "Excluir de vez", acao: "Exige digitar o nome exato; apaga do Hangar, não a pasta.", msg: "Para excluir, digite o nome exato: X · X saiu do sistema.", onde: "hangar/web.py:133", no: "EX,NOME,E3,APG,SAI" },
  ],
});
