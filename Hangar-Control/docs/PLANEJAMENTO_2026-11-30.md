# Hangar: abas Arquivos e Agentes, pop-up da composição e fim do "Novo planeta"

> Planejamento de 2026-11-30, aprovado no mesmo dia.
>
> **Andamento:**
> - Fase 1 feita: Novo planeta e /api/detectar saíram; regra no `C:\Cloude Code\CLAUDE.md`. O Sistema não tinha tela vazia (a carga inicial sempre preenche), então nada mudou lá.
> - Fase 2 feita: pop-up de cada peça e de cada opção, com texto do catálogo e o arquivo onde a peça foi achada (migração 8).
> - Fase 3 feita: aba Arquivos (lista, documentos por pasta com busca, leitura formatada com mistune).
> - Fase 4 feita: aba Agentes (listar e ver). Conferido na documentação do Claude Code: os agentes são procurados subindo da pasta da sessão até a raiz do repositório, então os de um projeto só valem com o Claude aberto na pasta dele; a tela avisa.
> - Fase 5 feita: criar, editar e apagar agentes (modelo, tools em lista, modelos prontos, prévia exata, cópia ao apagar); .gitignore libera `.claude/agents`; modelo de agente descrito no CLAUDE.md da raiz.
> - Fase 6 feita: fluxograma com as áreas 09 e 10 (republicado), README com as abas, memória atualizada.
> - **Planejamento FECHADO em 2026-11-30.** Falta só você conferir no iPhone.

## Contexto
Você quer quatro coisas no Hangar Control:
1. Ler os documentos escritos de cada projeto.
2. Cadastrar e conferir os **agentes do Claude Code** de cada projeto, dentro do próprio Hangar.
3. Tocar numa tecnologia da Composição e ver um pop-up explicando o que ela é e para que serve no app.
4. Tirar o "Novo planeta". Projeto novo entra no Hangar porque a regra manda, não porque alguém cadastra na mão.

O que você decidiu:
- "Agentes" são os agentes do Claude Code.
- Eles ficam numa aba do Hangar.
- Arquivos mostra só documentos.
- Cadastrar um agente já cria o arquivo dele no projeto.

**Como vamos trabalhar** (seguindo a sua regra de planejamento):
- O primeiro passo é criar `Hangar-Control/docs/PLANEJAMENTO_2026-11-30.md` com estas fases.
- Cada fase termina com commit e push, com o fluxograma atualizado no mesmo commit e o Artifact do fluxograma republicado.
- Depois de cada fase, religo o servidor da porta 5055: fecho o `pythonw` e chamo `explorer.exe iniciar_hangar.bat`.

Barra de baixo depois de tudo: **Sistema · Arquivos · Agentes · Registro · Controle** (5 abas, `.nav` passa a ter 5 colunas).

---

## Fase 1: tirar o "Novo planeta" e escrever a regra
- Sai do Hangar:
  - o item "Novo planeta" da barra (`hangar/templates/base.html`);
  - a rota `/novo` e o `GET /api/detectar` (`hangar/web.py`), que só servem a essa tela;
  - o arquivo `hangar/templates/novo.html`.
- **Fica** a API `POST /central/api/planetas`, com token. É por ela que projeto novo entra.
- Testes: `tests/test_rotas.py` deixa de testar `/novo` e `/api/detectar`. Os testes de Origin e CSRF passam a usar outra rota POST, por exemplo `/central/controle/regras`. Novo teste: `/central/novo` responde 404.
- A regra fica escrita em `C:\Cloude Code\CLAUDE.md`, um arquivo novo na raiz do monorepo que toda sessão do Claude lê:
  - todo projeto novo criado no monorepo é cadastrado no Hangar pela API (com o comando que já está no README);
  - os agentes do Claude Code de cada projeto são cadastrados pela aba Agentes do Hangar.
- O README do Hangar e a tela vazia do Sistema passam a dizer que projetos entram pela API.

## Fase 2: pop-up da Composição
- `hangar/catalogo.py` ganha `DESCRICOES`, com texto para todas as peças de `PECAS` e de `OPCOES`:
  - "O que é", em 2 ou 3 frases simples;
  - "Para que serve no seu app".
- **De onde veio cada peça:**
  - migração 8 em `hangar/db.py`, que cria `composicao.fonte TEXT DEFAULT ''`;
  - `varredura.detectar_composicao_com_fonte()` devolve (nome, versão, arquivo onde achou), por exemplo `apps/web/package.json`. O `detectar_composicao` atual continua existindo e passa a usar essa função;
  - `repositorio.aplicar_varredura` grava a fonte, e `_ficha_clara` coloca `sobre`, `uso` e `fonte` em cada peça.
- **Na ficha:**
  - cada peça da Composição (e cada item de "Outras opções") vira um botão;
  - tocar abre um `<dialog>`, que no celular sobe de baixo como uma folha;
  - a folha mostra: nome, versão, área colorida, "O que é", "Para que serve no seu app", "Aparece em: apps/web/package.json" (ou "cadastrada à mão") e o botão Fechar;
  - fecha também tocando fora ou com Esc;
  - o JavaScript novo fica em `hangar/static/js/ficha.js` e lê os dados de `window.PLANETA`.
- Peça que o catálogo não conhece: "O Hangar ainda não conhece esta peça".

## Fase 3: aba Arquivos (só documentos, só leitura)
- Telas:
  - `/central/arquivos`: lista os planetas, com a quantidade de documentos de cada um;
  - `/central/arquivos/<slug>`: os documentos agrupados por pasta (raiz, `docs/`, `apps/…`). O README vem primeiro. Cada um mostra o tamanho e quando mudou, e há um filtro de busca;
  - `/central/arquivos/<slug>/ver?caminho=…`: o documento formatado (títulos, listas, tabelas, código), com o caminho, a data e o botão voltar. Link para outro `.md` do mesmo projeto abre dentro do Hangar.
- Módulo novo `hangar/arquivos.py`:
  - aceita só `.md`, `.markdown` e `.txt`, de até 1 MB, e lista no máximo 500 por projeto;
  - pula `node_modules`, `.venv`, `venv`, `.git`, `.next`, `dist`, `build`, `dados`, `backups`, os caches e pastas que começam com ponto;
  - nunca mostra `.env*`;
  - o caminho é resolvido e precisa ficar dentro da pasta do planeta. Qualquer coisa fora dá 404.
- A formatação usa a biblioteca **mistune** (`uv add mistune`, grátis), com o HTML que estiver dentro do arquivo escapado.
- Visual: o mesmo vidro e a mesma fonte Space Grotesk da ficha.

## Fase 4: aba Agentes (listar e ver)
- O arquivo é a verdade:
  - os agentes são lidos de `<pasta do projeto>/.claude/agents/*.md` e de `C:\Cloude Code\.claude\agents` ("Todos os projetos");
  - agente escrito à mão também aparece;
  - não existe tabela no banco do Hangar.
- Módulo novo `hangar/agentes.py`: lê o cabeçalho com **PyYAML** (`uv add pyyaml`, campos `name`, `description`, `tools`, `model`, `color`) e as instruções. Arquivo quebrado aparece com aviso, sem derrubar a tela.
- Telas:
  - `/central/agentes`: uma explicação curta do que é um agente e de como chamar ("peça ao Claude: use o agente revisor"), o cartão "Todos os projetos" e um cartão por planeta, com quantos agentes tem;
  - `/central/agentes/<slug>` (o slug `todos` é a raiz): os cartões de cada agente, com nome, quando usar, modelo, ferramentas e o caminho do arquivo;
  - ver um agente mostra as instruções formatadas.
- **Conferir na documentação do Claude Code** de onde ele carrega os agentes. Se for só da pasta onde a sessão abre, a tela avisa: "vale quando o Claude é aberto na pasta do projeto; para valer sempre, use Todos os projetos".

## Fase 5: criar, editar e apagar agentes
**Modelo de criação do agente.** O formulário segue esta ordem, igual para todo agente:

| Campo | O que é | Vira no arquivo |
|---|---|---|
| **Nome** | identificador do agente, em letras minúsculas, números e hífen (ex.: `revisor-de-codigo`) | `name:` e o nome do arquivo |
| **Descrição** | quando o Claude deve usar este agente (obrigatória) | `description:` |
| **Tools** | **lista que vai sendo montada**: você escolhe uma ferramenta numa lista (Read, Write, Edit, Grep, Glob, Bash, WebSearch, WebFetch…, cada uma com uma frase do que faz), toca em **Adicionar**, e ela entra como etiqueta com um × para tirar. Também dá para **incluir uma que não está na lista**, digitando o nome (ex.: ferramenta de um MCP). Lista vazia = pode usar todas | `tools: Read, Write, Edit, WebSearch, WebFetch` |
| **Modelo** | qual IA do Claude ele usa: **Sonnet** (padrão sugerido), Opus, Haiku ou "o mesmo da sessão" | `model:` (`sonnet`, `opus`, `haiku` ou `inherit`) |
| **Corpo** | o que o agente faz e o passo a passo dele, em dois campos: **O que faz** (texto) e **Passo a passo** (um passo por linha, vira lista numerada) | o texto do arquivo, com as seções `## O que faz` e `## Passo a passo` |

Exemplo (o seu):

```
Nome: editor-de-pauta
Descrição: Monta a pauta da semana. Use quando eu pedir a pauta.
Tools: Read, Write, Edit, WebSearch, WebFetch
Modelo: Sonnet
Corpo: O que faz + Passo a passo
```

O Hangar grava como `.claude/agents/editor-de-pauta.md`:

```
---
name: editor-de-pauta
description: Monta a pauta da semana. Use quando eu pedir a pauta.
tools: Read, Write, Edit, WebSearch, WebFetch
model: sonnet
---
## O que faz
...
## Passo a passo
1. ...
```

- A lista de ferramentas não deixa repetir e mantém a ordem em que você adicionou. Nome digitado à mão só aceita letras, números, `_`, `-`, `.` e `*`.
- Também tem **Onde vale**: este projeto ou todos os projetos.
- Antes de salvar, uma prévia mostra o arquivo exatamente como vai ficar.
- Agente escrito à mão sem essas seções abre com o texto todo em "O que faz". Ao salvar, passa a seguir o modelo.
- **Modelos prontos** já vêm com os 5 campos preenchidos, e você só ajusta: Editor de pauta (o seu exemplo), Revisor de código, Testador, Documentador, Explorador do código e Planejador.
- Gravação:
  - o arquivo vai para `.claude/agents/<nome>.md`;
  - campos do cabeçalho que o Hangar não conhece são mantidos;
  - nome inválido ou caminho fora da pasta é recusado;
  - se o arquivo mudou no disco desde que você abriu, o Hangar recusa e manda recarregar;
  - CSRF e Origin valem como no resto do Hangar.
- Apagar: você digita o nome exato para confirmar, e uma cópia vai para `dados/agentes-apagados/`.
- Cada criação, edição ou exclusão entra no registro de voo do planeta, com a etiqueta "Agente".
- **Git:** o `.gitignore` da raiz ignora `.claude/` inteiro. Passa para `**/.claude/*` mais `!**/.claude/agents/`, para os agentes irem para o Git como código. Configurações locais continuam de fora.

## Fase 6: fechamento
- Fluxograma:
  - áreas novas `09-arquivos.js` e `10-agentes.js` (com script tags no `index.html`);
  - atualizações em `00-geral` (barra), `02-planeta` (pop-up), `03-cadastro` (sem Novo planeta), `08-bastidores` (API como única entrada e gravação de arquivos) e `meta.js`;
  - republicar o Artifact no mesmo link.
- Atualizar o README do Hangar e a memória: aba Agentes, Arquivos e a regra do CLAUDE.md da raiz.

## Arquivos principais
- **Novos:** `hangar/arquivos.py`, `hangar/agentes.py`, `hangar/static/js/ficha.js`, `hangar/templates/arquivos*.html`, `hangar/templates/agentes*.html`, `C:\Cloude Code\CLAUDE.md`, `docs/PLANEJAMENTO_2026-11-30.md`.
- **Alterados:** `hangar/web.py`, `hangar/catalogo.py`, `hangar/varredura.py`, `hangar/repositorio.py`, `hangar/db.py`, `hangar/templates/{base,planeta,sistema}.html`, `hangar/static/css/hangar.css`, `pyproject.toml`/`uv.lock`, `.gitignore` da raiz, testes e fluxograma.
- **Reaproveitados:**
  - conferência de Origin e CSRF (`hangar/__init__.py`);
  - `quando_relativo` e `registrar_evento` (`repositorio.py`);
  - `IGNORAR_PASTAS` (`varredura.py`);
  - a confirmação por nome que já existe em "Excluir planeta" (`web.py`);
  - o estilo `.vidro`, `.f-bloco` e `.f-nota` da ficha.

## Como conferir
- `uv run pytest` e `ruff check`, com testes novos:
  - Arquivos: lista só `.md`/`.txt`, pula `node_modules` e `.env`, e `caminho=../../x` dá 404;
  - Agentes: o modelo (Nome, Descrição, Tools, Modelo, Corpo com "O que faz" e "Passo a passo") gera o arquivo certo e lê de volta igual; grava sem perder campos; recusa nome inválido e caminho fora da pasta; recusa quando o arquivo mudou no disco; e apagar guarda a cópia;
  - catálogo: toda peça e toda opção tem descrição;
  - migração 8 e fonte gravada pela varredura;
  - `/novo` dá 404, e a API de cadastro continua criando planeta.
- Prévia em `hangar-dev` (5056), no tamanho de 390 px:
  - abrir o pop-up de várias peças;
  - navegar nos documentos do Kactus;
  - criar um agente de teste a partir de um modelo pronto;
  - montar a lista de tools adicionando, tirando e incluindo uma digitada;
  - conferir o arquivo em `.claude/agents`;
  - editar, apagar e ver a cópia guardada.
- Religar a 5055 e você conferir no iPhone pelo `:8443/central`.
