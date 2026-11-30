"""Varredura da pasta de um projeto: composição (tecnologias), nomes do .env e portas.

Só lê arquivos de pacote e o *nome* das variáveis do .env. O valor de uma
variável nunca é lido para fora da linha, nem guardado, nem mostrado.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

# dependência (minúscula) -> nome que aparece na ficha. Só o que diz algo sobre o projeto.
CONHECIDAS = {
    # JavaScript / TypeScript
    "next": "Next.js",
    "react": "React",
    "vue": "Vue",
    "svelte": "Svelte",
    "@sveltejs/kit": "SvelteKit",
    "astro": "Astro",
    "tailwindcss": "Tailwind",
    "prisma": "Prisma",
    "@prisma/client": "Prisma",
    "drizzle-orm": "Drizzle",
    "express": "Express",
    "typescript": "TypeScript",
    "vite": "Vite",
    "remotion": "Remotion",
    "@neondatabase/serverless": "Neon",
    "pg": "node-postgres",
    "recharts": "Recharts",
    "leaflet": "Leaflet",
    "electron": "Electron",
    "three": "Three.js",
    # Python
    "flask": "Flask",
    "fastapi": "FastAPI",
    "django": "Django",
    "sqlalchemy": "SQLAlchemy",
    "alembic": "Alembic",
    "waitress": "waitress",
    "uvicorn": "Uvicorn",
    "psycopg2": "psycopg2",
    "psycopg2-binary": "psycopg2",
    "psycopg": "psycopg",
    "pystray": "pystray",
    "pillow": "Pillow",
    "anthropic": "Claude API",
    "google-genai": "Gemini API",
    "pywebpush": "Web Push",
    "pandas": "pandas",
    "streamlit": "Streamlit",
}
# framework e banco primeiro, depois o resto na ordem em que apareceu
PRIORIDADE = [
    "Next.js", "React", "Vue", "Svelte", "SvelteKit", "Astro", "FastAPI", "Flask", "Django", "Express",
    "Electron", "Streamlit", "Prisma", "Drizzle", "SQLAlchemy", "Neon", "psycopg", "psycopg2", "node-postgres",
    "Tailwind", "TypeScript",
]
IGNORAR_PASTAS = {"node_modules", ".venv", "venv", ".git", "__pycache__", ".next", "dist", "build", "dados"}
ARQUIVOS_PORTA = ("servir.py", "app.py", "dev.py", "main.py", "server.py", "config.py")


def versao_curta(espec: str) -> str:
    """'^7.9.1' -> '7'; '>=0.115.0' -> '0.115'; '16.3.0' -> '16'; '^4' -> '4'; '' -> ''."""
    m = re.search(r"(\d+)(?:\.(\d+))?", espec or "")
    if not m:
        return ""
    major, minor = m.group(1), m.group(2)
    return f"0.{minor}" if major == "0" and minor else major


def _nome_dep_py(linha: str) -> tuple[str, str]:
    """'uvicorn[standard]>=0.32.0' -> ('uvicorn', '>=0.32.0')."""
    m = re.match(r"\s*([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*(.*)", linha)
    if not m:
        return "", ""
    return m.group(1).lower().replace("_", "-"), m.group(3)


def _pastas_de_pacote(raiz: Path) -> list[Path]:
    """A raiz do projeto, apps/* e packages/*, e as subpastas diretas que têm arquivo de pacote."""
    pastas = [raiz]
    try:
        filhas = sorted(p for p in raiz.iterdir() if p.is_dir() and p.name not in IGNORAR_PASTAS)
    except OSError:
        return pastas
    for f in filhas:
        if f.name in ("apps", "packages"):
            pastas += sorted(p for p in f.iterdir() if p.is_dir() and p.name not in IGNORAR_PASTAS)
        elif any((f / a).exists() for a in ("package.json", "pyproject.toml", "requirements.txt")):
            pastas.append(f)
    return pastas


def _deps_package_json(arq: Path) -> list[tuple[str, str]]:
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    deps = {**dados.get("devDependencies", {}), **dados.get("dependencies", {})}
    return [(k.lower(), v) for k, v in deps.items() if isinstance(v, str)]


def _deps_pyproject(arq: Path) -> list[tuple[str, str]]:
    try:
        dados = tomllib.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [_nome_dep_py(d) for d in dados.get("project", {}).get("dependencies", [])]


def _deps_requirements(arq: Path) -> list[tuple[str, str]]:
    try:
        linhas = arq.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [_nome_dep_py(linha) for linha in linhas if linha.strip() and not linha.lstrip().startswith(("#", "-"))]


def detectar_composicao_com_fonte(pasta: str | Path) -> list[tuple[str, str, str]]:
    """Lista (nome, versão curta, arquivo onde achou), sem repetir. O arquivo é relativo à pasta."""
    raiz = Path(pasta)
    if not raiz.is_dir():
        return []
    achadas: dict[str, tuple[str, str]] = {}
    tem_pacote = False
    for p in _pastas_de_pacote(raiz):
        fontes = []
        for arquivo, ler in (("package.json", _deps_package_json), ("pyproject.toml", _deps_pyproject),
                             ("requirements.txt", _deps_requirements)):
            if (p / arquivo).exists():
                rel = (p / arquivo).relative_to(raiz).as_posix()
                fontes += [(dep, espec, rel) for dep, espec in ler(p / arquivo)]
        tem_pacote = tem_pacote or bool(fontes)
        for dep, espec, rel in fontes:
            nome = CONHECIDAS.get(dep)
            if nome and nome not in achadas:
                achadas[nome] = (versao_curta(espec), rel)
    if not tem_pacote and (raiz / "index.html").exists():
        achadas["HTML"] = ("", "index.html")
        css = next(iter(raiz.rglob("*.css")), None)
        if css:
            achadas["CSS"] = ("", css.relative_to(raiz).as_posix())
        js = next((p for p in raiz.rglob("*.js") if "node_modules" not in p.parts), None)
        if js:
            achadas["JavaScript"] = ("", js.relative_to(raiz).as_posix())
    ordem = {nome: i for i, nome in enumerate(PRIORIDADE)}
    nomes = list(achadas)
    itens = sorted(nomes, key=lambda n: (ordem.get(n, len(PRIORIDADE)), nomes.index(n)))
    return [(n, achadas[n][0], achadas[n][1]) for n in itens]


def detectar_composicao(pasta: str | Path) -> list[tuple[str, str]]:
    """Lista (nome, versão curta), sem repetir, na ordem em que aparecem."""
    return [(n, v) for n, v, _ in detectar_composicao_com_fonte(pasta)]


def nomes_env(pasta: str | Path) -> list[str]:
    """Só os NOMES das variáveis dos arquivos .env* (raiz e apps/*). Valores são descartados na leitura."""
    raiz = Path(pasta)
    if not raiz.is_dir():
        return []
    nomes: list[str] = []
    lugares = [raiz] + ([p for p in (raiz / "apps").iterdir() if p.is_dir()] if (raiz / "apps").is_dir() else [])
    for lugar in lugares:
        for arq in sorted(lugar.glob(".env*")):
            if not arq.is_file():
                continue
            try:
                linhas = arq.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            for linha in linhas:
                m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", linha)
                if m and m.group(1) not in nomes:
                    nomes.append(m.group(1))
    return nomes


def portas(pasta: str | Path) -> list[int]:
    """Portas locais declaradas em scripts do package.json e nos servidores Python mais comuns."""
    raiz = Path(pasta)
    if not raiz.is_dir():
        return []
    achadas: list[int] = []

    def anotar(n: str) -> None:
        v = int(n)
        if 1000 <= v <= 65535 and v not in achadas:
            achadas.append(v)

    for p in _pastas_de_pacote(raiz):
        pj = p / "package.json"
        if pj.exists():
            try:
                scripts = json.loads(pj.read_text(encoding="utf-8")).get("scripts", {})
            except (OSError, ValueError):
                scripts = {}
            for cmd in scripts.values():
                for n in re.findall(r"(?:\s-p|--port)[ =](\d{2,5})", f" {cmd}"):
                    anotar(n)
        for nome in ARQUIVOS_PORTA:
            arq = p / nome
            if arq.exists():
                try:
                    texto = arq.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                for n in re.findall(r"\bPORTA?\s*=\s*(\d{4,5})\b|\bport\s*=\s*(\d{4,5})\b", texto):
                    anotar(n[0] or n[1])
    return achadas
