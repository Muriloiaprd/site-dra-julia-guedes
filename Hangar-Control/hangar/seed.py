"""Primeira carga: os 4 projetos que já existem em C:\\Cloude Code.

Só informação de cadastro (o que é, com o que foi feito, onde acessa). Números de
banco, commits e se está no ar vêm das coletas (Fases 4 e 5), nunca inventados.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from hangar import repositorio as repo

TAILNET = "https://murilo.tailf0dcb1.ts.net"

PROJETOS = [
    {
        "nome": "Kactus",
        "cor": "#16B67A",
        "proposito": "Análise de corrida, ciclismo e natação com a treinadora IA Duni",
        "pasta": "Kactus",
        "manual": (
            "API FastAPI em 127.0.0.1:8000 e web Next.js em 127.0.0.1:3003.\n"
            "No iPhone pela porta 443 do Tailscale; Kactus Controle na 8443.\n"
            "Ligado e desligado pelo ícone do Kactus Controle no relógio.\n"
            "Banco no Neon (projeto wispy-mountain-04630520); testes na branch \"test\"."
        ),
        "composicao": ["FastAPI", "Next.js", "Neon Postgres", "SQLAlchemy", "Tailwind"],
        "rotas": [
            {"nome": "App no iPhone", "url": TAILNET, "tipo": "iphone", "monitorar": True},
            {"nome": "Kactus Controle", "url": f"{TAILNET}:8443", "tipo": "iphone", "monitorar": True},
            {"nome": "Web local", "url": "http://127.0.0.1:3003", "tipo": "local", "monitorar": False},
            {"nome": "API local", "url": "http://127.0.0.1:8000/docs", "tipo": "local", "monitorar": False},
        ],
        "missoes": [
            "Teste ao vivo do plano até a Maratona do Rio",
            "Conferir as listas “Para verificar depois” dos planos de 09/10 e 20/10",
            "Revisar o vídeo animado",
        ],
    },
    {
        "nome": "Mago das Finanças",
        "cor": "#4D6FD6",
        "proposito": "Finanças pessoais sem login: faturas, investimentos e patrimônio",
        "pasta": "Gestao-Financeira",
        "manual": (
            "Flask servido pelo waitress em 127.0.0.1:5000 (servir.py).\n"
            "No iPhone em :10000 pelo Tailscale; ligado pelo Kactus Controle.\n"
            "Banco no Neon (projeto curly-violet-87141553)."
        ),
        "composicao": ["Flask", "waitress", "psycopg2", "Neon Postgres", "Bootstrap"],
        "rotas": [
            {"nome": "App no iPhone", "url": f"{TAILNET}:10000", "tipo": "iphone", "monitorar": True},
            {"nome": "Local", "url": "http://127.0.0.1:5000", "tipo": "local", "monitorar": False},
        ],
        "missoes": [],
    },
    {
        "nome": "Dunilo.GG",
        "cor": "#9B5CF6",
        "proposito": "Simulador de pick e ban de League of Legends, com jogadores e partidas",
        "pasta": "Site Draft Lol",
        "manual": (
            "npm run dev em :3000 (dev:hmg = staging, dev:prod em :3001).\n"
            "Produção na Vercel; banco Postgres pelo Prisma, em outra conta Neon."
        ),
        "composicao": ["Next.js", "React", "Prisma", "Tailwind"],
        "rotas": [
            {"nome": "Local", "url": "http://localhost:3000", "tipo": "local", "monitorar": False},
        ],
        "missoes": [
            "Cadastrar a URL de produção da Vercel como rota",
            "Atualizar a seção Deploy do README",
        ],
    },
    {
        "nome": "Site Dra. Julia",
        "cor": "#E86FA8",
        "proposito": "Site da dentista Dra. Julia Guedes, em Cataguases",
        "pasta": "site-dra-julia-guedes",
        "manual": "Site estático (HTML e CSS). Hospedagem ainda não escolhida.",
        "composicao": ["HTML", "CSS"],
        "rotas": [],
        "missoes": ["Escolher a hospedagem (GitHub Pages, Netlify ou Vercel)"],
    },
]


def semear(con: sqlite3.Connection, raiz: Path) -> int:
    """Cadastra os projetos atuais se o banco estiver vazio. Devolve quantos entraram."""
    if not repo.vazio(con):
        return 0
    for p in PROJETOS:
        slug = repo.criar_projeto(
            con, p["nome"], p["cor"], p["proposito"], pasta=str(raiz / p["pasta"]), manual=p["manual"]
        )
        repo.definir_composicao(con, slug, p["composicao"])
        repo.definir_rotas(con, slug, p["rotas"])
        for m in p["missoes"]:
            repo.adicionar_missao(con, slug, m)
    return len(PROJETOS)
