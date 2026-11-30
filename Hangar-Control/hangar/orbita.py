"""Traduz os dados de um projeto na linguagem visual do sistema orbital.

Tudo aqui é função pura (sem banco, sem rede) para dar para testar fácil:
- tamanho do planeta  = quanto ocupa no banco (escala log)
- velocidade da órbita = commits dos últimos 7 dias (0 = parado, não gira)
- órbita              = estado (1 no ar, 2 desligado/local, 3 parado/arquivado)
- halo                = alerta aberto ("critico" vermelho, "atencao" amarelo)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

RAIO_MIN = 8.0  # 1 MB ou menos (ou sem banco)
RAIO_MAX = 20.0  # 1 GB ou mais
DIAS_PARADO = 30
ATENCAO_PCT = 80.0
CRITICO_PCT = 95.0

ORBITA_NO_AR = 1
ORBITA_LOCAL = 2
ORBITA_PARADO = 3

# Só produção (hospedada na internet) "cai". Serviço do PC (iPhone/local) desligado é escolha,
# então vira "desligado", sem alerta.
PUBLICAS = ("producao",)


@dataclass
class Regras:
    """Limites ajustáveis na tela Controle."""

    atencao_pct: float = ATENCAO_PCT
    critico_pct: float = CRITICO_PCT
    dias_parado: int = DIAS_PARADO
    falhas_para_cair: int = 2


@dataclass
class Recurso:
    nome: str
    usado: float
    limite: float | None
    unidade: str = "B"

    @property
    def pct(self) -> float | None:
        if not self.limite:
            return None
        return max(0.0, min(100.0, self.usado / self.limite * 100))


@dataclass
class Rota:
    nome: str
    url: str
    tipo: str = "producao"  # producao | iphone | local | repo | docs
    monitorar: bool = True
    ok: bool | None = None  # None = nunca checada


@dataclass
class Projeto:
    slug: str
    nome: str
    cor: str
    proposito: str = ""
    arquivado: bool = False
    pausado: bool = False  # desligado de propósito: vai para fora, mas sem alerta de "parado"
    bytes_banco: int | None = None
    commits_7d: int = 0
    dias_sem_commit: int | None = None
    recursos: list[Recurso] = field(default_factory=list)
    rotas: list[Rota] = field(default_factory=list)
    regras: Regras = field(default_factory=Regras)


def tamanho_planeta(bytes_banco: int | None) -> float:
    """Raio em unidades do SVG: 1 MB -> 8, 1 GB -> 20, em escala logarítmica."""
    if not bytes_banco or bytes_banco <= 1_000_000:
        return RAIO_MIN
    t = (math.log10(bytes_banco) - 6) / 3  # 1e6..1e9
    return round(RAIO_MIN + max(0.0, min(1.0, t)) * (RAIO_MAX - RAIO_MIN), 1)


def velocidade(commits_7d: int) -> float:
    """Graus por segundo. Sem commit na semana o planeta fica parado."""
    if commits_7d <= 0:
        return 0.0
    return round(min(24.0, 3 + 4 * math.log2(1 + commits_7d)), 2)


def esta_parado(p: Projeto) -> bool:
    return p.dias_sem_commit is not None and p.dias_sem_commit > p.regras.dias_parado


def orbita(p: Projeto) -> int:
    """Interna = no ar agora (produção ou serviço do PC respondendo); meio = desligado; fora = parado."""
    if p.arquivado or p.pausado or esta_parado(p):
        return ORBITA_PARADO
    monitoradas = [r for r in p.rotas if r.monitorar]
    if any(r.tipo == "producao" for r in monitoradas) or any(r.ok for r in monitoradas):
        return ORBITA_NO_AR
    return ORBITA_LOCAL


def alertas(p: Projeto) -> list[dict]:
    """Frases curtas, sempre com texto (a cor nunca é a única pista)."""
    lista: list[dict] = []
    for r in p.rotas:
        # rota local desligada não é queda: é o projeto desligado de propósito
        if r.monitorar and r.tipo in PUBLICAS and r.ok is False:
            lista.append({"nivel": "critico", "texto": f"{r.nome} não responde", "chave": f"rota:{r.url}"})
    for rec in p.recursos:
        pct = rec.pct
        if pct is None:
            continue
        if pct >= p.regras.critico_pct:
            lista.append({"nivel": "critico", "texto": f"{rec.nome} em {pct:.0f}%", "chave": f"recurso:{rec.nome}"})
        elif pct >= p.regras.atencao_pct:
            lista.append({"nivel": "atencao", "texto": f"{rec.nome} em {pct:.0f}%", "chave": f"recurso:{rec.nome}"})
    if esta_parado(p) and not (p.arquivado or p.pausado):
        lista.append({"nivel": "atencao", "texto": f"sem commit há {p.dias_sem_commit} dias", "chave": "parado"})
    return lista


def halo(lista_alertas: list[dict]) -> str | None:
    niveis = {a["nivel"] for a in lista_alertas}
    if "critico" in niveis:
        return "critico"
    if "atencao" in niveis:
        return "atencao"
    return None


def estado_texto(p: Projeto, lista_alertas: list[dict]) -> str:
    """O rótulo curto que aparece embaixo do planeta e na lista."""
    if any(a["nivel"] == "critico" and "responde" in a["texto"] for a in lista_alertas):
        return "caiu"
    if p.arquivado:
        return "arquivado"
    if p.pausado:
        return "pausado"
    if esta_parado(p):
        return f"parado {p.dias_sem_commit}d"
    if orbita(p) == ORBITA_NO_AR:
        return "no ar"
    if any(r.monitorar and r.ok is False for r in p.rotas):
        return "desligado"
    return "local"


def para_sistema(p: Projeto) -> dict:
    """O que o front precisa para desenhar o planeta."""
    lista = alertas(p)
    return {
        "slug": p.slug,
        "nome": p.nome,
        "cor": p.cor,
        "proposito": p.proposito,
        "raio": tamanho_planeta(p.bytes_banco),
        "velocidade": velocidade(p.commits_7d),
        "orbita": orbita(p),
        "halo": halo(lista),
        "estado": estado_texto(p, lista),
        "alertas": lista,
        "commits_7d": p.commits_7d,
        "recursos": [
            {"nome": r.nome, "usado": r.usado, "limite": r.limite, "unidade": r.unidade, "pct": r.pct}
            for r in p.recursos
        ],
        "rotas": [{"nome": r.nome, "url": r.url, "tipo": r.tipo, "ok": r.ok} for r in p.rotas],
    }


def placar(planetas: list[dict]) -> dict:
    """girando = teve commit na semana; caiu = produção fora do ar; parado = na órbita de fora.

    Quem não teve commit na semana mas não está parado (ex.: só sem mexer há poucos dias)
    não entra em nenhuma das três contas.
    """
    caiu = sum(1 for p in planetas if p["estado"] == "caiu")
    parado = sum(1 for p in planetas if p["orbita"] == ORBITA_PARADO and p["estado"] != "caiu")
    girando = sum(1 for p in planetas if p["velocidade"] > 0 and p["estado"] != "caiu" and p["orbita"] != ORBITA_PARADO)
    return {"girando": girando, "caiu": caiu, "parado": parado}
