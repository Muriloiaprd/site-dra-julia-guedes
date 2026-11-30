from hangar.orbita import (
    ORBITA_LOCAL,
    ORBITA_NO_AR,
    ORBITA_PARADO,
    Projeto,
    Recurso,
    Rota,
    alertas,
    halo,
    orbita,
    para_sistema,
    placar,
    tamanho_planeta,
    velocidade,
)

MB = 1024 * 1024


def test_tamanho_planeta_escala_log_com_limites():
    assert tamanho_planeta(None) == 8
    assert tamanho_planeta(500_000) == 8
    assert tamanho_planeta(10**9) == 20
    assert tamanho_planeta(10**12) == 20
    assert 8 < tamanho_planeta(161 * MB) < 20


def test_velocidade_parado_nao_gira_e_cresce_com_commits():
    assert velocidade(0) == 0
    assert 0 < velocidade(1) < velocidade(12) <= 24
    assert velocidade(10_000) == 24


def test_orbita_por_estado():
    no_ar = Projeto("a", "A", "#000", rotas=[Rota("p", "https://x", "producao")], dias_sem_commit=1)
    local = Projeto("b", "B", "#000", rotas=[Rota("l", "http://127.0.0.1", "local")], dias_sem_commit=1)
    parado = Projeto("c", "C", "#000", rotas=[Rota("p", "https://x", "producao")], dias_sem_commit=41)
    arquivado = Projeto("d", "D", "#000", arquivado=True)
    assert orbita(no_ar) == ORBITA_NO_AR
    assert orbita(local) == ORBITA_LOCAL
    assert orbita(parado) == ORBITA_PARADO
    assert orbita(arquivado) == ORBITA_PARADO


def test_alertas_e_halo():
    p = Projeto(
        "a", "A", "#000",
        recursos=[Recurso("Armazenamento", 85, 100), Recurso("Transferência", 96, 100)],
        rotas=[Rota("Produção", "https://x", "producao", ok=False)],
    )
    lista = alertas(p)
    assert {a["nivel"] for a in lista} == {"critico", "atencao"}
    assert any("não responde" in a["texto"] for a in lista)
    assert halo(lista) == "critico"
    assert halo([{"nivel": "atencao", "texto": "x"}]) == "atencao"
    assert halo([]) is None


def test_rota_nunca_checada_nao_alerta():
    p = Projeto("a", "A", "#000", rotas=[Rota("Produção", "https://x", "producao", ok=None)])
    assert alertas(p) == []


def test_para_sistema_e_placar():
    caiu = para_sistema(Projeto("a", "A", "#000", commits_7d=2, rotas=[Rota("P", "https://x", "producao", ok=False)]))
    girando = para_sistema(Projeto("b", "B", "#000", commits_7d=5))
    parado = para_sistema(Projeto("c", "C", "#000", dias_sem_commit=60))
    assert caiu["estado"] == "caiu"
    assert parado["estado"] == "parado 60d"
    assert placar([caiu, girando, parado]) == {"girando": 1, "caiu": 1, "parado": 1}


def test_rota_local_desligada_nao_e_queda():
    p = Projeto("a", "A", "#000", commits_7d=3, rotas=[Rota("Local", "http://127.0.0.1:5000", "local", ok=False)])
    d = para_sistema(p)
    assert d["alertas"] == []
    assert d["estado"] == "desligado"
    assert d["orbita"] == ORBITA_LOCAL


def test_servico_do_pc_ligado_fica_na_orbita_interna_e_desligado_nao_alerta():
    ligado = Projeto("a", "A", "#000", rotas=[Rota("iPhone", "https://x:443", "iphone", ok=True)])
    desligado = Projeto("b", "B", "#000", rotas=[Rota("iPhone", "https://x:10000", "iphone", ok=False)])
    assert orbita(ligado) == ORBITA_NO_AR
    d = para_sistema(desligado)
    assert d["orbita"] == ORBITA_LOCAL
    assert d["estado"] == "desligado"
    assert d["alertas"] == []


def test_pausado_vai_para_fora_sem_alerta():
    p = Projeto("a", "A", "#000", pausado=True, dias_sem_commit=90)
    d = para_sistema(p)
    assert d["orbita"] == ORBITA_PARADO
    assert d["estado"] == "pausado"
    assert d["alertas"] == []


def test_placar_nao_conta_quieto_como_parado():
    quieto = para_sistema(Projeto("q", "Q", "#000", commits_7d=0, dias_sem_commit=5))
    assert placar([quieto]) == {"girando": 0, "caiu": 0, "parado": 0}
