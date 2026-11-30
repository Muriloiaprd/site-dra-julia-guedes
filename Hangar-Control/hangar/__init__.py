"""Hangar Control: central dos meus projetos.

Tudo mora debaixo de /central, porque no iPhone o app é publicado num caminho da
porta 8443 do Tailscale (a raiz da 8443 é do Kactus Controle):
    tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central
"""

from __future__ import annotations

from datetime import datetime

from flask import Blueprint, Flask, abort, jsonify, redirect, render_template, send_from_directory

from hangar import demo
from hangar.orbita import para_sistema, placar

PREFIXO = "/central"


def fmt_bytes(b: float | None) -> str:
    """161 MB, 1 GB, 1,5 GB (vírgula, como no Brasil)."""
    if b is None:
        return "–"
    unidades = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while b >= 1024 and i < len(unidades) - 1:
        b /= 1024
        i += 1
    texto = f"{b:.0f}" if b >= 100 or i == 0 or b == int(b) else f"{b:.1f}".replace(".", ",")
    return f"{texto} {unidades[i]}"


def _sistema() -> dict:
    planetas = [para_sistema(p) for p in demo.projetos()]
    for p in planetas:
        p.update({k: v for k, v in demo.DETALHES.get(p["slug"], {}).items()})
    return {
        "demonstracao": True,
        "coletado_em": datetime.now().isoformat(timespec="seconds"),
        "planetas": planetas,
        "placar": placar(planetas),
        "alertas": [
            {"slug": p["slug"], "nome": p["nome"], "cor": p["cor"], **a} for p in planetas for a in p["alertas"]
        ],
    }


def criar_app() -> Flask:
    app = Flask(__name__, static_folder=None)
    app.jinja_env.filters["bytes"] = fmt_bytes
    bp = Blueprint(
        "central",
        __name__,
        url_prefix=PREFIXO,
        static_folder="static",
        static_url_path="/static",
        template_folder="templates",
    )

    @bp.get("/")
    def sistema():
        return render_template("sistema.html")

    @bp.get("/planeta/<slug>")
    def planeta(slug: str):
        dados = _sistema()
        p = next((x for x in dados["planetas"] if x["slug"] == slug), None)
        if p is None:
            abort(404)
        return render_template("planeta.html", p=p, demonstracao=dados["demonstracao"])

    @bp.get("/em-breve/<nome>")
    def em_breve(nome: str):
        fases = {"registro": ("Registro de voo", 4), "novo": ("Novo planeta", 2), "controle": ("Controle", 6)}
        if nome not in fases:
            abort(404)
        titulo, fase = fases[nome]
        return render_template("em_breve.html", titulo=titulo, fase=fase, aba=nome)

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
        resp.headers["Service-Worker-Allowed"] = f"{PREFIXO}/"
        return resp

    app.register_blueprint(bp)

    @app.get("/")
    def raiz():
        return redirect(f"{PREFIXO}/")

    return app


app = criar_app()
