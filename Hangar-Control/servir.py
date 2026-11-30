"""Servidor de uso diário do Hangar Control (PC e iPhone pelo Tailscale).

Waitress em 127.0.0.1:5055, sem debugger. O iPhone chega por
`tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central`.
O ProxyFix faz o Flask saber que a requisição original veio por HTTPS.

Para desenvolver: `uv run python dev.py` (recarrega sozinho).
"""

import logging

from waitress import serve
from werkzeug.middleware.proxy_fix import ProxyFix

from hangar import app

PORTA = 5055

app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    serve(app, host="127.0.0.1", port=PORTA, threads=8, ident="hangar")
