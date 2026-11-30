// Área 02 — Ficha do planeta.
HANGAR_MAPA.areas.push({
  id: "planeta",
  n: 2,
  titulo: "Ficha do planeta",
  resumo:
    "A ficha de um projeto. No topo, o planeta grande com anéis (recursos: o arco preenchido é o % usado), luas (rotas: acesa = responde) e camadas de atmosfera (uma por tecnologia). Embaixo, em painéis de vidro: Precisa de você, Propósito, Composição, Anéis com o histórico ao tocar e as branches do Neon, Luas com o tempo de resposta, Manual de voo com portas e nomes do .env, Missões clicáveis e o Registro de voo do planeta.",
  rotas: ["/central/planeta/<slug>", "POST /central/planeta/<slug>/varrer", "POST /central/planeta/<slug>/missoes", "POST /central/planeta/<slug>/missoes/<id>/alternar", "POST /central/planeta/<slug>/missoes/<id>/remover"],
  arquivos: ["hangar/templates/planeta.html", "hangar/static/js/planeta.js", "hangar/repositorio.py", "hangar/web.py"],
  diagramas: [
    {
      titulo: "O que a ficha mostra e o que dá para fazer nela",
      mermaid: `
flowchart TD
  IN("Abre a ficha"):::acao --> OB[/"obter(slug)"/]:::api
  OB -->|não existe| N404["404"]:::erro
  OB --> CENA["Planeta com anéis, luas e atmosfera"]:::tela
  CENA --> TOP["Nome · estado · último commit · arquivos sem commit"]:::tela
  TOP --> PAIN["Painéis: propósito, composição, anéis, luas, manual, missões, registro"]:::tela
  PAIN --> AN("Toca num anel"):::acao --> HIST["Histórico em linha<br/>tracejado = 80%"]:::tela
  PAIN --> LUA("Toca numa lua"):::acao --> LINK["Abre o endereço em outra aba"]:::ext
  PAIN --> VAR("Varrer pasta"):::acao --> VP[/"POST .../varrer"/]:::api
  VP -->|sem pasta| VE["A pasta deste planeta não existe ou não foi informada."]:::erro
  VP -->|ok| VO["Pasta varrida: entrou X; saiu Y · nada mudou"]:::ok
  PAIN --> MC("Marca a missão"):::acao --> MA[/"POST .../alternar"/]:::api --> MR["missão cumprida no registro"]:::ok
  PAIN --> MN("Adicionar missão"):::acao --> MP[/"POST .../missoes"/]:::api
  MP -->|vazia| ME["Escreva a missão."]:::erro
  PAIN --> MX("× na missão"):::acao --> MD[/"POST .../remover"/]:::api
  TOP --> ED("Editar ficha"):::acao --> EDT["Editar ficha (área 03)"]:::tela
`,
    },
  ],
  inventario: [
    { tipo: "tela", nome: "Ficha do planeta", acao: "Voltar ao Sistema, Editar ficha, cena, nome e selo do estado (e do status, se não for ativo).", onde: "hangar/templates/planeta.html:1", no: "IN,TOP" },
    { tipo: "erro", nome: "Planeta inexistente", acao: "Slug que não existe dá 404.", onde: "hangar/web.py:50", no: "N404" },
    { tipo: "cálculo", nome: "Cena: anéis, luas e atmosfera", acao: "Cada recurso vira um anel inclinado (metade atrás, metade na frente do planeta); cor do arco: do planeta, amarelo ≥ 80%, vermelho ≥ 95%. Luas giram e passam por trás. Até 5 camadas de atmosfera, uma por tecnologia.", onde: "hangar/static/js/planeta.js:1", no: "CENA" },
    { tipo: "card", nome: "Último commit", acao: "último commit X · N na semana · N arquivos sem commit.", onde: "hangar/templates/planeta.html:17", no: "TOP" },
    { tipo: "seção", nome: "Composição", acao: "Detectadas primeiro (na ordem da varredura: framework e banco antes), depois as digitadas à mão.", onde: "hangar/templates/planeta.html:34", no: "PAIN" },
    { tipo: "seção", nome: "Anéis · recursos", acao: "Cabeçalho do Neon (projeto, PG, renova em), cada recurso com selo Neon, usado / limite · %, barra e histórico ao tocar; branches do Neon com as esquecidas.", msg: "Nenhum recurso medido ainda. Ligue um projeto do Neon ou cadastre à mão em Editar ficha. · O histórico aparece depois da segunda medição.", onde: "hangar/templates/planeta.html:41", no: "AN,HIST" },
    { tipo: "seção", nome: "Luas · rotas", acao: "Nome, responde / sem resposta / nunca checada / só link, tempo em ms e o endereço.", msg: "Sem rotas: este planeta ainda não tem endereço.", onde: "hangar/templates/planeta.html:85", no: "LUA,LINK" },
    { tipo: "seção", nome: "Manual de voo", acao: "Texto livre, portas declaradas, nomes das variáveis do .env (nunca os valores), pasta e quando foi varrida.", onde: "hangar/templates/planeta.html:100", no: "PAIN" },
    { tipo: "botão", nome: "Varrer pasta", api: "POST /central/planeta/<slug>/varrer", msg: "Pasta varrida: entrou ...; saiu .... · Pasta varrida: nada mudou na composição. · A pasta deste planeta não existe ou não foi informada.", onde: "hangar/web.py:181", no: "VAR,VP,VE,VO" },
    { tipo: "botão", nome: "Marcar missão", acao: "Marca ou desmarca; ao marcar, entra missão cumprida: ... no registro.", api: "POST /central/planeta/<slug>/missoes/<id>/alternar", onde: "hangar/web.py:220", no: "MC,MA,MR" },
    { tipo: "campo", nome: "Nova missão", acao: "Até 200 letras.", api: "POST /central/planeta/<slug>/missoes", msg: "Escreva a missão.", onde: "hangar/templates/planeta.html:137", no: "MN,MP,ME" },
    { tipo: "botão", nome: "Remover missão (×)", api: "POST /central/planeta/<slug>/missoes/<id>/remover", onde: "hangar/web.py:229", no: "MX,MD" },
    { tipo: "seção", nome: "Registro de voo do planeta", acao: "Os últimos 30 eventos: cadastro, edições, commits, quedas e voltas, alertas, missões, Neon.", msg: "Nada registrado ainda.", onde: "hangar/templates/planeta.html:145" },
  ],
});
