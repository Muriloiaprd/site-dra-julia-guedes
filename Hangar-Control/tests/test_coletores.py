import subprocess
from datetime import datetime, timedelta

import pytest

from hangar import agenda, coletores
from hangar import repositorio as repo


def _git(pasta, *args, data=None):
    env = None
    if data:
        import os

        env = {**os.environ, "GIT_AUTHOR_DATE": data, "GIT_COMMITTER_DATE": data}
    subprocess.run(["git", "-C", str(pasta), *args], check=True, capture_output=True, env=env)


@pytest.fixture()
def repo_git(tmp_path):
    raiz = tmp_path / "mono"
    proj = raiz / "app"
    outro = raiz / "outro"
    proj.mkdir(parents=True)
    outro.mkdir()
    _git(raiz, "init", "-q")
    _git(raiz, "config", "user.email", "teste@exemplo.com")
    _git(raiz, "config", "user.name", "Teste")
    antigo = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
    (proj / "a.txt").write_text("1")
    _git(raiz, "add", ".")
    _git(raiz, "commit", "-q", "-m", "primeiro commit do app", data=antigo)
    (outro / "b.txt").write_text("1")
    _git(raiz, "add", ".")
    _git(raiz, "commit", "-q", "-m", "commit de outro projeto")
    return raiz, proj


def test_ler_git_so_conta_a_pasta_do_projeto(repo_git):
    raiz, proj = repo_git
    dados = coletores.ler_git(str(proj))
    assert dados["commits_7d"] == 0  # o commit desta semana foi em outra pasta
    assert [c["assunto"] for c in dados["recentes"]] == ["primeiro commit do app"]
    (proj / "novo.txt").write_text("x")
    assert coletores.ler_git(str(proj))["pendentes"] == 1


def test_pasta_fora_do_git(tmp_path):
    assert coletores.ler_git(str(tmp_path)) is None
    assert coletores.ler_git("") is None


def test_aplicar_git_registra_commits_novos_uma_vez(con, repo_git):
    raiz, proj = repo_git
    repo.criar_projeto(con, "App", pasta=str(proj))
    pid = con.execute("SELECT id FROM projetos").fetchone()["id"]
    assert coletores.aplicar_git(con, pid, coletores.ler_git(str(proj))) == 1
    p = repo.obter(con, "app")
    assert p["dias_sem_commit"] == 20 and p["estado"] == "local"
    # sem commit novo, nada entra de novo
    assert coletores.aplicar_git(con, pid, coletores.ler_git(str(proj))) == 0
    (proj / "c.txt").write_text("1")
    _git(raiz, "add", ".")
    _git(raiz, "commit", "-q", "-m", "segundo commit do app")
    assert coletores.aplicar_git(con, pid, coletores.ler_git(str(proj))) == 1
    p = repo.obter(con, "app")
    assert p["commits_7d"] == 1 and p["dias_sem_commit"] == 0 and p["velocidade"] > 0
    commits = [e["texto"] for e in p["registro"] if e["tipo"] == "commit"]
    assert commits == ["commit: segundo commit do app", "commit: primeiro commit do app"]


def test_projeto_sem_commit_ha_muito_tempo_fica_parado(con, repo_git):
    raiz, proj = repo_git
    repo.criar_projeto(con, "App", pasta=str(proj))
    pid = con.execute("SELECT id FROM projetos").fetchone()["id"]
    coletores.aplicar_git(con, pid, coletores.ler_git(str(proj)), ref=datetime.now() + timedelta(days=20))
    p = repo.obter(con, "app")
    assert p["estado"] == "parado 40d"
    assert any("sem commit há 40 dias" in a["texto"] for a in p["alertas"])


def _rota(con, tipo="producao"):
    repo.criar_projeto(con, "App")
    repo.definir_rotas(con, "app", [{"nome": "Produção", "url": "https://app.exemplo", "tipo": tipo, "monitorar": True}])


def _rodar(con, respostas):
    for r in respostas:
        coletores.coletar_rotas(con, checar=lambda url, r=r: (r, 42 if r else None))


def test_producao_so_cai_depois_de_duas_falhas_e_volta(con):
    _rota(con)
    _rodar(con, [True])
    assert repo.obter(con, "app")["estado"] == "no ar"
    _rodar(con, [False])
    assert repo.obter(con, "app")["estado"] == "no ar"  # uma falha só ainda não é queda
    _rodar(con, [False])
    p = repo.obter(con, "app")
    assert p["estado"] == "caiu" and p["halo"] == "critico"
    _rodar(con, [True])
    p = repo.obter(con, "app")
    assert p["estado"] == "no ar"
    textos = [e["texto"] for e in p["registro"] if e["tipo"] == "rota"]
    assert textos == ["Produção voltou", "Produção caiu"]
    assert p["rotas_edicao"][0]["ms"] == 42


def test_servico_do_pc_desliga_na_hora_sem_alerta(con):
    _rota(con, tipo="iphone")
    _rodar(con, [True, False])
    p = repo.obter(con, "app")
    assert p["estado"] == "desligado" and p["alertas"] == []
    assert [e["texto"] for e in p["registro"] if e["tipo"] == "rota"] == ["Produção desligou"]


def test_checar_url_com_servidor_local():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class H(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(404 if self.path == "/nao" else 200)
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        assert coletores.checar_url(base + "/")[0] is True
        assert coletores.checar_url(base + "/nao")[0] is True  # 404 é servidor no ar
    finally:
        srv.shutdown()
    assert coletores.checar_url("http://127.0.0.1:1/", timeout=1) == (False, None)


def test_agenda_vencidas_e_rodar(con):
    assert set(agenda.vencidas(con)) == {"rotas", "git", "varredura", "neon", "backup"}
    ok, detalhe = agenda.rodar(con, "rotas")
    assert ok and detalhe == "nenhuma rota monitorada"
    assert "rotas" not in agenda.vencidas(con)
    assert "rotas" in agenda.vencidas(con, ref=datetime.now() + timedelta(minutes=6))
    assert agenda.ultima_coleta(con) is not None


def test_agenda_erro_nao_derruba(con, monkeypatch):
    monkeypatch.setattr(coletores, "coletar_git", lambda con: 1 / 0)
    ok, detalhe = agenda.rodar(con, "git")
    assert not ok and detalhe.startswith("erro:")


def test_registro_geral_agrupa_por_dia(con):
    repo.criar_projeto(con, "A")
    pid = con.execute("SELECT id FROM projetos").fetchone()["id"]
    with con:
        repo.registrar_evento(con, pid, "commit", "ontem", (datetime.now() - timedelta(days=1)).isoformat())
    dias = repo.registro_geral(con)
    assert [d["rotulo"] for d in dias] == ["Hoje", "Ontem"]
    assert dias[0]["itens"][0]["nome"] == "A"


def test_sem_chave_do_neon_confere_de_novo_em_um_minuto(con):
    agenda.rodar(con, "neon")  # sem chave nos testes
    assert "neon" not in agenda.vencidas(con)
    assert "neon" in agenda.vencidas(con, ref=datetime.now() + timedelta(seconds=61))
