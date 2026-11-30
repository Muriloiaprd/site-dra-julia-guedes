"""Aba Energia: nenhum teste desliga o PC de verdade (o comando é trocado por uma lista)."""

from datetime import datetime, timedelta

import pytest

from hangar import energia

SEG = datetime(2026, 11, 30, 23, 0)  # segunda-feira


@pytest.fixture()
def comandos(monkeypatch):
    feitos = []

    def falso(args):
        feitos.append(args)
        return 4321 if args[0] == "powershell" else 0

    monkeypatch.setattr(energia, "_comando", falso)
    return feitos


@pytest.fixture()
def pushes(monkeypatch):
    from hangar import avisos

    enviados = []
    monkeypatch.setattr(avisos, "enviar", lambda con, titulo, corpo, url="", tag="": enviados.append((titulo, url)) or 1)
    return enviados


def test_comando_real_e_bloqueado_nos_testes():
    with pytest.raises(RuntimeError):
        energia._comando(["shutdown", "/a"])


def test_comandos_de_cada_acao():
    assert energia.comando_da_acao("desligar")[:5] == ["shutdown", "/s", "/f", "/t", "30"]
    assert energia.comando_da_acao("reiniciar")[:5] == ["shutdown", "/r", "/f", "/t", "30"]
    sus = energia.comando_da_acao("suspender")
    assert sus[0] == "powershell" and "SetSuspendState('Suspend'" in sus[-1] and "Start-Sleep -Seconds 10" in sus[-1]


def test_agora_cria_pendencia_e_cancelar_aborta(con, comandos):
    energia.executar(con, "desligar", "agora", SEG)
    p = energia.pendente(con, SEG + timedelta(seconds=10))
    assert p["acao"] == "desligar" and p["segundos"] == 20
    assert energia.cancelar_proxima(con) == "Cancelado. O PC continua ligado."
    assert comandos[-1] == ["shutdown", "/a"]
    # suspender cancela matando o processo que espera
    energia.executar(con, "suspender", "agora", datetime.now())
    energia.cancelar_pendente(con)
    assert comandos[-1] == ["taskkill", "/PID", "4321", "/F"]
    # pendência vencida some sozinha
    energia.executar(con, "reiniciar", "agora", SEG)
    assert energia.pendente(con, SEG + timedelta(minutes=5)) is None


def test_proxima_da_repeticao_com_dias_e_virada():
    ag = {"ativa": 1, "tipo": "repetir", "hora": "23:30", "dias": "01234", "quando": None}
    assert energia.proxima(ag, SEG) == datetime(2026, 11, 30, 23, 30)
    sex = datetime(2026, 12, 4, 23, 45)  # sexta depois do horário: pula sáb e dom
    assert energia.proxima(ag, sex) == datetime(2026, 12, 7, 23, 30)
    assert energia.dias_texto("01234") == "seg a sex" and energia.dias_texto("02") == "seg, qua"


def test_aviso_uma_vez_e_execucao_na_hora(con, comandos, pushes):
    energia.criar_repeticao(con, "desligar", "23:30", "01234", agora=SEG)
    assert energia.verificar(con, datetime(2026, 11, 30, 23, 20)) == []
    energia.verificar(con, datetime(2026, 11, 30, 23, 26))
    energia.verificar(con, datetime(2026, 11, 30, 23, 27))
    assert pushes == [("O PC vai desligar às 23:30", "/central/energia")]
    feito = energia.verificar(con, datetime(2026, 11, 30, 23, 30, 20))
    assert feito == ["desligar executado (2026-11-30T23:30)"] and comandos[-1][:2] == ["shutdown", "/s"]
    assert energia.verificar(con, datetime(2026, 11, 30, 23, 31)) == []  # não repete no mesmo horário
    prox = energia.proximas(con, datetime(2026, 11, 30, 23, 31))[0]
    assert prox["alvo"] == datetime(2026, 12, 1, 23, 30)


def test_pular_a_proxima_e_horario_perdido(con, comandos, pushes):
    ag = energia.criar_repeticao(con, "reiniciar", "23:30", "0123456", agora=SEG)
    energia.pular_repeticao(con, ag)
    assert energia.verificar(con, datetime(2026, 11, 30, 23, 27)) == []  # pulada não avisa
    assert energia.verificar(con, datetime(2026, 11, 30, 23, 30)) == ["reiniciar pulado (2026-11-30T23:30)"]
    assert comandos == []
    # dia seguinte o PC estava desligado às 23:30: não roda atrasado
    feito = energia.verificar(con, datetime(2026, 12, 2, 9, 0))
    assert feito == ["reiniciar perdido (2026-12-01T23:30)"] and comandos == []
    texto = energia.registro(con)[0]["resultado"]
    assert texto.startswith("perdido")


def test_uma_vez_agendar_cancelar_e_validar(con, comandos, pushes):
    with pytest.raises(energia.ErroEnergia):
        energia.agendar_uma_vez(con, "desligar", SEG - timedelta(minutes=1), agora=SEG)
    with pytest.raises(energia.ErroEnergia):
        energia.criar_repeticao(con, "desligar", "25:00", "0")
    with pytest.raises(energia.ErroEnergia):
        energia.criar_repeticao(con, "desligar", "22:00", "")
    quando = energia.quando_por_texto(hora="22:00", agora=SEG)  # já passou hoje: vai para amanhã
    assert quando == datetime(2026, 12, 1, 22, 0)
    energia.agendar_uma_vez(con, "suspender", energia.quando_por_texto(minutos="30", agora=SEG), agora=SEG)
    assert energia.cancelar_proxima(con, SEG).startswith("Cancelado: suspender às 23:30")
    assert energia.proximas(con, SEG) == []
    energia.agendar_uma_vez(con, "desligar", SEG + timedelta(minutes=10), agora=SEG)
    energia.verificar(con, SEG + timedelta(minutes=10))
    assert energia.proximas(con, SEG + timedelta(minutes=11)) == []  # uma vez: depois de rodar, sai da lista


def test_religar_repeticao_nao_executa_o_que_passou(con, comandos, pushes):
    ag = energia.criar_repeticao(con, "desligar", "23:30", "0123456", agora=SEG)
    energia.alternar_repeticao(con, ag, SEG)  # desliga
    assert energia.verificar(con, datetime(2026, 11, 30, 23, 30)) == []
    energia.alternar_repeticao(con, ag, datetime(2026, 12, 3, 10, 0))  # religa dias depois
    assert energia.verificar(con, datetime(2026, 12, 3, 10, 0, 20)) == [] and comandos == []


def test_telas_da_aba_energia(cliente, comandos, pushes):
    assert "Nada agendado" in cliente.get("/central/energia").get_data(as_text=True)
    r = cliente.post("/central/energia/agendar", data={"acao": "desligar", "minutos": "30"}, follow_redirects=True)
    html = r.get_data(as_text=True)
    assert "Agendado: desligar o PC às" in html and "Próximo:" in html
    assert "Cancelado: desligar" in cliente.post("/central/energia/cancelar", follow_redirects=True).get_data(as_text=True)
    r = cliente.post("/central/energia/repetir", data={"acao": "reiniciar", "hora": "23:30", "dias": ["0", "1", "2", "3", "4"]},
                     follow_redirects=True)
    assert "Reiniciar · 23:30" in r.get_data(as_text=True) and "seg a sex" in r.get_data(as_text=True)
    assert "Repetição desligada." in cliente.post("/central/energia/repetir/1/ligar", follow_redirects=True).get_data(as_text=True)
    assert "Repetição apagada." in cliente.post("/central/energia/repetir/1/apagar", follow_redirects=True).get_data(as_text=True)
    r = cliente.post("/central/energia/agora", data={"acao": "reiniciar"}, follow_redirects=True)
    assert "O PC vai reiniciar em 30 segundos." in r.get_data(as_text=True) and comandos[-1][:2] == ["shutdown", "/r"]
    assert "Cancelado. O PC continua ligado." in cliente.post("/central/energia/cancelar", follow_redirects=True).get_data(as_text=True)
    assert "Ação desconhecida" in cliente.post("/central/energia/agora", data={"acao": "explodir"}, follow_redirects=True).get_data(as_text=True)
    assert cliente.post("/central/energia/repetir/1/qualquer").status_code in (302, 404)
