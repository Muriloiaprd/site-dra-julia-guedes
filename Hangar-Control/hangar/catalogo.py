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
        sobre, uso = descricao(it["nome"])
        grupos.setdefault(area, []).append({"nome": it["nome"], "versao": it.get("versao") or "", "faz": faz,
                                            "sobre": sobre, "uso": uso, "fonte": it.get("fonte") or "",
                                            "origem": it.get("origem") or ""})
    return [{"area": a, "rotulo": _ROTULO[a], "explica": _EXPLICA[a], "itens": grupos[a]}
            for a in sorted(grupos, key=_ORDEM.__getitem__)]


def _opcao(nome: str, faz: str) -> dict:
    sobre, uso = descricao(nome)
    return {"nome": nome, "faz": faz, "sobre": sobre, "uso": uso}


def outras_opcoes(grupos: list[dict], sem_internet: bool) -> list[dict]:
    """Ideias por área que o projeto já tem, sem repetir o que ele usa.

    `sem_internet`: só telas, sem servidor e sem rota de produção. Aí entra também onde publicar.
    """
    usadas = {it["nome"].lower() for g in grupos for it in g["itens"]}
    saida = []
    for g in grupos:
        opcoes = [_opcao(n, f) for n, f in OPCOES.get(g["area"], []) if n.lower() not in usadas]
        if opcoes:
            saida.append({"area": g["area"], "rotulo": g["rotulo"], "opcoes": opcoes})
    if sem_internet:
        saida.append({"area": "hospedagem", "rotulo": "Onde publicar", "opcoes": [_opcao(n, f) for n, f in OPCOES_HOSPEDAGEM]})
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
           "rota": "Endereço", "recurso": "Banco", "alerta": "Alerta", "missao": "Missão", "cadastro": "Cadastro", "agente": "Agente"}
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


# nome em minúsculas -> (o que é, para que serve no app). Vale para as peças e para as outras opções.
DESCRICOES: dict[str, tuple[str, str]] = {
    # telas
    "next.js": ("Framework em cima do React que já traz páginas, rotas, servidor e otimização de imagens.",
                "Organiza as telas do app em páginas e entrega cada uma pronta e rápida para o navegador."),
    "react": ("Biblioteca da Meta para montar telas com componentes reaproveitáveis, como blocos de montar.",
              "Desenha as telas e atualiza só o pedaço que mudou quando chega um dado novo."),
    "vue": ("Framework de telas reativas, conhecido por ser fácil de aprender.",
            "Monta as telas e mantém o que aparece sincronizado com os dados."),
    "svelte": ("Ferramenta de telas que transforma os componentes em JavaScript enxuto na hora de compilar.",
               "Deixa as telas leves e rápidas, com menos código para escrever."),
    "sveltekit": ("O Svelte com rotas, servidor e build prontos, parecido com o que o Next.js faz para o React.",
                  "Cuida das páginas, das rotas e da parte de servidor do app."),
    "astro": ("Gerador de sites que manda quase nenhum JavaScript para o navegador.",
              "Faz páginas de conteúdo abrirem muito rápido, com interatividade só onde precisa."),
    "tailwind": ("Biblioteca de estilos com classes prontas (cores, espaços, tamanhos) usadas direto no HTML.",
                 "Dá o visual das telas sem precisar escrever arquivos de CSS soltos."),
    "bootstrap": ("Kit clássico de estilos e componentes prontos: botões, grades, formulários, menus.",
                  "Dá um visual organizado às telas com pouco trabalho."),
    "typescript": ("JavaScript com tipos: o editor avisa quando um dado está no formato errado.",
                   "Pega erros antes de o app rodar e deixa o código mais fácil de mexer."),
    "javascript": ("A linguagem que roda dentro de todo navegador.",
                   "Deixa a página interativa: cliques, menus, formulários, animações."),
    "html": ("A linguagem que descreve a estrutura da página: títulos, textos, imagens, links.",
             "É o esqueleto de cada página do site."),
    "css": ("A linguagem dos estilos: cores, fontes, espaços e layout.",
            "Define a aparência do site no celular e no computador."),
    "svg": ("Formato de desenho vetorial, feito de formas e linhas, que não perde qualidade no zoom.",
            "Desenha ícones, gráficos e animações nítidas em qualquer tela."),
    "vite": ("Ferramenta que compila e serve o frontend durante o desenvolvimento, muito rápida.",
             "Junta os arquivos das telas e recarrega na hora quando o código muda."),
    "recharts": ("Biblioteca de gráficos feita para React.",
                 "Mostra os números do app em gráficos de linha, barras e área."),
    "leaflet": ("Biblioteca de mapas interativos, leve e de código aberto.",
                "Mostra mapas com zoom e desenha rotas e pontos em cima deles."),
    "three.js": ("Biblioteca de 3D para o navegador, usando a placa de vídeo.",
                 "Desenha cenas e objetos em 3D dentro da página."),
    "htmx": ("Biblioteca pequena que deixa o HTML buscar pedaços de página no servidor sozinho.",
             "Daria telas dinâmicas mantendo tudo no servidor Python, sem React."),
    # servidor
    "flask": ("Microframework web em Python: pequeno, simples e flexível.",
              "Recebe os pedidos do navegador, roda as regras do app e devolve as páginas."),
    "fastapi": ("Framework Python para APIs, rápido e com documentação gerada sozinha.",
                "Entrega os dados do app para as telas e confere tudo o que chega."),
    "django": ("Framework Python completo: banco, login, formulários e painel de administração prontos.",
               "Dá a estrutura inteira do servidor sem montar peça por peça."),
    "express": ("O framework web mais usado no Node.js, minimalista.",
                "Recebe os pedidos e responde com páginas ou dados."),
    "waitress": ("Servidor de produção para apps Python, que funciona bem no Windows.",
                 "Mantém o app no ar de forma estável, atendendo vários pedidos ao mesmo tempo."),
    "uvicorn": ("Servidor rápido para apps Python modernos (assíncronos), como o FastAPI.",
                "Deixa a API do app no ar, ouvindo uma porta do PC."),
    "streamlit": ("Ferramenta para criar painéis de dados em Python sem desenhar telas.",
                  "Transforma contas e tabelas num painel interativo."),
    "pandas": ("Biblioteca Python para tabelas de dados, parecida com uma planilha programável.",
               "Faz contas, filtros e resumos em cima de muitos dados."),
    "hono": ("Framework web pequeno e rápido em TypeScript, que roda em vários lugares.",
             "Faria o papel do servidor com pouco código e boa velocidade."),
    # banco
    "neon": ("Postgres na nuvem que separa o banco em branches, como cópias do Git.",
             "Guarda os dados do app na nuvem e permite criar cópias para testar sem medo."),
    "neon postgres": ("Postgres na nuvem que separa o banco em branches, como cópias do Git.",
                      "Guarda os dados do app na nuvem e permite criar cópias para testar sem medo."),
    "sqlite": ("Banco de dados inteiro dentro de um único arquivo, sem servidor.",
               "Guarda os dados no próprio PC, sem depender de internet."),
    "sqlalchemy": ("Biblioteca Python para conversar com o banco usando objetos em vez de SQL puro (um ORM).",
                   "Lê e grava os dados do app com segurança e menos código repetido."),
    "alembic": ("Ferramenta de migrações do banco para o SQLAlchemy.",
                "Muda a estrutura das tabelas passo a passo, sem perder dados."),
    "psycopg": ("O conector entre Python e Postgres, na versão 3 (a mais nova).",
                "Abre a conexão com o banco e manda as consultas."),
    "psycopg2": ("O conector clássico entre Python e Postgres, na versão 2.",
                 "Abre a conexão com o banco e manda as consultas."),
    "node-postgres": ("O conector entre Node.js e Postgres.",
                      "Abre a conexão com o banco e manda as consultas."),
    "prisma": ("ORM para TypeScript: descreve as tabelas num arquivo e gera o código de acesso.",
               "Lê e grava os dados com o editor avisando erros de digitação."),
    "drizzle": ("ORM leve para TypeScript, próximo do SQL.",
                "Lê e grava os dados com tipos e pouca mágica escondida."),
    "supabase": ("Plataforma com Postgres, login de usuários, arquivos e tempo real prontos.",
                 "Daria banco e login juntos, sem montar cada parte."),
    "turso": ("SQLite na nuvem, com cópias espalhadas perto de quem usa.",
              "Daria a simplicidade do SQLite com acesso de qualquer lugar."),
    "redis": ("Banco em memória, muito rápido, usado como cache e fila.",
              "Guardaria respostas prontas e tarefas na fila para o app ficar mais rápido."),
    # IA
    "claude api": ("A API da Anthropic para usar os modelos Claude dentro de um app.",
                   "Gera textos, análises e conversas com IA a partir dos dados do app."),
    "gemini api": ("A API do Google para usar os modelos Gemini dentro de um app.",
                   "Gera textos e análises com IA a partir dos dados do app."),
    "ollama": ("Ferramenta para rodar modelos de IA abertos no próprio computador.",
               "Usaria IA sem mandar dados para fora e sem custo por uso."),
    # avisos
    "web push": ("Padrão da web para mandar notificações ao celular ou computador, mesmo com o app fechado.",
                 "Avisa você no iPhone quando algo acontece no app."),
    "ntfy": ("Serviço de notificações simples: o app manda uma mensagem para um link e o celular recebe.",
             "Seria um jeito rápido de mandar avisos, sem configurar chaves."),
    "bot do telegram": ("Um robô dentro do Telegram que o app controla.",
                        "Mandaria avisos e responderia comandos pelo chat."),
    "resend": ("Serviço para enviar e-mails a partir do código.",
               "Mandaria e-mails de aviso, resumo ou confirmação."),
    # mídia
    "remotion": ("Ferramenta para criar vídeos escrevendo componentes React.",
                 "Gera vídeos (como explicativos e stories) a partir de código e dados."),
    "pillow": ("Biblioteca Python para criar e editar imagens.",
               "Monta imagens, recorta, escreve texto e salva em PNG ou JPG."),
    "ffmpeg": ("O canivete suíço de vídeo e áudio, usado por linha de comando.",
               "Cortaria, juntaria e converteria vídeos e áudios."),
    # PC
    "pystray": ("Biblioteca Python que coloca um ícone na bandeja do Windows, ao lado do relógio.",
                "Liga, desliga e mostra o estado do app com um clique no ícone."),
    "electron": ("Framework para fazer apps de desktop com HTML, CSS e JavaScript.",
                 "Transforma as telas web num programa instalável no PC."),
    "tauri": ("Framework para apps de desktop bem leves, usando o navegador do próprio sistema.",
              "Faria um programa instalável muito menor que o Electron."),
    # onde publicar
    "github pages": ("Hospedagem de sites estáticos do GitHub, direto do repositório.",
                     "Publicaria o site a cada push, sem servidor próprio."),
    "netlify": ("Plataforma que publica sites a cada push e tem formulários prontos.",
                "Colocaria o site no ar com endereço e HTTPS automáticos."),
    "cloudflare pages": ("Hospedagem de sites estáticos na rede da Cloudflare, espalhada pelo mundo.",
                         "Publicaria o site com boa velocidade em qualquer lugar."),
    "vercel": ("Plataforma de publicação feita pelos criadores do Next.js.",
               "Colocaria o site no ar a cada push, com prévia de cada mudança."),
}


def descricao(nome: str) -> tuple[str, str]:
    """(o que é, para que serve no app); vazio se o catálogo não conhece."""
    return DESCRICOES.get(nome.strip().lower(), ("", ""))
