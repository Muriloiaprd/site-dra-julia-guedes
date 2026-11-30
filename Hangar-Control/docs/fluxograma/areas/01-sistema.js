// Área 01 — Sistema: a tela inicial com as órbitas.
HANGAR_MAPA.areas.push({
  id: "sistema",
  n: 1,
  titulo: "Sistema (órbitas)",
  resumo:
    "A tela inicial desenha o sistema solar dos projetos a partir de GET /central/api/sistema. Cada planeta tem um tamanho (banco usado, escala log), uma velocidade (commits da semana; sem commit não gira), uma órbita (interna = no ar agora, meio = desligado ou local, fora = parado, pausado ou arquivado) e um halo quando há alerta. Embaixo ficam o cartão Precisa de você e o placar girando · caiu · parado. Dá para trocar para Lista, coletar na hora e ver o aviso de coleta velha.",
  rotas: ["/central/", "GET /central/api/sistema", "POST /central/coletar"],
  arquivos: ["hangar/templates/sistema.html", "hangar/static/js/orbita.js", "hangar/static/js/cores.js", "hangar/orbita.py", "hangar/web.py"],
  diagramas: [
    {
      titulo: "Do dado ao planeta na tela",
      mermaid: `
flowchart TD
  ABRE("Abre o Sistema"):::acao --> API[/"GET /central/api/sistema"/]:::api
  API -->|falhou| ERR["não consegui carregar o sistema"]:::erro
  API --> CALC[["Para cada projeto:<br/>tamanho = banco (log)<br/>velocidade = commits 7 dias<br/>órbita = estado<br/>halo = alerta"]]:::calc
  CALC --> MODO{"Órbita ou Lista?<br/>(lembrado no aparelho)"}:::decisao
  MODO -->|Órbita| CEU["Céu: sol H, 3 órbitas, planetas girando"]:::tela
  MODO -->|Lista| LISTA["Lista: alertas primeiro, banco % e commits/sem"]:::tela
  CEU --> TOQ("Encosta o dedo no céu"):::acao --> DEV[["Órbitas a 15% da velocidade"]]:::calc
  CEU --> TAP("Toca num planeta"):::acao --> ZOOM[["Zoom de 400 ms até o planeta"]]:::calc --> FICHA["Ficha do planeta"]:::tela
  LISTA --> FICHA
  CALC --> AT{"Algum alerta?"}:::decisao
  AT -->|sim| PDV["Precisa de você<br/>planeta · frase · crítico/atenção"]:::tela
  AT -->|não| PLA["Placar girando · caiu · parado"]:::tela
  PDV --> PLA
  API --> VEL{"Última checagem há 20 min ou mais?"}:::decisao
  VEL -->|sim| AV["Última checagem há X: os números podem estar velhos"]:::estado
  ABRE --> COL("Coletar agora"):::acao --> PC[/"POST /central/coletar<br/>rotas + Git + Neon"/]:::api --> FL["Coleta feita: ..."]:::ok
  NASC("Volta do Novo planeta<br/>?nasceu=slug"):::acao --> NS[["Planeta sai do sol e entra na órbita"]]:::calc --> CEU
`,
    },
  ],
  inventario: [
    { tipo: "tela", nome: "Sistema", acao: "Cabeçalho Hangar, N planetas · coleta às HH:MM, e o céu em SVG.", onde: "hangar/templates/sistema.html:21", no: "CEU,ABRE" },
    { tipo: "API", nome: "Dados do sistema", acao: "Planetas, placar, alertas, hora da última coleta e minutos de coleta velha.", api: "GET /central/api/sistema", onde: "hangar/web.py:36", no: "API" },
    { tipo: "cálculo", nome: "Tamanho, velocidade, órbita e halo", acao: "1 MB → raio 8, 1 GB → raio 20 (log); 3 + 4·log2(1+commits) graus/s, até 24; órbita pelas regras; halo pelo pior alerta.", onde: "hangar/orbita.py:79", no: "CALC" },
    { tipo: "erro", nome: "Falha ao carregar", msg: "não consegui carregar o sistema", onde: "hangar/static/js/orbita.js:220", no: "ERR" },
    { tipo: "botão", nome: "Órbita · Lista", acao: "Troca a vista; a escolha fica guardada no aparelho (localStorage). Na lista, a animação para.", onde: "hangar/templates/sistema.html:14", no: "MODO,LISTA" },
    { tipo: "cálculo", nome: "Desacelerar no toque", acao: "Com o dedo no céu, as órbitas vão a 15% para facilitar acertar o planeta; o alvo de toque tem no mínimo 44 px.", onde: "hangar/static/js/orbita.js:131", no: "TOQ,DEV" },
    { tipo: "botão", nome: "Tocar no planeta", acao: "Em navegador com transição entre páginas (Chrome 126+, Safari 18.2+), o planeta tocado cresce e vira o planeta da ficha; nos outros, zoom de ~400 ms até o planeta. Com Reduzir movimento, abre direto. Teclado: Enter ou espaço.", onde: "hangar/static/js/orbita.js:116", no: "TAP,ZOOM" },
    { tipo: "card", nome: "Precisa de você", acao: "Só aparece com alerta: bolinha da cor do planeta, nome, frase e o selo crítico/atenção; toca e abre a ficha.", onde: "hangar/templates/sistema.html:29", no: "AT,PDV" },
    { tipo: "card", nome: "Placar", acao: "Os números contam de 0 até o valor na primeira carga. girando = commit na semana; caiu = produção fora do ar; parado = órbita de fora. Quem está só quieto não entra.", onde: "hangar/orbita.py:177", no: "PLA" },
    { tipo: "estado", nome: "Coleta velha", msg: "Última checagem há X: os números podem estar velhos (o servidor pode ter dormido junto com o PC).", onde: "hangar/static/js/orbita.js:175", no: "VEL,AV" },
    { tipo: "botão", nome: "Coletar agora", acao: "Roda rotas, Git e Neon na hora e sincroniza os alertas.", api: "POST /central/coletar", msg: "Coleta feita: ... · Coleta com problema: ...", onde: "hangar/web.py:183", no: "COL,PC,FL" },
    { tipo: "estado", nome: "Planeta nascendo", acao: "Depois do Novo planeta, o planeta sai do sol e cresce até a órbita em 1,6 s.", onde: "hangar/static/js/orbita.js:75", no: "NASC,NS" },
    { tipo: "estado", nome: "Movimento reduzido e segundo plano", acao: "Com Reduzir movimento, nada gira nem pulsa; com o app em segundo plano, a animação pausa.", onde: "hangar/static/js/orbita.js:134" },
  ],
});
