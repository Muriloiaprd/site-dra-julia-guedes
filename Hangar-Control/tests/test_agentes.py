"""Aba Agentes: modelo de criação, leitura de arquivos escritos à mão, gravação segura e cópia ao apagar."""

import pytest

from hangar import agentes as ag

PAUTA = {
    "nome": "editor-de-pauta", "descricao": "Monta a pauta da semana. Use quando eu pedir a pauta.",
    "tools": ["Read", "Write", "Edit", "WebSearch", "WebFetch"], "modelo": "sonnet",
    "o_que_faz": "Monta a pauta.", "passos": ["Pesquisar.", "Escrever."],
}


def test_modelo_gera_o_arquivo_certo_e_le_de_volta_igual(tmp_path):
    texto = ag.gerar(ag.validar(PAUTA))
    assert texto.startswith("---\nname: editor-de-pauta\ndescription: Monta a pauta da semana. Use quando eu pedir a pauta.\n"
                            "tools: Read, Write, Edit, WebSearch, WebFetch\nmodel: sonnet\n---\n## O que faz\n")
    assert "## Passo a passo\n\n1. Pesquisar.\n2. Escrever.\n" in texto
    destino = ag.salvar(tmp_path, PAUTA)
    assert destino == tmp_path / ".claude" / "agents" / "editor-de-pauta.md"
    lido = ag.listar(tmp_path)[0]
    assert (lido["nome"], lido["tools"], lido["modelo"], lido["o_que_faz"], lido["passos"], lido["erro"]) == (
        "editor-de-pauta", PAUTA["tools"], "sonnet", "Monta a pauta.", ["Pesquisar.", "Escrever."], None)


def test_tools_sem_repetir_e_tool_digitada_valida():
    d = ag.validar({**PAUTA, "tools": ["Read", "Read", " mcp__docs__busca ", ""]})
    assert d["tools"] == ["Read", "mcp__docs__busca"]
    with pytest.raises(ag.ErroAgente):
        ag.validar({**PAUTA, "tools": ["Read; rm -rf"]})
    assert "tools:" not in ag.gerar(ag.validar({**PAUTA, "tools": []}))  # sem tools = todas


@pytest.mark.parametrize("nome", ["", "Editor", "../fora", "a b", "-x", "x:y", "a" * 70])
def test_nome_invalido_recusado(nome):
    with pytest.raises(ag.ErroAgente):
        ag.validar({**PAUTA, "nome": nome})


def test_le_agente_escrito_a_mao_e_mantem_campos_extras(tmp_path):
    pasta = tmp_path / ".claude" / "agents"
    pasta.mkdir(parents=True)
    (pasta / "meu.md").write_text("---\nname: meu\ndescription: faz algo\ntools:\n  - Read\n  - Bash\ncolor: blue\n---\nTexto livre.\n",
                                  encoding="utf-8")
    (pasta / "quebrado.md").write_text("sem cabeçalho", encoding="utf-8")
    lidos = {a["arquivo"]: a for a in ag.listar(tmp_path)}
    meu = lidos["meu.md"]
    assert meu["tools"] == ["Read", "Bash"] and meu["o_que_faz"] == "Texto livre." and meu["passos"] == []
    assert meu["extras"] == {"color": "blue"}
    assert lidos["quebrado.md"]["erro"]
    ag.salvar(tmp_path, {**PAUTA, "nome": "meu"}, arquivo_antigo="meu.md", mtime_esperado=meu["mtime"])
    texto = (pasta / "meu.md").read_text(encoding="utf-8")
    assert "color: blue" in texto and "## Passo a passo" in texto


def test_recusa_conflito_duplicado_e_fora_da_pasta(tmp_path):
    ag.salvar(tmp_path, PAUTA)
    with pytest.raises(ag.ErroAgente, match="Já existe"):
        ag.salvar(tmp_path, PAUTA)
    with pytest.raises(ag.ErroAgente, match="alterado fora"):
        ag.salvar(tmp_path, PAUTA, arquivo_antigo="editor-de-pauta.md", mtime_esperado=1)
    assert ag.localizar(tmp_path, "../../segredo.md") is None
    assert ag.localizar(tmp_path, "editor-de-pauta.txt") is None


def test_renomear_e_apagar_guardam_copia(tmp_path):
    lixo = tmp_path / "lixo"
    ag.salvar(tmp_path, PAUTA)
    a = ag.listar(tmp_path)[0]
    ag.salvar(tmp_path, {**PAUTA, "nome": "pauta"}, arquivo_antigo=a["arquivo"], mtime_esperado=a["mtime"], pasta_lixo=lixo)
    assert [x["arquivo"] for x in ag.listar(tmp_path)] == ["pauta.md"]
    copia = ag.apagar(tmp_path, "pauta.md", lixo)
    assert ag.listar(tmp_path) == [] and copia.exists() and len(list(lixo.iterdir())) == 2


def test_telas_da_aba_agentes(cliente, app, tmp_path):
    ag.salvar(tmp_path, PAUTA)  # HANGAR_RAIZ do teste = tmp_path, então é "Todos os projetos"
    assert "editor-de-pauta" in cliente.get("/central/agentes").get_data(as_text=True)
    assert "editor-de-pauta" in cliente.get("/central/agentes/todos").get_data(as_text=True)
    html = cliente.get("/central/agentes/todos/ver", query_string={"arquivo": "editor-de-pauta.md"}).get_data(as_text=True)
    assert "Monta a pauta." in html and "WebSearch" in html
    assert cliente.get("/central/agentes/todos/ver", query_string={"arquivo": "../x.md"}).status_code == 404
    assert cliente.get("/central/agentes/nao-existe").status_code == 404


def test_criar_editar_e_apagar_pela_tela(cliente, app, tmp_path):
    form = {"nome": "editor-de-pauta", "descricao": PAUTA["descricao"], "tools": PAUTA["tools"], "modelo": "sonnet",
            "o_que_faz": "Monta a pauta.", "passos": "Pesquisar.\nEscrever.", "onde": "todos"}
    r = cliente.post("/central/agentes/todos/novo", data=form)
    assert r.status_code == 302
    arquivo = tmp_path / ".claude" / "agents" / "editor-de-pauta.md"
    assert "tools: Read, Write, Edit, WebSearch, WebFetch" in arquivo.read_text(encoding="utf-8")
    # nome repetido volta com erro
    assert "Já existe" in cliente.post("/central/agentes/todos/novo", data=form).get_data(as_text=True)
    # editar com o mtime certo
    mtime = arquivo.stat().st_mtime_ns
    r = cliente.post("/central/agentes/todos/editar", data={**form, "arquivo": "editor-de-pauta.md", "mtime": str(mtime),
                                                             "modelo": "haiku"})
    assert r.status_code == 302 and "model: haiku" in arquivo.read_text(encoding="utf-8")
    # editar com mtime velho é recusado
    assert "alterado fora" in cliente.post("/central/agentes/todos/editar", data={
        **form, "arquivo": "editor-de-pauta.md", "mtime": str(mtime)}).get_data(as_text=True)
    # apagar exige o nome
    cliente.post("/central/agentes/todos/apagar", data={"arquivo": "editor-de-pauta.md", "confirmacao": "errado"})
    assert arquivo.exists()
    cliente.post("/central/agentes/todos/apagar", data={"arquivo": "editor-de-pauta.md", "confirmacao": "editor-de-pauta"})
    assert not arquivo.exists()
    assert any((tmp_path / "agentes-apagados").iterdir())


def test_previa_e_novo_com_modelo_pronto(cliente):
    r = cliente.post("/central/agentes/previa", json={**PAUTA, "passos": "Pesquisar.\nEscrever."}).get_json()
    assert r["ok"] and r["texto"].startswith("---\nname: editor-de-pauta\n")
    assert cliente.post("/central/agentes/previa", json={**PAUTA, "nome": "X Y"}).get_json()["ok"] is False
    html = cliente.get("/central/agentes/todos/novo", query_string={"modelo": "revisor-de-codigo"}).get_data(as_text=True)
    assert 'value="revisor-de-codigo"' in html
