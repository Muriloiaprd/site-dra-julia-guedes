"""Aba Arquivos: os documentos escritos de cada projeto (README, planejamentos, docs), só para ler.

Só entram .md, .markdown e .txt. Pastas de dependência, caches, dados e qualquer .env ficam de fora,
e todo caminho pedido precisa continuar dentro da pasta do projeto.
"""

from __future__ import annotations

import os
import posixpath
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import mistune
from mistune.renderers.html import HTMLRenderer

EXTENSOES = {".md", ".markdown", ".txt"}
PULAR = {"node_modules", "venv", "__pycache__", "dist", "build", "dados", "backups", "coverage", "out", "site-packages"}
LIMITE_BYTES = 1_000_000
MAX_ARQUIVOS = 500


def _pula_pasta(nome: str) -> bool:
    return nome.startswith(".") or nome in PULAR


def _aceita_arquivo(nome: str) -> bool:
    return not nome.lower().startswith(".env") and Path(nome).suffix.lower() in EXTENSOES


def listar(pasta: str | Path) -> list[dict]:
    """Documentos da pasta: caminho relativo (com /), pasta, nome, tamanho e quando mudou."""
    raiz = Path(pasta)
    if not raiz.is_dir():
        return []
    achados: list[dict] = []
    for atual, pastas, nomes in os.walk(raiz):
        pastas[:] = sorted(p for p in pastas if not _pula_pasta(p))
        for nome in sorted(nomes):
            if not _aceita_arquivo(nome):
                continue
            caminho = Path(atual) / nome
            try:
                info = caminho.stat()
            except OSError:
                continue
            if info.st_size > LIMITE_BYTES:
                continue
            rel = caminho.relative_to(raiz).as_posix()
            achados.append({
                "caminho": rel, "pasta": posixpath.dirname(rel), "nome": nome, "tamanho": info.st_size,
                "mudou_em": datetime.fromtimestamp(info.st_mtime).isoformat(timespec="seconds"),
            })
            if len(achados) >= MAX_ARQUIVOS:
                return achados
    return achados


def _ordem(item: dict) -> tuple:
    return (0 if item["nome"].lower().startswith("readme") else 1, item["nome"].lower())


def agrupar(itens: list[dict]) -> list[dict]:
    """Por pasta: a raiz primeiro, depois as outras em ordem; o README vem primeiro em cada uma."""
    grupos: dict[str, list[dict]] = {}
    for it in itens:
        grupos.setdefault(it["pasta"], []).append(it)
    return [{"pasta": p, "itens": sorted(grupos[p], key=_ordem)} for p in sorted(grupos, key=lambda p: (p != "", p.lower()))]


def abrir(pasta: str | Path, caminho: str) -> Path | None:
    """O arquivo pedido, se for um documento permitido dentro da pasta do projeto; senão None."""
    if not caminho or "\x00" in caminho:
        return None
    raiz = Path(pasta).resolve()
    try:
        alvo = (raiz / caminho).resolve()
    except (OSError, ValueError):
        return None
    if not alvo.is_relative_to(raiz) or not alvo.is_file():
        return None
    partes = alvo.relative_to(raiz).parts
    if any(_pula_pasta(p) for p in partes[:-1]) or not _aceita_arquivo(partes[-1]):
        return None
    if alvo.stat().st_size > LIMITE_BYTES:
        return None
    return alvo


class _Renderizador(HTMLRenderer):
    """HTML do arquivo vem escapado; link para outro documento do projeto abre dentro do Hangar; imagem vira texto."""

    def __init__(self, caminho_atual: str, url_ver: str):
        super().__init__(escape=True)
        self.base = posixpath.dirname(caminho_atual)
        self.url_ver = url_ver

    def link(self, text: str, url: str, title: str | None = None) -> str:
        partes = urlsplit(url)
        if not partes.scheme and not partes.netloc and partes.path and not url.startswith(("/", "#")):
            destino = posixpath.normpath(posixpath.join(self.base, unquote(partes.path)))
            if destino.startswith(".."):
                return text  # aponta para fora do projeto: fica só o texto
            if Path(destino).suffix.lower() in EXTENSOES:
                ancora = f"#{partes.fragment}" if partes.fragment else ""
                return f'<a href="{self.url_ver}?caminho={quote(destino)}{ancora}">{text}</a>'
        return super().link(text, url, title).replace("<a ", '<a target="_blank" rel="noopener" ', 1)

    def image(self, text: str, url: str, title: str | None = None) -> str:
        return f'<span class="doc-imagem">imagem: {text or "sem descrição"}</span>'


def renderizar(texto: str, caminho_atual: str, url_ver: str) -> str:
    """Markdown em HTML seguro. Um .txt aparece como texto corrido, sem formatação."""
    if Path(caminho_atual).suffix.lower() == ".txt":
        return "<pre class=\"doc-txt\">" + mistune.escape(texto) + "</pre>"
    md = mistune.create_markdown(renderer=_Renderizador(caminho_atual, url_ver),
                                 plugins=["table", "strikethrough", "task_lists", "url"])
    return md(texto)


def titulo(texto: str, nome: str) -> str:
    """O primeiro título '# ...' do documento, ou o nome do arquivo."""
    m = re.search(r"^#\s+(.+)$", texto, flags=re.M)
    return m.group(1).strip() if m else nome
