// Área 02 — Ficha do planeta.
HANGAR_MAPA.areas.push({
  id: "planeta",
  n: 2,
  titulo: "Ficha do planeta",
  resumo:
    "A ficha de um projeto. No topo, o planeta grande com anéis (recursos: o arco preenchido é o % usado), luas (endereços: acesa = responde) e camadas de atmosfera (uma por tecnologia). Embaixo, em painéis de vidro e em linguagem clara: Precisa de você, Propósito, Composição separada por área (Telas, Servidor, Banco, IA, Avisos, Vídeo e imagem, App no PC), cada peça com versão e o que ela faz, mais Outras opções por área; Anéis com título claro, explicação, % grande, barra com as marcas de atenção e crítico, quanto sobra e o histórico ao tocar; Luas agrupadas por onde abrem (internet, iPhone, PC, código); Manual de voo em passos numerados, portas com o endereço que usa cada uma e as chaves do .env em grupos; Missões; e o Registro de voo agrupado por dia, com etiqueta por tipo.",
  rotas: ["/central/planeta/<slug>", "POST /central/planeta/<slug>/varrer", "POST /central/planeta/<slug>/missoes", "POST /central/planeta/<slug>/missoes/<id>/alternar", "POST /central/planeta/<slug>/missoes/<id>/remover"],
  arquivos: ["hangar/templates/planeta.html", "hangar/static/js/planeta.js", "hangar/static/js/ficha.js", "hangar/catalogo.py", "hangar/repositorio.py", "hangar/web.py", "hangar/static/css/hangar.css"],
  diagramas: [
    {
      titulo: "O que a ficha mostra e o que dá para fazer nela",
      mermaid: `
flowchart TD
  IN("Abre a ficha"):::acao --> OB[/"obter(slug)"/]:::api
  OB -->|não existe| N404["404"]:::erro
  OB --> CLARA[["Catálogo: peças por área, outras opções,<br/>recursos explicados, endereços e registro por dia"]]:::calc
  CLARA --> CENA["Planeta com anéis, luas e atmosfera"]:::tela
  CENA --> TOP["Nome · estado · último commit · arquivos sem commit"]:::tela
  TOP --> PAIN["Painéis: propósito, composição, anéis, luas, manual, missões, registro"]:::tela
  PAIN --> PEC("Toca numa peça ou numa opção"):::acao --> POP["Pop-up: o que é, para que serve no seu app,<br/>onde aparece (arquivo) ou é só uma ideia"]:::tela
  PAIN --> OP("Outras opções que caberiam aqui"):::acao --> OPS["Ideias por área, sem repetir o que já usa<br/>(e onde publicar, se for só site)"]:::tela
  PAIN --> AN("Toca num recurso"):::acao --> HIST["Histórico em linha<br/>tracejado = atenção"]:::tela
  PAIN --> LUA("Toca num endereço"):::acao --> LINK["Abre em outra aba"]:::ext
  PAIN --> VAR("Varrer pasta"):::acao --> VP[/"POST .../varrer"/]:::api
  VP -->|sem pasta| VE["A pasta deste planeta não existe ou não foi informada."]:::erro
  VP -->|ok| VO["Pasta varrida: entrou X; saiu Y · nada mudou"]:::ok
  PAIN --> MC("Marca a missão"):::acao --> MA[/"POST .../alternar"/]:::api --> MR["Missão cumprida no registro"]:::ok
  PAIN --> MN("Adicionar missão"):::acao --> MP[/"POST .../missoes"/]:::api
  MP -->|vazia| ME["Escreva a missão."]:::erro
  PAIN --> MX("× na missão"):::acao --> MD[/"POST .../remover"/]:::api
  TOP --> ED("Editar ficha"):::acao --> EDT["Editar ficha (área 03)"]:::tela
`,
    },
  ],
  inventario: [
    { tipo: "tela", nome: "Ficha do planeta", acao: "Voltar ao Sistema, Editar ficha, cena, nome e selo do estado (e do status, se não for ativo).", onde: "hangar/templates/planeta.html:1", no: "IN,TOP" },
    { tipo: "erro", nome: "Planeta inexistente", acao: "Slug que não existe dá 404.", onde: "hangar/web.py:67", no: "N404" },
    { tipo: "cálculo", nome: "Ficha em linguagem clara", acao: "Monta peças por área, outras opções, grupos do .env, recursos com título e explicação, endereços por tipo, portas ligadas às rotas, passos do manual e registro por dia.", onde: "hangar/repositorio.py:463", no: "CLARA,OB" },
    { tipo: "cálculo", nome: "Catálogo de peças", acao: "Texto fixo: área, o que cada peça faz e, para o pop-up, o que é e para que serve (todas as peças e opções têm texto; teste garante). A varredura guarda o arquivo onde achou cada peça (coluna fonte, migração 8).", onde: "hangar/catalogo.py:140", no: "CLARA" },
    { tipo: "cálculo", nome: "Cena: anéis, luas e atmosfera", acao: "Cada recurso vira um anel inclinado (metade atrás, metade na frente do planeta); cor do arco: do planeta, amarelo ≥ 80%, vermelho ≥ 95%. Luas giram e passam por trás. Até 5 camadas de atmosfera, uma por tecnologia.", onde: "hangar/static/js/planeta.js:1", no: "CENA" },
    { tipo: "card", nome: "Último commit", acao: "último commit X · N na semana · N arquivos sem commit.", onde: "hangar/templates/planeta.html:17", no: "TOP" },
    { tipo: "seção", nome: "Composição por área", acao: "Telas, Servidor, Banco de dados, IA, Avisos e integrações, Vídeo e imagem, App no PC e Outras peças, cada área com um traço de cor; cada peça com versão e uma linha do que faz.", msg: "Nenhuma tecnologia cadastrada. Toque em Varrer pasta ou escreva em Editar ficha.", onde: "hangar/templates/planeta.html:36", no: "PAIN" },
    { tipo: "modal", nome: "Pop-up da peça", acao: "Tocar numa peça da Composição ou numa das Outras opções abre uma folha que sobe de baixo: área, nome e versão, o que é, para que serve no seu app (ou como ajudaria, se for opção) e de onde veio: Aparece em apps/web/package.json, Cadastrada à mão, ou Não está instalada neste app. Fecha no botão, tocando fora, com Esc ou arrastando a folha para baixo pela alça e título (volta ao lugar se o arrasto for curto; o resto da folha rola normal).", msg: "O Hangar ainda não conhece esta peça. Ela aparece aqui porque está no código do app.", onde: "hangar/templates/planeta.html:226", no: "PEC,POP" },
    { tipo: "menu", nome: "Outras opções que caberiam aqui", acao: "Abre e fecha. Ideias de troca ou complemento por área, sem repetir o que o projeto já usa; projeto só de telas, sem servidor e sem produção, ganha também Onde publicar.", msg: "Ideias de troca ou de complemento para cada área. Nada disso está instalado.", onde: "hangar/catalogo.py:158", no: "OP,OPS" },
    { tipo: "seção", nome: "Anéis · recursos", acao: "Cartões do Neon (banco, versão do Postgres, região, renovação). Cada recurso: título claro (Espaço do banco, Transferência no mês, Computação no mês), o que mede, % grande que conta de 0 até o valor, barra que enche ao abrir, com marcas de atenção e crítico (das Regras), usados de, quanto sobra e o selo tranquilo/atenção/crítico; tocar mostra o histórico. Cópias do banco (branches) com explicação.", msg: "Nenhum recurso medido ainda. Ligue um projeto do Neon ou cadastre à mão em Editar ficha. · O histórico aparece depois da segunda medição.", onde: "hangar/templates/planeta.html:68", no: "AN,HIST" },
    { tipo: "seção", nome: "Luas · onde acessar", acao: "Explica que cada lua é um endereço. Agrupa por Na internet, No iPhone, No PC, Código e Documentação; cada linha com nome, endereço curto, respondendo · ms / fora do ar / desligado agora / não é vigiado / link e quando foi checado.", msg: "Sem endereços ainda. Em Editar ficha, cadastre onde o app abre (iPhone, PC, internet ou GitHub).", onde: "hangar/templates/planeta.html:131", no: "LUA,LINK" },
    { tipo: "seção", nome: "Manual de voo", acao: "Passo a passo numerado (uma linha do manual por passo); Portas no PC com a rota que usa cada uma; Chaves de configuração (.env) em grupos (Banco, IA, Serviços de fora, Segurança e login, Ajustes), só os nomes; Pasta no PC e quando foi lida.", msg: "Ainda não escrito. Em Editar ficha, conte como ligar o app e onde ele abre.", onde: "hangar/templates/planeta.html:152", no: "PAIN" },
    { tipo: "botão", nome: "Varrer pasta", api: "POST /central/planeta/<slug>/varrer", msg: "Pasta varrida: entrou ...; saiu .... · Pasta varrida: nada mudou na composição. · A pasta deste planeta não existe ou não foi informada.", onde: "hangar/web.py:144", no: "VAR,VP,VE,VO" },
    { tipo: "botão", nome: "Marcar missão", acao: "Marca ou desmarca; ao marcar, entra Missão cumprida no registro.", api: "POST /central/planeta/<slug>/missoes/<id>/alternar", onde: "hangar/web.py:168", no: "MC,MA,MR" },
    { tipo: "campo", nome: "Nova missão", acao: "Até 200 letras; sem missão, mostra o convite para anotar o que falta.", api: "POST /central/planeta/<slug>/missoes", msg: "Escreva a missão. · Nenhuma missão. Anote aqui o que falta fazer neste app.", onde: "hangar/templates/planeta.html:203", no: "MN,MP,ME" },
    { tipo: "botão", nome: "Remover missão (×)", api: "POST /central/planeta/<slug>/missoes/<id>/remover", onde: "hangar/web.py:177", no: "MX,MD" },
    { tipo: "seção", nome: "Registro de voo do planeta", acao: "Os últimos 30 eventos agrupados por dia (Hoje, Ontem, data); cada um com a hora, uma etiqueta colorida (Commit, Ficha editada, Endereço, Alerta, Composição, Banco, Missão, Cadastro) e o texto sem o prefixo repetido.", msg: "Nada registrado ainda.", onde: "hangar/templates/planeta.html:210" },
  ],
});
