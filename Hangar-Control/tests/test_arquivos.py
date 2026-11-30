"""Aba Arquivos: só documentos, nada de dependências nem .env, e nunca fora da pasta do projeto."""

from hangar import arquivos


def _projeto(tmp_path):
    raiz = tmp_path / "proj"
    (raiz / "docs").mkdir(parents=True)
    (raiz / "node_modules" / "lib").mkdir(parents=True)
    (raiz / ".git").mkdir()
    (raiz / "README.md").write_text("# Meu projeto\n\nVeja [o plano](docs/PLANO.md).", encoding="utf-8")
    (raiz / "docs" / "PLANO.md").write_text("# Plano\n\n| a | b |\n|---|---|\n| 1 | 2 |", encoding="utf-8")
    (raiz / "docs" / "notas.txt").write_text("texto <b>solto</b>", encoding="utf-8")
    (raiz / "node_modules" / "lib" / "README.md").write_text("não entra", encoding="utf-8")
    (raiz / ".git" / "HEAD.md").write_text("não entra", encoding="utf-8")
    (raiz / ".env").write_text("SEGREDO=1", encoding="utf-8")
    (raiz / ".env.md").write_text("não entra", encoding="utf-8")
    (raiz / "app.py").write_text("print(1)", encoding="utf-8")
    return raiz


def test_lista_so_documentos_e_agrupa_com_readme_primeiro(tmp_path):
    raiz = _projeto(tmp_path)
    caminhos = [i["caminho"] for i in arquivos.listar(raiz)]
    assert sorted(caminhos) == ["README.md", "docs/PLANO.md", "docs/notas.txt"]
    grupos = arquivos.agrupar(arquivos.listar(raiz))
    assert [g["pasta"] for g in grupos] == ["", "docs"]


def test_abrir_recusa_fora_da_pasta_env_codigo_e_dependencias(tmp_path):
    raiz = _projeto(tmp_path)
    (tmp_path / "fora.md").write_text("x", encoding="utf-8")
    assert arquivos.abrir(raiz, "docs/PLANO.md") is not None
    for ruim in ["../fora.md", "..\\fora.md", ".env", ".env.md", "app.py", "node_modules/lib/README.md", ".git/HEAD.md", "", "nao.md"]:
        assert arquivos.abrir(raiz, ruim) is None, ruim


def test_renderiza_markdown_seguro_e_link_interno(tmp_path):
    html = arquivos.renderizar("Oi <script>x</script> [plano](docs/PLANO.md) [fora](../../x.md) [js](javascript:alert(1))",
                               "README.md", "/central/arquivos/p/ver")
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert 'href="/central/arquivos/p/ver?caminho=docs/PLANO.md"' in html
    assert "../../x.md" not in html and "javascript:" not in html
    assert "<table>" in arquivos.renderizar("| a | b |\n|---|---|\n| 1 | 2 |", "docs/A.md", "/v")
    assert arquivos.renderizar("a <b>c</b>", "notas.txt", "/v") == '<pre class="doc-txt">a &lt;b&gt;c&lt;/b&gt;</pre>'


def test_telas_da_aba_arquivos(cliente, app, tmp_path):
    raiz = _projeto(tmp_path)
    with app.app_context():
        from hangar import conexao
        conexao().execute("UPDATE projetos SET pasta = ? WHERE slug = 'kactus'", (str(raiz),))
        conexao().commit()
    assert "Kactus" in cliente.get("/central/arquivos").get_data(as_text=True)
    lista = cliente.get("/central/arquivos/kactus").get_data(as_text=True)
    assert "PLANO.md" in lista and "notas.txt" in lista and ".env" not in lista
    doc = cliente.get("/central/arquivos/kactus/ver", query_string={"caminho": "docs/PLANO.md"}).get_data(as_text=True)
    assert "<h1>Plano</h1>" in doc and "<table>" in doc
    assert cliente.get("/central/arquivos/kactus/ver", query_string={"caminho": "../fora.md"}).status_code == 404
    assert cliente.get("/central/arquivos/kactus/ver", query_string={"caminho": ".env"}).status_code == 404
    assert cliente.get("/central/arquivos/nao-existe").status_code == 404
