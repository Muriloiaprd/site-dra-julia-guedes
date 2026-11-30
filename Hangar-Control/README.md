# Hangar Control

Central dos meus projetos, desenhada como um **sistema orbital**: o sol é o Hangar e cada projeto é um planeta.

| No desenho | Significa |
|---|---|
| Tamanho do planeta | banco usado (escala log) |
| Velocidade | commits dos últimos 7 dias (parado não gira) |
| Órbita | interna = no ar agora, meio = desligado/local, fora = parado, pausado ou arquivado |
| Halo | alerta (vermelho = crítico, amarelo = atenção) |
| Anéis | recursos (Neon ou medidos à mão) |
| Luas | rotas (links); acesa = responde |

Planejamento e andamento: [docs/PLANEJAMENTO_2026-11-29.md](docs/PLANEJAMENTO_2026-11-29.md).

Fluxograma funcional (telas, botões, rotas, coletas, com arquivo:linha): [docs/fluxograma/index.html](docs/fluxograma/index.html). Mudança funcional no Hangar atualiza o fluxograma no mesmo commit (áreas em `docs/fluxograma/areas/`, data e histórico em `meta.js`). Publicado como página privada em <https://claude.ai/artifact/MCBBwMQg6PEN6BhSUXRSBZ>: depois de mexer no fluxograma, republicar com o mesmo `index.html` e os arquivos de `areas/`.

## Abas

- **Sistema:** as órbitas. Tocar num planeta abre a ficha, com composição por área (toque numa peça para ver o que ela é), recursos, endereços, manual de voo, missões e registro.
- **Arquivos:** os documentos `.md` e `.txt` de cada projeto, por pasta e com busca, formatados para ler. Só leitura, e nunca `.env` nem pastas de dependência.
- **Agentes:** os agentes do Claude Code de cada projeto (`<pasta>/.claude/agents/*.md`) e os de Todos os projetos (`C:\Cloude Code\.claudegents`).
  - Criar e editar segue o modelo **Nome, Descrição, Tools, Modelo e Corpo** (O que faz + Passo a passo), com modelos prontos e prévia do arquivo.
  - Apagar guarda uma cópia em `dados/agentes-apagados/`.
  - O agente de um projeto só vale com o Claude aberto na pasta daquele projeto.
- **Registro:** a linha do tempo de todos os planetas.
- **Controle:** alertas, avisos no iPhone, regras e coletas.
- **Energia:** desligar, reiniciar ou suspender o PC.
  - Pode ser agora (com 30 s para cancelar), agendado (daqui a X min ou às HH:MM) ou repetindo em dias da semana.
  - 5 minutos antes chega um push no iPhone.
  - Desligar e reiniciar forçam o fechamento dos programas.
  - Horário que passar com o PC desligado ou dormindo não roda atrasado.

## Endereços

- No PC: <http://127.0.0.1:5055/central/>
- No iPhone: `https://murilo.tailf0dcb1.ts.net:8443/central/`. No Safari, use Compartilhar → Adicionar à Tela de Início e abra pelo ícone. Os avisos só funcionam assim.

## Ligar

- **Sozinho:** o atalho `Hangar Control` na Inicialização do Windows liga o servidor ao entrar. Quem cria o atalho é o `instalar_inicio.bat`: rode com dois cliques no Explorer, não de dentro do app Claude, porque o app grava numa pasta virtual que o Windows não vê.
- **À mão:** `iniciar_hangar.bat` liga o servidor e abre no navegador. Se já estiver ligado, não abre outro.
- **Depois de mudar o código:** feche o `pythonw.exe` que está na porta 5055 e ligue de novo.

```powershell
cd "C:\Cloude Code\Hangar-Control"
uv sync
uv run python servir.py      # uso diário: waitress em 127.0.0.1:5055 + agenda de coletas
uv run python dev.py         # desenvolvimento: recarrega sozinho, porta 5056, sem agenda
uv run pytest
```

Publicação no Tailscale (já feita; o `tailscale serve` lembra sozinho depois de reiniciar). Rode pelo **PowerShell**, porque no Git Bash o `/central` vira um caminho do Windows:

```powershell
tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central
```

## Segredos (`.env`, fora do Git)

- `NEON_API_KEY`: lida na hora, não precisa reiniciar.
- `VAPID_PRIVATE_KEY` / `VAPID_PUBLIC_KEY`: geradas pelo próprio Hangar para o push. Não troque, senão o iPhone para de receber.

## O que roda sozinho (agenda no `servir.py`)

| Tarefa | Frequência |
|---|---|
| Rotas no ar | 5 min |
| Git e varredura das pastas | 1 h |
| Banco no Neon | 6 h (a cada minuto enquanto não houver chave) |
| Backup do banco do Hangar em `backups/` (guarda 14) | 1 dia |
| Resumo semanal no iPhone | domingo a partir das 20h |
| Energia: aviso 5 min antes e execução dos agendados | a cada 20 s |

Depois de cada coleta, os alertas abrem e fecham sozinhos, e cada alerta novo vira um push (uma vez só).

## Cadastrar um projeto novo

Não existe tela de cadastro: projeto novo entra **só pela API**, logo depois de criado (regra no `C:\Cloude Code\CLAUDE.md`). A composição é detectada sozinha a partir da pasta.

```powershell
$t = Get-Content "C:\Cloude Code\Hangar-Control\dados\token-api.txt"
$corpo = @{ nome = "Meu App"; proposito = "Do que se trata"; pasta = "C:\Cloude Code\meu-app" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:5055/central/api/planetas" -Headers @{ "X-Hangar-Token" = $t } -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($corpo))
```

Campos aceitos: `nome` (obrigatório), `proposito`, `pasta`, `composicao` (lista), `rotas` (lista de `{nome, url, tipo, monitorar}`; tipo `producao`, `iphone`, `local`, `repo` ou `docs`), `manual` e `cor`.

## Estrutura

- `hangar/orbita.py`: traduz os dados em tamanho, velocidade, órbita e halo, com as regras ajustáveis (funções puras).
- `hangar/db.py`: SQLite local (`dados/hangar.db`), com migrações por `PRAGMA user_version`.
- `hangar/repositorio.py`: cadastro, regras, alertas guardados e registro de voo.
- `hangar/seed.py`: primeira carga com os projetos que já existiam.
- `hangar/web.py`: telas e API debaixo de `/central`.
- `hangar/varredura.py`: lê a pasta (composição, nomes do .env, portas).
- `hangar/coletores.py`: Git da pasta e "está no ar?" das rotas.
- `hangar/neon.py`: uso do banco no Neon.
- `hangar/agentes.py`: aba Agentes (lê e grava os agentes do Claude Code em `<pasta>/.claude/agents/*.md`).
- `hangar/energia.py`: aba Energia (comandos do Windows, agendados e repetições; os testes nunca desligam o PC).
- `hangar/arquivos.py`: aba Arquivos (lista os documentos .md/.txt de cada projeto e formata para ler, só dentro da pasta).
- `hangar/catalogo.py`: o que a ficha explica (peças por área e o que fazem, outras opções, grupos do .env, recursos, endereços e eventos em linguagem clara).
- `hangar/avisos.py`: push no iPhone e resumo semanal.
- `hangar/backup.py`: backup diário.
- `hangar/agenda.py`: roda tudo em segundo plano (só no `servir.py`).
- `hangar/static/js/orbita.js`: motor do sistema orbital (SVG + requestAnimationFrame).
- `hangar/static/js/planeta.js`: cena da ficha (anéis e luas).
