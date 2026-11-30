from hangar.varredura import detectar_composicao, detectar_composicao_com_fonte, nomes_env, portas, versao_curta


def test_versao_curta():
    assert versao_curta("^7.9.1") == "7"
    assert versao_curta(">=0.115.0") == "0.115"
    assert versao_curta("16.3.0") == "16"
    assert versao_curta("^4") == "4"
    assert versao_curta("") == ""
    assert versao_curta("latest") == ""


def test_monorepo_python_e_js(tmp_path):
    (tmp_path / "apps" / "api").mkdir(parents=True)
    (tmp_path / "apps" / "web").mkdir(parents=True)
    (tmp_path / "apps" / "api" / "pyproject.toml").write_text(
        '[project]\nname="x"\ndependencies=["fastapi>=0.115.0", "uvicorn[standard]>=0.32", "pytest"]\n', encoding="utf-8")
    (tmp_path / "apps" / "web" / "package.json").write_text(
        '{"dependencies": {"next": "14.2.0"}, "devDependencies": {"typescript": "^5"}}', encoding="utf-8")
    (tmp_path / "node_modules" / "lixo").mkdir(parents=True)
    (tmp_path / "node_modules" / "lixo" / "package.json").write_text('{"dependencies": {"vue": "3"}}', encoding="utf-8")
    comp = detectar_composicao(tmp_path)
    assert comp[:2] == [("Next.js", "14"), ("FastAPI", "0.115")]  # framework primeiro
    assert ("Uvicorn", "0.32") in comp and ("TypeScript", "5") in comp
    assert all(n != "Vue" for n, _ in comp)


def test_requirements_e_porta_python(tmp_path):
    (tmp_path / "requirements.txt").write_text("# deps\nFlask==3.0.3\npsycopg2-binary==2.9.9\n-e .\n", encoding="utf-8")
    (tmp_path / "servir.py").write_text("PORTA = 5000\n", encoding="utf-8")
    assert detectar_composicao(tmp_path) == [("Flask", "3"), ("psycopg2", "2")]
    assert portas(tmp_path) == [5000]


def test_site_estatico(tmp_path):
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "estilo.css").write_text("body{}", encoding="utf-8")
    assert detectar_composicao(tmp_path) == [("HTML", ""), ("CSS", "")]


def test_env_so_nomes(tmp_path):
    (tmp_path / ".env").write_text("A=1\nexport B_2=dois\n# C=3\n  D = x\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("A=\nE=\n", encoding="utf-8")
    assert nomes_env(tmp_path) == ["A", "B_2", "D", "E"]


def test_pasta_inexistente(tmp_path):
    assert detectar_composicao(tmp_path / "nao") == []
    assert nomes_env(tmp_path / "nao") == []
    assert portas(tmp_path / "nao") == []


def test_composicao_guarda_o_arquivo_onde_achou(tmp_path):
    (tmp_path / "apps" / "web").mkdir(parents=True)
    (tmp_path / "apps" / "web" / "package.json").write_text('{"dependencies": {"react": "^18.2.0"}}', encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("flask>=3.0\n", encoding="utf-8")
    assert detectar_composicao_com_fonte(tmp_path) == [("React", "18", "apps/web/package.json"),
                                                        ("Flask", "3", "requirements.txt")]
