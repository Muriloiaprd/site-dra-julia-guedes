// Área 09 — Arquivos: os documentos escritos de cada projeto, só para ler.
HANGAR_MAPA.areas.push({
  id: "arquivos",
  n: 9,
  titulo: "Arquivos",
  resumo:
    "Aba da barra de baixo para ler os documentos de cada projeto sem abrir o PC: README, planejamentos, docs e outros .md e .txt. Primeiro a lista dos planetas com quantos documentos cada um tem; depois os documentos agrupados por pasta (a principal primeiro, README no topo), com tamanho, quando mudou e busca pelo nome; ao tocar, o documento formatado (títulos, listas, tabelas, código). Só leitura. Pastas de dependência, caches, dados, pastas que começam com ponto e qualquer .env ficam de fora, e todo caminho pedido precisa continuar dentro da pasta do planeta.",
  rotas: ["/central/arquivos", "/central/arquivos/<slug>", "/central/arquivos/<slug>/ver?caminho=..."],
  arquivos: ["hangar/arquivos.py", "hangar/web.py", "hangar/templates/arquivos.html", "hangar/templates/arquivos_planeta.html", "hangar/templates/arquivo_ver.html"],
  diagramas: [
    {
      titulo: "Da lista ao documento",
      mermaid: `
flowchart TD
  AB("Toca em Arquivos"):::acao --> LP["Lista dos planetas<br/>N documentos · tem README"]:::tela
  LP --> SP{"Planeta tem pasta?"}:::decisao
  SP -->|não| SV["sem pasta cadastrada"]:::estado
  SP -->|sim| VAR[["Percorre a pasta: só .md, .markdown e .txt até 1 MB, no máximo 500;<br/>pula node_modules, .venv, .git, dados, backups, caches, .env"]]:::calc
  VAR --> LD["Documentos por pasta<br/>README primeiro · tamanho · mudou há X"]:::tela
  LD --> BU("Digita na busca"):::acao --> FI["Filtra pelo nome"]:::estado
  LD --> TO("Toca num documento"):::acao --> CK{"Caminho dentro da pasta<br/>e documento permitido?"}:::decisao
  CK -->|não| E404["404"]:::erro
  CK -->|sim| MD[["mistune: HTML do arquivo escapado,<br/>link para outro .md abre aqui, imagem vira texto"]]:::calc --> DOC["Documento formatado"]:::tela
`,
    },
  ],
  inventario: [
    { tipo: "aba", nome: "Arquivos", acao: "Item da barra de baixo, entre Sistema e Registro.", onde: "hangar/templates/base.html:30", no: "AB" },
    { tipo: "tela", nome: "Lista dos planetas", acao: "Cada planeta com a esfera da cor dele, quantos documentos tem e se tem README.", msg: "sem pasta cadastrada", onde: "hangar/web.py:365", no: "LP,SP,SV" },
    { tipo: "cálculo", nome: "Percorrer a pasta", acao: "Só .md, .markdown e .txt de até 1 MB, no máximo 500 por projeto; pula pastas de dependência, caches, dados, backups e as que começam com ponto; nunca .env.", onde: "hangar/arquivos.py:33", no: "VAR" },
    { tipo: "tela", nome: "Documentos do planeta", acao: "Agrupados por pasta (Pasta principal primeiro, README no topo de cada uma), com tamanho e quando mudou; botão Ficha volta para a ficha do planeta.", msg: "Nenhum documento (.md ou .txt) nesta pasta. · Este planeta não tem pasta cadastrada. Informe a pasta em Editar ficha.", onde: "hangar/web.py:377", no: "LD" },
    { tipo: "filtro", nome: "Buscar pelo nome", acao: "Filtra na hora; pasta sem resultado some.", msg: "Nenhum documento com esse nome.", onde: "hangar/templates/arquivos_planeta.html:14", no: "BU,FI" },
    { tipo: "validação", nome: "Caminho seguro", acao: "O caminho é resolvido e precisa ficar dentro da pasta do planeta, num documento permitido; senão 404.", onde: "hangar/arquivos.py:73", no: "TO,CK,E404" },
    { tipo: "tela", nome: "Documento formatado", acao: "Caminho e quando mudou no topo; títulos, listas, tabelas (rolam de lado), citações e código; .txt aparece como texto corrido.", onde: "hangar/web.py:389", no: "DOC" },
    { tipo: "cálculo", nome: "Formatação segura", acao: "mistune com o HTML de dentro do arquivo escapado; link relativo para outro documento do projeto abre no Hangar, link externo abre em outra aba, link para fora do projeto vira só texto, imagem vira etiqueta com a descrição.", onde: "hangar/arquivos.py:92", no: "MD" },
  ],
});
