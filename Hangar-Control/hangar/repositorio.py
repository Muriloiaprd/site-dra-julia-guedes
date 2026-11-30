"""Leitura e escrita do cadastro no SQLite, e a montagem do que as telas desenham."""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from hangar.orbita import Projeto, Recurso, Regras, Rota, para_sistema

STATUS = ("ativo", "pausado", "arquivado")
TIPOS_ROTA = {
    "producao": "Produção (internet)",
    "iphone": "iPhone (Tailscale)",
    "local": "Local no PC",
    "repo": "Repositório",
    "docs": "Documentação",
}
UNIDADES = {"GB": 1024**3, "MB": 1024**2}  # guardadas em bytes (unidade "B")
CORES = ["#16B67A", "#4D6FD6", "#9B5CF6", "#E86FA8", "#F2A93B", "#22B8CF", "#E8590C", "#94D82D"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
COR_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class ErroCadastro(ValueError):  # noqa: N818 (nome em português)
    """Dado inválido vindo de formulário; a mensagem vai para a tela."""


def agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def quando_relativo(iso: str, ref: datetime | None = None) -> str:
    ref = ref or datetime.now()
    dt = datetime.fromisoformat(iso)
    if dt.date() == ref.date():
        return f"hoje {dt:%H:%M}"
    if dt.date() == (ref - timedelta(days=1)).date():
        return f"ontem {dt:%H:%M}"
    texto = f"{dt.day} {MESES[dt.month - 1]}"
    return texto if dt.year == ref.year else f"{texto} {dt.year}"


def gerar_slug(con: sqlite3.Connection, nome: str) -> str:
    base = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-") or "planeta"
    slug, n = base, 2
    while con.execute("SELECT 1 FROM projetos WHERE slug = ?", (slug,)).fetchone():
        slug, n = f"{base}-{n}", n + 1
    return slug


def proxima_cor(con: sqlite3.Connection) -> str:
    usadas = {r["cor"].upper() for r in con.execute("SELECT cor FROM projetos")}
    return next((c for c in CORES if c.upper() not in usadas), CORES[0])


def _validar_basico(nome: str, cor: str, status: str) -> None:
    if not nome.strip():
        raise ErroCadastro("Dê um nome ao planeta.")
    if len(nome) > 60:
        raise ErroCadastro("Nome muito longo (até 60 letras).")
    if not COR_HEX.match(cor):
        raise ErroCadastro("Cor inválida.")
    if status not in STATUS:
        raise ErroCadastro("Status inválido.")


# ── escrita ─────────────────────────────────────────────────────────


def registrar_evento(con: sqlite3.Connection, projeto_id: int, tipo: str, texto: str, quando: str | None = None) -> None:
    con.execute(
        "INSERT INTO eventos (projeto_id, quando, tipo, texto) VALUES (?, ?, ?, ?)",
        (projeto_id, quando or agora(), tipo, texto),
    )


def criar_projeto(
    con: sqlite3.Connection,
    nome: str,
    cor: str | None = None,
    proposito: str = "",
    pasta: str = "",
    repositorio: str = "",
    manual: str = "",
    status: str = "ativo",
) -> str:
    nome = nome.strip()
    cor = cor or proxima_cor(con)
    _validar_basico(nome, cor, status)
    with con:
        slug = gerar_slug(con, nome)
        momento = agora()
        cur = con.execute(
            """INSERT INTO projetos (slug, nome, cor, proposito, status, pasta, repositorio, manual, criado_em, atualizado_em)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (slug, nome, cor, proposito.strip(), status, pasta.strip(), repositorio.strip(), manual.strip(), momento, momento),
        )
        registrar_evento(con, cur.lastrowid, "cadastro", "planeta registrado no Hangar", momento)
    return slug


CAMPOS_EDITAVEIS = {
    "nome": "nome",
    "cor": "cor",
    "proposito": "propósito",
    "status": "status",
    "pasta": "pasta",
    "repositorio": "repositório",
    "manual": "manual de voo",
}


def atualizar_projeto(con: sqlite3.Connection, slug: str, campos: dict, extras: list[str] | None = None) -> list[str]:
    """Atualiza só o que mudou e anota no registro de voo. Devolve os nomes dos campos alterados.

    `extras` são outras partes da ficha que mudaram (rotas, composição...), para sair no mesmo evento.
    """
    atual = con.execute("SELECT * FROM projetos WHERE slug = ?", (slug,)).fetchone()
    if atual is None:
        raise ErroCadastro("Planeta não encontrado.")
    novos = {k: (str(v).strip() if v is not None else "") for k, v in campos.items() if k in CAMPOS_EDITAVEIS}
    _validar_basico(novos.get("nome", atual["nome"]), novos.get("cor", atual["cor"]), novos.get("status", atual["status"]))
    mudou = {k: v for k, v in novos.items() if v != (atual[k] or "")}
    extras = extras or []
    if not mudou and not extras:
        return []
    with con:
        if mudou:
            sets = ", ".join(f"{k} = ?" for k in mudou)
            con.execute(f"UPDATE projetos SET {sets}, atualizado_em = ? WHERE id = ?", (*mudou.values(), agora(), atual["id"]))
        if "status" in mudou:
            registrar_evento(con, atual["id"], "status", f"status: {atual['status']} → {mudou['status']}")
        outros = [CAMPOS_EDITAVEIS[k] for k in mudou if k != "status"] + extras
        if outros:
            registrar_evento(con, atual["id"], "ficha", "ficha editada: " + ", ".join(outros))
    return list(mudou) + extras


def _id(con: sqlite3.Connection, slug: str) -> int:
    linha = con.execute("SELECT id FROM projetos WHERE slug = ?", (slug,)).fetchone()
    if linha is None:
        raise ErroCadastro("Planeta não encontrado.")
    return linha["id"]


def definir_composicao(con: sqlite3.Connection, slug: str, nomes: list[str]) -> None:
    """Troca a composição digitada à mão. As peças detectadas na pasta (Fase 3) ficam."""
    pid = _id(con, slug)
    limpos: list[str] = []
    for n in nomes:
        n = n.strip()
        if n and n.lower() not in {x.lower() for x in limpos}:
            limpos.append(n[:40])
    with con:
        detectadas = {r["nome"].lower() for r in con.execute(
            "SELECT nome FROM composicao WHERE projeto_id = ? AND origem = 'detectada'", (pid,))}
        con.execute("DELETE FROM composicao WHERE projeto_id = ? AND origem = 'manual'", (pid,))
        for n in limpos:
            if n.lower() not in detectadas:
                con.execute("INSERT INTO composicao (projeto_id, nome, origem) VALUES (?, ?, 'manual')", (pid, n))


def definir_rotas(con: sqlite3.Connection, slug: str, rotas: list[dict]) -> None:
    """Troca a lista de rotas, mantendo o último estado conhecido das URLs que continuam."""
    pid = _id(con, slug)
    validas = []
    for r in rotas:
        url = (r.get("url") or "").strip()
        if not url:
            continue
        if not re.match(r"^https?://", url):
            raise ErroCadastro(f"A rota “{url}” precisa começar com http:// ou https://.")
        tipo = r.get("tipo") or "producao"
        if tipo not in TIPOS_ROTA:
            raise ErroCadastro("Tipo de rota inválido.")
        validas.append({"nome": (r.get("nome") or "").strip() or url, "url": url, "tipo": tipo,
                        "monitorar": bool(r.get("monitorar"))})
    with con:
        antigas = {row["url"]: row for row in con.execute("SELECT * FROM rotas WHERE projeto_id = ?", (pid,))}
        con.execute("DELETE FROM rotas WHERE projeto_id = ?", (pid,))
        for ordem, r in enumerate(validas):
            velha = antigas.get(r["url"])
            con.execute(
                """INSERT INTO rotas (projeto_id, nome, url, tipo, monitorar, ok, falhas_seguidas, ms, checado_em, ordem)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (pid, r["nome"], r["url"], r["tipo"], int(r["monitorar"]),
                 velha["ok"] if velha else None, velha["falhas_seguidas"] if velha else 0,
                 velha["ms"] if velha else None, velha["checado_em"] if velha else None, ordem),
            )


def _numero(texto: str | float | None, campo: str) -> float | None:
    if texto is None or str(texto).strip() == "":
        return None
    try:
        return float(str(texto).replace(",", "."))
    except ValueError as e:
        raise ErroCadastro(f"“{texto}” não é um número ({campo}).") from e


def definir_recursos_manuais(con: sqlite3.Connection, slug: str, recursos: list[dict]) -> None:
    """Recursos que você mede à mão. Os automáticos (Neon, Vercel) chegam na Fase 5."""
    pid = _id(con, slug)
    validos = []
    for r in recursos:
        nome = (r.get("nome") or "").strip()
        usado = _numero(r.get("usado"), nome or "usado")
        if not nome and usado is None:
            continue
        if not nome:
            raise ErroCadastro("Todo recurso precisa de um nome.")
        unidade = (r.get("unidade") or "GB").strip() or "GB"
        limite = _numero(r.get("limite"), f"limite de {nome}")
        fator = UNIDADES.get(unidade)
        if fator:
            usado = (usado or 0) * fator
            limite = limite * fator if limite is not None else None
            unidade = "B"
        validos.append((nome[:40], usado or 0, limite, unidade[:8]))
    with con:
        con.execute("DELETE FROM recursos WHERE projeto_id = ? AND tipo = 'manual'", (pid,))
        momento = agora()
        for ordem, (nome, usado, limite, unidade) in enumerate(validos):
            con.execute(
                """INSERT INTO recursos (projeto_id, nome, tipo, usado, limite, unidade, medido_em, ordem)
                   VALUES (?, ?, 'manual', ?, ?, ?, ?, ?)""",
                (pid, nome, usado, limite, unidade, momento, ordem),
            )


def adicionar_missao(con: sqlite3.Connection, slug: str, texto: str) -> None:
    texto = texto.strip()
    if not texto:
        raise ErroCadastro("Escreva a missão.")
    pid = _id(con, slug)
    with con:
        con.execute("INSERT INTO missoes (projeto_id, texto, criado_em) VALUES (?, ?, ?)", (pid, texto[:200], agora()))


def alternar_missao(con: sqlite3.Connection, slug: str, missao_id: int) -> bool:
    pid = _id(con, slug)
    m = con.execute("SELECT * FROM missoes WHERE id = ? AND projeto_id = ?", (missao_id, pid)).fetchone()
    if m is None:
        raise ErroCadastro("Missão não encontrada.")
    feita = not m["feita"]
    with con:
        con.execute("UPDATE missoes SET feita = ?, feita_em = ? WHERE id = ?", (int(feita), agora() if feita else None, m["id"]))
        if feita:
            registrar_evento(con, pid, "missao", f"missão cumprida: {m['texto']}")
    return feita


def remover_missao(con: sqlite3.Connection, slug: str, missao_id: int) -> None:
    pid = _id(con, slug)
    with con:
        con.execute("DELETE FROM missoes WHERE id = ? AND projeto_id = ?", (missao_id, pid))


def aplicar_varredura(con: sqlite3.Connection, slug: str) -> dict | None:
    """Lê a pasta do projeto e atualiza composição detectada, nomes do .env e portas.

    Devolve o que mudou na composição ({"entrou": [...], "saiu": [...]}) ou None se não há pasta.
    """
    from hangar import varredura

    row = con.execute("SELECT id, pasta FROM projetos WHERE slug = ?", (slug,)).fetchone()
    if row is None:
        raise ErroCadastro("Planeta não encontrado.")
    if not row["pasta"] or not Path(row["pasta"]).is_dir():
        return None
    pid = row["id"]
    com_fonte = varredura.detectar_composicao_com_fonte(row["pasta"])
    achadas = [(n, v) for n, v, _ in com_fonte]
    antes = {r["nome"]: r["versao"] for r in con.execute(
        "SELECT nome, versao FROM composicao WHERE projeto_id = ? AND origem = 'detectada'", (pid,))}
    depois = dict(achadas)
    entrou = [f"{n} {v}".strip() for n, v in achadas if antes.get(n) != v]
    saiu = [n for n in antes if n not in depois]
    with con:
        con.execute("DELETE FROM composicao WHERE projeto_id = ? AND origem = 'detectada'", (pid,))
        for nome, versao, fonte in com_fonte:
            # a detectada substitui a digitada à mão com o mesmo nome
            con.execute(
                "DELETE FROM composicao WHERE projeto_id = ? AND lower(nome) IN (lower(?), lower(?))",
                (pid, nome, f"{nome} {versao}".strip()),
            )
            con.execute("INSERT INTO composicao (projeto_id, nome, versao, origem, fonte) VALUES (?, ?, ?, 'detectada', ?)",
                        (pid, nome, versao, fonte))
        con.execute("UPDATE projetos SET env_nomes = ?, portas = ?, varrido_em = ? WHERE id = ?",
                    (json.dumps(varredura.nomes_env(row["pasta"])), json.dumps(varredura.portas(row["pasta"])),
                     agora(), pid))
        if antes and (entrou or saiu):
            partes = ([f"+{', '.join(entrou)}"] if entrou else []) + ([f"−{', '.join(saiu)}"] if saiu else [])
            registrar_evento(con, pid, "composicao", "composição mudou: " + " ".join(partes))
        elif not antes and achadas:
            registrar_evento(con, pid, "composicao", f"composição detectada na pasta: {len(achadas)} peças")
    return {"entrou": entrou, "saiu": saiu}


def aplicar_varredura_todos(con: sqlite3.Connection) -> int:
    slugs = [r["slug"] for r in con.execute("SELECT slug FROM projetos WHERE pasta != ''")]
    return sum(1 for s in slugs if aplicar_varredura(con, s) is not None)


def excluir_projeto(con: sqlite3.Connection, slug: str) -> None:
    with con:
        con.execute("DELETE FROM projetos WHERE slug = ?", (slug,))


# ── leitura ─────────────────────────────────────────────────────────


# ── regras e alertas (Fase 6) ─────────────────────────────────────

LIMITES_REGRAS = {  # campo: (mínimo, máximo)
    "atencao_pct": (10, 99),
    "critico_pct": (11, 100),
    "dias_parado": (1, 365),
    "falhas_para_cair": (1, 10),
}


def carregar_regras(con: sqlite3.Connection) -> Regras:
    valores = {r["chave"]: r["valor"] for r in con.execute("SELECT * FROM config WHERE chave LIKE 'regra.%'")}
    padrao = Regras()
    campos = {}
    for nome in LIMITES_REGRAS:
        bruto = valores.get(f"regra.{nome}")
        tipo = type(getattr(padrao, nome))
        campos[nome] = tipo(float(bruto)) if bruto is not None else getattr(padrao, nome)
    return Regras(**campos)


def salvar_regras(con: sqlite3.Connection, form: dict) -> Regras:
    novas = {}
    for nome, (minimo, maximo) in LIMITES_REGRAS.items():
        valor = _numero(form.get(nome), nome)
        if valor is None or not minimo <= valor <= maximo:
            raise ErroCadastro(f"Valor inválido em {nome}: use de {minimo} a {maximo}.")
        novas[nome] = valor
    if novas["atencao_pct"] >= novas["critico_pct"]:
        raise ErroCadastro("O amarelo (atenção) precisa ser menor que o vermelho (crítico).")
    with con:
        for nome, valor in novas.items():
            con.execute("INSERT INTO config (chave, valor) VALUES (?, ?) ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
                        (f"regra.{nome}", str(valor)))
    return carregar_regras(con)


def ler_config(con: sqlite3.Connection, chave: str, padrao: str = "") -> str:
    row = con.execute("SELECT valor FROM config WHERE chave = ?", (chave,)).fetchone()
    return row["valor"] if row else padrao


def gravar_config(con: sqlite3.Connection, chave: str, valor: str) -> None:
    with con:
        con.execute("INSERT INTO config (chave, valor) VALUES (?, ?) ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
                    (chave, valor))


def sincronizar_alertas(con: sqlite3.Connection) -> list[dict]:
    """Compara os alertas de agora com os guardados: abre os novos, fecha os que sumiram.

    Devolve os que acabaram de abrir (é para eles que vai o push, uma vez só).
    """
    atuais = {}
    for p in listar(con):
        for a in p["alertas"]:
            atuais[(p["id"], a["chave"])] = {**a, "projeto_id": p["id"], "nome": p["nome"], "slug": p["slug"]}
    abertos = {(r["projeto_id"], r["chave"]): r for r in con.execute("SELECT * FROM alertas WHERE fechado_em IS NULL")}
    momento = agora()
    novos = []
    with con:
        for chave, a in atuais.items():
            velho = abertos.get(chave)
            if velho is None:
                cur = con.execute(
                    "INSERT INTO alertas (projeto_id, chave, nivel, texto, aberto_em) VALUES (?, ?, ?, ?, ?)",
                    (a["projeto_id"], a["chave"], a["nivel"], a["texto"], momento),
                )
                registrar_evento(con, a["projeto_id"], "alerta", f"alerta: {a['texto']}", momento)
                novos.append({**a, "id": cur.lastrowid})
            elif velho["nivel"] != a["nivel"] or velho["texto"] != a["texto"]:
                piorou = velho["nivel"] == "atencao" and a["nivel"] == "critico"
                con.execute("UPDATE alertas SET nivel = ?, texto = ?, notificado = ? WHERE id = ?",
                            (a["nivel"], a["texto"], 0 if piorou else velho["notificado"], velho["id"]))
                if piorou:
                    novos.append({**a, "id": velho["id"]})
        for chave, velho in abertos.items():
            if chave not in atuais:
                con.execute("UPDATE alertas SET fechado_em = ? WHERE id = ?", (momento, velho["id"]))
                registrar_evento(con, velho["projeto_id"], "alerta", f"resolvido: {velho['texto']}", momento)
    return novos


def alertas_guardados(con: sqlite3.Connection, abertos: bool = True, limite: int = 30) -> list[dict]:
    filtro = "a.fechado_em IS NULL" if abertos else "a.fechado_em IS NOT NULL"
    ordem = "a.aberto_em DESC" if abertos else "a.fechado_em DESC"
    linhas = con.execute(
        f"""SELECT a.*, p.nome, p.cor, p.slug FROM alertas a JOIN projetos p ON p.id = a.projeto_id
            WHERE {filtro} ORDER BY {ordem} LIMIT ?""",
        (limite,),
    ).fetchall()
    return [{**dict(r), "desde": quando_relativo(r["aberto_em"]),
             "fechou": quando_relativo(r["fechado_em"]) if r["fechado_em"] else None} for r in linhas]


def _projeto_orbital(row: sqlite3.Row, rotas: list[sqlite3.Row], recursos: list[sqlite3.Row],
                     regras: Regras | None = None) -> Projeto:
    rec = [Recurso(r["nome"], r["usado"], r["limite"], r["unidade"]) for r in recursos]
    banco = next((r for r in recursos if r["unidade"] == "B" and r["nome"].lower().startswith("armazenamento")), None)
    return Projeto(
        slug=row["slug"],
        nome=row["nome"],
        cor=row["cor"],
        proposito=row["proposito"],
        arquivado=row["status"] == "arquivado",
        pausado=row["status"] == "pausado",
        bytes_banco=int(banco["usado"]) if banco else None,
        commits_7d=row["commits_7d"],
        dias_sem_commit=row["dias_sem_commit"],
        recursos=rec,
        regras=regras or Regras(),
        rotas=[Rota(r["nome"], r["url"], r["tipo"], bool(r["monitorar"]),
                    None if r["ok"] is None else bool(r["ok"])) for r in rotas],
    )


def _montar(con: sqlite3.Connection, row: sqlite3.Row, completo: bool, regras: Regras | None = None) -> dict:
    pid = row["id"]
    rotas = con.execute("SELECT * FROM rotas WHERE projeto_id = ? ORDER BY ordem, id", (pid,)).fetchall()
    recursos = con.execute("SELECT * FROM recursos WHERE projeto_id = ? ORDER BY ordem, id", (pid,)).fetchall()
    d = para_sistema(_projeto_orbital(row, rotas, recursos, regras or carregar_regras(con)))
    d.update({"id": pid, "status": row["status"], "pasta": row["pasta"], "repositorio": row["repositorio"],
              "env_nomes": json.loads(row["env_nomes"]), "portas": json.loads(row["portas"]),
              "varrido_em": quando_relativo(row["varrido_em"]) if row["varrido_em"] else None,
              "ultimo_commit_em": quando_relativo(row["ultimo_commit_em"]) if row["ultimo_commit_em"] else None,
              "dias_sem_commit": row["dias_sem_commit"], "pendentes": row["pendentes"]})
    comp = con.execute("SELECT nome, versao, origem, fonte FROM composicao WHERE projeto_id = ? ORDER BY origem, id",
                       (pid,)).fetchall()
    d["composicao"] = [f"{c['nome']} {c['versao']}".strip() for c in comp]
    if completo:
        d["composicao_manual"] = [c["nome"] for c in comp if c["origem"] == "manual"]
        d["manual"] = row["manual"]
        _ficha_clara(con, d, comp, rotas, recursos)
        d["missoes"] = [dict(m) for m in con.execute(
            "SELECT id, texto, feita FROM missoes WHERE projeto_id = ? ORDER BY feita, id", (pid,))]
        d["registro"] = [{"quando": quando_relativo(e["quando"]), "texto": e["texto"], "tipo": e["tipo"]}
                         for e in con.execute(
                             "SELECT * FROM eventos WHERE projeto_id = ? ORDER BY quando DESC, id DESC LIMIT 30", (pid,))]
        d["rotas_edicao"] = [dict(r) for r in rotas]
        d["recursos_manuais"] = [dict(r) for r in recursos if r["tipo"] == "manual"]
        d["recursos_detalhe"] = [_recurso_detalhe(con, r) for r in recursos]
        d["neon"] = _neon_info(con, pid)
    return d


def _ficha_clara(con: sqlite3.Connection, d: dict, comp: list[sqlite3.Row], rotas: list[sqlite3.Row],
                 recursos: list[sqlite3.Row]) -> None:
    """O que a ficha mostra em linguagem clara: peças por área, recursos explicados, endereços e registro por dia."""
    from hangar import catalogo

    grupos = catalogo.agrupar([{"nome": c["nome"], "versao": c["versao"], "fonte": c["fonte"], "origem": c["origem"]}
                               for c in comp])
    tem_servidor = any(g["area"] == "servidor" for g in grupos)
    tem_producao = any(r["tipo"] == "producao" for r in rotas)
    d["composicao_grupos"] = grupos
    d["outras_opcoes"] = catalogo.outras_opcoes(grupos, sem_internet=bool(grupos) and not tem_servidor and not tem_producao)
    d["env_grupos"] = catalogo.agrupar_env(d["env_nomes"])

    regras = carregar_regras(con)
    d["regras_pct"] = {"atencao": regras.atencao_pct, "critico": regras.critico_pct}
    d["recursos_ficha"] = []
    for r in recursos:
        titulo, explica = catalogo.recurso_claro(r["nome"])
        pct = r["usado"] / r["limite"] * 100 if r["usado"] is not None and r["limite"] else None
        nivel = None if pct is None else ("critico" if pct >= regras.critico_pct else "atencao" if pct >= regras.atencao_pct else "ok")
        d["recursos_ficha"].append({
            "titulo": titulo, "explica": explica, "tipo": r["tipo"], "usado": r["usado"], "limite": r["limite"],
            "unidade": r["unidade"], "pct": pct, "nivel": nivel,
            "sobra": (r["limite"] - r["usado"]) if r["limite"] and r["usado"] is not None else None,
            "medido_em": quando_relativo(r["medido_em"]) if r["medido_em"] else None,
        })

    portas_rota = {}
    luas = {tipo: [] for tipo, _, _ in catalogo.LUAS}
    for r in rotas:
        m = re.search(r"//(?:127\.0\.0\.1|localhost):(\d+)", r["url"])
        if m:
            portas_rota.setdefault(int(m.group(1)), r["nome"])
        if r["ok"] == 1:
            estado, texto = "ok", "respondendo" + (f" · {r['ms']} ms" if r["ms"] is not None else "")
        elif r["ok"] == 0:
            estado, texto = "fora", "fora do ar" if r["tipo"] == "producao" else "desligado agora"
        elif r["monitorar"]:
            estado, texto = "nunca", "ainda não checado"
        else:
            estado, texto = "link", "link" if r["tipo"] in ("repo", "docs") else "não é vigiado"
        luas.setdefault(r["tipo"], []).append({
            "nome": r["nome"], "url": r["url"], "estado": estado, "texto": texto,
            "url_curta": re.sub(r"^https?://", "", r["url"]).rstrip("/"),
            "checado": quando_relativo(r["checado_em"]) if r["checado_em"] else None,
        })
    d["luas_grupos"] = [{"tipo": t, "titulo": titulo, "explica": explica, "itens": luas[t]}
                        for t, titulo, explica in catalogo.LUAS if luas.get(t)]
    d["portas_info"] = [{"porta": p, "rota": portas_rota.get(p)} for p in d["portas"]]
    d["manual_passos"] = [linha.strip() for linha in (d.get("manual") or "").splitlines() if linha.strip()]

    eventos = con.execute("SELECT * FROM eventos WHERE projeto_id = ? ORDER BY quando DESC, id DESC LIMIT 30",
                          (d["id"],)).fetchall()
    ref = datetime.now()
    dias: list[dict] = []
    for e in eventos:
        dt = datetime.fromisoformat(e["quando"])
        rotulo_dia = _rotulo_dia(dt, ref)
        if not dias or dias[-1]["rotulo"] != rotulo_dia:
            dias.append({"rotulo": rotulo_dia, "itens": []})
        rotulo, texto = catalogo.evento_claro(e["tipo"], e["texto"])
        dias[-1]["itens"].append({"hora": f"{dt:%H:%M}", "tipo": e["tipo"], "rotulo": rotulo, "texto": texto})
    d["registro_dias"] = dias


def _rotulo_dia(dt: datetime, ref: datetime) -> str:
    if dt.date() == ref.date():
        return "Hoje"
    if dt.date() == (ref - timedelta(days=1)).date():
        return "Ontem"
    return f"{dt.day} {MESES[dt.month - 1]}" + ("" if dt.year == ref.year else f" {dt.year}")


def sparkline(valores: list[float], largura: int = 120, altura: int = 28) -> str:
    """Pontos de um polyline SVG para o histórico (0% embaixo, 100% em cima)."""
    if len(valores) < 2:
        return ""
    passo = largura / (len(valores) - 1)
    return " ".join(f"{i * passo:.1f},{altura - max(0.0, min(100.0, v)) / 100 * altura:.1f}"
                    for i, v in enumerate(valores))


def _recurso_detalhe(con: sqlite3.Connection, r: sqlite3.Row) -> dict:
    medidas = con.execute(
        "SELECT usado, limite, quando FROM medicoes WHERE recurso_id = ? ORDER BY quando DESC LIMIT 120", (r["id"],)
    ).fetchall()[::-1]
    pcts = [m["usado"] / m["limite"] * 100 for m in medidas if m["limite"]]
    return {
        "id": r["id"], "nome": r["nome"], "tipo": r["tipo"],
        "medido_em": quando_relativo(r["medido_em"]) if r["medido_em"] else None,
        "historico": sparkline(pcts),
        "historico_desde": quando_relativo(medidas[0]["quando"]) if len(pcts) >= 2 else None,
        "pct_min": round(min(pcts)) if pcts else None, "pct_max": round(max(pcts)) if pcts else None,
    }


def _neon_info(con: sqlite3.Connection, pid: int) -> dict | None:
    from hangar.neon import renova_texto

    v = con.execute("SELECT * FROM neon_vinculos WHERE projeto_id = ?", (pid,)).fetchone()
    if v is None:
        return None
    branches = json.loads(v["branches"])
    extras = [b for b in branches if not b["principal"]]
    return {
        "neon_id": v["neon_id"], "nome": v["nome"], "regiao": v["regiao"], "pg": v["pg"],
        "renova": renova_texto(v["renova_em"]),
        "coletado_em": quando_relativo(v["coletado_em"]) if v["coletado_em"] else None,
        "erro": v["erro"], "branches": branches,
        "extras_bytes": sum(b["tamanho"] for b in extras), "extras_qtd": len(extras),
    }


def listar(con: sqlite3.Connection) -> list[dict]:
    rows = con.execute("SELECT * FROM projetos ORDER BY criado_em, id").fetchall()
    regras = carregar_regras(con)
    return [_montar(con, r, completo=False, regras=regras) for r in rows]


def obter(con: sqlite3.Connection, slug: str) -> dict | None:
    row = con.execute("SELECT * FROM projetos WHERE slug = ?", (slug,)).fetchone()
    return _montar(con, row, completo=True) if row else None


def registro_geral(con: sqlite3.Connection, limite: int = 150, ref: datetime | None = None) -> list[dict]:
    """Eventos de todos os planetas, mais novos primeiro, agrupados por dia."""
    ref = ref or datetime.now()
    linhas = con.execute(
        """SELECT e.quando, e.texto, e.tipo, p.nome, p.cor, p.slug FROM eventos e
           JOIN projetos p ON p.id = e.projeto_id ORDER BY e.quando DESC, e.id DESC LIMIT ?""",
        (limite,),
    ).fetchall()
    dias: list[dict] = []
    for e in linhas:
        dt = datetime.fromisoformat(e["quando"])
        rotulo = _rotulo_dia(dt, ref)
        if not dias or dias[-1]["rotulo"] != rotulo:
            dias.append({"rotulo": rotulo, "itens": []})
        dias[-1]["itens"].append({"hora": f"{dt:%H:%M}", "texto": e["texto"], "tipo": e["tipo"],
                                  "nome": e["nome"], "cor": e["cor"], "slug": e["slug"]})
    return dias


def vazio(con: sqlite3.Connection) -> bool:
    return con.execute("SELECT 1 FROM projetos LIMIT 1").fetchone() is None
