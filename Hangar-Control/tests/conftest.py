import os

# não criar o app de uso diário (que abre dados/hangar.db) ao importar o pacote nos testes
os.environ["HANGAR_SEM_APP"] = "1"

import pytest  # noqa: E402

from hangar import criar_app, db  # noqa: E402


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
