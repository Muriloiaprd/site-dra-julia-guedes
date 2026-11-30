import sqlite3
from datetime import datetime, timedelta

from hangar import repositorio as repo
from hangar.backup import GUARDAR, fazer_backup


def test_backup_copia_e_guarda_so_os_ultimos(con, tmp_path):
    repo.criar_projeto(con, "A")
    pasta = tmp_path / "backups"
    hoje = datetime(2026, 12, 1)
    for i in range(GUARDAR + 3):
        fazer_backup(con, pasta, hoje + timedelta(days=i))
    copias = sorted(pasta.glob("hangar-*.db"))
    assert len(copias) == GUARDAR
    assert copias[-1].name == f"hangar-{hoje + timedelta(days=GUARDAR + 2):%Y-%m-%d}.db"
    c = sqlite3.connect(copias[-1])
    assert c.execute("SELECT nome FROM projetos").fetchone()[0] == "A"
    c.close()


def _token(app):
    from pathlib import Path

    with app.test_request_context():
        from hangar.web import token_api

        token = token_api()
    assert (Path(app.config["HANGAR_DB"]).parent / "token-api.txt").read_text(encoding="utf-8").strip() == token
    return token


def test_api_de_cadastro_exige_token(cliente, app):
    r = cliente.post("/central/api/planetas", json={"nome": "Novo"})
    assert r.status_code == 401
    r = cliente.post("/central/api/planetas", json={"nome": "Novo"}, headers={"X-Hangar-Token": "errado"})
    assert r.status_code == 401
    assert _token(app)


def test_api_de_cadastro_cria_planeta_com_pasta(cliente, app, tmp_path):
    pasta = tmp_path / "meu-app"
    pasta.mkdir()
    (pasta / "requirements.txt").write_text("flask==3\n", encoding="utf-8")
    r = cliente.post("/central/api/planetas", headers={"X-Hangar-Token": _token(app)}, json={
        "nome": "Meu App", "proposito": "teste", "pasta": str(pasta), "composicao": ["SQLite"],
        "rotas": [{"nome": "Local", "url": "http://127.0.0.1:7000", "tipo": "local", "monitorar": False}],
    })
    assert r.status_code == 201
    assert r.get_json() == {"ok": True, "slug": "meu-app", "url": "/central/planeta/meu-app"}
    p = cliente.get("/central/api/sistema").get_json()
    meu = next(x for x in p["planetas"] if x["slug"] == "meu-app")
    assert meu["composicao"] == ["Flask 3", "SQLite"] and meu["rotas"][0]["url"] == "http://127.0.0.1:7000"
    r = cliente.post("/central/api/planetas", headers={"X-Hangar-Token": _token(app)}, json={"nome": ""})
    assert r.status_code == 400


def test_api_de_cadastro_dispensa_csrf_mas_nao_origem(tmp_path):
    from hangar import criar_app

    app = criar_app({"TESTING": True, "HANGAR_DB": str(tmp_path / "c.db"), "HANGAR_RAIZ": str(tmp_path),
                     "SECRET_KEY": "x"})
    c = app.test_client()
    token = _token(app)
    assert c.post("/central/api/planetas", json={"nome": "Sem CSRF"}, headers={"X-Hangar-Token": token}).status_code == 201
    r = c.post("/central/api/planetas", json={"nome": "X"},
               headers={"X-Hangar-Token": token, "Origin": "https://malicioso.com"})
    assert r.status_code == 403
