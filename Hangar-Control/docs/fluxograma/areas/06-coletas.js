// Área 06 — Coletas automáticas (agenda).
HANGAR_MAPA.areas.push({
  id: "coletas",
  n: 6,
  titulo: "Coletas automáticas",
  resumo:
    "Uma thread no servir.py olha a cada 20 s o que está vencido e roda na ordem varredura → Git → Neon → rotas → backup. Rotas: GET em cada rota monitorada (abaixo de 500 = no ar), em paralelo, a cada 5 min. Git: commits da semana, último commit e arquivos pendentes só da pasta do projeto, a cada 1 h. Varredura: composição, nomes do .env e portas, a cada 1 h. Neon: armazenamento da branch principal, transferência e computação do mês, a cada 6 h (sem chave, confere o .env a cada minuto). Backup diário do banco do Hangar. Erro numa coleta não derruba as outras. A cada passo a agenda também confere a Energia (área 11): avisa no iPhone 5 minutos antes de um desligamento agendado e executa na hora.",
  rotas: ["(sem tela própria: estado no Controle)"],
  arquivos: ["hangar/agenda.py", "hangar/coletores.py", "hangar/varredura.py", "hangar/neon.py", "hangar/backup.py", "hangar/segredos.py", "hangar/energia.py"],
  diagramas: [
    {
      titulo: "A volta da agenda",
      mermaid: `
flowchart TD
  T{{"A cada 20 s"}}:::ia --> VC{"Alguma tarefa vencida?"}:::decisao
  VC -->|não| T
  VC -->|varredura · 1 h| VA[["Lê package.json, pyproject, requirements<br/>nomes do .env, portas"]]:::calc
  VC -->|git · 1 h| GI[["git log/status só da pasta<br/>commits 7 dias, dias parado, pendentes"]]:::calc
  VC -->|neon · 6 h| NE[/"API do Neon: /projects, /branches"/]:::ext
  VC -->|rotas · 5 min| RO[/"GET em cada rota monitorada<br/>até 8 de uma vez"/]:::ext
  VC -->|backup · 1 dia| BK[["Cópia em backups/ (guarda 14)"]]:::calc
  NE -->|sem NEON_API_KEY| NK["Tenta de novo em 1 min"]:::estado
  NE -->|404| ND["Projeto apagado no Neon: desliga do planeta"]:::estado
  NE -->|ok| LIG[["Liga sozinho por nome ou pasta<br/>e grava os 3 anéis + medição"]]:::calc
  RO --> PR{"Produção sem resposta?"}:::decisao
  PR -->|1ª falha| UMA["Ainda não é queda"]:::estado
  PR -->|2ª falha seguida| CAI["caiu + evento"]:::erro
  RO -->|iPhone/local| LD["ligou / desligou na hora, sem alerta"]:::estado
  VA --> REG[["Anota em coletas + sincroniza alertas + push"]]:::calc
  GI --> REG
  LIG --> REG
  RO --> REG
  BK --> REG
  DOM{{"Domingo 20h"}}:::ia --> RES["Resumo semanal (área 07)"]:::ok
  T --> EN[["Energia: aviso 5 min antes e execução na hora (área 11)"]]:::calc
`,
    },
  ],
  inventario: [
    { tipo: "cálculo", nome: "Agenda", acao: "Thread hangar-agenda; últimas execuções na tabela coletas, então reiniciar não refaz tudo nem esquece.", onde: "hangar/agenda.py:126", no: "T,VC,REG" },
    { tipo: "cálculo", nome: "Rodar uma tarefa", acao: "Executa, sincroniza os alertas, chama o push e anota ok/erro.", onde: "hangar/agenda.py:45", no: "REG" },
    { tipo: "cálculo", nome: "Varredura da pasta", acao: "Raiz, apps/*, packages/* e subpastas com pacote; framework e banco primeiro; site sem pacote vira HTML/CSS/JavaScript. Do .env só os nomes.", onde: "hangar/varredura.py:123", no: "VA" },
    { tipo: "cálculo", nome: "Git da pasta", acao: "git -C pasta log/status -- . (vale para monorepo e repositório próprio); primeira coleta guarda só os 5 últimos commits; sem janela de console.", onde: "hangar/coletores.py:45", no: "GI" },
    { tipo: "API", nome: "Rotas no ar", acao: "Qualquer resposta abaixo de 500 conta como no ar (401/404 também); guarda o tempo em ms.", onde: "hangar/coletores.py:104", no: "RO" },
    { tipo: "cálculo", nome: "Queda só com falhas seguidas", acao: "Produção cai depois de N falhas (regra, padrão 2); serviço do PC muda na hora e não alerta.", onde: "hangar/coletores.py:118", no: "PR,UMA,CAI,LD" },
    { tipo: "API", nome: "Neon", acao: "Armazenamento da branch principal vs. limite dela (1 GB), transferência (5 GB) e computação (100 CU-h) do mês; histórico em medicoes; renovação da cota pela lista de projetos. Não acorda o banco.", api: "GET /projects · /projects/{id} · /projects/{id}/branches", onde: "hangar/neon.py:209", no: "NE,LIG,ND" },
    { tipo: "estado", nome: "Sem chave do Neon", acao: "A chave é lida do .env na hora; enquanto vazia, a agenda tenta a cada minuto.", onde: "hangar/agenda.py:105", no: "NK" },
    { tipo: "cálculo", nome: "Backup diário", acao: "Cópia consistente com o servidor gravando; guarda as 14 últimas.", onde: "hangar/backup.py:12", no: "BK" },
  ],
});
