// Área 07 — Avisos no iPhone (Web Push) e resumo semanal.
HANGAR_MAPA.areas.push({
  id: "avisos",
  n: 7,
  titulo: "Avisos no iPhone",
  resumo:
    "Painel no Controle. No iPhone só funciona com o Hangar instalado na Tela de Início (iOS 16.4+) e com a permissão dada por um toque. Ativar inscreve o aparelho com a chave VAPID do Hangar (gerada uma vez e guardada no .env). Cada alerta novo vira uma notificação, uma vez só (de novo só se piorar), e tocar abre a ficha do planeta. Mandar teste confirma o caminho. Resumo semanal no domingo a partir das 20h, que dá para desligar. Aparelho que desinstalou sai da lista sozinho. A aba Energia também avisa 5 minutos antes de desligar, reiniciar ou suspender, com link para cancelar (área 11).",
  rotas: ["GET /central/push/chave", "POST /central/push/inscrever", "POST /central/push/cancelar", "POST /central/push/teste", "POST /central/push/resumo"],
  arquivos: ["hangar/templates/push.html", "hangar/avisos.py", "hangar/static/js/sw.js", "hangar/web.py"],
  diagramas: [
    {
      titulo: "Ativar, receber e o resumo",
      mermaid: `
flowchart TD
  PN["Avisos no iPhone"]:::tela --> SUP{"Aparelho aceita push?"}:::decisao
  SUP -->|Safari sem instalar| INS["Instale: Compartilhar → Adicionar à Tela de Início"]:::estado
  SUP -->|modo app não ativou| SW0["Este navegador não ativou o modo app do Hangar"]:::estado
  SUP -->|bloqueado| BLQ["Libere em Ajustes → Notificações → Hangar"]:::erro
  SUP -->|sim| AT("Ativar avisos neste aparelho"):::acao --> PERM{"Permitir?"}:::decisao
  PERM -->|sim| CH[/"GET /push/chave"/]:::api --> SUB[["Inscreve no serviço de push da Apple"]]:::ext --> IN[/"POST /push/inscrever"/]:::api --> ON["Este aparelho está recebendo avisos."]:::ok
  ON --> TE("Mandar teste"):::acao --> PT[/"POST /push/teste"/]:::api --> NOT["Notificação no iPhone"]:::ok
  ON --> DS("Desativar neste aparelho"):::acao --> PC[/"POST /push/cancelar"/]:::api
  AL{{"Alerta novo ou que piorou"}}:::ia --> ENV[["Envia a todos os aparelhos<br/>Caiu · Crítico · Atenção + planeta"]]:::calc --> NOT
  DOM{{"Domingo ≥ 20h, uma vez"}}:::ia --> RES[["Resumo: girando, commits, banco na semana, alertas"]]:::calc --> NOT
  NOT --> TOC("Toca na notificação"):::acao --> FIC["Abre a ficha do planeta"]:::tela
  ENV -->|404/410| SAI["Aparelho sai da lista"]:::estado
  PN --> RZ("Ligar/Desligar resumo"):::acao --> PR[/"POST /push/resumo"/]:::api
`,
    },
  ],
  inventario: [
    { tipo: "seção", nome: "Avisos no iPhone", acao: "Estado deste aparelho, botões e quantos aparelhos recebem.", msg: "Verificando este aparelho… · Este aparelho está recebendo avisos. · Este aparelho ainda não recebe avisos.", onde: "hangar/templates/push.html:1", no: "PN,SUP" },
    { tipo: "estado", nome: "Não instalado ou sem modo app", msg: "No iPhone, os avisos só funcionam com o Hangar instalado: Safari → Compartilhar → Adicionar à Tela de Início, e abra por lá. · Este navegador não ativou o modo app do Hangar. No iPhone, abra pelo ícone da Tela de Início.", onde: "hangar/templates/push.html:39", no: "INS,SW0" },
    { tipo: "erro", nome: "Bloqueado", msg: "Os avisos estão bloqueados. Libere em Ajustes → Notificações → Hangar.", onde: "hangar/templates/push.html:50", no: "BLQ" },
    { tipo: "botão", nome: "Ativar avisos neste aparelho", acao: "Pede a permissão (precisa do toque), busca a chave pública, inscreve e guarda.", api: "GET /central/push/chave · POST /central/push/inscrever", msg: "Não deu para ativar: ...", onde: "hangar/templates/push.html:5", no: "AT,PERM,CH,SUB,IN,ON" },
    { tipo: "botão", nome: "Mandar teste", api: "POST /central/push/teste", msg: "Teste enviado para N aparelho(s). · Nenhum aparelho recebeu. Ative os avisos no iPhone primeiro.", onde: "hangar/web.py:295", no: "TE,PT,NOT" },
    { tipo: "botão", nome: "Desativar neste aparelho", api: "POST /central/push/cancelar", onde: "hangar/templates/push.html:6", no: "DS,PC" },
    { tipo: "cálculo", nome: "Chaves VAPID", acao: "Geradas uma vez (P-256) e acrescentadas no .env; trocar faria o iPhone parar de receber.", onde: "hangar/avisos.py:48" },
    { tipo: "cálculo", nome: "Aviso de alerta", acao: "Título Caiu · / Crítico · / Atenção · planeta, corpo com a frase, link para a ficha; marca o alerta como notificado.", onde: "hangar/avisos.py:131", no: "AL,ENV" },
    { tipo: "cálculo", nome: "Envio", acao: "Para cada aparelho; 404/410 tira da lista, outro erro conta falha. Contato no token: e-mail genérico, não o dele.", onde: "hangar/avisos.py:91", no: "SAI" },
    { tipo: "cálculo", nome: "Resumo semanal", acao: "Domingo a partir das 20h, uma vez por semana, se ligado.", onde: "hangar/avisos.py:143", no: "DOM,RES" },
    { tipo: "botão", nome: "Ligar/Desligar resumo", api: "POST /central/push/resumo", msg: "Resumo semanal ligado. · Resumo semanal desligado.", onde: "hangar/web.py:305", no: "RZ,PR" },
    { tipo: "cálculo", nome: "Service worker", acao: "Mostra a notificação e, ao tocar, abre ou foca o Hangar na ficha.", onde: "hangar/static/js/sw.js:1", no: "TOC,FIC" },
  ],
});
