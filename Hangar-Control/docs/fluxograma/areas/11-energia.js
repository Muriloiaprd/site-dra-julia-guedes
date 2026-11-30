// Área 11 — Energia: desligar, reiniciar e suspender o PC, agora, agendado uma vez ou repetindo.
HANGAR_MAPA.areas.push({
  id: "energia",
  n: 11,
  titulo: "Energia",
  resumo:
    "Aba da barra de baixo para controlar o PC, também pelo iPhone. Três botões (Desligar, Reiniciar, Suspender) abrem uma folha com Agora, Daqui a 15/30/60/120 min ou um número, e Às um horário. Agora só confirma depois de segurar o botão por 1,5 s (a barra enche; toque rápido não faz nada) e então manda o comando ao Windows com espera de segurança (30 s para desligar e reiniciar, 10 s para suspender), mostrando a contagem num anel que esvazia, com Cancelar. Agendados e repetições (dias da semana) ficam no banco do Hangar; a agenda avisa no iPhone 5 minutos antes e executa na hora. Horário que passou com o PC desligado ou dormindo não roda atrasado, fica como perdido. Desligar e reiniciar forçam o fechamento dos programas.",
  rotas: ["/central/energia", "POST /central/energia/agora", "POST /central/energia/agendar", "POST /central/energia/cancelar", "POST /central/energia/repetir", "POST /central/energia/repetir/<id>/ligar|pular|apagar", "POST /central/energia/agenda/<id>/apagar"],
  arquivos: ["hangar/energia.py", "hangar/web.py", "hangar/agenda.py", "hangar/templates/energia.html", "hangar/static/js/energia.js"],
  diagramas: [
    {
      titulo: "Agora, agendado e repetição",
      mermaid: `
flowchart TD
  AB("Toca em Energia"):::acao --> TE["Estado: contagem, próximo agendado ou Nada agendado<br/>+ Desligar · Reiniciar · Suspender"]:::tela
  TE --> BT("Toca num botão"):::acao --> FO["Folha: Agora · Daqui a 15/30/60/120 min ou outro · Às HH:MM"]:::tela
  FO --> AG("Segura Agora por 1,5 s"):::acao --> CMD[/"shutdown /s ou /r /f /t 30<br/>ou suspender em 10 s"/]:::ext --> PE["O PC vai desligar em N s + Cancelar"]:::estado
  PE --> CA("Cancelar"):::acao --> AB2[/"shutdown /a (ou encerra a espera do suspender)"/]:::ext --> OK1["Cancelado. O PC continua ligado."]:::ok
  FO --> DA("Daqui a / Às"):::acao --> V{"Horário no futuro<br/>e até 30 dias?"}:::decisao
  V -->|não| E1["Escolha um horário no futuro."]:::erro
  V -->|sim| BD[["Guarda em energia_agendas"]]:::calc --> OK2["Agendado: desligar o PC às HH:MM."]:::ok
  TE --> NR("Nova repetição: ação, hora, dias"):::acao --> BD
  T{{"Agenda, a cada 20 s"}}:::ia --> Q{"Próxima vez de cada agenda"}:::decisao
  Q -->|faltam 5 min| PU["Push: O PC vai desligar às HH:MM"]:::ok
  Q -->|chegou a hora| PUL{"Pular a próxima?"}:::decisao
  PUL -->|sim| PZ["pulado"]:::estado
  PUL -->|não| CMD
  Q -->|passou mais de 2 min| PD["perdido: o PC estava desligado ou dormindo"]:::estado
`,
    },
  ],
  inventario: [
    { tipo: "aba", nome: "Energia", acao: "Último item da barra de baixo.", onde: "hangar/templates/base.html:38", no: "AB" },
    { tipo: "tela", nome: "Energia", acao: "Estado no topo (contagem com Cancelar, próximo agendado com Cancelar ou Pular esta vez, ou Nada agendado), os três botões, aviso de fechamento forçado, Agendados, Repetir e Últimas ações.", onde: "hangar/web.py:581", no: "TE" },
    { tipo: "modal", nome: "Folha da ação", acao: "Agora (em 30 s ou 10 s), Daqui a 15/30/60/120 min ou outro número, Às um horário (hoje, ou amanhã se já passou).", onde: "hangar/templates/energia.html:1", no: "BT,FO" },
    { tipo: "botão", nome: "Agora (segure 1,5 s)", acao: "Só vai depois de segurar 1,5 s; soltar antes mostra Soltou antes: segure até a barra encher. Desligar e reiniciar: shutdown /s ou /r com /f e 30 s; suspender: SetSuspendState pelo PowerShell depois de 10 s. Guarda a pendência e anota.", api: "POST /central/energia/agora", msg: "O PC vai desligar em 30 segundos. · O Windows recusou (...). Talvez já exista um desligamento agendado no PC.", onde: "hangar/energia.py:89", no: "AG,CMD,PE" },
    { tipo: "botão", nome: "Cancelar", acao: "Cancela a contagem (shutdown /a ou encerra a espera do suspender); sem contagem, cancela o próximo agendado (uma vez: apaga; repetição: pula esta vez).", api: "POST /central/energia/cancelar", msg: "Cancelado. O PC continua ligado. · Cancelado: desligar às HH:MM. · Não havia nada agendado.", onde: "hangar/energia.py:272", no: "CA,AB2,OK1" },
    { tipo: "botão", nome: "Agendar uma vez", api: "POST /central/energia/agendar", msg: "Agendado: desligar o PC às HH:MM. · Escolha um horário no futuro. · Dá para agendar até 30 dias à frente.", onde: "hangar/web.py:604", no: "DA,V,E1,BD,OK2" },
    { tipo: "campo", nome: "Nova repetição", acao: "Ação, hora e dias da semana (S T Q Q S S D, seg a sex já marcados).", api: "POST /central/energia/repetir", msg: "Repetição criada. 5 minutos antes chega um aviso no iPhone. · Escolha pelo menos um dia da semana.", onde: "hangar/web.py:628", no: "NR" },
    { tipo: "botão", nome: "Ligar/Desligar, Pular a próxima, Apagar", acao: "Religar começa a contar de agora (não executa o que passou). Pular vale uma vez.", api: "POST /central/energia/repetir/<id>/ligar|pular|apagar", onde: "hangar/web.py:639" },
    { tipo: "cálculo", nome: "Agenda da energia", acao: "A cada passo: aviso por push 5 min antes (uma vez), execução na hora, pulado se marcado, perdido se passou mais de 2 min. Cada horário roda uma vez só.", onde: "hangar/energia.py:213", no: "T,Q,PU,PUL,PZ,PD" },
    { tipo: "seção", nome: "Últimas ações", acao: "As 10 mais recentes: hora, ação, origem (agora, agendado, repetição, cancelar) e resultado.", onde: "hangar/templates/energia.html:1" },
  ],
});
