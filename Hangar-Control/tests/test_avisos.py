import base64
from datetime import datetime

import pytest

from hangar import avisos, segredos
from hangar import repositorio as repo

INSCRICAO = {"endpoint": "https://web.push.apple.com/abc", "keys": {"p256dh": "chave-p", "auth": "chave-a"}}


@pytest.fixture()
def enviados(monkeypatch):
    lista = []
    monkeypatch.setattr(avisos, "_webpush", lambda **kw: lista.append(kw))
    return lista


def test_gera_chaves_uma_vez_e_guarda_no_env():
    segredos.ARQUIVO.write_text("NEON_API_KEY=x\n", encoding="utf-8")
    privada, publica = avisos.garantir_chaves()
    assert len(base64.urlsafe_b64decode(publica + "==")) == 65  # ponto P-256 não comprimido
    assert len(base64.urlsafe_b64decode(privada + "==")) == 32
    texto = segredos.ARQUIVO.read_text(encoding="utf-8")
    assert "NEON_API_KEY=x" in texto and f"VAPID_PUBLIC_KEY={publica}" in texto
    assert avisos.garantir_chaves() == (privada, publica)  # não troca depois


def test_inscricao_invalida(con):
    with pytest.raises(repo.ErroCadastro):
        avisos.inscrever(con, {"endpoint": "http://x", "keys": {}})


def test_sem_aparelho_nao_envia_nem_gera_chave(con, enviados):
    assert avisos.enviar(con, "t", "c") == 0
    assert enviados == [] and not segredos.ARQUIVO.exists()


def test_alerta_novo_vira_push_uma_vez(con, enviados):
    avisos.inscrever(con, INSCRICAO, "iPhone")
    repo.criar_projeto(con, "Site")
    repo.definir_rotas(con, "site", [{"nome": "Produção", "url": "https://s.exemplo", "tipo": "producao", "monitorar": True}])
    with con:
        con.execute("UPDATE rotas SET ok = 0")
    novos = repo.sincronizar_alertas(con)
    assert avisos.avisar_alertas(con, novos) == 1
    carga = enviados[0]
    assert '"titulo": "Caiu · Site"' in carga["data"] and "/central/planeta/site" in carga["data"]
    assert carga["vapid_claims"]["sub"].startswith("mailto:")
    assert con.execute("SELECT notificado FROM alertas").fetchone()["notificado"] == 1
    assert avisos.avisar_alertas(con, repo.sincronizar_alertas(con)) == 0  # já avisado


def test_aparelho_que_saiu_e_removido(con, monkeypatch):
    avisos.inscrever(con, INSCRICAO)

    class Resposta:
        status_code = 410

    class Erro(Exception):  # noqa: N818
        response = Resposta()

    def falha(**kw):
        raise Erro("gone")

    monkeypatch.setattr(avisos, "_webpush", falha)
    assert avisos.enviar(con, "t", "c") == 0
    assert con.execute("SELECT count(*) FROM push_inscricoes").fetchone()[0] == 0


def test_resumo_semanal_so_domingo_20h_uma_vez(con, enviados):
    avisos.inscrever(con, INSCRICAO)
    repo.criar_projeto(con, "A")
    domingo = datetime(2026, 12, 6, 20, 30)
    assert not avisos.resumo_vencido(con, datetime(2026, 12, 6, 19, 0))
    assert not avisos.resumo_vencido(con, datetime(2026, 12, 5, 21, 0))
    assert avisos.resumo_vencido(con, domingo)
    assert avisos.enviar_resumo(con, domingo) == 1
    assert not avisos.resumo_vencido(con, domingo)
    assert "Resumo da semana" in enviados[0]["data"] and "nenhum alerta aberto" in enviados[0]["data"]
    repo.gravar_config(con, "push.resumo_semanal", "0")
    assert not avisos.resumo_vencido(con, datetime(2026, 12, 13, 20, 30))


def test_rotas_do_push(cliente, enviados):
    chave = cliente.get("/central/push/chave").get_json()["chave"]
    assert len(chave) > 80
    r = cliente.post("/central/push/inscrever", json={"inscricao": INSCRICAO, "aparelho": "iPhone"})
    assert r.get_json() == {"ok": True}
    assert cliente.post("/central/push/inscrever", json={"inscricao": {}}).status_code == 400
    r = cliente.post("/central/push/teste", follow_redirects=True)
    assert "Teste enviado para 1 aparelho." in r.get_data(as_text=True)
    html = cliente.get("/central/controle").get_data(as_text=True)
    assert "Avisos no iPhone" in html and "1 aparelho recebendo" in html
    cliente.post("/central/push/resumo", data={"resumo_semanal": "0"})
    assert "desligado" in cliente.get("/central/controle").get_data(as_text=True)
    cliente.post("/central/push/cancelar", json={"endpoint": INSCRICAO["endpoint"]})
    assert "0 aparelhos recebendo" in cliente.get("/central/controle").get_data(as_text=True)
