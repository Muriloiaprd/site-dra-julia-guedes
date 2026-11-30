"""Lê segredos do .env do Hangar na hora de usar.

Ler o arquivo a cada uso (em vez de só ao ligar) faz uma chave recém-colada
valer sem precisar reiniciar o servidor. O valor nunca vai para o banco nem para a tela.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values

ARQUIVO = Path(__file__).resolve().parent.parent / ".env"


def segredo(nome: str) -> str:
    valor = os.environ.get(nome)
    if valor:
        return valor.strip()
    try:
        return (dotenv_values(ARQUIVO).get(nome) or "").strip()
    except OSError:
        return ""
