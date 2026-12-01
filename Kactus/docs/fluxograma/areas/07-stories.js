// Área 07 — Compartilhar: gerador de Story (imagem 1080×1920 ou Feed 1080×1350, e vídeo).
KACTUS_MAPA.areas.push({
  id: "stories",
  n: 7,
  titulo: "Compartilhar (Stories)",
  resumo:
    "O botão Compartilhar do treino abre um gerador de Story no próprio navegador, sem servidor. São 27 modelos: 8 desenhados com os dados do treino e 19 artes da marca Kactus. Cada modelo só aparece se o treino tiver o que ele precisa (rota, FC, splits, subida). Quatro modelos viram vídeo; o Rota no mapa usa o mapa real (OpenStreetMap) com a câmera seguindo o percurso. Dá para trocar para o Feed 4:5 (15 modelos que cabem), pôr foto de fundo, deixar o fundo transparente e salvar, copiar ou compartilhar.",
  rotas: ["/activities/[id] → Compartilhar"],
  arquivos: [
    "apps/web/components/share/StoryGenerator.tsx",
    "apps/web/components/share/ModelGallery.tsx",
    "apps/web/components/share/useStoryThumbs.ts",
    "apps/web/lib/story/layouts/index.ts",
    "apps/web/lib/story/layouts/*.ts",
    "apps/web/lib/story/engine.ts",
    "apps/web/lib/story/feed.ts",
    "apps/web/lib/story/mapBase.ts",
    "apps/web/lib/story/art.ts",
    "apps/web/lib/story/metrics.ts",
    "apps/web/public/story-art/",
  ],
  diagramas: [
    {
      titulo: "Do botão à imagem ou vídeo",
      mermaid: `
flowchart TD
  BT("📤 Compartilhar"):::acao --> MOD["Modal Compartilhar"]:::tela
  MOD --> PRF[/"GET /profile<br/>nome e zonas de FC"/]:::api
  MOD --> AV[["Quais modelos cabem<br/>neste treino"]]:::calc
  AV --> GR["Grupos: Viram vídeo · Feitos com seus dados · Artes Kactus"]:::tela
  GR --> NAV("Setas ‹ ›, teclado,<br/>arrastar para o lado, trilho"):::acao
  GR --> ALL("Ver todos"):::acao --> GAL["Galeria de modelos"]:::tela
  GAL -->|escolhe| GR
  MOD --> FOTO("Escolher foto"):::acao
  FOTO --> FT{"É imagem?"}:::decisao
  FT -->|não| FE["Formato não suportado, use JPG ou PNG"]:::erro
  FT -->|sim| AJ("Arrastar e zoom 1× a 2,5×"):::acao
  MOD --> TR("Fundo transparente"):::acao
  MOD --> FMT("Story 9:16 · Feed 4:5"):::acao
  FMT -->|Feed| FD[["Desenha o modelo em 9:16 sem fundo,<br/>recorta o que tem tinta e centraliza em 1080×1350;<br/>foto cobre o 4:5 com um véu escuro"]]:::calc
  FD --> F15["Só os 15 modelos que cabem<br/>miniaturas em 4:5"]:::tela
  MOD --> PNG[["Desenha no canvas<br/>e prepara o PNG em 300 ms"]]:::calc
  PNG --> SH("Compartilhar"):::acao
  PNG --> SV("Salvar"):::acao
  PNG --> CP("Copiar"):::acao
  SH --> CAN{"navigator.share<br/>aceita arquivo?"}:::decisao
  CAN -->|sim| SHEET["Folha de compartilhar do iPhone<br/>Instagram, Salvar imagem"]:::ok
  CAN -->|não| SV
  SV --> DL["Baixa kactus_story_id.png ou kactus_feed_id.png<br/>no iPhone vai para Arquivos"]:::ok
  CP --> CL{"Navegador copia imagem?"}:::decisao
  CL -->|sim| OKC["Copiado!"]:::ok
  CL -->|não| CE["Copiar não é suportado neste navegador"]:::erro
  GR -->|modelo vira vídeo| DUR{"Modelo deixa escolher<br/>a duração?"}:::decisao
  DUR -->|Rota no mapa| SEG("15 s · 20 s · 25 s"):::acao
  SEG --> REC
  DUR -->|os outros| REC("🎬 Gravar vídeo"):::acao
  REC --> WC{"Gera quadro a quadro<br/>(WebCodecs H.264)?"}:::decisao
  WC -->|sim| GRAV
  WC -->|não ou falhou| MR{"MediaRecorder grava<br/>MP4 ou WebM?"}:::decisao
  MR -->|não| VE["Este navegador não grava o vídeo do Story; use a imagem"]:::erro
  MR -->|sim| GRAV(["Gravando… N%<br/>5,5 s desenhando + 2 s parado<br/>(Rota no mapa: a duração escolhida)"]):::estado
  GRAV --> VID["Vídeo pronto<br/>Compartilhar vídeo · Salvar"]:::ok
`,
    },
    {
      titulo: "Quando cada modelo aparece",
      mermaid: `
flowchart LR
  T["Treino"]:::tela
  T --> V{"Tem o dado?"}:::decisao
  V -->|FC média e 60+ pontos com FC| B1["Batimento 🎬"]:::ok
  V -->|2+ splits válidos| B2["Parciais 🎬"]:::ok
  V -->|30+ pontos de rota com ritmo| B3["Rota pelo ritmo 🎬"]:::ok
  V -->|30+ pontos de rota| B10["Rota no mapa 🎬<br/>(fora do Feed 4:5)"]:::ok
  V -->|subida de 20 m e 30+ pontos com altitude| B4["Montanha"]:::ok
  V -->|1+ split válido| B5["Recibo"]:::ok
  V -->|500 m ou mais| B6["Bilhete de embarque"]:::ok
  V -->|500 m ou mais| B9["Capa de revista<br/>(fora do Feed 4:5)"]:::ok
  V -->|rota com GPS| B7["Minimalista · Rota limpa · Rota + faixa<br/>Rota + ícones · Stats à direita · Rota grande"]:::ok
  V -->|sempre| B8["Ícones à direita · Ícones à esquerda · Logo lateral<br/>Só a faixa · Faixa + listras · Mão · Símbolo · Tênis<br/>Bandeiras · Ícones sólidos · Centralizado · Moldura · Desafio"]:::ok
`,
    },
  ],
  inventario: [
    { tipo: "modal", nome: "Compartilhar", acao: "Prévia 1080×1920 (ou 1080×1350 no Feed) em até 280 px de largura, sempre na proporção do arquivo (não encolhe quando o painel não cabe na tela; o painel rola). Fecha com ✕, clique fora ou Esc. Trava a rolagem da página.", onde: "apps/web/components/share/StoryGenerator.tsx:448", no: "MOD" },
    { tipo: "API", nome: "Perfil para o Story", acao: "Nome (passageiro do Bilhete) e zonas de FC (cores do Batimento).", api: "GET /profile", onde: "apps/web/components/share/StoryGenerator.tsx:93", no: "PRF" },
    { tipo: "cálculo", nome: "Modelos disponíveis", acao: "Filtra os 26 pela rota (requiresRoute) e pela regra de cada modelo de dados.", onde: "apps/web/lib/story/layouts/index.ts:59", no: "AV,V" },
    { tipo: "seção", nome: "Grupos do carrossel", acao: "🎬 Viram vídeo · Feitos com seus dados · Artes Kactus, nessa ordem.", onde: "apps/web/components/share/StoryGenerator.tsx:111", no: "GR" },
    { tipo: "botão", nome: "‹ Modelo anterior · Próximo modelo ›", acao: "Também pelas setas do teclado e arrastando a prévia para o lado (quando não há foto).", onde: "apps/web/components/share/StoryGenerator.tsx:471", no: "NAV" },
    { tipo: "botão", nome: "Ver todos", acao: "Abre a galeria com miniaturas de todos os modelos.", onde: "apps/web/components/share/StoryGenerator.tsx:498", no: "ALL" },
    { tipo: "modal", nome: "Galeria 'Modelos'", acao: "Grade por grupo; ‹ volta para a prévia; Esc fecha a galeria.", onde: "apps/web/components/share/StoryGenerator.tsx:442", no: "GAL" },
    { tipo: "seção", nome: "Trilho de miniaturas", acao: "Miniaturas desenhadas em segundo plano (no celular guarda só 6 de cada vez).", onde: "apps/web/components/share/useStoryThumbs.ts" },
    { tipo: "campo", nome: "Escolher foto / Trocar foto", acao: "Qualquer imagem do aparelho vira fundo.", onde: "apps/web/components/share/StoryGenerator.tsx:526", no: "FOTO,FT" },
    { tipo: "erro", nome: "Foto inválida", msg: "Formato não suportado, use JPG ou PNG", onde: "apps/web/components/share/StoryGenerator.tsx:307", no: "FE" },
    { tipo: "campo", nome: "Arrastar a foto + Zoom", acao: "Arrastar reposiciona; o controle deslizante vai de 1× a 2,5×.", msg: "Arraste a foto pra reposicionar", onde: "apps/web/components/share/StoryGenerator.tsx:540", no: "AJ" },
    { tipo: "botão", nome: "Story 9:16 · Feed 4:5", acao: "Troca o formato. No Feed (1080×1350) o modelo é desenhado sem fundo em 9:16, a área com tinta é recortada e centralizada (reduzida só se não couber) e a foto cobre o 4:5 inteiro com um véu escuro no lugar dos escurecimentos do modelo. Ficam fora os 10 modelos com conteúdo de cima a baixo (Ícones à direita, Logo lateral, Só a faixa, Rota + faixa, Faixa + listras, Mão, Símbolo, Tênis, Bandeiras, Desafio). O vídeo também sai em 4:5; o arquivo vira kactus_feed_<id>.png.", onde: "apps/web/components/share/StoryGenerator.tsx:511", no: "FMT,FD,F15" },
    { tipo: "botão", nome: "Fundo transparente", acao: "Tira o fundo (prévia em xadrez). O vídeo sempre sai com fundo.", onde: "apps/web/components/share/StoryGenerator.tsx:530", no: "TR" },
    { tipo: "cálculo", nome: "PNG pronto antes do toque", acao: "Gera o PNG 300 ms depois da última mudança, porque o Safari do iPhone só abre o compartilhar se nada for esperado no toque.", onde: "apps/web/components/share/StoryGenerator.tsx:200", no: "PNG" },
    { tipo: "botão", nome: "Compartilhar", acao: "Abre a folha de compartilhar; sem suporte, baixa o arquivo.", msg: "Não foi possível compartilhar a imagem", onde: "apps/web/components/share/StoryGenerator.tsx:370", no: "SH,CAN,SHEET" },
    { tipo: "botão", nome: "Salvar", acao: "Baixa kactus_story_<id>.png. No iPhone vai para o app Arquivos.", msg: "Não foi possível salvar a imagem", onde: "apps/web/components/share/StoryGenerator.tsx:358", no: "SV,DL" },
    { tipo: "botão", nome: "Copiar", acao: "Copia a imagem para a área de transferência.", msg: "Copiado! · Copiar não é suportado neste navegador", onde: "apps/web/components/share/StoryGenerator.tsx:398", no: "CP,CL,OKC,CE" },
    { tipo: "aviso", nome: "Dica no celular", msg: "Para a galeria: Compartilhar → Salvar imagem/vídeo. \"Salvar\" guarda no app Arquivos.", onde: "apps/web/components/share/StoryGenerator.tsx:592" },
    { tipo: "campo", nome: "Duração do vídeo (15 s · 20 s · 25 s)", acao: "Aparece ao lado do Gravar vídeo só nos modelos que deixam escolher (hoje o Rota no mapa; padrão 20 s). Só o trecho com a câmera seguindo estica; o afastamento e o final com a logo têm tempo fixo.", onde: "apps/web/components/share/StoryGenerator.tsx:587", no: "DUR,SEG" },
    { tipo: "botão", nome: "🎬 Gravar vídeo", acao: "Só nos modelos que se animam. De preferência gera o vídeo quadro a quadro (WebCodecs + MP4 pela biblioteca mediabunny): 30 fps cravados, codificador em modo qualidade, 16 Mbps, sem pular quadro (iPhone com iOS 17+, Chrome, Edge). Sem isso, ou se o codificador falhar, grava o canvas em tempo real com o MediaRecorder a 16 Mbps, MP4 se o navegador deixar, senão WebM. Os modelos comuns desenham em 5,5 s e seguram 2 s; o Rota no mapa segue o próprio roteiro na duração escolhida.", msg: "Gravando… N%", onde: "apps/web/components/share/StoryGenerator.tsx:239", no: "REC,WC,MR,GRAV" },
    { tipo: "erro", nome: "Vídeo não suportado ou vazio", msg: "Este navegador não grava o vídeo do Story; use a imagem · O vídeo saiu vazio; tente de novo ou use a imagem", onde: "apps/web/components/share/StoryGenerator.tsx:227", no: "VE" },
    { tipo: "sucesso", nome: "Vídeo pronto", acao: "Prévia em loop com duração (7,5 s, ou a escolhida no Rota no mapa), formato e tamanho; Compartilhar vídeo e Salvar. Só aparece enquanto o modelo e a duração escolhidos são os do vídeo gravado: trocou a duração ou o modelo, o cartão some (volta se voltar à escolha) e é preciso gravar de novo. O arquivo leva a duração no nome (kactus_<modelo>_<N>s_<id>.mp4).", onde: "apps/web/components/share/StoryGenerator.tsx:636", no: "VID" },
    { tipo: "erro", nome: "Aparelho bloqueou", acao: "O nome do erro aparece na tela porque o iPhone não tem console.", msg: "O aparelho bloqueou a ação; toque de novo. (NotAllowedError)", onde: "apps/web/components/share/StoryGenerator.tsx:27" },
    { tipo: "card", nome: "Batimento 🎬", acao: "Curva de FC colorida pelas zonas. Precisa de FC média e 60+ pontos com FC.", onde: "apps/web/lib/story/layouts/batimento.ts:62", no: "B1" },
    { tipo: "card", nome: "Parciais 🎬", acao: "Barras por km. Precisa de 2+ splits válidos.", onde: "apps/web/lib/story/layouts/parciais.ts:19", no: "B2" },
    { tipo: "card", nome: "Rota pelo ritmo 🎬", acao: "Percurso colorido pelo ritmo. Precisa de 30+ pontos de rota com velocidade ou distância.", onde: "apps/web/lib/story/layouts/rotaRitmo.ts:111", no: "B3" },
    { tipo: "card", nome: "Rota no mapa 🎬", acao: "O treino sobre o mapa real (tiles do OpenStreetMap, grátis e sem chave, escurecidos no tom do app), colorido pelo ritmo, com marcadores de km e o crédito © OpenStreetMap. No vídeo a câmera começa perto da largada, segue o ponto por onde o atleta passou (distância e tempo correndo) e depois se afasta até a rota inteira, que é também a imagem parada. O vídeo dura 15, 20 ou 25 s (escolha do atleta) e termina com a marca: um cometa de luz percorre a rota, na chegada estoura uma onda verde que abre a tela preta do Kactus, onde o símbolo entra crescendo com um brilho, o nome KACTUS abre do meio, o traçado do treino se desenha atrás e o resumo (distância, tempo, data) fecha a cena. Baixa o mapa ao escolher o modelo: um mosaico geral para a rota inteira e, para a câmera perto, tiles soltos no zoom em que ficam quase em tamanho natural (até o zoom 19, no máximo 1,5× ampliados), só os que a câmera vai mostrar (até 240; rota muito longa desce um zoom e a câmera fica um pouco mais longe), com o aviso Carregando o mapa… na prévia; sem internet sai sem o mapa. Com foto ou fundo transparente, o mapa não aparece. Precisa de 30+ pontos de rota. Não entra no Feed 4:5.", msg: "Carregando o mapa…", onde: "apps/web/lib/story/layouts/rotaMapa.ts:604", no: "B10" },
    { tipo: "integração", nome: "Mapa do Story", acao: "Monta o mosaico de tiles do OSM (CORS liberado, então o PNG e o vídeo continuam funcionando), no máximo 4096 px por lado por causa do Safari, e escurece pixel a pixel. O gerador espera o mapa antes de gravar o vídeo e redesenha a prévia quando ele chega.", onde: "apps/web/lib/story/mapBase.ts:1 · apps/web/components/share/StoryGenerator.tsx:181", no: "B10" },
    { tipo: "card", nome: "Montanha", acao: "Perfil de subida. Precisa de 20 m de subida e 30+ pontos com altitude e distância.", onde: "apps/web/lib/story/layouts/montanha.ts:15", no: "B4" },
    { tipo: "card", nome: "Recibo", acao: "Cada km como item de nota fiscal. Precisa de 1+ split.", onde: "apps/web/lib/story/layouts/recibo.ts:47", no: "B5" },
    { tipo: "card", nome: "Bilhete de embarque", acao: "Precisa de 500 m ou mais.", onde: "apps/web/lib/story/layouts/bilhete.ts:33", no: "B6" },
    { tipo: "card", nome: "Capa de revista", acao: "Precisa de 500 m ou mais. KACTUS como nome da revista na cor do esporte, edição do mês e Nº (dia do ano), até 3 chamadas (ritmo ou velocidade, FC, subida de 30 m+, tempo), selo Edição especial com a data, a distância como manchete com o título do treino e código de barras feito das parciais. Com foto, a foto é a capa; sem foto, a rota faz o papel da imagem. Não entra no Feed 4:5.", onde: "apps/web/lib/story/layouts/capaRevista.ts:35", no: "B9" },
    { tipo: "card", nome: "Artes com rota (6)", acao: "Minimalista, Rota limpa, Rota + faixa, Rota + ícones, Stats à direita, Rota grande. Só com GPS.", onde: "apps/web/lib/story/layouts/index.ts:29", no: "B7" },
    { tipo: "card", nome: "Artes sempre disponíveis (13)", acao: "Ícones à direita, Ícones à esquerda, Logo lateral, Só a faixa, Faixa + listras, Mão, Símbolo, Tênis, Bandeiras, Ícones sólidos, Centralizado, Moldura, Desafio.", onde: "apps/web/lib/story/layouts/index.ts:29", no: "B8" },
    { tipo: "cálculo", nome: "Cor por esporte", acao: "A arte é recolorida conforme o esporte do treino.", onde: "apps/web/lib/story/art.ts" },
  ],
});
