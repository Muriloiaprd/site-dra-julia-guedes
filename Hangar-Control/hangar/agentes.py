"""Aba Agentes: os agentes do Claude Code de cada projeto, lidos e gravados como arquivos.

O arquivo é a verdade: `<pasta>/.claude/agents/*.md` (cabeçalho YAML + corpo). Agente escrito à mão
também aparece. O modelo de criação é: Nome, Descrição, Tools, Modelo e Corpo (O que faz + Passo a passo).
"""

from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path

import yaml

NOME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
TOOL_RE = re.compile(r"^[A-Za-z0-9_.*-]{1,80}$")
MODELOS = {"sonnet": "Sonnet", "opus": "Opus", "haiku": "Haiku", "inherit": "O mesmo da sessão"}
FERRAMENTAS = [
    ("Read", "lê arquivos"),
    ("Write", "cria arquivos novos"),
    ("Edit", "altera trechos de arquivos"),
    ("Grep", "procura texto dentro dos arquivos"),
    ("Glob", "acha arquivos pelo nome"),
    ("Bash", "roda comandos no terminal"),
    ("WebSearch", "pesquisa na internet"),
    ("WebFetch", "lê uma página da internet"),
    ("NotebookEdit", "edita notebooks Jupyter"),
]
CONHECIDOS = {"name", "description", "tools", "model"}

MODELOS_PRONTOS = [
    {"id": "editor-de-pauta", "titulo": "Editor de pauta", "nome": "editor-de-pauta",
     "descricao": "Monta a pauta da semana. Use quando eu pedir a pauta.",
     "tools": ["Read", "Write", "Edit", "WebSearch", "WebFetch"], "modelo": "sonnet",
     "o_que_faz": "Pesquisa os assuntos da semana e monta uma pauta organizada, com fontes, pronta para revisar.",
     "passos": ["Ler a pauta anterior, se existir, para não repetir assuntos.",
                "Pesquisar na internet os temas da semana.",
                "Escolher de 5 a 8 assuntos e escrever um resumo curto de cada um, com o link da fonte.",
                "Salvar a pauta num arquivo com a data da semana.",
                "Responder com a lista de assuntos e onde o arquivo ficou."]},
    {"id": "revisor-de-codigo", "titulo": "Revisor de código", "nome": "revisor-de-codigo",
     "descricao": "Revisa o código alterado e aponta erros. Use depois de terminar uma mudança.",
     "tools": ["Read", "Grep", "Glob", "Bash"], "modelo": "sonnet",
     "o_que_faz": "Lê as mudanças ainda não enviadas e procura erros de lógica, casos esquecidos e riscos de segurança. Não altera nada.",
     "passos": ["Rodar git diff para ver o que mudou.",
                "Ler cada arquivo alterado e o código que ele chama.",
                "Listar os problemas do mais grave para o menos grave, com arquivo e linha.",
                "Dizer como reproduzir cada problema.",
                "Terminar com um resumo de uma linha: pode seguir ou precisa corrigir."]},
    {"id": "testador", "titulo": "Testador", "nome": "testador",
     "descricao": "Roda os testes e explica as falhas. Use quando eu pedir para testar.",
     "tools": ["Read", "Grep", "Glob", "Bash"], "modelo": "haiku",
     "o_que_faz": "Roda os testes do projeto e explica cada falha em português simples, sem corrigir o código.",
     "passos": ["Descobrir como o projeto roda os testes (README, pyproject ou package.json).",
                "Rodar todos os testes.",
                "Para cada falha, mostrar o teste, o erro e a causa provável.",
                "Responder com quantos passaram, quantos falharam e o que olhar primeiro."]},
    {"id": "documentador", "titulo": "Documentador", "nome": "documentador",
     "descricao": "Atualiza o README e os docs depois de uma mudança. Use quando a mudança estiver pronta.",
     "tools": ["Read", "Write", "Edit", "Grep", "Glob"], "modelo": "sonnet",
     "o_que_faz": "Mantém o README e a pasta docs em dia com o que o código faz de verdade, em português claro.",
     "passos": ["Ver o que mudou no código.",
                "Achar no README e em docs/ os trechos que ficaram desatualizados.",
                "Reescrever só esses trechos, sem mudar o tom do documento.",
                "Listar o que foi alterado em cada arquivo."]},
    {"id": "explorador", "titulo": "Explorador do código", "nome": "explorador",
     "descricao": "Encontra onde algo está no código e explica como funciona. Use para perguntas sobre o projeto.",
     "tools": ["Read", "Grep", "Glob"], "modelo": "haiku",
     "o_que_faz": "Procura no código onde fica uma função, tela ou regra e explica o caminho, sem mexer em nada.",
     "passos": ["Procurar pelos nomes e palavras da pergunta.",
                "Abrir os arquivos encontrados e seguir as chamadas.",
                "Responder com os arquivos e linhas principais e uma explicação curta do fluxo."]},
    {"id": "planejador", "titulo": "Planejador", "nome": "planejador",
     "descricao": "Transforma um pedido em plano de fases. Use antes de começar uma mudança grande.",
     "tools": ["Read", "Grep", "Glob"], "modelo": "opus",
     "o_que_faz": "Estuda o projeto e escreve um plano em fases, cada uma pequena o bastante para um commit.",
     "passos": ["Entender o pedido e o que já existe no código.",
                "Listar riscos e decisões que precisam de resposta.",
                "Dividir o trabalho em fases, cada uma com o que muda e como conferir.",
                "Entregar o plano em markdown, sem alterar arquivos."]},
]


class ErroAgente(ValueError):  # noqa: N818 (nome em português)
    """Dado inválido ou conflito; a mensagem vai para a tela."""


def pasta_agentes(pasta: str | Path) -> Path:
    return Path(pasta) / ".claude" / "agents"


def _separar(texto: str) -> tuple[dict | None, str, str | None]:
    """(cabeçalho, corpo, erro)."""
    texto = texto.lstrip("﻿")
    m = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)(.*)$", texto, flags=re.S)
    if not m:
        return None, texto, "sem cabeçalho (--- name/description ---)"
    try:
        cab = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return None, m.group(2), "cabeçalho YAML com erro"
    if not isinstance(cab, dict):
        return None, m.group(2), "cabeçalho YAML com erro"
    return cab, m.group(2), None


def _lista_tools(valor) -> list[str]:
    if not valor:
        return []
    itens = valor if isinstance(valor, list) else str(valor).split(",")
    return [str(t).strip() for t in itens if str(t).strip()]


def dividir_corpo(corpo: str) -> tuple[str, list[str]]:
    """Separa '## O que faz' e '## Passo a passo'. Sem essas seções, tudo vai para 'O que faz'."""
    m = re.search(r"^##\s*O que faz\s*$(.*?)^##\s*Passo a passo\s*$(.*)", corpo, flags=re.M | re.S | re.I)
    if not m:
        return corpo.strip(), []
    passos = [re.sub(r"^\s*(?:\d+[.)]|[-*])\s*", "", linha).strip() for linha in m.group(2).strip().splitlines()]
    return m.group(1).strip(), [p for p in passos if p]


def montar_corpo(o_que_faz: str, passos: list[str]) -> str:
    linhas = ["## O que faz", "", o_que_faz.strip(), "", "## Passo a passo", ""]
    linhas += [f"{i}. {p.strip()}" for i, p in enumerate(passos, 1) if p.strip()]
    return "\n".join(linhas).rstrip() + "\n"


def ler(caminho: Path, base: Path) -> dict:
    texto = caminho.read_text(encoding="utf-8", errors="replace")
    cab, corpo, erro = _separar(texto)
    cab = cab or {}
    if not erro and not cab.get("name"):
        erro = "sem name: o Claude trata como documento"
    elif not erro and not cab.get("description"):
        erro = "sem description: o Claude ignora"
    o_que_faz, passos = dividir_corpo(corpo)
    modelo = str(cab.get("model") or "")
    return {
        "arquivo": caminho.relative_to(base).as_posix(), "caminho": str(caminho),
        "nome": str(cab.get("name") or caminho.stem), "descricao": str(cab.get("description") or ""),
        "tools": _lista_tools(cab.get("tools")), "modelo": modelo, "modelo_rotulo": MODELOS.get(modelo, modelo or "padrão"),
        "o_que_faz": o_que_faz, "passos": passos, "corpo": corpo, "erro": erro,
        "extras": {k: v for k, v in cab.items() if k not in CONHECIDOS},
        "mtime": caminho.stat().st_mtime_ns, "texto": texto,
    }


def listar(pasta: str | Path) -> list[dict]:
    base = pasta_agentes(pasta)
    if not base.is_dir():
        return []
    return [ler(arq, base) for arq in sorted(base.rglob("*.md"), key=lambda a: a.as_posix().lower()) if arq.is_file()]


def localizar(pasta: str | Path, arquivo: str) -> Path | None:
    """O arquivo do agente, se estiver dentro de .claude/agents e for .md; senão None."""
    if not arquivo or "\x00" in arquivo:
        return None
    base = pasta_agentes(pasta).resolve()
    try:
        alvo = (base / arquivo).resolve()
    except (OSError, ValueError):
        return None
    if not alvo.is_relative_to(base) or alvo.suffix.lower() != ".md" or not alvo.is_file():
        return None
    return alvo


def validar(dados: dict) -> dict:
    """Confere e limpa o formulário do modelo de criação."""
    nome = (dados.get("nome") or "").strip()
    if not NOME_RE.match(nome):
        raise ErroAgente("Nome: use letras minúsculas, números e hífen, começando com letra ou número (ex.: editor-de-pauta).")
    descricao = " ".join((dados.get("descricao") or "").split())
    if not descricao:
        raise ErroAgente("Escreva a descrição: quando o Claude deve usar este agente.")
    tools: list[str] = []
    for t in dados.get("tools") or []:
        t = t.strip()
        if not t:
            continue
        if not TOOL_RE.match(t):
            raise ErroAgente(f"Tool “{t}”: use só letras, números, _, -, . e *.")
        if t not in tools:
            tools.append(t)
    modelo = dados.get("modelo") or "sonnet"
    if modelo not in MODELOS:
        raise ErroAgente("Escolha um modelo da lista.")
    o_que_faz = (dados.get("o_que_faz") or "").strip()
    if not o_que_faz:
        raise ErroAgente("Escreva o que o agente faz.")
    passos = [p.strip() for p in (dados.get("passos") or []) if p.strip()]
    return {"nome": nome, "descricao": descricao, "tools": tools, "modelo": modelo, "o_que_faz": o_que_faz, "passos": passos}


def gerar(dados: dict, extras: dict | None = None) -> str:
    """O texto do arquivo .md, a partir de dados já validados. Campos extras do cabeçalho são mantidos."""
    cab = {"name": dados["nome"], "description": dados["descricao"]}
    if dados["tools"]:
        cab["tools"] = ", ".join(dados["tools"])
    cab["model"] = dados["modelo"]
    cab.update({k: v for k, v in (extras or {}).items() if k not in CONHECIDOS})
    yml = yaml.safe_dump(cab, sort_keys=False, allow_unicode=True, width=10_000, default_flow_style=False)
    return f"---\n{yml}---\n" + montar_corpo(dados["o_que_faz"], dados["passos"])


def salvar(pasta: str | Path, dados: dict, arquivo_antigo: str | None = None, mtime_esperado: int | None = None,
           pasta_lixo: Path | None = None) -> Path:
    """Cria (arquivo_antigo=None) ou edita. Recusa se o arquivo mudou no disco desde que foi aberto."""
    dados = validar(dados)
    base = pasta_agentes(pasta)
    destino = base / f"{dados['nome']}.md"
    extras: dict = {}
    antigo = None
    if arquivo_antigo:
        antigo = localizar(pasta, arquivo_antigo)
        if antigo is None:
            raise ErroAgente("O arquivo deste agente não existe mais. Volte e abra de novo.")
        if mtime_esperado is not None and antigo.stat().st_mtime_ns != mtime_esperado:
            raise ErroAgente("Este agente foi alterado fora do Hangar desde que você abriu. Recarregue a página e edite de novo.")
        extras = ler(antigo, base.resolve())["extras"]
        if antigo.parent != base.resolve():
            destino = antigo.parent / f"{dados['nome']}.md"
    if destino.exists() and (antigo is None or destino.resolve() != antigo):
        raise ErroAgente(f"Já existe um agente chamado {dados['nome']} aqui.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_suffix(".md.tmp")
    temporario.write_text(gerar(dados, extras), encoding="utf-8", newline="\n")
    temporario.replace(destino)
    if antigo is not None and antigo != destino.resolve():
        guardar_copia(antigo, pasta_lixo)
        antigo.unlink()
    return destino


def guardar_copia(caminho: Path, pasta_lixo: Path | None) -> Path | None:
    if pasta_lixo is None:
        return None
    pasta_lixo.mkdir(parents=True, exist_ok=True)
    copia = pasta_lixo / f"{datetime.now():%Y-%m-%d_%H%M%S}_{caminho.name}"
    shutil.copy2(caminho, copia)
    return copia


def apagar(pasta: str | Path, arquivo: str, pasta_lixo: Path) -> Path:
    """Guarda uma cópia em pasta_lixo e apaga o arquivo do agente."""
    alvo = localizar(pasta, arquivo)
    if alvo is None:
        raise ErroAgente("Este agente não existe mais.")
    copia = guardar_copia(alvo, pasta_lixo)
    alvo.unlink()
    return copia
