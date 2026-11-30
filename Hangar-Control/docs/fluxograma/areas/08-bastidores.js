// Área 08 — Bastidores: segurança, dados, PWA e API de cadastro.
HANGAR_MAPA.areas.push({
  id: "bastidores",
  n: 8,
  titulo: "Bastidores",
  resumo:
    "Sem login: o Hangar escuta só em 127.0.0.1 e chega no iPhone só pela tailnet. Todo POST passa pela conferência de Origin (o Tailscale entrega tudo como 127.0.0.1) e pelo token CSRF dos formulários. Os dados ficam num SQLite local (dados/hangar.db, fora do Git) com migrações numeradas. Segredos (chave do Neon, chaves do push) só no .env, lidos na hora. A API de cadastro por programa é a única entrada de projeto novo (o Claude chama ao criar um projeto, pela regra do CLAUDE.md da raiz) e pede um token próprio. O PWA tem manifest, ícones e um service worker com tela offline e as fontes guardadas.",
  rotas: ["POST /central/api/planetas", "GET /central/saude", "/central/manifest.webmanifest", "/central/sw.js"],
  arquivos: ["hangar/__init__.py", "hangar/db.py", "hangar/segredos.py", "hangar/seed.py", "hangar/web.py", "hangar/static/js/sw.js", "hangar/static/manifest.webmanifest"],
  diagramas: [
    {
      titulo: "Um POST passando pelas proteções",
      mermaid: `
flowchart TD
  P("POST de um formulário ou programa"):::acao --> OR{"Origin presente e fora da lista?"}:::decisao
  OR -->|sim| F403["403"]:::erro
  OR -->|não| API{"É a API de cadastro?"}:::decisao
  API -->|sim| TK{"X-Hangar-Token confere?"}:::decisao
  TK -->|não| F401["401 token inválido"]:::erro
  TK -->|sim| CRIA[["Cria o planeta, rotas, composição e varre a pasta"]]:::calc --> R201["201 com slug e url"]:::ok
  API -->|não| CS{"Token CSRF válido?"}:::decisao
  CS -->|não| F400["400"]:::erro
  CS -->|sim| ROTA["Rota da tela"]:::ok
  ROTA --> DB[("dados/hangar.db<br/>migrações por user_version")]:::calc
  ENV[(".env: NEON_API_KEY, VAPID_*")]:::ext -.->|lido na hora| ROTA
`,
    },
  ],
  inventario: [
    { tipo: "cálculo", nome: "Conferência de Origin", acao: "Recusa POST de outra origem que não seja a própria, o PC (5055/5056) ou o endereço do iPhone (:8443). Sem Origin = chamada local.", onde: "hangar/__init__.py:103", no: "P,OR,F403" },
    { tipo: "cálculo", nome: "CSRF", acao: "Flask-WTF em todos os formulários; a chave da sessão fica em dados/segredo.txt; o token não expira (o app fica aberto por dias).", onde: "hangar/__init__.py:54", no: "CS,F400,ROTA" },
    { tipo: "API", nome: "Cadastro por programa", acao: "Exige X-Hangar-Token (dados/token-api.txt); aceita nome, proposito, pasta, composicao, rotas, manual, cor. Dispensa CSRF, mas não a conferência de Origin.", api: "POST /central/api/planetas", msg: "token inválido", onde: "hangar/web.py:242", no: "API,TK,F401,CRIA,R201" },
    { tipo: "cálculo", nome: "Banco e migrações", acao: "SQLite com WAL; uma conexão por requisição; 9 migrações (cadastro, varredura, coletas, Neon, sem Neon, regras e alertas, push, fonte da peça, energia).", onde: "hangar/db.py:1", no: "DB" },
    { tipo: "cálculo", nome: "Segredos", acao: "Lidos do .env a cada uso (chave nova vale sem reiniciar); nunca vão para o banco nem para a tela; os testes nunca leem o .env real.", onde: "hangar/segredos.py:17", no: "ENV" },
    { tipo: "cálculo", nome: "Primeira carga", acao: "Com o banco vazio, entram os projetos que já existiam, só com cadastro (sem números inventados), e a pasta é varrida.", onde: "hangar/seed.py:1" },
    { tipo: "API", nome: "Saúde", api: "GET /central/saude", acao: "Responde {ok: true} sem tocar no banco.", onde: "hangar/web.py:330" },
    { tipo: "cálculo", nome: "Versão nos arquivos estáticos", acao: "Todo CSS, JS e ícone sai com ?v=<data de modificação>: o app do iPhone nunca mistura página nova com estilo velho.", onde: "hangar/__init__.py:125" },
    { tipo: "cálculo", nome: "PWA e offline", acao: "Manifest com escopo /central/, ícones, service worker servido em /central/sw.js; rede primeiro e, sem rede, a tela offline; CSS, ícone e fontes guardados.", onde: "hangar/static/js/sw.js:1" },
  ],
});
