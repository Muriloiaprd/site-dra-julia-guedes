import os

# não criar o app de uso diário (que abre dados/hangar.db) ao importar o pacote nos testes
os.environ["HANGAR_SEM_APP"] = "1"

import pytest  # noqa: E402

from hangar import criar_app, db  # noqa: E402


@pytest.fixture(autouse=True)
def sem_segredos_reais(tmp_path, monkeypatch):
    """Os testes nunca leem o .env de verdade (nem chamam o Neon com a chave dele)."""
    from hangar import segredos

    monkeypatch.setattr(segredos, "ARQUIVO", tmp_path / "sem.env")
    monkeypatch.delenv("NEON_API_KEY", raising=False)


@pytest.fixture()
def app(tmp_path):
    return criar_app({
        "TESTING": True,
        "HANGAR_DB": str(tmp_path / "teste.db"),
        "HANGAR_RAIZ": str(tmp_path),
        "SECRET_KEY": "teste",
        "WTF_CSRF_ENABLED": False,
    })


@pytest.fixture()
def cliente(app):
    return app.test_client()


@pytest.fixture()
def con(tmp_path):
    c = db.conectar(tmp_path / "repo.db")
    yield c
    c.close()
