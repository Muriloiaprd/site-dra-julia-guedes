import pytest

from hangar import neon
from hangar import repositorio as repo

MB = 1024 * 1024
GB = 1024 * MB

# respostas no formato real da API v2 do Neon (valores conferidos em 2026-11-29)
PROJETOS = {
    "wispy-mountain-04630520": {
        "id": "wispy-mountain-04630520", "name": "Kactus", "region_id": "aws-sa-east-1", "pg_version": 17,
        "branch_logical_size_limit_bytes": GB, "quota_reset_at": "2026-12-01T00:00:00Z",
    },
    "curly-violet-87141553": {
        "id": "curly-violet-87141553", "name": "Gestao-Financeira", "region_id": "aws-sa-east-1", "pg_version": 18,
        "branch_logical_size_limit_bytes": GB, "quota_reset_at": "2026-12-01T00:00:00Z",
    },
}
BRANCHES = {
    "wispy-mountain-04630520": [
        {"name": "main", "default": True, "current_state": "ready", "logical_size": 168869888,
         "compute_time_seconds": 175839, "data_transfer_bytes": 250080053},
        {"name": "test", "default": False, "current_state": "archived", "logical_size": 189128704,
         "compute_time_seconds": 230, "data_transfer_bytes": 2761057},
    ],
    "curly-violet-87141553": [
        {"name": "main", "default": True, "current_state": "ready", "logical_size": 32800768,
         "compute_time_seconds": 4360, "data_transfer_bytes": 661489},
    ],
}


class NeonFalso(neon.ClienteNeon):
    def __init__(self, exigir_org=False, recusar=False):
        super().__init__(chave="chave-falsa")
        self.exigir_org = exigir_org
        self.recusar = recusar
        self.chamadas = []

    def _get(self, caminho, params=None):
        self.chamadas.append((caminho, params))
        if self.recusar:
            raise neon.ErroNeon("A chave do Neon foi recusada (401). Confira a NEON_API_KEY.")
        if caminho == "/projects":
            if self.exigir_org and not (params or {}).get("org_id"):
                raise neon.ErroNeon('Neon respondeu 400: {"message":"org_id is required"}')
            return {"projects": list(PROJETOS.values())}
        if caminho == "/users/me/organizations":
            return {"organizations": [{"id": "org-1"}]}
        pid = caminho.split("/")[2]
        if caminho.endswith("/branches"):
            return {"branches": BRANCHES[pid]}
        return {"project": PROJETOS[pid]}


def test_ler_neon_junta_os_numeros():
    d = neon.ler_neon(NeonFalso(), "wispy-mountain-04630520")
    assert d["armazenamento"] == 168869888  # só a branch principal conta para o limite
    assert d["limite_armazenamento"] == GB
    assert d["transferencia"] == 250080053 + 2761057
    assert d["computacao_h"] == round((175839 + 230) / 3600, 1)
    assert [b["nome"] for b in d["branches"]] == ["main", "test"]


def test_listar_projetos_com_chave_pessoal_pede_org():
    c = NeonFalso(exigir_org=True)
    assert len(c.listar_projetos()) == 2
    assert ("/projects", {"limit": 400, "org_id": "org-1"}) in c.chamadas


def test_sem_chave_nao_chama_nada(con):
    assert neon.coletar_neon(con, neon.ClienteNeon(chave="")) == "sem NEON_API_KEY no .env"
    with pytest.raises(neon.ErroNeon):
        neon.ClienteNeon(chave="")._get("/projects")


def test_coleta_liga_sozinho_por_nome_e_pasta_e_mede(con):
    repo.criar_projeto(con, "Kactus")
    repo.criar_projeto(con, "Mago das Finanças", pasta=r"C:\Cloude Code\Gestao-Financeira")
    repo.criar_projeto(con, "Sem banco")
    texto = neon.coletar_neon(con, NeonFalso())
    assert texto == "2 de 2 bancos medidos; ligados sozinhos: Kactus, Mago das Finanças"
    k = repo.obter(con, "kactus")
    assert [r["nome"] for r in k["recursos"]] == ["Armazenamento", "Transferência no mês", "Computação no mês"]
    assert k["recursos"][0]["pct"] == pytest.approx(168869888 / GB * 100)
    assert k["raio"] > 8  # o banco define o tamanho do planeta
    assert k["neon"]["nome"] == "Kactus" and k["neon"]["extras_qtd"] == 1 and k["neon"]["renova"]
    assert repo.obter(con, "sem-banco")["neon"] is None


def test_historico_e_cruzamento_de_80(con):
    repo.criar_projeto(con, "Kactus")
    c = NeonFalso()
    neon.coletar_neon(con, c)
    assert repo.obter(con, "kactus")["recursos_detalhe"][0]["historico"] == ""  # uma medição só
    BRANCHES["wispy-mountain-04630520"][0]["logical_size"] = int(0.85 * GB)
    try:
        neon.coletar_neon(con, c)
    finally:
        BRANCHES["wispy-mountain-04630520"][0]["logical_size"] = 168869888
    k = repo.obter(con, "kactus")
    assert k["recursos_detalhe"][0]["historico"]  # duas medições: já tem linha
    assert any(a["nivel"] == "atencao" and "Armazenamento" in a["texto"] for a in k["alertas"])
    assert any("Armazenamento passou de 80%" in e["texto"] for e in k["registro"])


def test_erro_do_neon_fica_anotado_sem_derrubar(con):
    repo.criar_projeto(con, "Kactus")
    neon.vincular(con, con.execute("SELECT id FROM projetos").fetchone()["id"], "wispy-mountain-04630520")

    class Meio(NeonFalso):
        def projeto(self, projeto_id):
            raise neon.ErroNeon("Sem conexão com o Neon: teste")

    assert neon.coletar_neon(con, Meio()) == "0 de 1 bancos medidos"
    assert "Sem conexão" in repo.obter(con, "kactus")["neon"]["erro"]


def test_desvincular_apaga_os_aneis_do_neon(con):
    repo.criar_projeto(con, "Kactus")
    neon.coletar_neon(con, NeonFalso())
    pid = con.execute("SELECT id FROM projetos").fetchone()["id"]
    neon.vincular(con, pid, None)
    k = repo.obter(con, "kactus")
    assert k["neon"] is None and k["recursos"] == []


def test_tela_editar_lista_e_liga_o_neon(cliente, monkeypatch):
    monkeypatch.setattr(neon, "ClienteNeon", lambda *a, **k: NeonFalso())
    html = cliente.get("/central/planeta/site-dra-julia/editar").get_data(as_text=True)
    assert "Gestao-Financeira · curly-violet-87141553" in html
    r = cliente.post("/central/planeta/site-dra-julia/editar", data={
        "nome": "Site Dra. Julia", "cor": "#E86FA8", "status": "ativo", "neon_projeto": "curly-violet-87141553",
    }, follow_redirects=True)
    html = r.get_data(as_text=True)
    assert "Banco no Neon" in html and "<b>Gestao-Financeira</b>" in html and "banco no Neon" in html


def test_tela_editar_sem_chave_explica(cliente):
    html = cliente.get("/central/planeta/kactus/editar").get_data(as_text=True)
    assert "NEON_API_KEY" in html


def test_sparkline():
    assert repo.sparkline([50]) == ""
    assert repo.sparkline([0, 100], largura=10, altura=10) == "0.0,10.0 10.0,0.0"


def test_projeto_apagado_no_neon_desliga_sozinho(con):
    repo.criar_projeto(con, "Kactus")
    neon.vincular(con, con.execute("SELECT id FROM projetos").fetchone()["id"], "sumiu-123")

    class SemKactus(NeonFalso):
        def projeto(self, projeto_id):
            if projeto_id == "sumiu-123":
                raise neon.ErroNeon("Projeto não encontrado no Neon (404).")
            return super().projeto(projeto_id)

    # o auto-vínculo não religa porque o planeta já tinha vínculo quando a lista foi lida
    neon.coletar_neon(con, SemKactus())
    k = repo.obter(con, "kactus")
    assert k["neon"] is None
    assert any("não existe mais" in e["texto"] for e in k["registro"])


def test_renova_texto_usa_a_data_do_neon():
    assert neon.renova_texto("2026-12-01T00:00:00Z") == "1 dez"
    assert neon.renova_texto(None) is None


def test_escolher_nenhum_nao_religa_sozinho(con):
    repo.criar_projeto(con, "Kactus")
    neon.coletar_neon(con, NeonFalso())
    pid = con.execute("SELECT id FROM projetos").fetchone()["id"]
    neon.vincular(con, pid, None)
    neon.coletar_neon(con, NeonFalso())
    assert repo.obter(con, "kactus")["neon"] is None
    neon.vincular(con, pid, "wispy-mountain-04630520")  # religar à mão continua funcionando
    neon.coletar_neon(con, NeonFalso())
    assert repo.obter(con, "kactus")["neon"]["nome"] == "Kactus"
