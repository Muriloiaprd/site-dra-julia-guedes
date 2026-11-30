from datetime import datetime

import pytest

from hangar import repositorio as repo


def test_slug_unico_e_sem_acento(con):
    assert repo.criar_projeto(con, "Mago das Finanças") == "mago-das-financas"
    assert repo.criar_projeto(con, "Mago das Finanças") == "mago-das-financas-2"


def test_cor_sugerida_pula_as_usadas(con):
    repo.criar_projeto(con, "A", repo.CORES[0])
    assert repo.proxima_cor(con) == repo.CORES[1]


def test_validacoes(con):
    with pytest.raises(repo.ErroCadastro):
        repo.criar_projeto(con, "")
    with pytest.raises(repo.ErroCadastro):
        repo.criar_projeto(con, "X", "vermelho")


def test_atualizar_so_anota_o_que_mudou(con):
    repo.criar_projeto(con, "A")
    assert repo.atualizar_projeto(con, "a", {"nome": "A"}) == []
    assert repo.atualizar_projeto(con, "a", {"status": "pausado"}) == ["status"]
    textos = [e["texto"] for e in repo.obter(con, "a")["registro"]]
    assert "status: ativo → pausado" in textos
    assert repo.obter(con, "a")["estado"] == "pausado"


def test_rotas_mantem_estado_da_url_que_continua(con):
    repo.criar_projeto(con, "A")
    repo.definir_rotas(con, "a", [{"nome": "P", "url": "https://a.com", "tipo": "producao", "monitorar": True}])
    with con:
        con.execute("UPDATE rotas SET ok = 0, falhas_seguidas = 2")
    repo.definir_rotas(con, "a", [{"nome": "Produção", "url": "https://a.com", "tipo": "producao", "monitorar": True},
                                  {"nome": "Novo", "url": "https://b.com", "tipo": "producao", "monitorar": True}])
    rotas = repo.obter(con, "a")["rotas_edicao"]
    assert rotas[0]["ok"] == 0 and rotas[0]["nome"] == "Produção"
    assert rotas[1]["ok"] is None


def test_composicao_manual_nao_apaga_detectada(con):
    repo.criar_projeto(con, "A")
    pid = con.execute("SELECT id FROM projetos").fetchone()["id"]
    with con:
        con.execute(
            "INSERT INTO composicao (projeto_id, nome, versao, origem) VALUES (?, 'Flask', '3.0', 'detectada')", (pid,)
        )
    repo.definir_composicao(con, "a", ["flask", "SQLite", "SQLite"])
    assert repo.obter(con, "a")["composicao"] == ["Flask 3.0", "SQLite"]


def test_recursos_em_gb_viram_bytes(con):
    repo.criar_projeto(con, "A")
    repo.definir_recursos_manuais(con, "a", [
        {"nome": "Armazenamento", "usado": "0,25", "limite": "1", "unidade": "GB"},
        {"nome": "Horas", "usado": "10", "limite": "100", "unidade": "h"},
    ])
    rec = repo.obter(con, "a")["recursos"]
    assert rec[0]["unidade"] == "B" and rec[0]["pct"] == 25
    assert rec[1]["unidade"] == "h" and rec[1]["pct"] == 10
    with pytest.raises(repo.ErroCadastro):
        repo.definir_recursos_manuais(con, "a", [{"nome": "X", "usado": "abc"}])


def test_quando_relativo():
    ref = datetime(2026, 11, 29, 22, 0)
    assert repo.quando_relativo("2026-11-29T18:02:00", ref) == "hoje 18:02"
    assert repo.quando_relativo("2026-11-28T09:15:00", ref) == "ontem 09:15"
    assert repo.quando_relativo("2026-10-03T10:00:00", ref) == "3 out"
    assert repo.quando_relativo("2025-10-03T10:00:00", ref) == "3 out 2025"


def test_varredura_detecta_e_registra(con, tmp_path):
    pasta = tmp_path / "app"
    pasta.mkdir()
    (pasta / "package.json").write_text('{"dependencies": {"next": "^16.1.0", "react": "19.0.0"}, '
                                        '"scripts": {"dev": "next dev -p 3005"}}', encoding="utf-8")
    (pasta / ".env").write_text("DATABASE_URL=postgres://segredo\nAUTH_SECRET=nao-mostrar\n", encoding="utf-8")
    repo.criar_projeto(con, "App", pasta=str(pasta))
    repo.definir_composicao(con, "app", ["Next.js 16", "Neon"])  # como vem do Novo planeta
    mudou = repo.aplicar_varredura(con, "app")
    p = repo.obter(con, "app")
    assert p["composicao"] == ["Next.js 16", "React 19", "Neon"]
    assert p["env_nomes"] == ["DATABASE_URL", "AUTH_SECRET"]
    assert p["portas"] == [3005]
    assert "segredo" not in str(p) and "nao-mostrar" not in str(p)
    assert mudou["saiu"] == []
    # uma peça nova entra e vai para o registro de voo
    (pasta / "package.json").write_text('{"dependencies": {"next": "^16.1.0", "react": "19.0.0", '
                                        '"tailwindcss": "^4"}}', encoding="utf-8")
    mudou = repo.aplicar_varredura(con, "app")
    assert mudou["entrou"] == ["Tailwind 4"]
    assert any("composição mudou: +Tailwind 4" in e["texto"] for e in repo.obter(con, "app")["registro"])


def test_varredura_sem_pasta(con):
    repo.criar_projeto(con, "Sem pasta")
    assert repo.aplicar_varredura(con, "sem-pasta") is None
