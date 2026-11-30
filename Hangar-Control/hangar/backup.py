"""Backup diário do banco do Hangar (dados/hangar.db) em backups/, guardando os últimos 14."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

GUARDAR = 14


def fazer_backup(con: sqlite3.Connection, pasta: Path, ref: datetime | None = None) -> Path:
    ref = ref or datetime.now()
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"hangar-{ref:%Y-%m-%d}.db"
    copia = sqlite3.connect(destino)
    try:
        con.backup(copia)  # cópia consistente mesmo com o servidor gravando
    finally:
        copia.close()
    antigos = sorted(pasta.glob("hangar-*.db"))[:-GUARDAR]
    for velho in antigos:
        velho.unlink(missing_ok=True)
    return destino
