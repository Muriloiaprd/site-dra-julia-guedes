"""Servidor de uso diário do Hangar Control (PC e iPhone pelo Tailscale).

Waitress em 127.0.0.1:5055, sem debugger. O iPhone chega por
`tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central`.
O ProxyFix faz o Flask saber que a requisição original veio por HTTPS.
A agenda de coletas (rotas a cada 5 min, Git e varredura a cada 1 h, Neon a cada
6 h, backup diário, resumo semanal) roda só aqui.

Liga sozinho com o Windows pelo atalho que o `instalar_inicio.bat` cria.
Se já houver um Hangar na porta, este sai quieto (o atalho pode rodar duas vezes).
Log em dados/hangar.log (o pythonw não tem console).

Para desenvolver: `uv run python dev.py` (recarrega sozinho).
"""

import logging
import socket
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from waitress import serve
from werkzeug.middleware.proxy_fix import ProxyFix

from hangar import app
from hangar.agenda import Agenda

PORTA = 5055


def porta_ocupada(porta: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", porta)) == 0


app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

if __name__ == "__main__":
    if porta_ocupada(PORTA):
        sys.exit(0)  # já tem um Hangar rodando
    log = Path(app.config["HANGAR_DB"]).parent / "hangar.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[RotatingFileHandler(log, maxBytes=5 * 1024 * 1024, backupCount=2, encoding="utf-8")],
    )
    Agenda(app.config["HANGAR_DB"]).start()
    serve(app, host="127.0.0.1", port=PORTA, threads=8, ident="hangar")
