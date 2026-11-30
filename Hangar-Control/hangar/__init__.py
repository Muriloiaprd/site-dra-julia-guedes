"""Hangar Control: central dos meus projetos.

Tudo mora debaixo de /central, porque no iPhone o app é publicado num caminho da
porta 8443 do Tailscale (a raiz da 8443 é do Kactus Controle):
    tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from flask import Flask, abort, g, redirect, request
from flask_wtf.csrf import CSRFProtect

from hangar import db, seed

PREFIXO = "/central"
PASTA_PROJETO = Path(__file__).resolve().parent.parent
ORIGENS_PADRAO = {
    "http://127.0.0.1:5055",
    "http://localhost:5055",
    "http://127.0.0.1:5056",
    "http://localhost:5056",
    "https://murilo.tailf0dcb1.ts.net:8443",
}

csrf = CSRFProtect()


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


def fmt_medida(valor: float | None, unidade: str = "B") -> str:
    if valor is None:
        return "–"
    if unidade == "B":
        return fmt_bytes(valor)
    texto = f"{valor:.0f}" if valor == int(valor) else f"{valor:.1f}".replace(".", ",")
    return f"{texto} {unidade}".strip()


def _segredo(pasta_dados: Path) -> str:
    """Chave das sessões/CSRF: gerada uma vez e guardada fora do Git (dados/)."""
    arquivo = pasta_dados / "segredo.txt"
    if arquivo.exists():
        return arquivo.read_text(encoding="utf-8").strip()
    pasta_dados.mkdir(parents=True, exist_ok=True)
    chave = secrets.token_hex(32)
    arquivo.write_text(chave, encoding="utf-8")
    return chave


def conexao():
    """Uma conexão SQLite por requisição (o waitress atende em várias threads)."""
    from flask import current_app

    if "con" not in g:
        g.con = db.conectar(current_app.config["HANGAR_DB"])
    return g.con


def criar_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    pasta_dados = Path(os.environ.get("HANGAR_DADOS", PASTA_PROJETO / "dados"))
    app.config.update(
        HANGAR_DB=str(pasta_dados / "hangar.db"),
        HANGAR_RAIZ=os.environ.get("HANGAR_RAIZ", str(PASTA_PROJETO.parent)),
        HANGAR_SEMEAR=True,
        HANGAR_ORIGENS=ORIGENS_PADRAO | set(filter(None, os.environ.get("HANGAR_ORIGENS", "").split(","))),
        WTF_CSRF_TIME_LIMIT=None,  # o app fica aberto no iPhone por dias
    )
    if config:
        app.config.update(config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _segredo(Path(app.config["HANGAR_DB"]).parent)

    app.jinja_env.filters["bytes"] = fmt_bytes
    app.jinja_env.filters["medida"] = fmt_medida

    if app.config["HANGAR_SEMEAR"]:
        con = db.conectar(app.config["HANGAR_DB"])
        try:
            if seed.semear(con, Path(app.config["HANGAR_RAIZ"])):
                from hangar import repositorio

                repositorio.aplicar_varredura_todos(con)
        finally:
            con.close()

    @app.before_request
    def conferir_origem():
        # O Tailscale entrega tudo como 127.0.0.1; a defesa contra outra página mandando
        # formulário é o Origin (além do token CSRF). Sem Origin = curl/teste local.
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            origem = request.headers.get("Origin")
            mesma = f"{request.scheme}://{request.host}"
            if origem and origem != mesma and origem not in app.config["HANGAR_ORIGENS"]:
                abort(403)

    csrf.init_app(app)  # depois da conferência de origem, que é mais barata e vem primeiro

    @app.teardown_appcontext
    def fechar(_erro):
        con = g.pop("con", None)
        if con is not None:
            con.close()

    from hangar.web import bp

    app.register_blueprint(bp)

    @app.url_defaults
    def _versao_estatico(endpoint: str, valores: dict) -> None:
        """?v=<modificação> nos arquivos estáticos: o app do iPhone não mistura página nova com CSS/JS velho."""
        if endpoint == "central.static" and "filename" in valores and "v" not in valores:
            arquivo = Path(bp.static_folder) / valores["filename"]
            if arquivo.is_file():
                valores["v"] = int(arquivo.stat().st_mtime)

    @app.get("/")
    def raiz():
        return redirect(f"{PREFIXO}/")

    return app


app = criar_app() if os.environ.get("HANGAR_SEM_APP") != "1" else None
