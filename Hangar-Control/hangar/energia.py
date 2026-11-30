"""Aba Energia: desligar, reiniciar e suspender o PC, agora, agendado uma vez ou repetindo em dias da semana.

Os comandos do Windows saem todos por `_comando` (os testes trocam essa função e, por garantia, nada roda
com o pytest carregado). Os agendamentos ficam no banco e quem dispara é a thread da agenda (agenda.py),
que chama `verificar` a cada passo: 5 minutos antes manda push, na hora executa. Horário que passou com o
PC desligado ou dormindo não roda atrasado, só fica anotado como perdido.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta

from hangar import repositorio as repo

log = logging.getLogger("hangar.energia")

ACOES = {
    "desligar": {"rotulo": "Desligar", "verbo": "desligar", "espera": 30},
    "reiniciar": {"rotulo": "Reiniciar", "verbo": "reiniciar", "espera": 30},
    "suspender": {"rotulo": "Suspender", "verbo": "suspender", "espera": 10},
}
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]  # weekday() 0..6
AVISO_ANTES = timedelta(minutes=5)
TOLERANCIA = timedelta(minutes=2)  # passou disso sem executar (PC desligado/dormindo) = perdido
MAX_ANTECEDENCIA = timedelta(days=30)
SEM_JANELA = 0x08000000  # CREATE_NO_WINDOW


class ErroEnergia(ValueError):  # noqa: N818 (nome em português)
    """Pedido inválido; a mensagem vai para a tela."""


# ── comandos do Windows ─────────────────────────────────────────────


def _comando(args: list[str]) -> int | None:
    """Roda o comando sem janela. Devolve o código de saída, ou o pid quando fica rodando (suspender)."""
    if "pytest" in sys.modules:  # garantia: teste nunca desliga o PC de verdade
        raise RuntimeError("comando de energia chamado durante os testes")
    if args[0] == "powershell":
        p = subprocess.Popen(args, creationflags=SEM_JANELA, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return p.pid
    return subprocess.run(args, creationflags=SEM_JANELA, capture_output=True, timeout=15).returncode


def comando_da_acao(acao: str) -> list[str]:
    espera = ACOES[acao]["espera"]
    if acao == "desligar":
        return ["shutdown", "/s", "/f", "/t", str(espera), "/c", "Hangar: o PC vai desligar."]
    if acao == "reiniciar":
        return ["shutdown", "/r", "/f", "/t", str(espera), "/c", "Hangar: o PC vai reiniciar."]
    script = (f"Start-Sleep -Seconds {espera}; Add-Type -AssemblyName System.Windows.Forms; "
              "[System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false)")
    return ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script]


# ── registro e pendência ────────────────────────────────────────────


def anotar(con: sqlite3.Connection, acao: str, origem: str, resultado: str, quando: datetime | None = None) -> None:
    with con:
        con.execute("INSERT INTO energia_registro (quando, acao, origem, resultado) VALUES (?, ?, ?, ?)",
                    ((quando or datetime.now()).isoformat(timespec="seconds"), acao, origem, resultado))


def pendente(con: sqlite3.Connection, agora: datetime | None = None) -> dict | None:
    """A ação que está em contagem regressiva (já mandada ao Windows), se ainda não passou da hora."""
    agora = agora or datetime.now()
    bruto = repo.ler_config(con, "energia_pendente")
    if not bruto:
        return None
    try:
        p = json.loads(bruto)
        ate = datetime.fromisoformat(p["ate"])
    except (ValueError, KeyError):
        ate = agora - timedelta(seconds=1)
        p = {}
    if ate < agora - timedelta(seconds=5):
        repo.gravar_config(con, "energia_pendente", "")
        return None
    return {**p, "ate_dt": ate, "segundos": max(0, int((ate - agora).total_seconds()))}


def executar(con: sqlite3.Connection, acao: str, origem: str, agora: datetime | None = None) -> str:
    """Manda a ação ao Windows agora (com a espera de segurança) e guarda a pendência."""
    if acao not in ACOES:
        raise ErroEnergia("Ação desconhecida.")
    agora = agora or datetime.now()
    ate = agora + timedelta(seconds=ACOES[acao]["espera"])
    try:
        saida = _comando(comando_da_acao(acao))
    except Exception as e:  # noqa: BLE001 (registrar e mostrar)
        anotar(con, acao, origem, f"falhou: {e}"[:200], agora)
        raise ErroEnergia(f"Não consegui {ACOES[acao]['verbo']} o PC: {e}") from e
    if acao != "suspender" and saida not in (0, None):
        anotar(con, acao, origem, f"falhou: o Windows respondeu {saida}", agora)
        raise ErroEnergia(f"O Windows recusou ({saida}). Talvez já exista um desligamento agendado no PC.")
    repo.gravar_config(con, "energia_pendente", json.dumps(
        {"acao": acao, "ate": ate.isoformat(timespec="seconds"), "pid": saida if acao == "suspender" else None}))
    anotar(con, acao, origem, f"enviado: em {ACOES[acao]['espera']} s", agora)
    return f"O PC vai {ACOES[acao]['verbo']} em {ACOES[acao]['espera']} segundos."


def cancelar_pendente(con: sqlite3.Connection) -> bool:
    p = pendente(con)
    if p is None:
        return False
    if p.get("acao") == "suspender" and p.get("pid"):
        _comando(["taskkill", "/PID", str(int(p["pid"])), "/F"])
    else:
        _comando(["shutdown", "/a"])
    repo.gravar_config(con, "energia_pendente", "")
    anotar(con, p.get("acao", "?"), "cancelar", "cancelado")
    return True


# ── agendamentos ────────────────────────────────────────────────────


def _hora(texto: str) -> tuple[int, int]:
    try:
        h, m = (int(x) for x in texto.strip().split(":"))
    except ValueError as e:
        raise ErroEnergia("Hora inválida. Use HH:MM.") from e
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ErroEnergia("Hora inválida. Use HH:MM.")
    return h, m


def agendar_uma_vez(con: sqlite3.Connection, acao: str, quando: datetime, agora: datetime | None = None) -> int:
    agora = agora or datetime.now()
    if acao not in ACOES:
        raise ErroEnergia("Ação desconhecida.")
    quando = quando.replace(second=0, microsecond=0)
    if quando <= agora:
        raise ErroEnergia("Escolha um horário no futuro.")
    if quando - agora > MAX_ANTECEDENCIA:
        raise ErroEnergia("Dá para agendar até 30 dias à frente.")
    with con:
        cur = con.execute("INSERT INTO energia_agendas (acao, tipo, quando, criado_em) VALUES (?, 'uma_vez', ?, ?)",
                          (acao, quando.isoformat(timespec="minutes"), agora.isoformat(timespec="seconds")))
    return cur.lastrowid


def quando_por_texto(minutos: str = "", hora: str = "", agora: datetime | None = None) -> datetime:
    """'daqui a N minutos' ou 'às HH:MM' (hoje, ou amanhã se já passou)."""
    agora = agora or datetime.now()
    if minutos:
        try:
            n = int(minutos)
        except ValueError as e:
            raise ErroEnergia("Minutos inválidos.") from e
        if not 1 <= n <= 24 * 60:
            raise ErroEnergia("Escolha de 1 a 1440 minutos.")
        return agora + timedelta(minutes=n)
    h, m = _hora(hora)
    alvo = agora.replace(hour=h, minute=m, second=0, microsecond=0)
    return alvo if alvo > agora else alvo + timedelta(days=1)


def criar_repeticao(con: sqlite3.Connection, acao: str, hora: str, dias: list[str] | str,
                    agora: datetime | None = None) -> int:
    agora = agora or datetime.now()
    if acao not in ACOES:
        raise ErroEnergia("Ação desconhecida.")
    h, m = _hora(hora)
    dias_ok = "".join(sorted({d for d in "".join(dias) if d in "0123456"}))
    if not dias_ok:
        raise ErroEnergia("Escolha pelo menos um dia da semana.")
    with con:
        cur = con.execute(
            "INSERT INTO energia_agendas (acao, tipo, hora, dias, criado_em) VALUES (?, 'repetir', ?, ?, ?)",
            (acao, f"{h:02d}:{m:02d}", dias_ok, agora.isoformat(timespec="seconds")))
    return cur.lastrowid


def proxima(ag: sqlite3.Row | dict, depois_de: datetime) -> datetime | None:
    """A primeira ocorrência estritamente depois de `depois_de`."""
    if not ag["ativa"]:
        return None
    if ag["tipo"] == "uma_vez":
        quando = datetime.fromisoformat(ag["quando"])
        return quando if quando > depois_de else None
    h, m = _hora(ag["hora"])
    base = depois_de.replace(hour=h, minute=m, second=0, microsecond=0)
    for i in range(8):
        alvo = base + timedelta(days=i)
        if alvo > depois_de and str(alvo.weekday()) in ag["dias"]:
            return alvo
    return None


def _referencia(ag) -> datetime:
    """Depois de quando procurar a próxima: a última ocorrência tratada ou a criação."""
    return datetime.fromisoformat(ag["executado_em"] or ag["criado_em"])


def dias_texto(dias: str) -> str:
    if dias == "0123456":
        return "todo dia"
    if dias == "01234":
        return "seg a sex"
    if dias == "56":
        return "sáb e dom"
    return ", ".join(DIAS[int(d)] for d in dias)


def verificar(con: sqlite3.Connection, agora: datetime | None = None) -> list[str]:
    """Um passo da agenda: avisa 5 min antes e executa na hora. Devolve o que aconteceu (para o log)."""
    from hangar import avisos

    agora = agora or datetime.now()
    feito: list[str] = []
    for ag in con.execute("SELECT * FROM energia_agendas WHERE ativa = 1 ORDER BY id").fetchall():
        alvo = proxima(ag, _referencia(ag))
        if alvo is None:
            if ag["tipo"] == "uma_vez":
                with con:
                    con.execute("UPDATE energia_agendas SET ativa = 0 WHERE id = ?", (ag["id"],))
            continue
        verbo = ACOES[ag["acao"]]["verbo"]
        origem = "agendado" if ag["tipo"] == "uma_vez" else "repetição"
        if agora >= alvo:
            marca = alvo.isoformat(timespec="minutes")
            if agora - alvo > TOLERANCIA:
                anotar(con, ag["acao"], origem, f"perdido: era às {alvo:%H:%M} de {alvo:%d/%m} e o PC estava desligado ou dormindo", agora)
                feito.append(f"{verbo} perdido ({marca})")
            elif ag["pular_proxima"]:
                anotar(con, ag["acao"], origem, f"pulado: era às {alvo:%H:%M}", agora)
                feito.append(f"{verbo} pulado ({marca})")
            else:
                try:
                    executar(con, ag["acao"], origem, agora)
                    feito.append(f"{verbo} executado ({marca})")
                except ErroEnergia as e:
                    feito.append(f"{verbo} falhou: {e}")
            with con:
                con.execute("UPDATE energia_agendas SET executado_em = ?, pular_proxima = 0, ativa = ? WHERE id = ?",
                            (marca, 0 if ag["tipo"] == "uma_vez" else 1, ag["id"]))
        elif alvo - agora <= AVISO_ANTES and ag["avisado_em"] != alvo.isoformat(timespec="minutes") and not ag["pular_proxima"]:
            try:
                avisos.enviar(con, f"O PC vai {verbo} às {alvo:%H:%M}", "Toque para cancelar ou pular esta vez.",
                              url="/central/energia", tag=f"energia-{ag['id']}")
            except Exception:  # noqa: BLE001 (sem push, segue)
                log.exception("push da energia falhou")
            with con:
                con.execute("UPDATE energia_agendas SET avisado_em = ? WHERE id = ?",
                            (alvo.isoformat(timespec="minutes"), ag["id"]))
            feito.append(f"aviso: {verbo} às {alvo:%H:%M}")
    return feito


def proximas(con: sqlite3.Connection, agora: datetime | None = None) -> list[dict]:
    """Todas as agendas ativas com a próxima vez, da mais perto para a mais longe."""
    agora = agora or datetime.now()
    saida = []
    for ag in con.execute("SELECT * FROM energia_agendas ORDER BY id").fetchall():
        alvo = proxima(ag, _referencia(ag)) if ag["ativa"] else None
        if ag["tipo"] == "uma_vez" and alvo is None:
            continue
        saida.append({**dict(ag), "alvo": alvo, "rotulo": ACOES[ag["acao"]]["rotulo"], "verbo": ACOES[ag["acao"]]["verbo"],
                      "dias_texto": dias_texto(ag["dias"]) if ag["tipo"] == "repetir" else "",
                      "falta_min": int((alvo - agora).total_seconds() // 60) if alvo else None})
    return sorted(saida, key=lambda a: (a["alvo"] is None, a["alvo"] or agora))


def cancelar_proxima(con: sqlite3.Connection, agora: datetime | None = None) -> str:
    """O botão Cancelar do topo: a contagem em curso, ou a próxima agendada (uma vez = apaga; repetição = pula)."""
    if cancelar_pendente(con):
        return "Cancelado. O PC continua ligado."
    lista = [a for a in proximas(con, agora) if a["alvo"] and not a["pular_proxima"]]
    if not lista:
        return "Não havia nada agendado."
    a = lista[0]
    with con:
        if a["tipo"] == "uma_vez":
            con.execute("DELETE FROM energia_agendas WHERE id = ?", (a["id"],))
        else:
            con.execute("UPDATE energia_agendas SET pular_proxima = 1 WHERE id = ?", (a["id"],))
    anotar(con, a["acao"], "cancelar", f"cancelado o das {a['alvo']:%H:%M}")
    return f"Cancelado: {a['verbo']} às {a['alvo']:%H:%M}." + (" A repetição continua nos outros dias." if a["tipo"] == "repetir" else "")


def alternar_repeticao(con: sqlite3.Connection, ag_id: int, agora: datetime | None = None) -> bool:
    agora = agora or datetime.now()
    ag = con.execute("SELECT * FROM energia_agendas WHERE id = ? AND tipo = 'repetir'", (ag_id,)).fetchone()
    if ag is None:
        raise ErroEnergia("Repetição não encontrada.")
    nova = 0 if ag["ativa"] else 1
    with con:
        # religar começa a contar de agora: não executa o que passou enquanto estava desligada
        con.execute("UPDATE energia_agendas SET ativa = ?, executado_em = ?, pular_proxima = 0 WHERE id = ?",
                    (nova, agora.isoformat(timespec="minutes") if nova else ag["executado_em"], ag_id))
    return bool(nova)


def pular_repeticao(con: sqlite3.Connection, ag_id: int) -> bool:
    ag = con.execute("SELECT pular_proxima FROM energia_agendas WHERE id = ? AND tipo = 'repetir'", (ag_id,)).fetchone()
    if ag is None:
        raise ErroEnergia("Repetição não encontrada.")
    with con:
        con.execute("UPDATE energia_agendas SET pular_proxima = ? WHERE id = ?", (0 if ag["pular_proxima"] else 1, ag_id))
    return not ag["pular_proxima"]


def apagar_agenda(con: sqlite3.Connection, ag_id: int) -> None:
    with con:
        con.execute("DELETE FROM energia_agendas WHERE id = ?", (ag_id,))


def registro(con: sqlite3.Connection, limite: int = 10) -> list[dict]:
    return [{**dict(r), "rotulo": ACOES.get(r["acao"], {}).get("rotulo", r["acao"]),
             "quando_rel": repo.quando_relativo(r["quando"])}
            for r in con.execute("SELECT * FROM energia_registro ORDER BY quando DESC, id DESC LIMIT ?", (limite,))]
