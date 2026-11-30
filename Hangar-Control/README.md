# Hangar Control

Central dos meus projetos, desenhada como um **sistema orbital**: o sol é o Hangar e cada projeto é um planeta.

- **Tamanho do planeta:** banco usado (escala log).
- **Velocidade:** commits nos últimos 7 dias. Planeta parado não gira.
- **Órbita:** interna = no ar, do meio = desligado ou só local, externa = parado ou arquivado.
- **Halo:** alerta (vermelho = crítico, amarelo = atenção).
- **Anéis:** recursos. **Luas:** rotas.

Planejamento: [docs/PLANEJAMENTO_2026-11-29.md](docs/PLANEJAMENTO_2026-11-29.md).

## Rodar

```powershell
cd "C:\Cloude Code\Hangar-Control"
uv sync
uv run python servir.py      # uso diário: waitress em 127.0.0.1:5055
uv run python dev.py         # desenvolvimento: recarrega sozinho, porta 5056
uv run pytest
```

Abrir no PC em <http://127.0.0.1:5055/central/>.

## iPhone (Tailscale)

O app fica num caminho da porta 8443; a raiz dela continua sendo do Kactus Controle:

```powershell
tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central
```

Rode pelo **PowerShell**: no Git Bash, o `/central` vira um caminho do Windows.

No iPhone, abra `https://murilo.tailf0dcb1.ts.net:8443/central/` no Safari e toque em Compartilhar → Adicionar à Tela de Início.

## Estrutura

- `hangar/orbita.py`: traduz os dados de um projeto em tamanho, velocidade, órbita e halo (funções puras, testadas).
- `hangar/demo.py`: dados de demonstração da Fase 1.
- `hangar/static/js/orbita.js`: motor do sistema orbital (SVG + requestAnimationFrame).
- `hangar/static/js/planeta.js`: cena da ficha (anéis e luas).
