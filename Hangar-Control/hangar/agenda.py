"""Agenda das coletas: uma thread que roda junto com o servidor de uso diário.

Cada tarefa tem um intervalo; a última execução fica na tabela `coletas`, então
reiniciar o servidor não faz tudo rodar de novo à toa (nem esquece de rodar).
"""

from __future__ import annotations

import logging
import sqlite3
import threading
from datetime import datetime, timedelta

from hangar import coletores, db, neon
from hangar import repositorio as repo

log = logging.getLogger("hangar.agenda")

INTERVALOS = {  # segundos
    "rotas": 5 * 60,
    "git": 60 * 60,
    "varredura": 60 * 60,
    "neon": 6 * 60 * 60,
    "backup": 24 * 60 * 60,
}


def _executar(con: sqlite3.Connection, nome: str) -> str:
    if nome == "rotas":
        return coletores.coletar_rotas(con)
    if nome == "git":
        return coletores.coletar_git(con)
    if nome == "varredura":
        return f"{repo.aplicar_varredura_todos(con)} pastas varridas"
    if nome == "neon":
        return neon.coletar_neon(con)
    if nome == "backup":
        from hangar import PASTA_PROJETO
        from hangar.backup import fazer_backup

        return f"cópia em {fazer_backup(con, PASTA_PROJETO / 'backups').name}"
    raise ValueError(nome)


def rodar(con: sqlite3.Connection, nome: str) -> tuple[bool, str]:
    """Roda uma tarefa agora e anota em `coletas`. Erro numa coleta não derruba as outras."""
    try:
        detalhe, ok = _executar(con, nome), True
    except Exception as e:  # noqa: BLE001 (registrar e seguir)
        log.exception("coleta %s falhou", nome)
        detalhe, ok = f"erro: {e}"[:300], False
    try:
        novos = repo.sincronizar_alertas(con)
        avisar(con, novos)
    except Exception:  # noqa: BLE001
        log.exception("falha ao sincronizar alertas")
    with con:
        con.execute(
            "INSERT INTO coletas (nome, ultima_em, ok, detalhe) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(nome) DO UPDATE SET ultima_em = excluded.ultima_em, ok = excluded.ok, detalhe = excluded.detalhe",
            (nome, repo.agora(), int(ok), detalhe),
        )
    return ok, detalhe


ESPERA_SEM_CHAVE = 60  # sem chave do Neon, confere o .env a cada minuto em vez de esperar 6 h


def avisar(con: sqlite3.Connection, novos: list[dict]) -> None:
    """Gancho do push no iPhone (Fase 7). Sem push configurado, não faz nada."""
    try:
        from hangar import avisos
    except ImportError:
        return
    avisos.avisar_alertas(con, novos)


MINUTOS_COLETA_VELHA = 20  # rotas rodam a cada 5 min; 20 sem nada = agenda parada ou PC dormindo


def coleta_velha(con: sqlite3.Connection, ref: datetime | None = None) -> int | None:
    """Minutos desde a última checagem de rotas, se passou do normal; senão None."""
    row = con.execute("SELECT ultima_em FROM coletas WHERE nome = 'rotas'").fetchone()
    if row is None:
        return None
    minutos = int(((ref or datetime.now()) - datetime.fromisoformat(row["ultima_em"])).total_seconds() // 60)
    return minutos if minutos >= MINUTOS_COLETA_VELHA else None


def estado_coletas(con: sqlite3.Connection) -> list[dict]:
    linhas = {r["nome"]: r for r in con.execute("SELECT * FROM coletas")}
    nomes = {"rotas": "Rotas no ar", "git": "Git das pastas", "varredura": "Varredura das pastas",
             "neon": "Banco no Neon", "backup": "Backup do Hangar"}
    saida = []
    for nome, seg in INTERVALOS.items():
        r = linhas.get(nome)
        saida.append({
            "nome": nome, "titulo": nomes[nome], "intervalo_min": seg // 60,
            "ultima": repo.quando_relativo(r["ultima_em"]) if r else None,
            "ok": bool(r["ok"]) if r else None, "detalhe": r["detalhe"] if r else "",
        })
    return saida


def vencidas(con: sqlite3.Connection, ref: datetime | None = None) -> list[str]:
    ref = ref or datetime.now()
    linhas = {r["nome"]: r for r in con.execute("SELECT * FROM coletas")}
    saida = []
    for nome, seg in INTERVALOS.items():
        r = linhas.get(nome)
        if r is None:
            saida.append(nome)
            continue
        if nome == "neon" and r["detalhe"].startswith("sem NEON_API_KEY"):
            seg = ESPERA_SEM_CHAVE
        if ref - datetime.fromisoformat(r["ultima_em"]) >= timedelta(seconds=seg):
            saida.append(nome)
    return saida


def ultima_coleta(con: sqlite3.Connection) -> str | None:
    row = con.execute("SELECT max(ultima_em) AS m FROM coletas").fetchone()
    return row["m"] if row else None


class Agenda(threading.Thread):
    def __init__(self, caminho_db: str, passo: float = 20):
        super().__init__(name="hangar-agenda", daemon=True)
        self.caminho_db = caminho_db
        self.passo = passo
        self.parar = threading.Event()

    def run(self) -> None:
        con = db.conectar(self.caminho_db)
        try:
            while not self.parar.is_set():
                # varredura antes do git: o git usa a pasta, a varredura atualiza composição
                for nome in sorted(vencidas(con), key=["varredura", "git", "neon", "rotas", "backup"].index):
                    ok, detalhe = rodar(con, nome)
                    log.info("coleta %s: %s", nome, detalhe)
                self.resumo_se_for_hora(con)
                self.energia_se_for_hora(con)
                self.parar.wait(self.passo)
        finally:
            con.close()

    @staticmethod
    def energia_se_for_hora(con: sqlite3.Connection) -> None:
        from hangar import energia

        try:
            for linha in energia.verificar(con):
                log.info("energia: %s", linha)
        except Exception:  # noqa: BLE001
            log.exception("falha na agenda da energia")

    @staticmethod
    def resumo_se_for_hora(con: sqlite3.Connection) -> None:
        from hangar import avisos

        try:
            if avisos.resumo_vencido(con):
                log.info("resumo semanal enviado para %s aparelhos", avisos.enviar_resumo(con))
        except Exception:  # noqa: BLE001
            log.exception("falha no resumo semanal")
