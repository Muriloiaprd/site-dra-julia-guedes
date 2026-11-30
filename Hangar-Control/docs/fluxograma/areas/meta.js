// Fechamento do mapa: data, commit de referência, o que existe e o que não existe,
// achados do mapeamento e histórico. Atualizar "atualizado", "commit" e "historico"
// a cada mudança funcional do Hangar.
HANGAR_MAPA.meta = {
  atualizado: "30/11/2026",
  commit: "correções do app no iPhone",

  existe: [
    { existe: false, nome: "Login", detalhe: "Não tem: escuta só em 127.0.0.1 e o iPhone chega só pela tailnet. A proteção é o Origin + CSRF nos formulários e um token na API de cadastro." },
    { existe: false, nome: "Funcionar com o PC desligado", detalhe: "Tudo roda no PC; com ele desligado, o iPhone mostra a tela offline e as coletas param (o Sistema avisa coleta velha quando volta)." },
    { existe: false, nome: "Vercel e outros provedores", detalhe: "Só o Neon é medido sozinho. Outros recursos entram à mão em Editar ficha." },
    { existe: false, nome: "Vários usuários", detalhe: "Feito para uma pessoa só." },
    { existe: true, nome: "App na Tela de Início do iPhone", detalhe: "Manifest, ícones e service worker com tela offline, pelo Tailscale em :8443/central.", onde: "hangar/static/manifest.webmanifest" },
    { existe: true, nome: "Notificações no iPhone", detalhe: "Web Push: um aviso por alerta novo e o resumo semanal.", onde: "hangar/avisos.py" },
    { existe: true, nome: "Ligar sozinho com o Windows", detalhe: "Atalho Hangar Control na Inicialização (instalar_inicio.bat).", onde: "instalar_inicio.bat" },
    { existe: true, nome: "Backup", detalhe: "Cópia diária do banco do Hangar em backups/, guardando 14.", onde: "hangar/backup.py" },
    { existe: true, nome: "Cadastro automático de projeto novo", detalhe: "API com token, usada pelo Claude a cada projeto que ele criar.", onde: "hangar/web.py:242" },
    { existe: true, nome: "Modo lista e movimento reduzido", detalhe: "Para ler rápido ou com Reduzir movimento ligado no iPhone.", onde: "hangar/static/js/orbita.js" },
  ],

  achados: [
    { gravidade: "baixa", titulo: "Computação do Neon pode somar mais que o mês", detalhe: "Somamos compute_time_seconds das branches e comparamos com 100 CU-h por mês; se o Neon não zerar esse campo na virada da cota, o anel mostra o acumulado.", onde: "hangar/neon.py:84" },
    { gravidade: "baixa", titulo: "Painel de avisos no navegador do app Claude", detalhe: "O painel de prévia do app não registra o service worker; o painel cai na mensagem de modo app não ativado. No iPhone instalado funciona.", onde: "hangar/templates/push.html:39" },
    { gravidade: "baixa", titulo: "Mudar código exige religar", detalhe: "O servir.py não recarrega sozinho; depois de mudar o código, fechar o pythonw da 5055 e ligar de novo pelo iniciar_hangar.bat.", onde: "servir.py" },
  ],

  historico: [
    { data: "30/11/2026", commit: "correções iPhone", mudanca: "App do iPhone bugado: arquivos estáticos com versão na URL (sem CSS/JS velho), transição entre páginas tirada (piscava) e folha arrastando só pela alça, com limite maior." },
    { data: "30/11/2026", commit: "movimento 3", mudanca: "Planeta que vira a ficha: transição entre páginas com um planeta voador no lugar do toque; sem suporte, o zoom de antes." },
    { data: "30/11/2026", commit: "movimento 2", mudanca: "Energia: segure 1,5 s para confirmar Agora (toque rápido não desliga) e contagem regressiva em anel." },
    { data: "30/11/2026", commit: "movimento 1", mudanca: "Números que contam, barras que enchem, mensagem ilha com check desenhado, estado vazio com órbita e folha que fecha arrastando (efeitos.js)." },
    { data: "30/11/2026", commit: "layout PC", mudanca: "Layout próprio para o navegador do PC: menu lateral, Sistema em duas colunas, ficha com o planeta fixo e seções em colunas, listas em grade. Celular sem mudança." },
    { data: "30/11/2026", commit: "energia 2", mudanca: "Aba Energia (área 11): três botões com folha Agora / Daqui a / Às, contagem com Cancelar, repetições por dia da semana com ligar, pular e apagar, e últimas ações." },
    { data: "30/11/2026", commit: "energia 1", mudanca: "Motor da Energia: desligar, reiniciar e suspender agora ou agendado (uma vez ou repetindo); a agenda avisa 5 min antes e executa na hora; horário perdido não roda atrasado (migração 9)." },
    { data: "30/11/2026", commit: "fase 5", mudanca: "Criar, editar e apagar agentes no modelo Nome, Descrição, Tools (lista que vai sendo montada), Modelo e Corpo, com modelos prontos e prévia exata; agentes vão para o Git; regra no CLAUDE.md da raiz." },
    { data: "30/11/2026", commit: "fase 4", mudanca: "Aba Agentes (área 10): lê os agentes do Claude Code de .claude/agents de cada planeta e da raiz, com aviso de onde cada um vale e o detalhe no modelo Nome, Descrição, Tools, Modelo e Corpo." },
    { data: "30/11/2026", commit: "fase 3", mudanca: "Aba Arquivos (área 09): documentos .md e .txt de cada projeto, por pasta, com busca e leitura formatada; só leitura, sem .env nem dependências, sempre dentro da pasta do planeta." },
    { data: "30/11/2026", commit: "fase 2", mudanca: "Pop-up da Composição: cada peça e cada opção abre uma folha com o que é, para que serve no app e o arquivo onde foi achada (migração 8 guarda a fonte)." },
    { data: "30/11/2026", commit: "fase 1", mudanca: "Tela Novo planeta e GET /api/detectar saíram: projeto novo entra só pela API, com a regra escrita no CLAUDE.md da raiz. Barra de baixo com Sistema, Registro e Controle." },
    { data: "30/11/2026", commit: "correções do app no iPhone", mudanca: "Ficha do planeta reescrita em linguagem clara: composição por área com o que cada peça faz e outras opções; recursos explicados com quanto sobra; luas viram Onde acessar, agrupadas; manual em passos, portas e .env em grupos; registro por dia com etiquetas. Fonte mono saiu da ficha." },
    { data: "30/11/2026", commit: "fluxograma", mudanca: "Fluxograma do Hangar criado: 9 áreas (mapa geral, Sistema, Ficha, Cadastro, Registro, Controle, Coletas, Avisos, Bastidores), no mesmo visualizador do mapa do Kactus." },
    { data: "30/11/2026", commit: "f50fbf1", mudanca: "Fase 8: liga com o Windows, backup diário, fontes locais e API de cadastro." },
    { data: "30/11/2026", commit: "3673aaa", mudanca: "Fase 7: avisos no iPhone (Web Push) e resumo semanal." },
    { data: "30/11/2026", commit: "aeea348", mudanca: "Fase 6: tela Controle, regras ajustáveis e alertas guardados." },
    { data: "30/11/2026", commit: "4dd4015", mudanca: "Fase 5: uso do banco no Neon (anéis, histórico e branches)." },
    { data: "29/11/2026", commit: "6d8ab61", mudanca: "Fase 4: coletas de Git e rotas, agenda e registro de voo geral." },
    { data: "29/11/2026", commit: "9e153d0", mudanca: "Fase 3: varredura da pasta (composição, nomes do .env e portas)." },
    { data: "29/11/2026", commit: "22ff1e4", mudanca: "Fase 2: cadastro real em SQLite, Novo planeta e Editar ficha." },
    { data: "29/11/2026", commit: "ddb2376", mudanca: "Fases 0 e 1: esqueleto, publicação em /central e motor orbital." },
  ],
};
