"""Catálogo das peças que aparecem na ficha: área, o que cada uma faz e outras opções por área.

Tudo aqui é texto fixo, sem rede. Uma peça que o catálogo não conhece vai para "Outras peças",
sem descrição, e continua aparecendo normalmente.
"""

from __future__ import annotations

AREAS = [
    ("tela", "Telas", "o que aparece para quem usa"),
    ("servidor", "Servidor", "recebe os pedidos e roda as regras"),
    ("banco", "Banco de dados", "onde os dados ficam guardados"),
    ("ia", "Inteligência artificial", "modelos de IA que o app chama"),
    ("avisos", "Avisos e integrações", "notificações e serviços de fora"),
    ("midia", "Vídeo e imagem", "gera e edita mídia"),
    ("pc", "App no PC", "o que roda no Windows"),
    ("outras", "Outras peças", "o catálogo ainda não conhece"),
]
_ORDEM = {a[0]: i for i, a in enumerate(AREAS)}
_ROTULO = {a[0]: a[1] for a in AREAS}
_EXPLICA = {a[0]: a[2] for a in AREAS}

# nome em minúsculas -> (área, o que faz)
PECAS: dict[str, tuple[str, str]] = {
    # telas
    "next.js": ("tela", "React com páginas, rotas e servidor prontos"),
    "react": ("tela", "monta as telas em componentes"),
    "vue": ("tela", "telas reativas, fácil de começar"),
    "svelte": ("tela", "telas leves, com pouco código"),
    "sveltekit": ("tela", "Svelte com rotas e servidor"),
    "astro": ("tela", "sites rápidos, quase sem JavaScript"),
    "tailwind": ("tela", "estilo por classes prontas"),
    "bootstrap": ("tela", "estilo e componentes prontos"),
    "typescript": ("tela", "JavaScript com tipos: pega erro antes de rodar"),
    "javascript": ("tela", "deixa a página interativa"),
    "html": ("tela", "a estrutura da página"),
    "css": ("tela", "cores, fontes e layout"),
    "svg": ("tela", "desenhos vetoriais no navegador"),
    "vite": ("tela", "compila e serve o frontend"),
    "recharts": ("tela", "gráficos nas telas"),
    "leaflet": ("tela", "mapas interativos"),
    "three.js": ("tela", "3D no navegador"),
    # servidor
    "flask": ("servidor", "servidor web em Python, simples e leve"),
    "fastapi": ("servidor", "API em Python com documentação automática"),
    "django": ("servidor", "Python completo, com painel de administração"),
    "express": ("servidor", "servidor web em Node.js"),
    "waitress": ("servidor", "deixa o app Python no ar no Windows"),
    "uvicorn": ("servidor", "deixa a API FastAPI no ar"),
    "streamlit": ("servidor", "painéis de dados em Python"),
    "pandas": ("servidor", "contas e tabelas em Python"),
    # banco
    "neon": ("banco", "Postgres na nuvem, com branches"),
    "neon postgres": ("banco", "Postgres na nuvem, com branches"),
    "sqlite": ("banco", "banco num arquivo do PC, sem servidor"),
    "sqlalchemy": ("banco", "conversa com o banco pelo Python"),
    "alembic": ("banco", "muda a estrutura do banco com segurança"),
    "psycopg": ("banco", "liga o Python ao Postgres"),
    "psycopg2": ("banco", "liga o Python ao Postgres"),
    "node-postgres": ("banco", "liga o Node ao Postgres"),
    "prisma": ("banco", "conversa com o banco pelo TypeScript"),
    "drizzle": ("banco", "conversa com o banco pelo TypeScript, mais leve"),
    # IA
    "claude api": ("ia", "IA da Anthropic"),
    "gemini api": ("ia", "IA do Google"),
    # avisos
    "web push": ("avisos", "notificação no celular pelo navegador"),
    # mídia
    "remotion": ("midia", "vídeos feitos com React"),
    "pillow": ("midia", "gera e edita imagens no Python"),
    # PC
    "pystray": ("pc", "ícone no relógio do Windows"),
    "electron": ("pc", "app de desktop feito com tecnologia web"),
}

# outras opções por área: (nome, o que oferece). As que o projeto já usa não aparecem.
OPCOES: dict[str, list[tuple[str, str]]] = {
    "tela": [
        ("Next.js", "React com rotas e servidor prontos"),
        ("HTMX", "telas dinâmicas direto do servidor, sem React"),
        ("Astro", "site rápido, ótimo para conteúdo"),
        ("SvelteKit", "telas leves com menos código"),
        ("Tailwind", "estilo por classes, sem CSS solto"),
    ],
    "servidor": [
        ("FastAPI", "API em Python com documentação automática"),
        ("Flask", "servidor Python simples e leve"),
        ("Django", "Python completo, com painel de administração"),
        ("Hono", "servidor leve em TypeScript"),
    ],
    "banco": [
        ("SQLite", "um arquivo no PC, sem servidor"),
        ("Neon Postgres", "Postgres na nuvem, com branches"),
        ("Supabase", "Postgres com login e arquivos prontos"),
        ("Turso", "SQLite na nuvem"),
        ("Redis", "memória rápida para cache e filas"),
    ],
    "ia": [
        ("Claude API", "IA da Anthropic"),
        ("Gemini API", "IA do Google"),
        ("Ollama", "IA rodando no próprio PC"),
    ],
    "avisos": [
        ("ntfy", "push simples por um link"),
        ("Bot do Telegram", "mensagens num chat do Telegram"),
        ("Resend", "e-mails enviados pelo app"),
    ],
    "midia": [
        ("FFmpeg", "corta e converte vídeo e áudio"),
        ("Remotion", "vídeos feitos com React"),
        ("Pillow", "gera e edita imagens no Python"),
    ],
    "pc": [
        ("Tauri", "app de desktop leve"),
        ("pystray", "ícone no relógio do Windows"),
        ("Electron", "app de desktop com tecnologia web"),
    ],
}
OPCOES_HOSPEDAGEM = [
    ("GitHub Pages", "publica o site direto do repositório"),
    ("Netlify", "publica a cada push, com formulários"),
    ("Cloudflare Pages", "site estático na rede da Cloudflare"),
    ("Vercel", "publica a cada push"),
]

# nome da variável do .env -> grupo (a primeira regra que bater vale)
_GRUPOS_ENV = [
    ("banco", "Banco", ("DATABASE", "POSTGRES", "DB_")),
    ("ia", "Inteligência artificial", ("ANTHROPIC", "GEMINI", "OPENAI", "COACH", "CLAUDE")),
    ("servicos", "Serviços de fora", ("GARMIN", "VAPID", "NEON", "VERCEL", "STRAVA", "TELEGRAM", "RESEND")),
    ("seguranca", "Segurança e login", ("SECRET", "JWT", "FERNET", "PASSWORD", "TOKEN", "REGISTRATION", "USER", "CORS")),
]


def peca(nome: str) -> tuple[str, str]:
    """(área, o que faz) de uma peça; desconhecida vai para 'outras'."""
    return PECAS.get(nome.strip().lower(), ("outras", ""))


def agrupar(itens: list[dict]) -> list[dict]:
    """Agrupa as peças ({nome, versao}) por área, na ordem das áreas."""
    grupos: dict[str, list[dict]] = {}
    for it in itens:
        area, faz = peca(it["nome"])
        grupos.setdefault(area, []).append({"nome": it["nome"], "versao": it.get("versao") or "", "faz": faz})
    return [{"area": a, "rotulo": _ROTULO[a], "explica": _EXPLICA[a], "itens": grupos[a]}
            for a in sorted(grupos, key=_ORDEM.__getitem__)]


def outras_opcoes(grupos: list[dict], sem_internet: bool) -> list[dict]:
    """Ideias por área que o projeto já tem, sem repetir o que ele usa.

    `sem_internet`: só telas, sem servidor e sem rota de produção. Aí entra também onde publicar.
    """
    usadas = {it["nome"].lower() for g in grupos for it in g["itens"]}
    saida = []
    for g in grupos:
        opcoes = [{"nome": n, "faz": f} for n, f in OPCOES.get(g["area"], []) if n.lower() not in usadas]
        if opcoes:
            saida.append({"area": g["area"], "rotulo": g["rotulo"], "opcoes": opcoes})
    if sem_internet:
        saida.append({"area": "hospedagem", "rotulo": "Onde publicar", "opcoes": [{"nome": n, "faz": f} for n, f in OPCOES_HOSPEDAGEM]})
    return saida


def agrupar_env(nomes: list[str]) -> list[dict]:
    """Separa os nomes do .env em grupos fáceis de ler. Só nomes: valor nunca passa por aqui."""
    grupos: dict[str, list[str]] = {}
    for nome in nomes:
        maiusc = nome.upper()
        chave = next((g for g, _, pistas in _GRUPOS_ENV if any(p in maiusc for p in pistas)), "ajustes")
        grupos.setdefault(chave, []).append(nome)
    ordem = [(g, r) for g, r, _ in _GRUPOS_ENV] + [("ajustes", "Ajustes do app")]
    return [{"grupo": g, "rotulo": r, "nomes": grupos[g]} for g, r in ordem if g in grupos]


# nome do recurso -> (título claro, o que ele mede)
RECURSOS = {
    "armazenamento": ("Espaço do banco", "Tamanho dos dados guardados na branch principal."),
    "transferência no mês": ("Transferência no mês", "Dados que saíram do banco para o app neste mês."),
    "computação no mês": ("Computação no mês", "Horas em que o banco ficou ligado trabalhando neste mês."),
}


def recurso_claro(nome: str) -> tuple[str, str]:
    return RECURSOS.get(nome.strip().lower(), (nome, ""))


# tipo de rota -> (título do grupo, explicação)
LUAS = [
    ("producao", "Na internet", "Qualquer pessoa com o link abre."),
    ("iphone", "No iPhone", "Pelo Tailscale: só abre nos seus aparelhos."),
    ("local", "No PC", "Só abre neste computador, com o app ligado."),
    ("repo", "Código", "Onde o código está guardado."),
    ("docs", "Documentação", "Guias e referências do projeto."),
]

# tipo do evento -> rótulo; prefixos do texto que viram rótulo próprio
EVENTOS = {"commit": "Commit", "ficha": "Ficha editada", "status": "Status", "composicao": "Composição",
           "rota": "Endereço", "recurso": "Banco", "alerta": "Alerta", "missao": "Missão", "cadastro": "Cadastro"}
_PREFIXOS = [("commit: ", None), ("ficha editada: ", None), ("alerta: ", None), ("resolvido: ", "Alerta resolvido"),
             ("composição mudou: ", None), ("composição detectada na pasta: ", "Composição detectada"),
             ("missão cumprida: ", "Missão cumprida"), ("status: ", None)]


def evento_claro(tipo: str, texto: str) -> tuple[str, str]:
    """('Commit', 'feat: ...') a partir do evento guardado ('commit', 'commit: feat: ...')."""
    rotulo = EVENTOS.get(tipo, tipo.capitalize())
    for prefixo, outro in _PREFIXOS:
        if texto.startswith(prefixo):
            return outro or rotulo, texto[len(prefixo):]
    return rotulo, texto
