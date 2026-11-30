"""Uso do banco no Neon pela API comum (a de consumo dá 403 no plano grátis).

- GET /projects/{id}           -> limite por branch, data em que a cota renova, região, Postgres
- GET /projects/{id}/branches  -> por branch: logical_size, compute_time_seconds, data_transfer_bytes

Essas chamadas não acordam o banco (não gastam computação).
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from hangar.repositorio import agora, registrar_evento
from hangar.segredos import segredo

API = "https://console.neon.tech/api/v2"
GB = 1024**3
# limites do plano grátis por projeto (dá para ajustar aqui se o plano mudar)
LIMITE_TRANSFERENCIA = 5 * GB
LIMITE_COMPUTACAO_H = 100.0  # CU-horas por mês
LIMITE_ARMAZENAMENTO_PADRAO = 0.5 * GB  # se o projeto não disser o dele


class ErroNeon(RuntimeError):  # noqa: N818 (nome em português)
    pass


class ClienteNeon:
    def __init__(self, chave: str | None = None, base: str = API, timeout: float = 15):
        self.chave = chave if chave is not None else segredo("NEON_API_KEY")
        self.base = base
        self.timeout = timeout

    @property
    def configurado(self) -> bool:
        return bool(self.chave)

    def _get(self, caminho: str, params: dict | None = None) -> dict:
        if not self.chave:
            raise ErroNeon("Falta a NEON_API_KEY no .env do Hangar.")
        url = self.base + caminho + (("?" + urllib.parse.urlencode(params)) if params else "")
        pedido = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {self.chave}", "Accept": "application/json", "User-Agent": "HangarControl/0.1",
        })
        try:
            with urllib.request.urlopen(pedido, timeout=self.timeout) as resp:  # noqa: S310 (URL fixa do Neon)
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise ErroNeon("A chave do Neon foi recusada (401). Confira a NEON_API_KEY.") from e
            if e.code == 404:
                raise ErroNeon("Projeto não encontrado no Neon (404).") from e
            corpo = e.read().decode("utf-8", "replace")[:200]
            raise ErroNeon(f"Neon respondeu {e.code}: {corpo}") from e
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            raise ErroNeon(f"Sem conexão com o Neon: {e}") from e

    def listar_projetos(self) -> list[dict]:
        """Projetos da conta. Chave pessoal com organização pede org_id: tenta sem e depois por organização."""
        try:
            return self._get("/projects", {"limit": 400}).get("projects", [])
        except ErroNeon as e:
            if "org_id" not in str(e):
                raise
        projetos: list[dict] = []
        for org in self._get("/users/me/organizations").get("organizations", []):
            projetos += self._get("/projects", {"limit": 400, "org_id": org["id"]}).get("projects", [])
        return projetos

    def projeto(self, projeto_id: str) -> dict:
        return self._get(f"/projects/{urllib.parse.quote(projeto_id)}")["project"]

    def branches(self, projeto_id: str) -> list[dict]:
        return self._get(f"/projects/{urllib.parse.quote(projeto_id)}/branches").get("branches", [])


def ler_neon(cliente: ClienteNeon, projeto_id: str, da_lista: dict | None = None) -> dict:
    """Junta projeto + branches nos números que viram anéis.

    `da_lista` é o mesmo projeto vindo de /projects, que traz campos (ex.: quota_reset_at)
    que a consulta de um projeto só às vezes não traz.
    """
    proj = {**(da_lista or {}), **cliente.projeto(projeto_id)}
    branches = cliente.branches(projeto_id)
    principal = next((b for b in branches if b.get("default")), branches[0] if branches else None)
    limite_branch = proj.get("branch_logical_size_limit_bytes") or LIMITE_ARMAZENAMENTO_PADRAO
    return {
        "neon_id": proj["id"],
        "nome": proj.get("name", ""),
        "regiao": proj.get("region_id", ""),
        "pg": proj.get("pg_version"),
        "renova_em": proj.get("quota_reset_at") or (da_lista or {}).get("quota_reset_at"),
        "armazenamento": (principal or {}).get("logical_size") or 0,
        "limite_armazenamento": limite_branch,
        "transferencia": sum(b.get("data_transfer_bytes") or 0 for b in branches),
        "computacao_h": round(sum(b.get("compute_time_seconds") or 0 for b in branches) / 3600, 1),
        "branches": [
            {"nome": b.get("name", ""), "tamanho": b.get("logical_size") or 0, "principal": bool(b.get("default")),
             "estado": b.get("current_state", "")}
            for b in sorted(branches, key=lambda b: (not b.get("default"), b.get("name", "")))
        ],
    }


# ── gravação ────────────────────────────────────────────────────────

RECURSOS = (  # nome, chave em ler_neon, chave do limite, unidade, ordem
    ("Armazenamento", "armazenamento", "limite_armazenamento", "B", -3),
    ("Transferência no mês", "transferencia", None, "B", -2),
    ("Computação no mês", "computacao_h", None, "h", -1),
)
LIMITES_FIXOS = {"transferencia": LIMITE_TRANSFERENCIA, "computacao_h": LIMITE_COMPUTACAO_H}


def vincular(con: sqlite3.Connection, projeto_id: int, neon_id: str | None) -> None:
    """Liga (ou desliga, com None) o planeta a um projeto do Neon."""
    with con:
        if not neon_id:
            con.execute("DELETE FROM neon_vinculos WHERE projeto_id = ?", (projeto_id,))
            con.execute("DELETE FROM recursos WHERE projeto_id = ? AND tipo = 'neon'", (projeto_id,))
            con.execute("UPDATE projetos SET sem_neon = 1 WHERE id = ?", (projeto_id,))
            return
        con.execute("UPDATE projetos SET sem_neon = 0 WHERE id = ?", (projeto_id,))
        atual = con.execute("SELECT neon_id FROM neon_vinculos WHERE projeto_id = ?", (projeto_id,)).fetchone()
        if atual and atual["neon_id"] == neon_id:
            return
        con.execute("DELETE FROM recursos WHERE projeto_id = ? AND tipo = 'neon'", (projeto_id,))
        con.execute(
            "INSERT INTO neon_vinculos (projeto_id, neon_id) VALUES (?, ?) "
            "ON CONFLICT(projeto_id) DO UPDATE SET neon_id = excluded.neon_id, nome = '', branches = '[]', "
            "coletado_em = NULL, erro = NULL",
            (projeto_id, neon_id),
        )


def aplicar_neon(con: sqlite3.Connection, projeto_id: int, dados: dict) -> None:
    momento = agora()
    with con:
        con.execute(
            """UPDATE neon_vinculos SET nome = ?, regiao = ?, pg = ?, renova_em = ?, branches = ?, coletado_em = ?,
               erro = NULL WHERE projeto_id = ?""",
            (dados["nome"], dados["regiao"], dados["pg"], dados["renova_em"], json.dumps(dados["branches"]),
             momento, projeto_id),
        )
        for nome, chave, chave_limite, unidade, ordem in RECURSOS:
            usado = float(dados[chave])
            limite = float(dados[chave_limite]) if chave_limite else LIMITES_FIXOS[chave]
            atual = con.execute(
                "SELECT id, usado, limite FROM recursos WHERE projeto_id = ? AND tipo = 'neon' AND nome = ?",
                (projeto_id, nome),
            ).fetchone()
            if atual is None:
                rid = con.execute(
                    """INSERT INTO recursos (projeto_id, nome, tipo, usado, limite, unidade, medido_em, ordem)
                       VALUES (?, ?, 'neon', ?, ?, ?, ?, ?)""",
                    (projeto_id, nome, usado, limite, unidade, momento, ordem),
                ).lastrowid
            else:
                rid = atual["id"]
                _anotar_cruzamento(con, projeto_id, nome, atual["usado"], atual["limite"], usado, limite)
                con.execute("UPDATE recursos SET usado = ?, limite = ?, medido_em = ? WHERE id = ?",
                            (usado, limite, momento, rid))
            con.execute("INSERT INTO medicoes (recurso_id, quando, usado, limite) VALUES (?, ?, ?, ?)",
                        (rid, momento, usado, limite))


def _anotar_cruzamento(con, projeto_id, nome, usado_antes, limite_antes, usado, limite) -> None:
    """Registro de voo quando um recurso passa de 80% ou 95% (subindo)."""
    if not limite or not limite_antes:
        return
    antes, depois = usado_antes / limite_antes * 100, usado / limite * 100
    for marca in (95, 80):
        if antes < marca <= depois:
            registrar_evento(con, projeto_id, "recurso", f"{nome} passou de {marca}% ({depois:.0f}%)")
            return


def _normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", t)


def auto_vincular(con: sqlite3.Connection, projetos_neon: list[dict]) -> list[str]:
    """Liga sozinho os planetas sem vínculo cujo nome ou pasta bate com o nome do projeto no Neon."""
    ligados = []
    por_nome = {_normalizar(p.get("name", "")): p["id"] for p in projetos_neon}
    usados = {r["neon_id"] for r in con.execute("SELECT neon_id FROM neon_vinculos")}
    for row in con.execute(
        "SELECT id, nome, pasta FROM projetos WHERE sem_neon = 0 AND id NOT IN (SELECT projeto_id FROM neon_vinculos)"
    ).fetchall():
        candidatos = [_normalizar(row["nome"])]
        if row["pasta"]:
            candidatos.append(_normalizar(row["pasta"].replace("\\", "/").rstrip("/").split("/")[-1]))
        neon_id = next((por_nome[c] for c in candidatos if c in por_nome), None)
        if neon_id and neon_id not in usados:
            vincular(con, row["id"], neon_id)
            usados.add(neon_id)
            ligados.append(row["nome"])
    return ligados


def coletar_neon(con: sqlite3.Connection, cliente: ClienteNeon | None = None) -> str:
    cliente = cliente or ClienteNeon()
    if not cliente.configurado:
        return "sem NEON_API_KEY no .env"
    lista = cliente.listar_projetos()
    por_id = {p["id"]: p for p in lista}
    ligados = auto_vincular(con, lista)
    vinculos = con.execute("SELECT projeto_id, neon_id FROM neon_vinculos").fetchall()
    erros = 0
    for v in vinculos:
        try:
            aplicar_neon(con, v["projeto_id"], ler_neon(cliente, v["neon_id"], por_id.get(v["neon_id"])))
        except ErroNeon as e:
            if "(404)" in str(e):
                # o projeto foi apagado no Neon: desliga do planeta em vez de ficar dando erro
                vincular(con, v["projeto_id"], None)
                with con:
                    registrar_evento(con, v["projeto_id"], "recurso", "projeto do Neon não existe mais; banco desligado")
                continue
            erros += 1
            with con:
                con.execute("UPDATE neon_vinculos SET erro = ? WHERE projeto_id = ?", (str(e)[:300], v["projeto_id"]))
    vivos = con.execute("SELECT count(*) FROM neon_vinculos").fetchone()[0]
    texto = f"{vivos - erros} de {vivos} bancos medidos"
    if ligados:
        texto += f"; ligados sozinhos: {', '.join(ligados)}"
    return texto


def renova_texto(iso: str | None) -> str | None:
    if not iso:
        return None
    # a cota vira à meia-noite UTC: mostrar a data do Neon (1 dez), não a hora local (30 nov 21h)
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    return f"{dt.day} {meses[dt.month - 1]}"
