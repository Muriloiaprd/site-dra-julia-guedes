# Hangar: aba Energia (desligar, reiniciar e suspender o PC)

> Planejamento de 2026-11-30 (o segundo do dia), aprovado no mesmo dia.
>
> **Andamento:**
> - Fase 1 feita: hangar/energia.py, migração 9 e a agenda chamando energia.verificar a cada passo. Agendamentos ficam no banco do Hangar (não no Windows): na hora, o Hangar manda o shutdown com 30 s de espera.
> - Fase 2 feita: aba Energia. Teste real seguro feito: agendado e cancelado pela tela, e shutdown /t 7200 + /a direto no Windows (os dois responderam 0; nada ficou pendente).
> - Fase 3 feita: fluxograma (área 11) republicado, README e memória.
> - **Planejamento FECHADO em 2026-11-30.** Falta você testar de verdade pelo iPhone quando quiser.

## Contexto
Você quer controlar o PC pelo Hangar, inclusive pelo iPhone: desligar, reiniciar ou suspender **agora**, **agendar uma vez** ("daqui a 30 min", "às 23h30") e **repetir** em dias da semana ("seg a sex às 23h30").

Não é difícil. O Hangar já roda no PC com o seu usuário, e o Windows aceita desligar e reiniciar sem permissão de administrador (`shutdown`). O Hangar também já tem uma agenda que acorda a cada 20 segundos e já manda push para o iPhone. As duas coisas são reaproveitadas aqui.

O que você decidiu:
- tem repetição com dias da semana, e um aviso no iPhone 5 minutos antes, com opção de cancelar;
- o fechamento dos programas é **forçado**, porque pelo iPhone não dá para clicar em "desligar mesmo assim" no PC;
- os três botões entram: Desligar, Reiniciar e Suspender.

**Como vamos trabalhar** (regra de planejamento):
- O primeiro passo é criar o documento `Hangar-Control/docs/PLANEJAMENTO_2026-11-30_2.md`.
- Cada fase termina com commit e push, com o fluxograma atualizado e o Artifact republicado.
- Depois de cada fase, religo a porta 5055 pelo `explorer.exe iniciar_hangar.bat`.

Barra de baixo depois: **Sistema · Arquivos · Agentes · Registro · Controle · Energia** (6 abas; a letra da barra diminui um pouco para caber no iPhone).

---

## Fase 1: o motor (`hangar/energia.py`) e o banco
- **Comandos do Windows**, todos isolados numa função que os testes trocam (o teste nunca desliga nada de verdade):
  - desligar: `shutdown /s /f /t 30`;
  - reiniciar: `shutdown /r /f /t 30`;
  - os 30 segundos servem para a resposta chegar ao iPhone e ainda dar tempo de cancelar. O Windows também mostra o aviso na tela do PC;
  - cancelar: `shutdown /a`;
  - suspender: `SetSuspendState('Suspend')` pelo PowerShell, com 10 segundos de espera. O `rundll32` às vezes hiberna em vez de suspender, então fica de fora.
- **Migração 9**, com duas tabelas:
  - `energia_agendas`: id, ação, tipo (`uma_vez` ou `repetir`), quando (para `uma_vez`), hora e dias da semana (para `repetir`), ativa, `pular_proxima`, `avisado_em`, `executado_em`;
  - `energia_registro`: quando, ação, origem (agora, agendado ou repetição), resultado.
- **Ação pendente** (o "agora" com contagem de 30 s) guardada em `config`. Quando o horário passa sem desligar (porque você cancelou no PC, por exemplo), a pendência some sozinha.
- `energia.verificar(con, agora)` roda a cada passo da agenda (`hangar/agenda.py`, classe `Agenda.run`, ao lado de `resumo_se_for_hora`):
  - 5 minutos antes de uma ação agendada, manda push pelo `avisos.enviar()` (`hangar/avisos.py`), por exemplo "PC desliga às 23:30 · toque para cancelar", com o link para a aba Energia;
  - na hora, executa a ação e anota no registro;
  - repetição marcada com "pular a próxima" é pulada uma vez e volta a valer depois.
- Proteções:
  - uma ação só roda uma vez por horário (`executado_em`);
  - horário que passou com o PC desligado ou dormindo **não** roda atrasado: só fica anotado como "perdido";
  - em modo de teste (`TESTING`), nenhum comando é executado.
- Testes:
  - cálculo da próxima vez (dias da semana, virada do dia);
  - o aviso sai uma vez só;
  - "pular a próxima";
  - horário perdido não executa;
  - o comando certo para cada ação, com o `subprocess` trocado.

## Fase 2: a aba Energia
- Rotas novas no fim de `hangar/web.py`:
  - `GET /central/energia`;
  - `POST /energia/agora`;
  - `POST /energia/agendar`;
  - `POST /energia/cancelar`;
  - `POST /energia/repetir` (criar);
  - `POST /energia/repetir/<id>/ligar` (ligar e desligar);
  - `POST /energia/repetir/<id>/pular`;
  - `POST /energia/repetir/<id>/apagar`.
  - Todas com CSRF e Origin, como o resto do Hangar.
- **Tela** (`hangar/templates/energia.html`, no mesmo vidro e fonte da ficha):
  - **cartão de cima**: o estado. Ou "Nada agendado", ou "O PC vai **desligar** às 23:30 · faltam 12 min", com o botão grande **Cancelar**;
  - **três botões grandes**: Desligar, Reiniciar e Suspender, com ícone e cor (o desligar em vermelho);
  - ao tocar num botão, uma folha sobe de baixo (o mesmo `<dialog>` do pop-up da composição) com as opções:
    - **Agora** (o PC desliga em 30 s);
    - **Daqui a** 15, 30, 60 ou 120 min, ou um número digitado;
    - **Às** um horário escolhido;
    - e o botão de confirmar, que diz por extenso o que vai acontecer ("Desligar o PC às 23:30");
  - **Repetir**: a lista das repetições, por exemplo "Desligar · seg a sex · 23:30", com interruptor, **Pular a próxima** e apagar. Em "Nova repetição" você escolhe a ação, a hora e os dias (botões S T Q Q S S D);
  - **Últimas ações**: as 10 mais recentes, com quando, o quê, de onde veio e se deu certo;
  - **avisos na tela**: "Suspenso, o Hangar e os apps param de responder no iPhone até o PC acordar." e "Desligar força o fechamento dos programas: o que não estiver salvo se perde.".
- Barra de baixo: o item **Energia**, com ícone de liga e desliga.
- O JavaScript da folha e da contagem regressiva fica em `hangar/static/js/energia.js`.

## Fase 3: fechamento
- Fluxograma:
  - área nova `11-energia.js` (com a script tag no `index.html`);
  - atualizações em `00-geral` (barra), `06-coletas` (a agenda passa a cuidar da energia), `07-avisos` (o push de 5 minutos antes), `08-bastidores` (migração 9 e os comandos do Windows) e `meta.js`;
  - republicar no mesmo link.
- README (a seção Abas e o que roda sozinho), planejamento fechado e memória.

## Arquivos principais
- **Novos:** `hangar/energia.py`, `hangar/templates/energia.html`, `hangar/static/js/energia.js`, `tests/test_energia.py`, `docs/PLANEJAMENTO_2026-11-30_2.md` e `docs/fluxograma/areas/11-energia.js`.
- **Alterados:** `hangar/db.py` (migração 9), `hangar/agenda.py`, `hangar/web.py`, `hangar/templates/base.html`, `hangar/static/css/hangar.css`, o README e o fluxograma.
- **Reaproveitados:**
  - a thread `Agenda` (`hangar/agenda.py`);
  - `avisos.enviar` (`hangar/avisos.py`);
  - `ler_config`/`gravar_config` (`hangar/repositorio.py`);
  - o estilo do pop-up `.f-pop` e de `.botao-perigo` (`hangar/static/css/hangar.css`).

## Como conferir
- `uv run pytest` e `ruff check`, sem nenhum desligamento de verdade nos testes.
- Prévia no `hangar-dev` (5056), no tamanho de 390 px:
  - abrir a folha de cada botão;
  - criar uma repetição, ligar e desligar, pular e apagar.
- Teste real seguro, feito por mim:
  - agendar "desligar daqui a 120 min";
  - conferir que o Windows registrou (aparece o aviso de desligamento agendado);
  - **cancelar na hora** pelo botão Cancelar.
- O teste de desligar e suspender de verdade fica com você, quando quiser, pelo iPhone.
