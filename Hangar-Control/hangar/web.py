"""Telas e API do Hangar (tudo debaixo de /central)."""

from __future__ import annotations

import hmac
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from hangar import agenda, conexao, csrf, neon
from hangar import repositorio as repo
from hangar.orbita import placar

bp = Blueprint(
    "central",
    __name__,
    url_prefix="/central",
    static_folder="static",
    static_url_path="/static",
    template_folder="templates",
)


def _sistema() -> dict:
    con = conexao()
    planetas = repo.listar(con)
    return {
        "demonstracao": False,
        "coletado_em": agenda.ultima_coleta(con),
        "coleta_velha_min": agenda.coleta_velha(con),
        "planetas": planetas,
        "placar": placar(planetas),
        "alertas": [
            {"slug": p["slug"], "nome": p["nome"], "cor": p["cor"], **a} for p in planetas for a in p["alertas"]
        ],
    }


def _planeta_ou_404(slug: str) -> dict:
    p = repo.obter(conexao(), slug)
    if p is None:
        abort(404)
    return p


# ── telas ─────────────────────────────────────────────────────────


@bp.get("/")
def sistema():
    return render_template("sistema.html", nasceu=request.args.get("nasceu", ""))


@bp.get("/planeta/<slug>")
def planeta(slug: str):
    return render_template("planeta.html", p=_planeta_ou_404(slug), demonstracao=False)


def _linhas(prefixo: str, campos: tuple[str, ...]) -> list[dict]:
    """Lê campos numerados do formulário: rota-0-nome, rota-0-url, rota-1-nome..."""
    linhas = []
    for i in range(50):
        if not any(f"{prefixo}-{i}-{c}" in request.form for c in campos):
            break
        linhas.append({c: request.form.get(f"{prefixo}-{i}-{c}", "") for c in campos})
    return linhas


@bp.route("/planeta/<slug>/editar", methods=["GET", "POST"])
def editar(slug: str):
    con = conexao()
    p = _planeta_ou_404(slug)
    if request.method == "POST":
        try:
            antes = (p["composicao_manual"], p["rotas_edicao"], p["recursos_manuais"])
            repo.definir_composicao(con, slug, request.form.get("composicao", "").split(","))
            repo.definir_rotas(con, slug, _linhas("rota", ("nome", "url", "tipo", "monitorar")))
            repo.definir_recursos_manuais(con, slug, _linhas("rec", ("nome", "usado", "limite", "unidade")))
            depois = repo.obter(con, slug)
            extras = []
            if antes[0] != depois["composicao_manual"]:
                extras.append("composição")
            chave_rota = lambda rs: [(r["nome"], r["url"], r["tipo"], r["monitorar"]) for r in rs]  # noqa: E731
            if chave_rota(antes[1]) != chave_rota(depois["rotas_edicao"]):
                extras.append("rotas")
            chave_rec = lambda rs: [(r["nome"], r["usado"], r["limite"], r["unidade"]) for r in rs]  # noqa: E731
            if chave_rec(antes[2]) != chave_rec(depois["recursos_manuais"]):
                extras.append("recursos")
            neon_novo = request.form.get("neon_projeto", "")
            neon_antes = (p["neon"] or {}).get("neon_id", "")
            if "neon_projeto" in request.form and neon_novo != neon_antes:
                neon.vincular(con, p["id"], neon_novo or None)
                extras.append("banco no Neon")
                if neon_novo:
                    try:
                        neon.aplicar_neon(con, p["id"], neon.ler_neon(neon.ClienteNeon(), neon_novo))
                    except neon.ErroNeon as e:
                        flash(f"Ligado ao Neon, mas a primeira medição falhou: {e}", "erro")
            campos = {k: request.form.get(k, "") for k in repo.CAMPOS_EDITAVEIS}
            repo.atualizar_projeto(con, slug, campos, extras)
            flash("Ficha salva.", "ok")
            return redirect(url_for("central.planeta", slug=slug))
        except repo.ErroCadastro as e:
            flash(str(e), "erro")
            p = repo.obter(con, slug)
    cliente = neon.ClienteNeon()
    neon_projetos, neon_erro = [], None
    if cliente.configurado:
        try:
            neon_projetos = sorted(cliente.listar_projetos(), key=lambda x: x.get("name", "").lower())
        except neon.ErroNeon as e:
            neon_erro = str(e)
    return render_template(
        "editar.html", p=p, cores=repo.CORES, status=repo.STATUS, tipos=repo.TIPOS_ROTA,
        unidades=["GB", "MB", "h", "%", "un"], neon_configurado=cliente.configurado,
        neon_projetos=neon_projetos, neon_erro=neon_erro,
    )


@bp.post("/planeta/<slug>/excluir")
def excluir(slug: str):
    p = _planeta_ou_404(slug)
    if request.form.get("confirmacao", "").strip() != p["nome"]:
        flash(f"Para excluir, digite o nome exato: {p['nome']}", "erro")
        return redirect(url_for("central.editar", slug=slug))
    repo.excluir_projeto(conexao(), slug)
    flash(f"{p['nome']} saiu do sistema.", "ok")
    return redirect(url_for("central.sistema"))


@bp.post("/planeta/<slug>/varrer")
def varrer(slug: str):
    _planeta_ou_404(slug)
    mudou = repo.aplicar_varredura(conexao(), slug)
    if mudou is None:
        flash("A pasta deste planeta não existe ou não foi informada.", "erro")
    elif mudou["entrou"] or mudou["saiu"]:
        partes = ([f"entrou {', '.join(mudou['entrou'])}"] if mudou["entrou"] else []) + (
            [f"saiu {', '.join(mudou['saiu'])}"] if mudou["saiu"] else [])
        flash("Pasta varrida: " + "; ".join(partes) + ".", "ok")
    else:
        flash("Pasta varrida: nada mudou na composição.", "ok")
    return redirect(url_for("central.planeta", slug=slug))


@bp.post("/planeta/<slug>/missoes")
def missao_nova(slug: str):
    try:
        repo.adicionar_missao(conexao(), slug, request.form.get("texto", ""))
    except repo.ErroCadastro as e:
        flash(str(e), "erro")
    return redirect(url_for("central.planeta", slug=slug) + "#missoes")


@bp.post("/planeta/<slug>/missoes/<int:missao_id>/alternar")
def missao_alternar(slug: str, missao_id: int):
    try:
        repo.alternar_missao(conexao(), slug, missao_id)
    except repo.ErroCadastro as e:
        flash(str(e), "erro")
    return redirect(url_for("central.planeta", slug=slug) + "#missoes")


@bp.post("/planeta/<slug>/missoes/<int:missao_id>/remover")
def missao_remover(slug: str, missao_id: int):
    repo.remover_missao(conexao(), slug, missao_id)
    return redirect(url_for("central.planeta", slug=slug) + "#missoes")


@bp.post("/coletar")
def coletar():
    """Botão "Coletar agora": rotas e Git na hora (a agenda faz sozinha no servidor diário)."""
    con = conexao()
    resultados = [agenda.rodar(con, n) for n in ("rotas", "git", "neon")]
    erro = next((d for ok, d in resultados if not ok), None)
    if erro:
        flash(f"Coleta com problema: {erro}", "erro")
    else:
        flash("Coleta feita: " + "; ".join(d for _, d in resultados) + ".", "ok")
    return redirect(url_for("central.sistema"))


@bp.get("/registro")
def registro():
    return render_template("registro.html", aba="registro", dias=repo.registro_geral(conexao()))


@bp.get("/controle")
def controle():
    con = conexao()
    return render_template(
        "controle.html", aba="controle", abertos=repo.alertas_guardados(con, abertos=True),
        fechados=repo.alertas_guardados(con, abertos=False, limite=10), regras=repo.carregar_regras(con),
        coletas=agenda.estado_coletas(con), coleta_velha=agenda.coleta_velha(con), push=_push_info(con),
    )


def _push_info(con) -> dict | None:
    try:
        from hangar import avisos
    except ImportError:
        return None
    return avisos.info(con)


@bp.post("/controle/regras")
def controle_regras():
    try:
        repo.salvar_regras(conexao(), request.form)
        repo.sincronizar_alertas(conexao())
        flash("Regras salvas.", "ok")
    except repo.ErroCadastro as e:
        flash(str(e), "erro")
    return redirect(url_for("central.controle") + "#regras")


def token_api() -> str:
    """Token da API local de cadastro (dados/token-api.txt), criado no primeiro uso."""
    import secrets

    arquivo = Path(current_app.config["HANGAR_DB"]).parent / "token-api.txt"
    if not arquivo.exists():
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(secrets.token_urlsafe(32), encoding="utf-8")
    return arquivo.read_text(encoding="utf-8").strip()


@bp.post("/api/planetas")
@csrf.exempt
def api_criar_planeta():
    """Cadastro por programa (o Claude usa ao criar um projeto novo).

    Exige o cabeçalho X-Hangar-Token com o conteúdo de dados/token-api.txt.
    Corpo JSON: nome (obrigatório), proposito, pasta, composicao [..], rotas [{nome,url,tipo,monitorar}], manual.
    """
    if not hmac.compare_digest(request.headers.get("X-Hangar-Token", ""), token_api()):
        return jsonify({"ok": False, "erro": "token inválido"}), 401
    d = request.get_json(silent=True) or {}
    con = conexao()
    try:
        slug = repo.criar_projeto(con, d.get("nome", ""), d.get("cor") or None, d.get("proposito", ""),
                                  pasta=d.get("pasta", ""), manual=d.get("manual", ""))
        if d.get("composicao"):
            repo.definir_composicao(con, slug, list(d["composicao"]))
        if d.get("rotas"):
            repo.definir_rotas(con, slug, list(d["rotas"]))
        if d.get("pasta"):
            repo.aplicar_varredura(con, slug)
    except repo.ErroCadastro as e:
        return jsonify({"ok": False, "erro": str(e)}), 400
    return jsonify({"ok": True, "slug": slug, "url": url_for("central.planeta", slug=slug)}), 201


@bp.get("/push/chave")
def push_chave():
    from hangar import avisos

    return jsonify({"chave": avisos.garantir_chaves()[1]})


@bp.post("/push/inscrever")
def push_inscrever():
    from hangar import avisos

    dados = request.get_json(silent=True) or {}
    try:
        avisos.inscrever(conexao(), dados.get("inscricao") or {}, dados.get("aparelho", ""))
    except repo.ErroCadastro as e:
        return jsonify({"ok": False, "erro": str(e)}), 400
    return jsonify({"ok": True})


@bp.post("/push/cancelar")
def push_cancelar():
    from hangar import avisos

    dados = request.get_json(silent=True) or {}
    avisos.cancelar(conexao(), dados.get("endpoint", ""))
    return jsonify({"ok": True})


@bp.post("/push/teste")
def push_teste():
    from hangar import avisos

    n = avisos.enviar(conexao(), "Hangar Control", "Teste de aviso: está funcionando.", tag="teste")
    flash(f"Teste enviado para {n} aparelho{'s' if n != 1 else ''}." if n else
          "Nenhum aparelho recebeu. Ative os avisos no iPhone primeiro.", "ok" if n else "erro")
    return redirect(url_for("central.controle") + "#avisos")


@bp.post("/push/resumo")
def push_resumo():
    ligado = request.form.get("resumo_semanal") == "1"
    repo.gravar_config(conexao(), "push.resumo_semanal", "1" if ligado else "0")
    flash("Resumo semanal ligado." if ligado else "Resumo semanal desligado.", "ok")
    return redirect(url_for("central.controle") + "#avisos")


@bp.post("/coletar/<nome>")
def coletar_uma(nome: str):
    if nome not in agenda.INTERVALOS:
        abort(404)
    ok, detalhe = agenda.rodar(conexao(), nome)
    flash(("Feito: " if ok else "Problema: ") + detalhe, "ok" if ok else "erro")
    return redirect(url_for("central.controle") + "#coletas")


# ── API e PWA ─────────────────────────────────────────────────────


@bp.get("/api/sistema")
def api_sistema():
    return jsonify(_sistema())


@bp.get("/saude")
def saude():
    return jsonify({"ok": True})


@bp.get("/manifest.webmanifest")
def manifest():
    resp = send_from_directory(bp.static_folder, "manifest.webmanifest")
    resp.mimetype = "application/manifest+json"
    return resp


@bp.get("/sw.js")
def service_worker():
    # servido em /central/sw.js para o escopo ser /central/
    resp = send_from_directory(bp.static_folder, "js/sw.js")
    resp.headers["Cache-Control"] = "no-cache"
    resp.headers["Service-Worker-Allowed"] = "/central/"
    return resp


# ── aba Arquivos: documentos de cada projeto, só leitura ────────────


def _planetas_com_pasta() -> list:
    return conexao().execute("SELECT slug, nome, cor, pasta FROM projetos ORDER BY criado_em, id").fetchall()


def _planeta_pasta_ou_404(slug: str):
    linha = conexao().execute("SELECT slug, nome, cor, pasta FROM projetos WHERE slug = ?", (slug,)).fetchone()
    if linha is None:
        abort(404)
    return linha


@bp.get("/arquivos")
def arquivos():
    from hangar import arquivos as docs

    lista = []
    for p in _planetas_com_pasta():
        itens = docs.listar(p["pasta"]) if p["pasta"] else []
        lista.append({"slug": p["slug"], "nome": p["nome"], "cor": p["cor"], "pasta": p["pasta"], "qtd": len(itens),
                      "tem_readme": any(i["pasta"] == "" and i["nome"].lower().startswith("readme") for i in itens)})
    return render_template("arquivos.html", aba="arquivos", planetas=lista)


@bp.get("/arquivos/<slug>")
def arquivos_planeta(slug: str):
    from hangar import arquivos as docs

    p = _planeta_pasta_ou_404(slug)
    itens = docs.listar(p["pasta"]) if p["pasta"] else []
    for it in itens:
        it["mudou"] = repo.quando_relativo(it["mudou_em"])
    return render_template("arquivos_planeta.html", aba="arquivos", p=p, grupos=docs.agrupar(itens), total=len(itens),
                           limite=docs.MAX_ARQUIVOS)


@bp.get("/arquivos/<slug>/ver")
def arquivo_ver(slug: str):
    from hangar import arquivos as docs

    p = _planeta_pasta_ou_404(slug)
    caminho = request.args.get("caminho", "")
    alvo = docs.abrir(p["pasta"], caminho) if p["pasta"] else None
    if alvo is None:
        abort(404)
    texto = alvo.read_text(encoding="utf-8", errors="replace")
    rel = alvo.relative_to(Path(p["pasta"]).resolve()).as_posix()
    from datetime import datetime

    mudou = repo.quando_relativo(datetime.fromtimestamp(alvo.stat().st_mtime).isoformat(timespec="seconds"))
    html = docs.renderizar(texto, rel, url_for("central.arquivo_ver", slug=slug))
    return render_template("arquivo_ver.html", aba="arquivos", p=p, caminho=rel, mudou=mudou, html=html,
                           titulo_doc=docs.titulo(texto, alvo.name))


# ── aba Agentes: agentes do Claude Code de cada projeto (o arquivo é a verdade) ──


def _escopo_agentes(slug: str) -> dict:
    """'todos' = raiz do monorepo (vale em todos os projetos); senão a pasta do planeta."""
    if slug == "todos":
        return {"slug": "todos", "nome": "Todos os projetos", "cor": "#ffb547", "pasta": current_app.config["HANGAR_RAIZ"],
                "projeto_id": None}
    linha = conexao().execute("SELECT id, slug, nome, cor, pasta FROM projetos WHERE slug = ?", (slug,)).fetchone()
    if linha is None:
        abort(404)
    return {"slug": linha["slug"], "nome": linha["nome"], "cor": linha["cor"], "pasta": linha["pasta"], "projeto_id": linha["id"]}


@bp.get("/agentes")
def agentes():
    from hangar import agentes as ag

    escopos = [_escopo_agentes("todos")] + [_escopo_agentes(p["slug"]) for p in _planetas_com_pasta()]
    for e in escopos:
        e["agentes"] = ag.listar(e["pasta"]) if e["pasta"] else []
    return render_template("agentes.html", aba="agentes", escopos=escopos)


@bp.get("/agentes/<slug>")
def agentes_escopo(slug: str):
    from hangar import agentes as ag

    e = _escopo_agentes(slug)
    lista = ag.listar(e["pasta"]) if e["pasta"] else []
    return render_template("agentes_escopo.html", aba="agentes", e=e, agentes=lista,
                           pasta_agentes=str(ag.pasta_agentes(e["pasta"])) if e["pasta"] else "")


@bp.get("/agentes/<slug>/ver")
def agente_ver(slug: str):
    from hangar import agentes as ag
    from hangar import arquivos as docs

    e = _escopo_agentes(slug)
    alvo = ag.localizar(e["pasta"], request.args.get("arquivo", "")) if e["pasta"] else None
    if alvo is None:
        abort(404)
    a = ag.ler(alvo, ag.pasta_agentes(e["pasta"]).resolve())
    return render_template("agente_ver.html", aba="agentes", e=e, a=a, ferramentas=dict(ag.FERRAMENTAS),
                           corpo_html=docs.renderizar(a["corpo"], "agente.md", url_for("central.agente_ver", slug=slug)))


def _form_agente() -> dict:
    f = request.form
    return {"nome": f.get("nome", ""), "descricao": f.get("descricao", ""), "tools": f.getlist("tools"),
            "modelo": f.get("modelo", "sonnet"), "o_que_faz": f.get("o_que_faz", ""),
            "passos": f.get("passos", "").splitlines()}


def _lixo_agentes() -> Path:
    return Path(current_app.config["HANGAR_DB"]).parent / "agentes-apagados"


def _anotar_agente(e: dict, texto: str) -> None:
    if e["projeto_id"] is not None:
        con = conexao()
        with con:
            repo.registrar_evento(con, e["projeto_id"], "agente", texto)


def _render_form_agente(e: dict, dados: dict, editando: dict | None = None):
    from hangar import agentes as ag

    escopos = [_escopo_agentes("todos")] + [_escopo_agentes(p["slug"]) for p in _planetas_com_pasta() if p["pasta"]]
    return render_template("agente_form.html", aba="agentes", e=e, d=dados, editando=editando, escopos=escopos,
                           ferramentas=ag.FERRAMENTAS, modelos=ag.MODELOS, prontos=ag.MODELOS_PRONTOS)


@bp.route("/agentes/<slug>/novo", methods=["GET", "POST"])
def agente_novo(slug: str):
    from hangar import agentes as ag

    e = _escopo_agentes(slug)
    if request.method == "POST":
        dados = _form_agente()
        destino = _escopo_agentes(request.form.get("onde", slug))
        if not destino["pasta"]:
            flash("Este planeta não tem pasta cadastrada.", "erro")
            return _render_form_agente(e, dados)
        try:
            caminho = ag.salvar(destino["pasta"], dados)
        except ag.ErroAgente as erro:
            flash(str(erro), "erro")
            return _render_form_agente(e, dados)
        _anotar_agente(destino, f"agente criado: {dados['nome'].strip()}")
        flash(f"Agente {dados['nome'].strip()} criado em {caminho}.", "ok")
        return redirect(url_for("central.agente_ver", slug=destino["slug"], arquivo=caminho.name))
    pronto = next((m for m in ag.MODELOS_PRONTOS if m["id"] == request.args.get("modelo")), None)
    dados = ({"nome": pronto["nome"], "descricao": pronto["descricao"], "tools": pronto["tools"], "modelo": pronto["modelo"],
              "o_que_faz": pronto["o_que_faz"], "passos": pronto["passos"]} if pronto else
             {"nome": "", "descricao": "", "tools": [], "modelo": "sonnet", "o_que_faz": "", "passos": []})
    return _render_form_agente(e, dados)


@bp.route("/agentes/<slug>/editar", methods=["GET", "POST"])
def agente_editar(slug: str):
    from hangar import agentes as ag

    e = _escopo_agentes(slug)
    arquivo = request.values.get("arquivo", "")
    alvo = ag.localizar(e["pasta"], arquivo) if e["pasta"] else None
    if alvo is None:
        abort(404)
    atual = ag.ler(alvo, ag.pasta_agentes(e["pasta"]).resolve())
    if request.method == "POST":
        dados = _form_agente()
        try:
            mtime = int(request.form.get("mtime", "0"))
        except ValueError:
            mtime = 0
        try:
            caminho = ag.salvar(e["pasta"], dados, arquivo_antigo=arquivo, mtime_esperado=mtime, pasta_lixo=_lixo_agentes())
        except ag.ErroAgente as erro:
            flash(str(erro), "erro")
            return _render_form_agente(e, dados, editando={**atual, "mtime": mtime})
        _anotar_agente(e, f"agente editado: {dados['nome'].strip()}")
        flash("Agente salvo.", "ok")
        base = ag.pasta_agentes(e["pasta"]).resolve()
        return redirect(url_for("central.agente_ver", slug=slug, arquivo=caminho.resolve().relative_to(base).as_posix()))
    dados = {"nome": atual["nome"], "descricao": atual["descricao"], "tools": atual["tools"],
             "modelo": atual["modelo"] if atual["modelo"] in ag.MODELOS else "sonnet",
             "o_que_faz": atual["o_que_faz"], "passos": atual["passos"]}
    return _render_form_agente(e, dados, editando=atual)


@bp.post("/agentes/<slug>/apagar")
def agente_apagar(slug: str):
    from hangar import agentes as ag

    e = _escopo_agentes(slug)
    arquivo = request.form.get("arquivo", "")
    alvo = ag.localizar(e["pasta"], arquivo) if e["pasta"] else None
    if alvo is None:
        abort(404)
    nome = ag.ler(alvo, ag.pasta_agentes(e["pasta"]).resolve())["nome"]
    if request.form.get("confirmacao", "").strip() != nome:
        flash(f"Para apagar, digite o nome exato: {nome}", "erro")
        return redirect(url_for("central.agente_ver", slug=slug, arquivo=arquivo))
    copia = ag.apagar(e["pasta"], arquivo, _lixo_agentes())
    _anotar_agente(e, f"agente apagado: {nome}")
    flash(f"Agente {nome} apagado. Uma cópia ficou em {copia}.", "ok")
    return redirect(url_for("central.agentes_escopo", slug=slug))


@bp.post("/agentes/previa")
def agente_previa():
    """Texto exato do arquivo que o formulário vai gravar (para a prévia ao vivo)."""
    from hangar import agentes as ag

    d = request.get_json(silent=True) or {}
    dados = {"nome": d.get("nome", ""), "descricao": d.get("descricao", ""), "tools": list(d.get("tools") or []),
             "modelo": d.get("modelo", "sonnet"), "o_que_faz": d.get("o_que_faz", ""),
             "passos": str(d.get("passos", "")).splitlines()}
    try:
        return jsonify({"ok": True, "texto": ag.gerar(ag.validar(dados))})
    except ag.ErroAgente as erro:
        return jsonify({"ok": False, "erro": str(erro)})


# ── aba Energia: desligar, reiniciar e suspender o PC ───────────────


def _energia_voltar(msg: str, cat: str = "ok"):
    flash(msg, cat)
    return redirect(url_for("central.energia"))


@bp.get("/energia")
def energia():
    from hangar import energia as en

    con = conexao()
    lista = en.proximas(con)
    proxima = next((a for a in lista if a["alvo"] and not a["pular_proxima"]), None)
    return render_template("energia.html", aba="energia", pend=en.pendente(con), proxima=proxima,
                           repeticoes=[a for a in lista if a["tipo"] == "repetir"],
                           uma_vez=[a for a in lista if a["tipo"] == "uma_vez"],
                           registro=en.registro(con), acoes=en.ACOES, dias=en.DIAS)


@bp.post("/energia/agora")
def energia_agora():
    from hangar import energia as en

    try:
        return _energia_voltar(en.executar(conexao(), request.form.get("acao", ""), "agora"))
    except en.ErroEnergia as e:
        return _energia_voltar(str(e), "erro")


@bp.post("/energia/agendar")
def energia_agendar():
    from hangar import energia as en

    acao = request.form.get("acao", "")
    try:
        quando = en.quando_por_texto(minutos=request.form.get("minutos", ""), hora=request.form.get("hora", ""))
        en.agendar_uma_vez(conexao(), acao, quando)
    except en.ErroEnergia as e:
        return _energia_voltar(str(e), "erro")
    verbo = en.ACOES[acao]["verbo"]
    return _energia_voltar(f"Agendado: {verbo} o PC às {quando:%H:%M}" + ("" if quando.date() == datetime.now().date() else " de amanhã") + ".")


@bp.post("/energia/cancelar")
def energia_cancelar():
    from hangar import energia as en

    try:
        return _energia_voltar(en.cancelar_proxima(conexao()))
    except Exception as e:  # noqa: BLE001 (o Windows pode recusar o shutdown /a)
        return _energia_voltar(f"Não consegui cancelar: {e}", "erro")


@bp.post("/energia/repetir")
def energia_repetir():
    from hangar import energia as en

    try:
        en.criar_repeticao(conexao(), request.form.get("acao", ""), request.form.get("hora", ""), request.form.getlist("dias"))
    except en.ErroEnergia as e:
        return _energia_voltar(str(e), "erro")
    return _energia_voltar("Repetição criada. 5 minutos antes chega um aviso no iPhone.")


@bp.post("/energia/repetir/<int:ag_id>/<oque>")
def energia_repetir_acao(ag_id: int, oque: str):
    from hangar import energia as en

    con = conexao()
    try:
        if oque == "ligar":
            msg = "Repetição ligada." if en.alternar_repeticao(con, ag_id) else "Repetição desligada."
        elif oque == "pular":
            msg = "A próxima vez será pulada." if en.pular_repeticao(con, ag_id) else "A próxima vez volta a valer."
        elif oque == "apagar":
            en.apagar_agenda(con, ag_id)
            msg = "Repetição apagada."
        else:
            abort(404)
    except en.ErroEnergia as e:
        return _energia_voltar(str(e), "erro")
    return _energia_voltar(msg)


@bp.post("/energia/agenda/<int:ag_id>/apagar")
def energia_apagar_uma_vez(ag_id: int):
    from hangar import energia as en

    en.apagar_agenda(conexao(), ag_id)
    return _energia_voltar("Agendamento apagado.")
