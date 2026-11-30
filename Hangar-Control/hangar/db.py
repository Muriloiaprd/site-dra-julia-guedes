"""Banco do próprio Hangar: um arquivo SQLite local (dados/hangar.db).

Sem ORM: sqlite3 da biblioteca padrão. As migrações são uma lista em ordem e
o número da última aplicada fica em PRAGMA user_version.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

MIGRACOES: list[str] = [
    # 1: cadastro (Fase 2)
    """
    CREATE TABLE projetos (
        id INTEGER PRIMARY KEY,
        slug TEXT NOT NULL UNIQUE,
        nome TEXT NOT NULL,
        cor TEXT NOT NULL,
        proposito TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'ativo' CHECK (status IN ('ativo', 'pausado', 'arquivado')),
        pasta TEXT NOT NULL DEFAULT '',
        repositorio TEXT NOT NULL DEFAULT '',
        manual TEXT NOT NULL DEFAULT '',
        commits_7d INTEGER NOT NULL DEFAULT 0,
        dias_sem_commit INTEGER,
        criado_em TEXT NOT NULL,
        atualizado_em TEXT NOT NULL
    );
    CREATE TABLE composicao (
        id INTEGER PRIMARY KEY,
        projeto_id INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
        nome TEXT NOT NULL,
        versao TEXT NOT NULL DEFAULT '',
        origem TEXT NOT NULL DEFAULT 'manual' CHECK (origem IN ('manual', 'detectada')),
        UNIQUE (projeto_id, nome)
    );
    CREATE TABLE rotas (
        id INTEGER PRIMARY KEY,
        projeto_id INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
        nome TEXT NOT NULL,
        url TEXT NOT NULL,
        tipo TEXT NOT NULL DEFAULT 'producao',
        monitorar INTEGER NOT NULL DEFAULT 1,
        ok INTEGER,
        falhas_seguidas INTEGER NOT NULL DEFAULT 0,
        ms INTEGER,
        checado_em TEXT,
        ordem INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE recursos (
        id INTEGER PRIMARY KEY,
        projeto_id INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
        nome TEXT NOT NULL,
        tipo TEXT NOT NULL DEFAULT 'manual',
        usado REAL NOT NULL DEFAULT 0,
        limite REAL,
        unidade TEXT NOT NULL DEFAULT 'B',
        config TEXT NOT NULL DEFAULT '{}',
        medido_em TEXT,
        ordem INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE missoes (
        id INTEGER PRIMARY KEY,
        projeto_id INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
        texto TEXT NOT NULL,
        feita INTEGER NOT NULL DEFAULT 0,
        criado_em TEXT NOT NULL,
        feita_em TEXT
    );
    CREATE TABLE eventos (
        id INTEGER PRIMARY KEY,
        projeto_id INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
        quando TEXT NOT NULL,
        tipo TEXT NOT NULL,
        texto TEXT NOT NULL
    );
    CREATE INDEX eventos_projeto_quando ON eventos (projeto_id, quando DESC);
    """,
    # 2: varredura da pasta (Fase 3)
    """
    ALTER TABLE projetos ADD COLUMN env_nomes TEXT NOT NULL DEFAULT '[]';
    ALTER TABLE projetos ADD COLUMN portas TEXT NOT NULL DEFAULT '[]';
    ALTER TABLE projetos ADD COLUMN varrido_em TEXT;
    """,
    # 3: coletas de Git e rotas (Fase 4)
    """
    ALTER TABLE projetos ADD COLUMN ultimo_commit TEXT;
    ALTER TABLE projetos ADD COLUMN ultimo_commit_em TEXT;
    ALTER TABLE projetos ADD COLUMN pendentes INTEGER;
    CREATE TABLE coletas (
        nome TEXT PRIMARY KEY,
        ultima_em TEXT NOT NULL,
        ok INTEGER NOT NULL,
        detalhe TEXT NOT NULL DEFAULT ''
    );
    """,
    # 4: Neon e histórico de medições (Fase 5)
    """
    CREATE TABLE neon_vinculos (
        projeto_id INTEGER PRIMARY KEY REFERENCES projetos(id) ON DELETE CASCADE,
        neon_id TEXT NOT NULL,
        nome TEXT NOT NULL DEFAULT '',
        regiao TEXT NOT NULL DEFAULT '',
        pg INTEGER,
        renova_em TEXT,
        branches TEXT NOT NULL DEFAULT '[]',
        coletado_em TEXT,
        erro TEXT
    );
    CREATE TABLE medicoes (
        id INTEGER PRIMARY KEY,
        recurso_id INTEGER NOT NULL REFERENCES recursos(id) ON DELETE CASCADE,
        quando TEXT NOT NULL,
        usado REAL NOT NULL,
        limite REAL
    );
    CREATE INDEX medicoes_recurso_quando ON medicoes (recurso_id, quando);
    """,
    # 5: lembrar quem escolheu "sem Neon" (a ligação automática não religa)
    """
    ALTER TABLE projetos ADD COLUMN sem_neon INTEGER NOT NULL DEFAULT 0;
    """,
    # 6: regras ajustáveis e alertas guardados (Fase 6)
    """
    CREATE TABLE config (
        chave TEXT PRIMARY KEY,
        valor TEXT NOT NULL
    );
    CREATE TABLE alertas (
        id INTEGER PRIMARY KEY,
        projeto_id INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
        chave TEXT NOT NULL,
        nivel TEXT NOT NULL,
        texto TEXT NOT NULL,
        aberto_em TEXT NOT NULL,
        fechado_em TEXT,
        notificado INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX alertas_abertos ON alertas (projeto_id, chave) WHERE fechado_em IS NULL;
    """,
    # 7: aparelhos inscritos no push (Fase 7)
    """
    CREATE TABLE push_inscricoes (
        id INTEGER PRIMARY KEY,
        endpoint TEXT NOT NULL UNIQUE,
        p256dh TEXT NOT NULL,
        auth TEXT NOT NULL,
        aparelho TEXT NOT NULL DEFAULT '',
        criado_em TEXT NOT NULL,
        ultimo_ok TEXT,
        falhas INTEGER NOT NULL DEFAULT 0
    );
    """,
    # 8: de onde veio cada peça da composição (pop-up da ficha)
    """
    ALTER TABLE composicao ADD COLUMN fonte TEXT NOT NULL DEFAULT '';
    """,
    # 9: aba Energia (desligar, reiniciar e suspender o PC, agendado ou repetindo)
    """
    CREATE TABLE energia_agendas (
        id INTEGER PRIMARY KEY,
        acao TEXT NOT NULL CHECK (acao IN ('desligar', 'reiniciar', 'suspender')),
        tipo TEXT NOT NULL CHECK (tipo IN ('uma_vez', 'repetir')),
        quando TEXT,
        hora TEXT,
        dias TEXT NOT NULL DEFAULT '',
        ativa INTEGER NOT NULL DEFAULT 1,
        pular_proxima INTEGER NOT NULL DEFAULT 0,
        avisado_em TEXT,
        executado_em TEXT,
        criado_em TEXT NOT NULL
    );
    CREATE TABLE energia_registro (
        id INTEGER PRIMARY KEY,
        quando TEXT NOT NULL,
        acao TEXT NOT NULL,
        origem TEXT NOT NULL,
        resultado TEXT NOT NULL
    );
    """,
]


def conectar(caminho: str | Path) -> sqlite3.Connection:
    if str(caminho) != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    migrar(con)
    return con


def migrar(con: sqlite3.Connection) -> int:
    versao = con.execute("PRAGMA user_version").fetchone()[0]
    for numero, sql in enumerate(MIGRACOES[versao:], start=versao + 1):
        with con:
            con.executescript(sql)
            con.execute(f"PRAGMA user_version = {numero}")
        versao = numero
    return versao
