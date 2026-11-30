"""Avisos no iPhone (Web Push) e resumo semanal.

- As chaves VAPID são geradas uma vez pelo próprio Hangar e guardadas no .env
  (se mudassem a cada reinício, o iPhone pararia de receber).
- No iOS, o push só funciona com o app instalado na Tela de Início (iOS 16.4+)
  e com a permissão dada por um toque dentro do app.
- Cada alerta avisa uma vez quando abre (e de novo só se piorar).
"""

from __future__ import annotations

import base64
import json
import logging
import sqlite3
from datetime import datetime, timedelta

from hangar import repositorio as repo
from hangar import segredos

log = logging.getLogger("hangar.avisos")

# contato que vai dentro do token para o serviço de push da Apple/Google (não é o e-mail dele)
CONTATO_VAPID = "mailto:hangar-control@users.noreply.github.com"
ENDERECO = "/central/"


# ── chaves ──────────────────────────────────────────────────────────


def _b64url(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode()


def gerar_chaves() -> tuple[str, str]:
    """(privada, pública) em base64url, no formato que o pywebpush e o navegador esperam."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    privada = ec.generate_private_key(ec.SECP256R1())
    numero = privada.private_numbers().private_value.to_bytes(32, "big")
    publica = privada.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    return _b64url(numero), _b64url(publica)


def garantir_chaves() -> tuple[str, str]:
    """Lê as chaves do .env; se não houver, gera e acrescenta no .env (sem mostrar)."""
    privada, publica = segredos.segredo("VAPID_PRIVATE_KEY"), segredos.segredo("VAPID_PUBLIC_KEY")
    if privada and publica:
        return privada, publica
    privada, publica = gerar_chaves()
    arquivo = segredos.ARQUIVO
    texto = arquivo.read_text(encoding="utf-8") if arquivo.exists() else ""
    linhas = [linha for linha in texto.splitlines() if not linha.startswith(("VAPID_PRIVATE_KEY=", "VAPID_PUBLIC_KEY="))]
    linhas += ["# chaves do push no iPhone (geradas pelo Hangar; não trocar, senão o iPhone para de receber)",
               f"VAPID_PRIVATE_KEY={privada}", f"VAPID_PUBLIC_KEY={publica}"]
    arquivo.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return privada, publica


# ── inscrições ──────────────────────────────────────────────────────


def inscrever(con: sqlite3.Connection, inscricao: dict, aparelho: str = "") -> None:
    endpoint = inscricao.get("endpoint", "")
    chaves = inscricao.get("keys") or {}
    if not endpoint.startswith("https://") or not chaves.get("p256dh") or not chaves.get("auth"):
        raise repo.ErroCadastro("Inscrição de push inválida.")
    with con:
        con.execute(
            """INSERT INTO push_inscricoes (endpoint, p256dh, auth, aparelho, criado_em) VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(endpoint) DO UPDATE SET p256dh = excluded.p256dh, auth = excluded.auth,
               aparelho = excluded.aparelho, falhas = 0""",
            (endpoint, chaves["p256dh"], chaves["auth"], aparelho[:80], repo.agora()),
        )


def cancelar(con: sqlite3.Connection, endpoint: str) -> None:
    with con:
        con.execute("DELETE FROM push_inscricoes WHERE endpoint = ?", (endpoint,))


def _webpush(**kwargs):  # separado para os testes trocarem
    from pywebpush import webpush

    return webpush(**kwargs)


def enviar(con: sqlite3.Connection, titulo: str, corpo: str, url: str = ENDERECO, tag: str = "hangar") -> int:
    """Manda para todos os aparelhos inscritos. Devolve quantos receberam."""
    inscricoes = con.execute("SELECT * FROM push_inscricoes").fetchall()
    if not inscricoes:
        return 0
    privada, _ = garantir_chaves()
    carga = json.dumps({"titulo": titulo, "corpo": corpo, "url": url, "tag": tag}, ensure_ascii=False)
    entregues = 0
    for i in inscricoes:
        try:
            _webpush(
                subscription_info={"endpoint": i["endpoint"], "keys": {"p256dh": i["p256dh"], "auth": i["auth"]}},
                data=carga, vapid_private_key=privada, vapid_claims={"sub": CONTATO_VAPID}, ttl=24 * 3600,
                timeout=15,
            )
            entregues += 1
            with con:
                con.execute("UPDATE push_inscricoes SET ultimo_ok = ?, falhas = 0 WHERE id = ?", (repo.agora(), i["id"]))
        except Exception as e:  # noqa: BLE001 (um aparelho com problema não impede os outros)
            status = getattr(getattr(e, "response", None), "status_code", None)
            with con:
                if status in (404, 410):  # o aparelho desinstalou ou revogou: tira da lista
                    con.execute("DELETE FROM push_inscricoes WHERE id = ?", (i["id"],))
                else:
                    con.execute("UPDATE push_inscricoes SET falhas = falhas + 1 WHERE id = ?", (i["id"],))
            log.warning("push falhou (%s): %s", status, e)
    return entregues


def info(con: sqlite3.Connection) -> dict:
    aparelhos = [dict(r) for r in con.execute("SELECT id, aparelho, criado_em, ultimo_ok FROM push_inscricoes")]
    return {
        "aparelhos": aparelhos,
        "resumo_semanal": repo.ler_config(con, "push.resumo_semanal", "1") == "1",
    }


# ── o que é avisado ─────────────────────────────────────────────────


def avisar_alertas(con: sqlite3.Connection, novos: list[dict]) -> int:
    enviados = 0
    for a in novos:
        prefixo = "Caiu" if a["nivel"] == "critico" and "responde" in a["texto"] else (
            "Crítico" if a["nivel"] == "critico" else "Atenção")
        if enviar(con, f"{prefixo} · {a['nome']}", a["texto"], f"{ENDERECO}planeta/{a['slug']}", tag=f"alerta-{a['id']}"):
            enviados += 1
        with con:
            con.execute("UPDATE alertas SET notificado = 1 WHERE id = ?", (a["id"],))
    return enviados


def montar_resumo(con: sqlite3.Connection, ref: datetime | None = None) -> tuple[str, str]:
    ref = ref or datetime.now()
    planetas = repo.listar(con)
    girando = [p for p in planetas if p["velocidade"] > 0]
    commits = sum(p["commits_7d"] for p in planetas)
    abertos = repo.alertas_guardados(con, abertos=True)
    partes = [f"{len(girando)} de {len(planetas)} planetas girando, {commits} commits na semana"]
    semana = (ref - timedelta(days=7)).isoformat(timespec="seconds")
    for p in planetas:
        r = con.execute(
            """SELECT r.id, r.usado FROM recursos r JOIN projetos pr ON pr.id = r.projeto_id
               WHERE pr.slug = ? AND r.nome = 'Armazenamento' AND r.unidade = 'B'""", (p["slug"],)).fetchone()
        if not r:
            continue
        antes = con.execute("SELECT usado FROM medicoes WHERE recurso_id = ? AND quando <= ? ORDER BY quando DESC LIMIT 1",
                            (r["id"], semana)).fetchone()
        if antes and abs(r["usado"] - antes["usado"]) >= 1024 * 1024:
            delta = (r["usado"] - antes["usado"]) / (1024 * 1024)
            partes.append(f"banco do {p['nome']} {'+' if delta > 0 else ''}{delta:.0f} MB")
    partes.append(f"{len(abertos)} alerta{'s' if len(abertos) != 1 else ''} aberto{'s' if len(abertos) != 1 else ''}"
                  if abertos else "nenhum alerta aberto")
    return "Resumo da semana no Hangar", "; ".join(partes) + "."


def resumo_vencido(con: sqlite3.Connection, ref: datetime | None = None) -> bool:
    """Domingo a partir das 20h, uma vez por semana, se estiver ligado."""
    ref = ref or datetime.now()
    if repo.ler_config(con, "push.resumo_semanal", "1") != "1":
        return False
    if ref.weekday() != 6 or ref.hour < 20:
        return False
    return repo.ler_config(con, "push.ultimo_resumo") != ref.date().isoformat()


def enviar_resumo(con: sqlite3.Connection, ref: datetime | None = None) -> int:
    ref = ref or datetime.now()
    titulo, corpo = montar_resumo(con, ref)
    repo.gravar_config(con, "push.ultimo_resumo", ref.date().isoformat())
    return enviar(con, titulo, corpo, tag="resumo-semanal")
