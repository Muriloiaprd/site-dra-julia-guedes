"""Coletas automáticas: Git da pasta de cada projeto e "está no ar?" das rotas.

Cada coletor tem uma parte que só lê o mundo (git, HTTP) e outra que grava no
banco (aplicar_*), para dar para testar a gravação sem rede.
"""

from __future__ import annotations

import sqlite3
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from hangar.repositorio import agora, carregar_regras, registrar_evento

SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # o servidor roda com pythonw (sem console)
FALHAS_PARA_CAIR = 2  # produção só "cai" depois de 2 checagens seguidas sem resposta
SEP = "\x1f"


# ── Git ─────────────────────────────────────────────────────────────


def _git(pasta: str, *args: str) -> str | None:
    try:
        r = subprocess.run(
            ["git", "-C", pasta, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20, creationflags=SEM_JANELA,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def _local_ingenuo(iso: str) -> str:
    """'2026-11-29T18:02:00-03:00' -> horário local sem fuso, igual aos outros eventos."""
    return datetime.fromisoformat(iso).astimezone().replace(tzinfo=None).isoformat(timespec="seconds")


def ler_git(pasta: str) -> dict | None:
    """Commits da semana, últimos commits e arquivos pendentes, só desta pasta. None se não for Git."""
    if not pasta or not Path(pasta).is_dir() or _git(pasta, "rev-parse", "--is-inside-work-tree") is None:
        return None
    semana = _git(pasta, "log", "--since=7 days ago", "--format=%H", "--", ".") or ""
    recentes_txt = _git(pasta, "log", "-20", f"--format=%H{SEP}%cI{SEP}%s", "--", ".") or ""
    pendentes_txt = _git(pasta, "status", "--porcelain", "--", ".") or ""
    recentes = []
    for linha in recentes_txt.splitlines():
        partes = linha.split(SEP)
        if len(partes) == 3:
            recentes.append({"hash": partes[0], "quando": _local_ingenuo(partes[1]), "assunto": partes[2]})
    return {
        "commits_7d": len([x for x in semana.splitlines() if x.strip()]),
        "recentes": recentes,
        "pendentes": len([x for x in pendentes_txt.splitlines() if x.strip()]),
    }


def aplicar_git(con: sqlite3.Connection, projeto_id: int, dados: dict | None, ref: datetime | None = None) -> int:
    """Grava os números do Git e põe os commits novos no registro de voo. Devolve quantos commits novos."""
    if dados is None:
        return 0
    ref = ref or datetime.now()
    row = con.execute("SELECT ultimo_commit FROM projetos WHERE id = ?", (projeto_id,)).fetchone()
    visto = row["ultimo_commit"] if row else None
    recentes = dados["recentes"]
    novos = []
    for c in recentes:
        if c["hash"] == visto:
            break
        novos.append(c)
    if visto is None:
        novos = novos[:5]  # primeira coleta: só os 5 últimos, para não lotar o registro
    ultimo = recentes[0] if recentes else None
    dias = (ref - datetime.fromisoformat(ultimo["quando"])).days if ultimo else None
    with con:
        con.execute(
            """UPDATE projetos SET commits_7d = ?, dias_sem_commit = ?, ultimo_commit = ?, ultimo_commit_em = ?,
               pendentes = ? WHERE id = ?""",
            (dados["commits_7d"], dias, ultimo["hash"] if ultimo else None, ultimo["quando"] if ultimo else None,
             dados["pendentes"], projeto_id),
        )
        for c in reversed(novos):
            registrar_evento(con, projeto_id, "commit", f"commit: {c['assunto'][:140]}", c["quando"])
    return len(novos)


def coletar_git(con: sqlite3.Connection) -> str:
    projetos = con.execute("SELECT id, pasta FROM projetos WHERE pasta != ''").fetchall()
    total = 0
    for p in projetos:
        total += aplicar_git(con, p["id"], ler_git(p["pasta"]))
    return f"{len(projetos)} pastas, {total} commits novos"


# ── rotas ───────────────────────────────────────────────────────────


def checar_url(url: str, timeout: float = 10) -> tuple[bool, int | None]:
    """(respondeu?, milissegundos). Qualquer resposta abaixo de 500 conta como no ar (401/404 também)."""
    pedido = urllib.request.Request(url, headers={"User-Agent": "HangarControl/0.1"})
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resp:  # noqa: S310 (URLs cadastradas por ele)
            ok = resp.status < 500
    except urllib.error.HTTPError as e:
        ok = e.code < 500
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False, None
    return ok, round((time.perf_counter() - inicio) * 1000)


def aplicar_rota(con: sqlite3.Connection, rota: sqlite3.Row, respondeu: bool, ms: int | None,
                 falhas_para_cair: int = FALHAS_PARA_CAIR) -> None:
    falhas = 0 if respondeu else rota["falhas_seguidas"] + 1
    antes = None if rota["ok"] is None else bool(rota["ok"])
    # em produção, uma falha só ainda não é queda
    uma_falha_so = rota["tipo"] == "producao" and not respondeu and falhas < falhas_para_cair
    novo = antes if uma_falha_so else respondeu
    with con:
        con.execute(
            "UPDATE rotas SET ok = ?, falhas_seguidas = ?, ms = ?, checado_em = ? WHERE id = ?",
            (None if novo is None else int(novo), falhas, ms, agora(), rota["id"]),
        )
        if antes is not None and novo is not None and novo != antes:
            if rota["tipo"] == "producao":
                texto = f"{rota['nome']} voltou" if novo else f"{rota['nome']} caiu"
            else:
                texto = f"{rota['nome']} ligou" if novo else f"{rota['nome']} desligou"
            registrar_evento(con, rota["projeto_id"], "rota", texto)


def coletar_rotas(con: sqlite3.Connection, checar: Callable[[str], tuple[bool, int | None]] = checar_url) -> str:
    rotas = con.execute("SELECT * FROM rotas WHERE monitorar = 1").fetchall()
    if not rotas:
        return "nenhuma rota monitorada"
    with ThreadPoolExecutor(max_workers=8) as ex:
        resultados = list(ex.map(lambda r: checar(r["url"]), rotas))
    falhas = carregar_regras(con).falhas_para_cair
    for rota, (respondeu, ms) in zip(rotas, resultados, strict=True):
        aplicar_rota(con, rota, respondeu, ms, falhas)
    no_ar = sum(1 for ok, _ in resultados if ok)
    return f"{no_ar} de {len(rotas)} rotas respondendo"
