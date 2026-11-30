// Área 00 — Mapa geral: como se entra no Hangar e como as telas se ligam.
HANGAR_MAPA.areas.push({
  id: "geral",
  n: 0,
  titulo: "Mapa geral",
  resumo:
    "O Hangar Control roda no PC: um Flask servido pelo waitress em 127.0.0.1:5055, que liga sozinho com o Windows pelo atalho \"Hangar Control\" da Inicialização. No iPhone, abre pelo Tailscale em :8443/central (a raiz da 8443 é do Kactus Controle) e pode ser instalado como app na Tela de Início. Tudo fica debaixo de /central. As abas da barra de baixo são Sistema, Arquivos, Agentes, Registro, Controle e Energia; a ficha de cada planeta abre a partir do Sistema, da lista ou de um alerta. Não há tela de cadastro: projeto novo entra pela API local (área 08). No navegador do PC (1024 px ou mais) o layout muda: a barra vira um menu fixo na lateral esquerda, o Sistema mostra as órbitas com o placar ao lado, a ficha deixa o planeta fixo à esquerda com as seções em duas colunas, e as listas viram grade. No celular nada muda. As mensagens de resultado (salvo, agendado, erro) aparecem como uma "ilha" que desce do topo e some sozinha (4 s; erro 8 s), com um check desenhado no sucesso.",
  rotas: ["/", "/central/", "/central/planeta/<slug>", "/central/arquivos", "/central/agentes", "/central/registro", "/central/controle", "/central/energia"],
  arquivos: ["hangar/__init__.py", "hangar/web.py", "hangar/templates/base.html", "servir.py", "instalar_inicio.bat", "iniciar_hangar.bat"],
  diagramas: [
    {
      titulo: "Pontos de entrada e mapa das telas",
      nota: "Seta tracejada = redirecionamento automático.",
      mermaid: `
flowchart TD
  WIN("Entrar no Windows"):::acao --> LNK["Atalho Hangar Control<br/>na Inicialização"]:::ext --> SRV[["servir.py<br/>waitress 127.0.0.1:5055 + agenda"]]:::calc
  PC("Navegador do PC<br/>127.0.0.1:5055"):::acao --> RAIZ["/"]:::estado
  RAIZ -.-> SIS
  IPH("iPhone · ícone da Tela de Início<br/>:8443/central pelo Tailscale"):::acao --> TS["tailscale serve<br/>--set-path=/central"]:::ext --> NO{"Servidor no ar?"}:::decisao
  NO -->|não| OFF["O Hangar está fora de alcance<br/>offline.html (service worker)"]:::erro
  NO -->|sim| SIS
  subgraph ABAS["Barra de baixo"]
    SIS["Sistema<br/>órbitas e planetas"]:::tela
    ARQ["Arquivos<br/>documentos de cada projeto"]:::tela
    AGE["Agentes<br/>do Claude Code"]:::tela
    REG["Registro de voo"]:::tela
    CTL["Controle<br/>alertas, regras, coletas, avisos"]:::tela
    ENE["Energia<br/>desligar, reiniciar, suspender"]:::tela
  end
  SIS -->|tocar no planeta| FICHA["Ficha do planeta"]:::tela
  CTL -->|tocar no alerta| FICHA
  REG -->|tocar no evento| FICHA
  FICHA -->|Editar ficha| EDT["Editar ficha"]:::tela
  APIC[/"POST /central/api/planetas<br/>(Claude, ao criar projeto)"/]:::api -->|planeta novo| SIS
`,
    },
  ],
  inventario: [
    { tipo: "tela", nome: "Raiz /", acao: "Redireciona para /central/, onde mora tudo.", onde: "hangar/__init__.py:124", no: "RAIZ" },
    { tipo: "estado", nome: "Hangar fora de alcance", acao: "Com o PC desligado ou fora do Tailscale, o service worker mostra a tela offline guardada.", msg: "O Hangar está fora de alcance · O PC pode estar desligado ou fora do Tailscale. Ligue o PC e abra de novo.", onde: "hangar/static/offline.html:1", no: "OFF" },
    { tipo: "card", nome: "Barra de baixo", acao: "Sistema, Arquivos, Agentes, Registro, Controle e Energia; a aba atual fica destacada. No PC vira menu lateral com o nome Hangar. Projeto novo não tem tela: entra pela API.", onde: "hangar/templates/base.html:27", no: "SIS,ARQ,AGE,REG,CTL,ENE,APIC" },
    { tipo: "API", nome: "Publicação no iPhone", acao: "tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central (só na tailnet, nunca Funnel).", onde: "README.md", no: "TS" },
    { tipo: "cálculo", nome: "Servidor de uso diário", acao: "Waitress na 5055 com ProxyFix; sai quieto se já houver um Hangar na porta; log em dados/hangar.log; liga a agenda de coletas.", onde: "servir.py:36", no: "SRV" },
    { tipo: "botão", nome: "Atalho da Inicialização", acao: "Criado pelo instalar_inicio.bat (rodar pelo Explorer: o app Claude grava numa pasta virtual).", onde: "instalar_inicio.bat:1", no: "LNK,WIN" },
    { tipo: "aviso", nome: "Mensagem ilha", acao: "Pílula fixa no topo que desce e some sozinha (4 s; erro 8 s); tocar fecha. Sucesso com check desenhado, erro com ! vermelho. Movimento reduzido: sem animação.", onde: "hangar/static/js/efeitos.js:1" },
  ],
});
