"""Servidor de desenvolvimento (recarrega sozinho). Uso diário: servir.py."""

import os

from hangar import app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORTA", "5056")), debug=True)
