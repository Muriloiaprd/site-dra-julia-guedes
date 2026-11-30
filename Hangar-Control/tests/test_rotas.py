import pytest

from hangar import criar_app, fmt_bytes


@pytest.fixture()
def cliente():
    return criar_app().test_client()


def test_raiz_redireciona_para_central(cliente):
    r = cliente.get("/")
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/central/")


def test_paginas_principais(cliente):
    assert cliente.get("/central/").status_code == 200
    assert cliente.get("/central/planeta/kactus").status_code == 200
    assert cliente.get("/central/planeta/nao-existe").status_code == 404
    assert cliente.get("/central/em-breve/controle").status_code == 200


def test_api_sistema(cliente):
    dados = cliente.get("/central/api/sistema").get_json()
    assert dados["demonstracao"] is True
    assert {p["slug"] for p in dados["planetas"]} == {"kactus", "financas", "dunilo", "julia"}
    assert set(dados["placar"]) == {"girando", "caiu", "parado"}


def test_pwa_e_saude(cliente):
    assert cliente.get("/central/saude").get_json() == {"ok": True}
    m = cliente.get("/central/manifest.webmanifest")
    assert m.mimetype == "application/manifest+json"
    assert m.get_json(force=True)["scope"] == "/central/"
    sw = cliente.get("/central/sw.js")
    assert sw.status_code == 200
    assert sw.headers["Service-Worker-Allowed"] == "/central/"


def test_fmt_bytes():
    assert fmt_bytes(None) == "–"
    assert fmt_bytes(161 * 1024 * 1024) == "161 MB"
    assert fmt_bytes(1024**3) == "1 GB"
    assert fmt_bytes(1.5 * 1024**3) == "1,5 GB"
