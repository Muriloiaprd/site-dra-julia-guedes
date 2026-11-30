from hangar import criar_app, db, fmt_bytes, fmt_medida


def test_raiz_redireciona_para_central(cliente):
    r = cliente.get("/")
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/central/")


def test_paginas_principais(cliente):
    assert cliente.get("/central/").status_code == 200
    assert cliente.get("/central/planeta/kactus").status_code == 200
    assert cliente.get("/central/planeta/kactus/editar").status_code == 200
    assert cliente.get("/central/novo").status_code == 200
    assert cliente.get("/central/planeta/nao-existe").status_code == 404
    assert cliente.get("/central/em-breve/controle").status_code == 200


def test_semeia_os_quatro_projetos_sem_numeros_inventados(cliente):
    dados = cliente.get("/central/api/sistema").get_json()
    assert dados["demonstracao"] is False
    assert {p["slug"] for p in dados["planetas"]} == {"kactus", "mago-das-financas", "dunilo-gg", "site-dra-julia"}
    for p in dados["planetas"]:
        assert p["recursos"] == []
        assert all(r["ok"] is None for r in p["rotas"])
        assert p["alertas"] == []


def test_criar_planeta_pelo_formulario(cliente):
    r = cliente.post("/central/novo", data={"nome": "Meu App", "cor": "#22B8CF", "proposito": "teste",
                                            "composicao": "Flask, SQLite"})
    assert r.status_code == 302
    assert "nasceu=meu-app" in r.headers["Location"]
    html = cliente.get("/central/planeta/meu-app").get_data(as_text=True)
    assert "Meu App" in html and "SQLite" in html and "planeta registrado" in html


def test_criar_sem_nome_mostra_erro(cliente):
    r = cliente.post("/central/novo", data={"nome": "  "})
    assert r.status_code == 200
    assert "Dê um nome ao planeta." in r.get_data(as_text=True)


def test_editar_ficha_rotas_e_recursos(cliente):
    r = cliente.post("/central/planeta/kactus/editar", data={
        "nome": "Kactus", "cor": "#16B67A", "proposito": "novo propósito", "status": "ativo",
        "pasta": "", "repositorio": "", "manual": "roda assim", "composicao": "FastAPI, Next.js",
        "rota-0-nome": "Prod", "rota-0-url": "https://exemplo.com", "rota-0-tipo": "producao", "rota-0-monitorar": "1",
        "rota-1-nome": "", "rota-1-url": "", "rota-1-tipo": "producao",
        "rec-0-nome": "Armazenamento", "rec-0-usado": "0,5", "rec-0-limite": "1", "rec-0-unidade": "GB",
    })
    assert r.status_code == 302
    p = next(x for x in cliente.get("/central/api/sistema").get_json()["planetas"] if x["slug"] == "kactus")
    assert p["proposito"] == "novo propósito"
    assert [x["url"] for x in p["rotas"]] == ["https://exemplo.com"]
    assert p["recursos"][0]["pct"] == 50
    assert p["raio"] > 8  # o armazenamento define o tamanho do planeta
    html = cliente.get("/central/planeta/kactus").get_data(as_text=True)
    assert "ficha editada" in html and "rotas" in html and "recursos" in html


def test_rota_sem_http_e_recusada(cliente):
    r = cliente.post("/central/planeta/kactus/editar", data={
        "nome": "Kactus", "cor": "#16B67A", "status": "ativo", "rota-0-url": "exemplo.com", "rota-0-tipo": "producao",
    })
    assert r.status_code == 200
    assert "precisa começar com http" in r.get_data(as_text=True)


def test_missoes(cliente, app):
    cliente.post("/central/planeta/kactus/missoes", data={"texto": "Missão de teste"})
    con = db.conectar(app.config["HANGAR_DB"])
    mid = con.execute("SELECT id FROM missoes WHERE texto = ?", ("Missão de teste",)).fetchone()["id"]
    cliente.post(f"/central/planeta/kactus/missoes/{mid}/alternar")
    assert con.execute("SELECT feita FROM missoes WHERE id = ?", (mid,)).fetchone()["feita"] == 1
    assert "missão cumprida" in cliente.get("/central/planeta/kactus").get_data(as_text=True)
    cliente.post(f"/central/planeta/kactus/missoes/{mid}/remover")
    assert con.execute("SELECT 1 FROM missoes WHERE id = ?", (mid,)).fetchone() is None
    con.close()


def test_excluir_exige_nome_exato(cliente):
    cliente.post("/central/planeta/kactus/excluir", data={"confirmacao": "kactus"})
    assert cliente.get("/central/planeta/kactus").status_code == 200
    cliente.post("/central/planeta/kactus/excluir", data={"confirmacao": "Kactus"})
    assert cliente.get("/central/planeta/kactus").status_code == 404


def test_csrf_e_origem(tmp_path):
    app = criar_app({"TESTING": True, "HANGAR_DB": str(tmp_path / "c.db"), "HANGAR_RAIZ": str(tmp_path),
                     "SECRET_KEY": "x"})
    c = app.test_client()
    assert c.post("/central/novo", data={"nome": "Sem token"}).status_code == 400
    assert c.post("/central/novo", data={"nome": "X"}, headers={"Origin": "https://malicioso.com"}).status_code == 403


def test_pwa_e_saude(cliente):
    assert cliente.get("/central/saude").get_json() == {"ok": True}
    m = cliente.get("/central/manifest.webmanifest")
    assert m.mimetype == "application/manifest+json"
    assert m.get_json(force=True)["scope"] == "/central/"
    sw = cliente.get("/central/sw.js")
    assert sw.headers["Service-Worker-Allowed"] == "/central/"


def test_formatos():
    assert fmt_bytes(None) == "–"
    assert fmt_bytes(161 * 1024 * 1024) == "161 MB"
    assert fmt_bytes(1024**3) == "1 GB"
    assert fmt_bytes(1.5 * 1024**3) == "1,5 GB"
    assert fmt_medida(48.5, "h") == "48,5 h"


def test_api_detectar_so_dentro_da_raiz(cliente, app, tmp_path):
    pasta = tmp_path / "proj"
    pasta.mkdir()
    (pasta / "requirements.txt").write_text("fastapi>=0.110\n", encoding="utf-8")
    r = cliente.get("/central/api/detectar", query_string={"pasta": str(pasta)}).get_json()
    assert r == {"ok": True, "composicao": ["FastAPI 0.110"]}
    fora = cliente.get("/central/api/detectar", query_string={"pasta": r"C:\Windows"}).get_json()
    assert fora["ok"] is False


def test_botao_varrer(cliente, tmp_path):
    pasta = tmp_path / "Kactus"
    pasta.mkdir(exist_ok=True)
    (pasta / "requirements.txt").write_text("flask==3\n", encoding="utf-8")
    r = cliente.post("/central/planeta/kactus/varrer", follow_redirects=True)
    assert "Pasta varrida" in r.get_data(as_text=True)


def test_coletar_agora_e_registro(cliente):
    r = cliente.post("/central/coletar", follow_redirects=True)
    assert "Coleta feita" in r.get_data(as_text=True)
    assert cliente.get("/central/api/sistema").get_json()["coletado_em"] is not None
    html = cliente.get("/central/registro").get_data(as_text=True)
    assert "Registro de voo" in html and "planeta registrado no Hangar" in html
