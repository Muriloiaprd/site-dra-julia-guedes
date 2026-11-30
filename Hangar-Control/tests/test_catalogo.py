"""Catálogo da ficha: peças por área, outras opções, grupos do .env e textos claros."""

from hangar import catalogo


def test_agrupa_por_area_na_ordem_e_desconhecida_vai_para_outras():
    grupos = catalogo.agrupar([
        {"nome": "Neon Postgres", "versao": ""}, {"nome": "React", "versao": "18"},
        {"nome": "Flask", "versao": "3"}, {"nome": "Coisa Nova", "versao": "1"},
    ])
    assert [g["area"] for g in grupos] == ["tela", "servidor", "banco", "outras"]
    react = grupos[0]["itens"][0]
    assert react["faz"] == "monta as telas em componentes" and react["versao"] == "18"
    assert react["sobre"] and react["uso"]
    assert grupos[-1]["itens"][0]["faz"] == ""


def test_outras_opcoes_nao_repete_o_que_ja_usa_e_hospedagem_so_sem_internet():
    grupos = catalogo.agrupar([{"nome": "Flask", "versao": "3"}, {"nome": "SQLite", "versao": ""}])
    opcoes = catalogo.outras_opcoes(grupos, sem_internet=False)
    nomes = {o["nome"] for g in opcoes for o in g["opcoes"]}
    assert "Flask" not in nomes and "SQLite" not in nomes and "FastAPI" in nomes
    assert all(g["area"] != "hospedagem" for g in opcoes)
    site = catalogo.outras_opcoes(catalogo.agrupar([{"nome": "HTML", "versao": ""}]), sem_internet=True)
    assert site[-1]["area"] == "hospedagem" and site[-1]["opcoes"][0]["nome"] == "GitHub Pages"


def test_env_em_grupos_pela_primeira_regra():
    grupos = catalogo.agrupar_env(["DATABASE_URL", "JWT_SECRET_KEY", "VERCEL_TOKEN", "GEMINI_MODEL", "LOG_LEVEL"])
    por_grupo = {g["grupo"]: g["nomes"] for g in grupos}
    assert por_grupo == {"banco": ["DATABASE_URL"], "ia": ["GEMINI_MODEL"], "servicos": ["VERCEL_TOKEN"],
                         "seguranca": ["JWT_SECRET_KEY"], "ajustes": ["LOG_LEVEL"]}
    assert [g["grupo"] for g in grupos] == ["banco", "ia", "servicos", "seguranca", "ajustes"]


def test_textos_claros_de_recurso_e_evento():
    assert catalogo.recurso_claro("Armazenamento")[0] == "Espaço do banco"
    assert catalogo.recurso_claro("Créditos")[0] == "Créditos"
    assert catalogo.evento_claro("commit", "commit: feat: x") == ("Commit", "feat: x")
    assert catalogo.evento_claro("alerta", "resolvido: caiu") == ("Alerta resolvido", "caiu")
    assert catalogo.evento_claro("cadastro", "planeta registrado no Hangar") == ("Cadastro", "planeta registrado no Hangar")


def test_toda_peca_e_toda_opcao_tem_descricao_para_o_pop_up():
    nomes = list(catalogo.PECAS) + [n.lower() for lista in catalogo.OPCOES.values() for n, _ in lista]
    nomes += [n.lower() for n, _ in catalogo.OPCOES_HOSPEDAGEM]
    faltam = [n for n in nomes if not all(catalogo.descricao(n))]
    assert faltam == []
    assert catalogo.descricao("coisa desconhecida") == ("", "")
