"""Testes da rolagem de eventos de viagem: categorias por gênero, tabelas consistentes, contas iguais às da planilha e a API."""

import random

import pytest

import app
from core import bestiario
from features.viagem import viagem

SITUACAO = {"area": "Média", "periodo": "Noite", "estacao": "Outono", "terreno": "Floresta",
            "situacao": "Acampado com fogueira"}


def test_categorias_por_genero():
    categorias = {c["id"]: c["nome"] for c in viagem.categorias()}
    assert categorias == {
        "escola_de_magia": "Escola de Magia",
        "fantasia": "Fantasia medieval",
        "star_wars": "Star Wars (viagem espacial)",
    }
    with pytest.raises(ValueError):
        viagem.tabelas("faroeste")


@pytest.mark.parametrize("categoria", [c["id"] for c in viagem.categorias()])
def test_tabelas_fecham_e_cobrem_todas_as_situacoes(categoria):
    t = viagem.tabelas(categoria)
    areas = [a["id"] for a in t["areas"]]
    for estacao in t["estacoes"]:
        assert sum(c["pesos"][estacao] for c in t["climas"]) == 100
    for area in areas:
        assert sum(x["pesos"][area] for x in t["tipos"]) == 100
    for tipo in t["tipos"]:
        assert len(t["eventos"][tipo["nome"]]) == 6
    # Toda categoria pedida por um tipo tem criatura possível em qualquer área, período e terreno.
    for categoria in {x["categoria"] for x in t["tipos"] if x["categoria"]}:
        candidatas = [c for c in t["criaturas"] if c["categoria"] == categoria]
        for area in areas:
            for periodo in t["atividade"]["Qualquer"]:
                for terreno in (x["id"] for x in t["terrenos"]):
                    assert sum(viagem.peso_da_criatura(t, c, area, periodo, terreno) for c in candidatas) > 0


@pytest.mark.parametrize("categoria", [c["id"] for c in viagem.categorias()])
def test_fichas_do_bestiario_existem(categoria):
    for criatura in viagem.tabelas(categoria)["criaturas"]:
        if criatura["bestiario_id"]:
            assert bestiario.ficha(criatura["bestiario_id"]) is not None, criatura["nome"]


def test_dia_da_simulacao():
    # Os mesmos dados da simulação feita na conversa: noite com neblina, nekkers.
    r = viagem.rolar("fantasia", SITUACAO, {"clima": 80, "evento": 11, "tipo": 71, "qual": 5, "criatura": 30, "intensidade": 4})
    assert [e["id"] for e in r["etapas"]] == ["clima", "evento", "tipo", "qual", "criatura", "intensidade"]
    assert r["clima"]["nome"] == "Neblina"
    assert r["acontece"]  # 11 + 2 (noite) + 1 (fogueira) + 2 (neblina) = 16 ≥ 14
    assert r["tipo"] == "Monstro"  # 71 + 10 + 10 = 91
    assert r["evento"]["nome"] == "Ataque da água ou do mato"
    assert r["criatura"]["nome"] == "Nekkers"
    assert r["intensidade"]["nome"] == "Encontro padrão"
    assert r["combate"]
    assert all(e["informado"] for e in r["etapas"])


def test_nada_acontece_para_na_segunda_etapa():
    r = viagem.rolar("fantasia", {**SITUACAO, "periodo": "Manhã", "situacao": "Na estrada"}, {"clima": 62, "evento": 13})
    assert r["clima"]["nome"] == "Chuva forte"
    assert not r["acontece"]  # 13 - 2 (manhã) - 1 (chuva) = 10 < 14
    assert [e["id"] for e in r["etapas"]] == ["clima", "evento"]
    assert r["narrar"][-1]["rotulo"] == "Cena"


def test_pista_mostra_quem_deixou_o_sinal_sem_intensidade():
    r = viagem.rolar("fantasia", {**SITUACAO, "periodo": "Madrugada"},
                     {"mudanca_clima": 2, "evento": 9, "tipo": 40, "qual": 2, "criatura": 88}, clima_atual="Neblina")
    assert r["etapas"][0]["id"] == "mudanca_clima" and r["clima"]["nome"] == "Neblina"
    assert r["tipo"] == "Pista / presságio"  # 40 + 15 + 10 = 65
    assert r["criatura"]["nome"] == "Lobisomem"
    assert r["intensidade"] is None and not r["combate"]


def test_clima_muda_no_seis_e_aviso_de_segundo_combate():
    r = viagem.rolar("fantasia", SITUACAO, {"mudanca_clima": 6, "clima": 5, "evento": 20, "tipo": 95, "intensidade": 6},
                     clima_atual="Neblina", combate_hoje=True, rng=random.Random(1))
    assert [e["id"] for e in r["etapas"]][:2] == ["mudanca_clima", "clima"]
    assert r["clima"]["nome"] == "Céu limpo"
    assert r["combate"] and r["avisos"]


def test_sorteio_com_semente_e_dados_invalidos():
    a = viagem.rolar("fantasia", SITUACAO, rng=random.Random(7))
    b = viagem.rolar("fantasia", SITUACAO, rng=random.Random(7))
    assert a == b
    with pytest.raises(ValueError):
        viagem.rolar("fantasia", SITUACAO, {"evento": 21})
    with pytest.raises(ValueError):
        viagem.rolar("fantasia", {**SITUACAO, "area": "Inexistente"})


def test_rotas_da_api():
    cliente = app.app.test_client()
    assert "fantasia" in [c["id"] for c in cliente.get("/api/viagem").get_json()["categorias"]]
    opcoes = cliente.get("/api/viagem/fantasia").get_json()
    assert [a["id"] for a in opcoes["areas"]] == ["Tranquila", "Média", "Perigosa", "Mortal"]
    assert cliente.get("/api/viagem/faroeste").status_code == 404
    resposta = cliente.post("/api/viagem/rolar", json={"categoria": "fantasia", "situacao": SITUACAO,
                                                       "dados": {"evento": 1, "clima": 1}})
    assert resposta.status_code == 200 and resposta.get_json()["acontece"] is False
    assert cliente.post("/api/viagem/rolar", json={"categoria": "fantasia", "situacao": {}}).status_code == 400
    assert cliente.post("/api/viagem/rolar", json={"categoria": "faroeste", "situacao": SITUACAO}).status_code == 400
    assert 'data-aba="viagem"' in cliente.get("/?genero=fantasia").get_data(as_text=True)


def test_previa_avisa_o_proximo_dado_e_o_que_nao_precisa():
    manha = {**SITUACAO, "periodo": "Manhã", "situacao": "Na estrada"}
    p = viagem.previa("fantasia", manha, {})
    assert p["proxima"] == "clima" and p["dispensadas"] == ["mudanca_clima"] and p["etapas"] == []
    # Nada acontece: tipo, evento, criatura e intensidade sobram.
    p = viagem.previa("fantasia", manha, {"clima": 62, "evento": 13})
    assert p["proxima"] is None
    assert p["dispensadas"] == ["mudanca_clima", "tipo", "qual", "criatura", "intensidade"]
    assert p["mensagem"].startswith("Nada acontece")
    # Tipo sem criatura: já avisa antes do d6 do evento.
    p = viagem.previa("fantasia", manha, {"clima": 62, "evento": 20, "tipo": 44})
    assert p["proxima"] == "qual" and p["dispensadas"] == ["mudanca_clima", "criatura", "intensidade"]
    # Pista: tem criatura, mas não intensidade.
    p = viagem.previa("fantasia", manha, {"clima": 62, "evento": 20, "tipo": 70})
    assert p["proxima"] == "qual" and p["dispensadas"] == ["mudanca_clima", "intensidade"]
    # Clima do dia já rolado: o d6 de mudança vem antes, e o d100 só é preciso no 6.
    p = viagem.previa("fantasia", manha, {}, clima_atual="Neblina")
    assert p["proxima"] == "mudanca_clima"
    p = viagem.previa("fantasia", manha, {"mudanca_clima": 3}, clima_atual="Neblina")
    assert p["proxima"] == "evento" and p["dispensadas"] == ["clima"]


def test_previa_e_rolagem_concordam():
    # O que a prévia dispensa não muda o resultado da rolagem: os dados extras são ignorados.
    manha = {**SITUACAO, "periodo": "Manhã", "situacao": "Na estrada"}
    dados = {"clima": 62, "evento": 13, "tipo": 99, "qual": 6, "criatura": 50, "intensidade": 6}
    p = viagem.previa("fantasia", manha, dados)
    r = viagem.rolar("fantasia", manha, dados)
    assert [e["id"] for e in r["etapas"]] == [e["id"] for e in p["etapas"]] == ["clima", "evento"]


def test_rota_da_previa():
    cliente = app.app.test_client()
    resposta = cliente.post("/api/viagem/previa", json={"categoria": "fantasia", "situacao": SITUACAO, "dados": {"clima": 1}})
    assert resposta.status_code == 200 and resposta.get_json()["proxima"] == "evento"
    resposta = cliente.post("/api/viagem/previa", json={"categoria": "fantasia", "situacao": SITUACAO, "dados": {"clima": 300}})
    assert resposta.status_code == 400


ESCOLA = {"area": "Proibida", "periodo": "Noite", "estacao": "Outono", "terreno": "Floresta", "situacao": "Em incursão"}


def test_escola_de_magia_noite_na_floresta():
    r = viagem.rolar("escola_de_magia", ESCOLA, {"clima": 80, "evento": 6, "tipo": 78, "qual": 1, "criatura": 60,
                                                 "intensidade": 4})
    assert r["clima"]["nome"] == "Neblina"
    assert r["acontece"]  # 6 + 2 (noite) + 1 (incursão) + 2 (neblina) = 11 ≥ 11
    assert r["tipo"] == "Magia das trevas"  # 78 + 10 + 10 = 98
    assert r["evento"]["nome"] == "Frio e escuridão"
    assert r["criatura"]["nome"] == "Dementador"
    assert r["criatura"]["bestiario_id"] == "fantasia/mortos_vivos/aparicao"
    assert r["intensidade"]["nome"] == "No terreno dela" and r["combate"]
    assert "na categoria Trevas" in r["etapas"][4]["detalhe"]


def test_escola_de_magia_lugar_protegido_e_criaturas_no_lugar_certo():
    # Na sala comunal de manhã, nem um 20 faz algo acontecer na rotina: 20 - 2 - 6 = 12 < 17.
    r = viagem.rolar("escola_de_magia", {**ESCOLA, "area": "Rotina", "periodo": "Manhã", "situacao": "Lugar protegido",
                                         "terreno": "Corredores"}, {"clima": 1, "evento": 20})
    assert not r["acontece"]
    t = viagem.tabelas("escola_de_magia")
    terrenos = {x["id"] for x in t["terrenos"]}
    for c in t["criaturas"]:
        assert set(c["terrenos"]) <= terrenos, c["nome"]
    # Acromântulas só na Floresta: nos corredores, à noite, o d100 alto não cai nelas.
    candidatas = [c for c in t["criaturas"] if c["categoria"] == "Criatura mágica"]
    pesos = [viagem.peso_da_criatura(t, c, "Mortal", "Noite", "Corredores") for c in candidatas]
    aranhas = next(c for c in candidatas if c["nome"] == "Acromântulas")
    assert pesos[candidatas.index(aranhas)] < max(pesos) / 3


def test_escola_de_magia_abre_na_pagina_do_genero():
    cliente = app.app.test_client()
    opcoes = cliente.get("/api/viagem/escola_de_magia").get_json()
    assert [a["id"] for a in opcoes["areas"]] == ["Rotina", "Fora de hora", "Proibida", "Mortal"]
    assert 'data-aba="viagem"' in cliente.get("/?genero=escola_de_magia").get_data(as_text=True)


STAR_WARS = {"area": "Fronteira", "periodo": "Reentrada", "estacao": "Rota de contrabando",
             "terreno": "Órbita e porto", "situacao": "Carga quente / procurados"}


def test_star_wars_viagem_espacial_e_rotulos():
    r = viagem.rolar("star_wars", STAR_WARS, {"clima": 50, "evento": 10, "tipo": 50, "qual": 1, "criatura": 40,
                                              "intensidade": 3})
    assert r["acontece"]  # 10 + 2 (Reentrada) + 2 (Carga quente) + 0 = 14 >= 11
    assert r["evento"] is not None
    assert r["criatura"] is not None
    assert r["narrar"][0]["rotulo"] == "Condição espacial"
    assert any(l["rotulo"] == "Encontro / força" for l in r["narrar"])
    assert "em rota de contrabando" in r["etapas"][0]["detalhe"]

    cliente = app.app.test_client()
    opcoes = cliente.get("/api/viagem/star_wars").get_json()
    assert opcoes["rotulos"]["area"] == "Zona galáctica"
    assert opcoes["rotulos"]["clima"] == "Condição espacial"
    assert opcoes["rotulos"]["criatura"] == "Encontro / força"
    assert [a["id"] for a in opcoes["areas"]] == ["Segura", "Movimentada", "Fronteira", "Hostil"]
    assert 'data-aba="viagem"' in cliente.get("/?genero=star_wars").get_data(as_text=True)

    # Fantasia mantém os rótulos padrão intactos.
    opcoes_fantasia = cliente.get("/api/viagem/fantasia").get_json()
    assert opcoes_fantasia["rotulos"]["clima"] == "Clima"
    assert opcoes_fantasia["rotulos"]["criatura"] == "Criatura"


def test_fantasia_com_np_da_campanha_puxa_direto_do_bestiario():
    # Com np_campanha=3 em Floresta (tipo Fera -> d100=58 ou Monstro -> d100=80), sorteia diretamente do bestiário.
    sorteados = set()
    for dado_c in (5, 25, 45, 65, 85, 99):
        r = viagem.rolar("fantasia", {**SITUACAO, "area": "Média", "terreno": "Floresta"},
                         {"clima": 10, "evento": 20, "tipo": 80, "qual": 1, "criatura": dado_c, "intensidade": 3},
                         np_campanha=3, tamanho_grupo="grupo")
        assert r["criatura"]["bestiario_id"].startswith("fantasia/")
        assert r["criatura"]["np_sugerido"] <= 6
        assert r["criatura"]["resumo_ficha"].startswith("NP ")
        sorteados.add(r["criatura"]["bestiario_id"])
    # Deve variar com criatura do bestiario e nunca trazer Lich (NP 14) ou Dragão Vermelho Adulto (NP 13) para NP 3.
    assert "fantasia/mortos_vivos/lich" not in sorteados
    assert "fantasia/dragoes/dragao_vermelho_adulto" not in sorteados
    assert len(sorteados) >= 3

    # Modo solo reduz a faixa de NP esperada (em Tranquila, Fera vai de 96 a 99; período Manhã -10, então tipo=98 + 0 ou Tarde).
    solo = viagem.rolar("fantasia", {**SITUACAO, "area": "Tranquila", "periodo": "Tarde", "terreno": "Estrada"},
                        {"clima": 10, "evento": 20, "tipo": 97, "qual": 1, "criatura": 50, "intensidade": 3},
                        np_campanha=4, tamanho_grupo="solo")
    assert solo["tipo"] == "Fera"
    assert solo["criatura"]["bestiario_id"].startswith("fantasia/feras/")
    assert solo["criatura"]["np_sugerido"] <= 4

    # Rota HTTP aceita np_campanha/tamanho_grupo e rejeita NP fora de 1..20.
    cliente = app.app.test_client()
    ok = cliente.post("/api/viagem/rolar", json={
        "categoria": "fantasia",
        "situacao": SITUACAO,
        "dados": {"clima": 10, "evento": 20, "tipo": 80, "qual": 1, "criatura": 40, "intensidade": 3},
        "np_campanha": 5,
        "tamanho_grupo": "grupo",
    })
    assert ok.status_code == 200
    assert ok.get_json()["criatura"]["resumo_ficha"].startswith("NP ")

    ruim = cliente.post("/api/viagem/rolar", json={
        "categoria": "fantasia",
        "situacao": SITUACAO,
        "np_campanha": 25,
    })
    assert ruim.status_code == 400
