from datetime import datetime, timedelta

import pytest

from hangar import agenda
from hangar import repositorio as repo


def _projeto_com_recurso(con, pct):
    repo.criar_projeto(con, "A")
    repo.definir_recursos_manuais(con, "a", [{"nome": "Horas", "usado": str(pct), "limite": "100", "unidade": "h"}])


def test_regras_padrao_e_salvas(con):
    r = repo.carregar_regras(con)
    assert (r.atencao_pct, r.critico_pct, r.dias_parado, r.falhas_para_cair) == (80, 95, 30, 2)
    r = repo.salvar_regras(con, {"atencao_pct": "70", "critico_pct": "90", "dias_parado": "14", "falhas_para_cair": "3"})
    assert (r.atencao_pct, r.dias_parado, r.falhas_para_cair) == (70, 14, 3)
    assert isinstance(r.dias_parado, int)


@pytest.mark.parametrize("form", [
    {"atencao_pct": "95", "critico_pct": "80", "dias_parado": "30", "falhas_para_cair": "2"},
    {"atencao_pct": "80", "critico_pct": "95", "dias_parado": "0", "falhas_para_cair": "2"},
    {"atencao_pct": "x", "critico_pct": "95", "dias_parado": "30", "falhas_para_cair": "2"},
])
def test_regras_invalidas(con, form):
    with pytest.raises(repo.ErroCadastro):
        repo.salvar_regras(con, form)


def test_regra_muda_o_alerta(con):
    _projeto_com_recurso(con, 75)
    assert repo.obter(con, "a")["alertas"] == []
    repo.salvar_regras(con, {"atencao_pct": "70", "critico_pct": "90", "dias_parado": "30", "falhas_para_cair": "2"})
    assert repo.obter(con, "a")["alertas"][0]["nivel"] == "atencao"


def test_alerta_abre_uma_vez_piora_e_fecha(con):
    _projeto_com_recurso(con, 85)
    novos = repo.sincronizar_alertas(con)
    assert [a["texto"] for a in novos] == ["Horas em 85%"]
    assert repo.sincronizar_alertas(con) == []  # já aberto: não avisa de novo
    repo.definir_recursos_manuais(con, "a", [{"nome": "Horas", "usado": "87", "limite": "100", "unidade": "h"}])
    assert repo.sincronizar_alertas(con) == []  # só mudou o número
    repo.definir_recursos_manuais(con, "a", [{"nome": "Horas", "usado": "97", "limite": "100", "unidade": "h"}])
    piorou = repo.sincronizar_alertas(con)
    assert [a["nivel"] for a in piorou] == ["critico"]  # amarelo -> vermelho avisa de novo
    repo.definir_recursos_manuais(con, "a", [{"nome": "Horas", "usado": "10", "limite": "100", "unidade": "h"}])
    assert repo.sincronizar_alertas(con) == []
    assert repo.alertas_guardados(con, abertos=True) == []
    fechados = repo.alertas_guardados(con, abertos=False)
    assert len(fechados) == 1 and fechados[0]["fechou"]
    textos = [e["texto"] for e in repo.obter(con, "a")["registro"]]
    assert "alerta: Horas em 85%" in textos and "resolvido: Horas em 10%" not in textos
    assert any(t.startswith("resolvido: Horas em 97%") for t in textos)


def test_agenda_sincroniza_alertas_e_chama_o_aviso(con, monkeypatch):
    _projeto_com_recurso(con, 99)
    recebidos = []
    monkeypatch.setattr(agenda, "avisar", lambda con, novos: recebidos.extend(novos))
    agenda.rodar(con, "rotas")
    assert [a["nivel"] for a in recebidos] == ["critico"]


def test_coleta_velha(con):
    assert agenda.coleta_velha(con) is None  # nunca rodou
    agenda.rodar(con, "rotas")
    assert agenda.coleta_velha(con) is None
    assert agenda.coleta_velha(con, ref=datetime.now() + timedelta(minutes=45)) >= 44


def test_falhas_para_cair_vem_da_regra(con):
    from hangar import coletores

    repo.criar_projeto(con, "P")
    repo.definir_rotas(con, "p", [{"nome": "Prod", "url": "https://p.exemplo", "tipo": "producao", "monitorar": True}])
    repo.salvar_regras(con, {"atencao_pct": "80", "critico_pct": "95", "dias_parado": "30", "falhas_para_cair": "1"})
    coletores.coletar_rotas(con, checar=lambda url: (True, 10))
    coletores.coletar_rotas(con, checar=lambda url: (False, None))
    assert repo.obter(con, "p")["estado"] == "caiu"  # com 1 falha já cai


def test_tela_controle(cliente):
    html = cliente.get("/central/controle").get_data(as_text=True)
    assert "Alertas abertos" in html and "Regras" in html and "Coletas automáticas" in html
    r = cliente.post("/central/controle/regras", data={"atencao_pct": "70", "critico_pct": "90", "dias_parado": "20",
                                                       "falhas_para_cair": "2"}, follow_redirects=True)
    assert "Regras salvas." in r.get_data(as_text=True)
    r = cliente.post("/central/coletar/rotas", follow_redirects=True)
    assert "Feito:" in r.get_data(as_text=True)
    assert cliente.post("/central/coletar/inexistente").status_code == 404
