"""Dados de demonstração da Fase 1 (o cadastro de verdade chega na Fase 2).

Os números do Kactus vêm da API do Neon em 2026-11-29; o resto é ilustrativo.
"""

from __future__ import annotations

from hangar.orbita import Projeto, Recurso, Rota

MB = 1024 * 1024
GB = 1024 * MB

DETALHES = {
    "kactus": {
        "composicao": ["FastAPI", "Next.js 14", "Neon PG17", "SQLAlchemy", "Tailwind"],
        "manual": "API em 127.0.0.1:8000, web em 127.0.0.1:3003.\niPhone pela porta 443 do Tailscale; Kactus Controle na 8443.\nLigado e desligado pelo ícone do relógio.",
        "missoes": [
            {"texto": "Arquivar a branch de backup antiga", "feita": True},
            {"texto": "Teste ao vivo do plano até a Maratona do Rio", "feita": False},
            {"texto": "Revisar o vídeo animado", "feita": False},
        ],
        "registro": [
            {"quando": "hoje 18:02", "texto": "commit: botão Atualizar busca treino novo no Garmin"},
            {"quando": "ontem", "texto": "banco subiu 3 MB"},
            {"quando": "27 nov", "texto": "commit: download do .FIT com o mesmo Accept do cliente oficial"},
        ],
    },
    "financas": {
        "composicao": ["Flask 3", "waitress", "psycopg2", "Neon PG18", "Bootstrap"],
        "manual": "waitress em 127.0.0.1:5000.\niPhone em :10000 pelo Tailscale; ligado pelo Kactus Controle.",
        "missoes": [{"texto": "Revisar o visual claro laranja e preto no iPhone", "feita": False}],
        "registro": [{"quando": "22 nov", "texto": "commit: visual claro laranja e preto"}],
    },
    "dunilo": {
        "composicao": ["Next.js 16", "React 19", "Prisma 7", "Tailwind 4"],
        "manual": "npm run dev em :3000; produção na Vercel.\nBanco Postgres pelo Prisma (outra conta Neon).",
        "missoes": [{"texto": "Atualizar a seção Deploy do README", "feita": False}],
        "registro": [{"quando": "hoje 21:28", "texto": "produção parou de responder (demonstração)"}],
    },
    "julia": {
        "composicao": ["HTML", "CSS"],
        "manual": "Site estático; hospedagem ainda não escolhida (GitHub Pages, Netlify ou Vercel).",
        "missoes": [{"texto": "Escolher a hospedagem", "feita": False}],
        "registro": [{"quando": "19 out", "texto": "último commit"}],
    },
}


def projetos() -> list[Projeto]:
    return [
        Projeto(
            slug="kactus",
            nome="Kactus",
            cor="#16B67A",
            proposito="Análise de corrida, ciclismo e natação com a treinadora IA Duni",
            bytes_banco=161 * MB,
            commits_7d=12,
            dias_sem_commit=0,
            recursos=[
                Recurso("Armazenamento", 161 * MB, 1 * GB),
                Recurso("Transferência no mês", 250 * MB, 5 * GB),
            ],
            rotas=[
                Rota("App no iPhone", "https://murilo.tailf0dcb1.ts.net", "iphone", ok=True),
                Rota("Kactus Controle", "https://murilo.tailf0dcb1.ts.net:8443", "iphone", ok=True),
                Rota("API local", "http://127.0.0.1:8000", "local", ok=True),
            ],
        ),
        Projeto(
            slug="financas",
            nome="Mago das Finanças",
            cor="#4D6FD6",
            proposito="Finanças pessoais sem login: faturas, investimentos e patrimônio",
            bytes_banco=42 * MB,
            commits_7d=3,
            dias_sem_commit=7,
            recursos=[Recurso("Armazenamento", 42 * MB, 1 * GB)],
            rotas=[Rota("Local", "http://127.0.0.1:5000", "local", ok=False)],
        ),
        Projeto(
            slug="dunilo",
            nome="Dunilo.GG",
            cor="#9B5CF6",
            proposito="Simulador de pick e ban de League of Legends, com jogadores e partidas",
            bytes_banco=96 * MB,
            commits_7d=2,
            dias_sem_commit=3,
            recursos=[Recurso("Armazenamento", 96 * MB, 1 * GB)],
            rotas=[Rota("Produção", "https://dunilo.vercel.app", "producao", ok=False)],
        ),
        Projeto(
            slug="julia",
            nome="Site Dra. Julia",
            cor="#E86FA8",
            proposito="Site da dentista Dra. Julia Guedes, em Cataguases",
            commits_7d=0,
            dias_sem_commit=41,
        ),
    ]
