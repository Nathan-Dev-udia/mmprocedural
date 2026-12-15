"""Gênero fantasia medieval: arranjos de magia, magias que acompanham o NP, raças, escudos e PJs."""

import random

import pytest

from core import data_loader, formatter, poderes, rules, validator
from core.geracao import generator, player


@pytest.fixture(scope="module")
def fantasia():
    return data_loader.carregar_genero("fantasia")


def _complicacoes():
    return [{"categoria": "motivacao", "nome": "Fé", "detalhe": ""},
            {"categoria": "complicacao", "nome": "Honra", "detalhe": "Nunca quebra a palavra dada."}]


def gerar_pj(dados, arquetipo="mago", np=5, foco=None, semente=1, riqueza="classe_media", **kwargs):
    arq = dados["jogador"]["arquetipos"][arquetipo]
    return player.gerar_personagem(dados, arquetipo, np, foco or arq["focos"][0]["id"], riqueza, _complicacoes(),
                                   rng=random.Random(semente), **kwargs)


# ---------------------------------------------------------------- arranjos (efeitos alternativos)

def _poder(custo, arranjo=None):
    return {"nome": "x", "custo_informado": custo, "ajustes": {}, **({"arranjo": arranjo} if arranjo else {})}


def test_arranjo_paga_o_mais_caro_e_1_pp_por_alternativo():
    # Cultista Arcano do Guia do Mestre: Dano à Distância 6 (12 PP) + 3 efeitos alternativos = Poderes 15.
    conjunto = {"dano": _poder(12, "Magia Negra"), "aflicao": _poder(12, "Magia Negra"),
                "teleporte": _poder(6, "Magia Negra"), "mover": _poder(12, "Magia Negra")}
    assert poderes.custo_total(conjunto) == 15
    papeis = poderes.papeis_no_arranjo(conjunto)
    assert papeis["dano"] == "principal"   # no empate, vale o primeiro
    assert sorted(papeis.values()).count("alternativo") == 3


def test_poderes_fora_de_arranjo_somam_normalmente():
    conjunto = {"a": _poder(10, "Arcana"), "b": _poder(4, "Arcana"), "c": _poder(3), "d": _poder(8, "Divina")}
    assert poderes.custo_total(conjunto) == 10 + 1 + 3 + 8


def test_validador_usa_o_custo_do_arranjo(fantasia):
    ficha = {"habilidades": {h: 0 for h in rules.HABILIDADES}, "vantagens": {}, "pericias": {},
             "poderes": {"a": _poder(10, "Arcana"), "b": _poder(9, "Arcana")}}
    custos, _, total = validator.calcular_custos(ficha)
    assert custos["poderes"] == 11 and total == 11


def test_exibicao_agrupa_o_arranjo(fantasia):
    pj = gerar_pj(fantasia, "mago", 5, "evocacao", implantes={"modo": "manual",
                  "ids": ["raio_de_fogo", "bola_de_fogo", "armadura_arcana"]})
    textos = formatter.exibicao(pj)["poderes"]
    principal = next(t for t in textos if "efeito principal" in t)
    alternativo = next(t for t in textos if "efeito alternativo" in t)
    assert textos.index(principal) < textos.index(alternativo)
    assert not any("Arranjo" in t for t in textos if t.startswith("Armadura arcana"))


# ---------------------------------------------------------------- magias que acompanham o NP

@pytest.mark.parametrize("np", [3, 5, 8, 10])
def test_magia_acompanha_o_np(fantasia, np):
    poder = player.poder_do_genero(fantasia, "raio_de_fogo", np)
    assert poder["graduacao"] == np and poder["ataque"]["efeito"] == np
    assert poder["custo_informado"] == 2 * np
    assert poder["ataque"]["pericia"] == "Combate à Distância: Magia"


def test_graduacao_minima_e_1(fantasia):
    assert player.poder_do_genero(fantasia, "armadura_arcana", 2)["graduacao"] == 1


def test_estatistica_do_genero_substitui_a_do_catalogo(fantasia):
    poder = player.poder_do_genero(fantasia, "misseis_magicos", 5)
    assert "força" in poder["nome"] and "Laser" not in poder["nome"]


# ---------------------------------------------------------------- raças

def test_raca_aplica_tracos_e_custa_pontos(fantasia):
    elfo = fantasia["jogador"]["racas"]["elfo"]
    pj = gerar_pj(fantasia, "ladino", 5, raca="elfo")
    assert pj["raca"] == {"id": "elfo", "nome": "Elfo"}
    assert {"visao_penumbra", "ancestralidade_feerica", "sentidos_agucados"} <= set(pj["ficha"]["poderes"])
    assert pj["ficha"]["habilidades"]["Agi"] >= 1
    assert pj["validacao"]["total_pp"] == rules.orcamento_de_jogador(5)
    # Agi, visão na penumbra (1 PP menos o desconto racial de 1 PP), feérica, sentidos, Percepção
    assert player.custo_da_raca(fantasia, elfo, 5) == 2 + 0 + 2 + 1 + 1
    anao = fantasia["jogador"]["racas"]["anao"]
    assert player.custo_da_raca(fantasia, anao, 5) == 5   # visão no escuro 3 (3 PP menos 1) fica como era


def test_escada_da_visao_no_escuro_tem_custo_da_casa(fantasia):
    poderes = fantasia["poderes_do_genero"]
    custos = {i: poderes[i]["poder"]["custo_informado"] for i in
              ("visao_penumbra", "visao_escuro", "olhos_de_gato", "olhos_da_noite", "visao_diabo")}
    assert custos == {"visao_penumbra": 0, "visao_escuro": 2, "olhos_de_gato": 3, "olhos_da_noite": 3,
                      "visao_diabo": 4}


def test_humano_nao_tem_tracos_e_e_o_padrao(fantasia):
    assert player.custo_da_raca(fantasia, fantasia["jogador"]["racas"]["humano"], 5) == 0
    assert gerar_pj(fantasia, "guerreiro")["raca"]["id"] == "humano"


def test_raca_com_poder_que_acompanha_o_np(fantasia):
    draconato = fantasia["jogador"]["racas"]["draconato"]
    assert player.custo_da_raca(fantasia, draconato, 8) > player.custo_da_raca(fantasia, draconato, 5)


def test_raca_desconhecida(fantasia):
    with pytest.raises(generator.GeneratorError, match="Raça"):
        gerar_pj(fantasia, raca="hobgoblin")


def test_nome_segue_a_raca(fantasia):
    nomes_anoes = set(fantasia["nomes"]["anao"]["nomes"])
    pj = gerar_pj(fantasia, "guerreiro", raca="anao")
    assert pj["nome"].split(" ")[0] in nomes_anoes


def test_generos_sem_raca_continuam_iguais(dados):
    pj = player.gerar_personagem(dados, "pistoleiro", 6, "duelista", "classe_media", _complicacoes_faroeste(),
                                 rng=random.Random(1))
    assert pj["raca"] is None
    assert player.racas(dados) == []


def _complicacoes_faroeste():
    return [{"categoria": "motivacao", "nome": "Justiça"}, {"categoria": "complicacao", "nome": "Honra"}]


# ---------------------------------------------------------------- equipamento

def test_escudo_soma_nas_defesas_ativas(fantasia):
    ficha = {"habilidades": {h: 0 for h in rules.HABILIDADES}, "equipamento": ["escudo"]}
    valores = validator.calcular(ficha, fantasia["equipamentos"])
    assert valores["defesas"]["Esquiva"] == 2 and valores["defesas"]["Aparar"] == 2


def test_escudo_que_estoura_o_np_sai_e_devolve_o_dinheiro(fantasia):
    pj = gerar_pj(fantasia, "guerreiro", 3, equipamento={"modo": "manual",
                  "ids": ["espada_longa", "cota_malha", "escudo_torre"]})
    assert "escudo_torre" not in pj["ficha"]["equipamento"]
    assert "Escudo de torre" in pj["dinheiro"]["fora_do_np"]
    assert pj["validacao"]["problemas"] == []


def test_preco_em_pecas_de_ouro(fantasia):
    assert formatter.dolares(120, "po") == "120 po"
    assert formatter.dolares(2.5, "po") == "2 po e 5 pp"
    assert formatter.dolares(2550, "eb") == "2.550eb"
    assert formatter.dolares(250, "$") == "$250"


def test_sorteio_nao_compra_municao_sem_arma(fantasia):
    municoes = {i["municao"] for i in fantasia["equipamentos"].values() if i.get("municao")}
    for semente in range(10):
        pj = gerar_pj(fantasia, "guerreiro", 5, "campeao", semente=semente, raca="anao")
        armas = {fantasia["equipamentos"][i].get("municao") for i in pj["ficha"]["equipamento"]}
        for item in pj["ficha"]["equipamento"]:
            if item in municoes:
                assert item in armas


# ---------------------------------------------------------------- todas as classes

@pytest.mark.parametrize("np", [3, 5, 8])
def test_todas_as_classes_e_subclasses_fecham_o_orcamento(fantasia, np):
    for arquetipo in fantasia["jogador"]["arquetipos"].values():
        for foco in arquetipo["focos"]:
            if np < player.np_minimo(fantasia, arquetipo, foco):
                continue   # abaixo do NP mínimo a ficha não sai (tests/test_np_minimo.py)
            for raca in ("humano", "elfo", "anao"):
                pj = gerar_pj(fantasia, arquetipo["id"], np, foco["id"], raca=raca)
                rel = pj["validacao"]
                assert rel["problemas"] == [], (arquetipo["id"], foco["id"], raca, rel["problemas"])
                assert rel["total_pp"] == rules.orcamento_de_jogador(np)


def test_conjuradores_recebem_a_magia_principal(fantasia):
    for arquetipo, magia in (("mago", "raio_de_fogo"), ("clerigo", "chama_sagrada"), ("druida", "chamar_relampago"),
                             ("bruxo", "rajada_mistica"), ("bardo", "zombaria_cruel")):
        pj = gerar_pj(fantasia, arquetipo, 5)
        assert magia in pj["ficha"]["poderes"], arquetipo


# ---------------------------------------------------------------- NPCs do bestiário

@pytest.mark.parametrize("arquetipo,faixa,total", [
    ("cultista", "Acólito", 12), ("cultista", "Feiticeiro do culto", 88), ("soldado", "Soldado", 45),
    ("bandido", "Bandido", 32), ("demonio", "Demônio brutamontes", 100), ("dragao", "Dragão", 88),
])
def test_fichas_base_batem_com_o_livro(fantasia, arquetipo, faixa, total):
    base = next(f for f in fantasia["arquetipos"][arquetipo]["faixas"] if f["nome"] == faixa)
    rel = validator.validar(base["ficha"], base["np"], fantasia["equipamentos"])
    assert rel["total_pp"] == total
    assert rel["problemas"] == []


def test_protecao_das_armaduras_reflete_as_equivalencias_do_catalogo(fantasia):
    protecoes = {
        "acolchoada": 1,
        "couro": 1,
        "couro_batido": 2,
        "gibao_peles": 2,
        "camisao_malha": 2,
        "brunea": 3,
        "peitoral": 4,
        "cota_malha": 3,
        "meia_armadura": 5,
        "cota_talas": 4,
        "placas": 6,
    }
    for item_id, protecao in protecoes.items():
        armadura = fantasia["equipamentos"][item_id]
        assert armadura["protecao"] == protecao
        assert armadura["custo"] == protecao


def test_npcs_de_todos_os_arquetipos_e_nps(fantasia):
    for arquetipo in fantasia["arquetipos"].values():
        for np in generator.nps_disponiveis(fantasia, arquetipo):
            grupo = generator.gerar_grupo(fantasia, arquetipo["id"], np, "aleatorio", 3, random.Random(np))
            for npc in grupo["npcs"]:
                assert npc["validacao"]["problemas"] == [], (arquetipo["id"], np)


def test_habilidade_ausente_nao_sobe(fantasia):
    for semente in range(6):
        for arquetipo in ("esqueleto", "zumbi"):
            grupo = generator.gerar_grupo(fantasia, arquetipo, 6, "aleatorio", 2, random.Random(semente))
            assert all(n["ficha"]["habilidades"]["Vig"] == rules.HABILIDADE_MINIMA for n in grupo["npcs"])


# ---------------------------------------------------------------- tipo de NPC (módulo principal escolhido)

def test_tipo_escolhido_vira_o_principal_de_todos(fantasia):
    grupo = generator.gerar_grupo(fantasia, "dragao", 10, "aleatorio", 4, random.Random(1), tipo="dragao_relampago")
    assert len(grupo["npcs"]) == 4
    assert all(n["modulos"][0]["id"] == "dragao_relampago" for n in grupo["npcs"])
    assert not any("repetem" in a for a in grupo["avisos"])


def test_tipo_que_nao_existe_no_np(fantasia):
    with pytest.raises(generator.GeneratorError, match="tipo"):
        generator.gerar_grupo(fantasia, "lobo", 3, "aleatorio", 2, random.Random(1), tipo="dragao_relampago")


def test_tipos_listam_so_os_principais(fantasia):
    tipos = {m["id"] for m in generator.tipos_do_arquetipo(fantasia, "dragao", 10)}
    assert "dragao_relampago" in tipos
    assert all(fantasia["modulos"][t].get("papel", "ambos") != "extra" for t in tipos)


# ---------------------------------------------------------------- caçador de monstros (referencias/dd/The witcher.docx)

def test_cacador_de_monstros_segue_a_ficha_de_referencia(fantasia):
    pj = gerar_pj(fantasia, "bruxo", 7, "cacador_monstros", variante="lobo")
    poderes = pj["ficha"]["poderes"]
    papeis = poderes_mod_papeis(poderes)
    assert papeis["igni"] == "principal" and poderes["igni"]["graduacao"] == 7
    assert {papeis[s] for s in ("quen", "aard", "axii")} == {"alternativo"}
    assert "rajada_mistica" not in poderes   # não fez pacto
    assert "Especialidade: Bruxo" in pj["ficha"]["pericias"]
    assert {"Ritualista", "Artífice", "Rastrear"} <= set(pj["ficha"]["vantagens"])


def test_vibora_tem_o_axii_como_sinal_base(fantasia):
    """Na Víbora o Axii (sem Grau Limitado, alcance de Percepção) é o principal e o Sinal mais forte."""
    pj = gerar_pj(fantasia, "bruxo", 7, "cacador_monstros", variante="vibora")
    poderes = pj["ficha"]["poderes"]
    papeis = poderes_mod_papeis(poderes)
    assert "axii" not in poderes and "igni" not in poderes
    assert papeis["axii_vibora"] == "principal" and poderes["axii_vibora"]["graduacao"] == 7
    assert poderes["axii_vibora"]["ataque"]["tipo"] == "percepcao"
    assert papeis["igni_vibora"] == "alternativo" and poderes["igni_vibora"]["graduacao"] == 6
    assert "Controlado" in poderes["axii_vibora"]["nome"] and "Grau Limitado" not in poderes["axii_vibora"]["nome"]


def test_grifo_tem_os_sinais_um_grau_acima(fantasia):
    lobo = gerar_pj(fantasia, "bruxo", 7, "cacador_monstros", variante="lobo")["ficha"]["poderes"]
    grifo = gerar_pj(fantasia, "bruxo", 7, "cacador_monstros", variante="grifo")["ficha"]["poderes"]
    assert grifo["igni"]["graduacao"] == lobo["igni"]["graduacao"] == 7
    for sinal in ("aard", "axii", "quen"):
        assert grifo[sinal]["graduacao"] == lobo[sinal]["graduacao"] + 1, sinal
    assert grifo["yrden"]["graduacao"] == 6
    papeis = poderes_mod_papeis(grifo)
    assert papeis["igni"] == "principal" and papeis["aard"] == "alternativo"
    assert "Escola do Grifo" in grifo["aard"]["descricao"]


def test_axii_da_escola_nao_aparece_solto(fantasia):
    ids = {i["id"] for i in player.implantes_do_jogador(fantasia)}
    assert "axii" in ids and "axii_vibora" not in ids and "igni_vibora" not in ids


def poderes_mod_papeis(poderes_da_ficha):
    return poderes.papeis_no_arranjo(poderes_da_ficha)


def test_complicacao_fixa_sempre_sorteada(fantasia):
    for semente in range(10):
        sorteadas = player.sortear_complicacoes(fantasia, "bruxo", random.Random(semente), foco_id="cacador_monstros")
        assert any(c["nome"] == "Preconceito" and "odiado" in c["detalhe"] for c in sorteadas)


def test_kit_de_bruxo_traz_os_itens_com_estatistica(fantasia):
    pj = gerar_pj(fantasia, "bruxo", 5, "cacador_monstros", variante="lobo")
    equipamento = pj["ficha"]["equipamento"]
    assert {"kit_bruxo", "espada_prata", "espada_longa", "couro_batido"} <= set(equipamento)
    assert {"pocao_andorinha", "elixir_trovoada", "elixir_gato", "oleo_necrofago", "oleo_fera"} <= set(equipamento)
    compras = {c["id"]: c["preco"] for c in pj["dinheiro"]["compras"]}
    # O kit vem da escola: em vez dos 120 po, deixa metade do dinheiro do Aventureiro (150 po)
    assert compras["kit_bruxo"] == 75 and "espada_prata" not in compras   # paga o pacote, não as peças
    assert "veio da origem do personagem por 75 po (preço normal 120 po)" in formatter.texto_dinheiro(pj["dinheiro"])
    ataques = {a["nome"] for a in pj["validacao"]["valores"]["ataques"]}
    assert {"Espada de prata", "Espada longa"} <= ataques
    assert pj["validacao"]["valores"]["protecao"] == 2

    # Até o Camponês (30 po) sai da escola com o kit, por 15 po
    pobre = gerar_pj(fantasia, "bruxo", 5, "cacador_monstros", variante="urso", riqueza="trabalhador")
    assert {c["id"]: c["preco"] for c in pobre["dinheiro"]["compras"]}["kit_bruxo_urso"] == 15


def test_sorteio_guarda_parte_do_dinheiro(fantasia):
    """O equipamento sorteado nunca gasta tudo: os essenciais deixam 5% e os extras deixam 15% do dinheiro."""
    for riqueza in ("trabalhador", "classe_media"):
        for arquetipo, dados_arq in fantasia["jogador"]["arquetipos"].items():
            for semente in range(3):
                pj = gerar_pj(fantasia, arquetipo, 5, dados_arq["focos"][0]["id"], semente, riqueza)
                dinheiro = pj["dinheiro"]
                assert dinheiro["restante"] >= round(dinheiro["inicial"] * player.PARTE_MINIMA, 2), (arquetipo, riqueza)
    # Com dinheiro sobrando para os essenciais, o arqueiro compra a cota de malha e ainda guarda dinheiro
    arqueiro = gerar_pj(fantasia, "guerreiro", 5, "arqueiro")
    assert "cota_malha" in arqueiro["ficha"]["equipamento"] and arqueiro["dinheiro"]["restante"] > 0


def test_ficha_explica_protecao_da_armadura_na_resistencia(fantasia):
    pj = gerar_pj(fantasia, "bruxo", 5, "cacador_monstros", variante="lobo")
    exibicao = formatter.exibicao(pj)
    assert "Resistência" in exibicao["defesas"]
    assert "Proteção +2 de Couro batido" in exibicao["defesas"]


def test_kit_escolhido_a_mao(fantasia):
    pj = gerar_pj(fantasia, "bruxo", 5, "cacador_monstros", variante="lobo",
                  equipamento={"modo": "manual", "ids": ["kit_bruxo"]})
    assert pj["dinheiro"]["gasto"] == 120
    assert "espada_prata" in pj["ficha"]["equipamento"]


# ---------------------------------------------------------------- escolas do caçador de monstros

ESCOLAS = ["lobo", "gato", "grifo", "vibora", "urso", "manticora", "lince", "garca"]


@pytest.mark.parametrize("np", [4, 5, 8])   # o caçador de monstros começa no NP 4
@pytest.mark.parametrize("escola", ESCOLAS)
def test_todas_as_escolas_fecham_o_orcamento(fantasia, np, escola):
    pj = gerar_pj(fantasia, "bruxo", np, "cacador_monstros", variante=escola)
    assert pj["validacao"]["problemas"] == []
    assert pj["validacao"]["total_pp"] == rules.orcamento_de_jogador(np)
    assert pj["estilo"]["nome"].startswith("Caçador de monstros · Escola")


def test_vibora_troca_as_espadas_por_adagas(fantasia):
    pj = gerar_pj(fantasia, "bruxo", 6, "cacador_monstros", variante="vibora")
    equipamento = set(pj["ficha"]["equipamento"])
    assert {"kit_bruxo_vibora", "adaga_longa_prata", "adaga_longa"} <= equipamento
    assert not equipamento & {"espada_prata", "espada_longa"}
    assert "Combate Corpo-a-Corpo: Adagas" in pj["ficha"]["pericias"]
    assert "Combate Corpo-a-Corpo: Espadas" not in pj["ficha"]["pericias"]
    assert {"Investigação", "Furtividade"} <= set(pj["ficha"]["pericias"])


def test_urso_usa_cota_de_malha_e_grifo_ganha_yrden(fantasia):
    urso = gerar_pj(fantasia, "bruxo", 6, "cacador_monstros", variante="urso")
    assert "cota_malha" in urso["ficha"]["equipamento"] and "Ataque Poderoso" in urso["ficha"]["vantagens"]
    grifo = gerar_pj(fantasia, "bruxo", 6, "cacador_monstros", variante="grifo")
    assert "yrden" in grifo["ficha"]["poderes"]


def test_lince_treina_a_besta(fantasia):
    pj = gerar_pj(fantasia, "bruxo", 6, "cacador_monstros", variante="lince")
    assert "besta_leve" in pj["ficha"]["equipamento"]
    assert "Combate à Distância: Bestas" in pj["ficha"]["pericias"]


def test_escola_sorteada_quando_nao_escolhida(fantasia):
    nomes = {gerar_pj(fantasia, "bruxo", 5, "cacador_monstros", semente=s)["estilo"]["nome"] for s in range(12)}
    assert len(nomes) > 1 and all("Escola" in n for n in nomes)


def test_escola_que_nao_existe(fantasia):
    with pytest.raises(generator.GeneratorError):
        gerar_pj(fantasia, "bruxo", 5, "cacador_monstros", variante="escola_do_pato")


def test_complicacao_da_escola_entra_no_sorteio(fantasia):
    for semente in range(10):
        sorteadas = player.sortear_complicacoes(fantasia, "bruxo", random.Random(semente),
                                                foco_id="cacador_monstros", variante_id="gato")
        nomes = [c["nome"] for c in sorteadas]
        assert "Preconceito" in nomes and "Reputação" in nomes


def test_subclasses_sem_escola_continuam_iguais(fantasia):
    pj = gerar_pj(fantasia, "bruxo", 5, "lamina", variante="lobo")   # variante ignorada sem escolas
    assert pj["estilo"]["nome"] == "Pacto da lâmina"


# ---------------------------------------------------------------- armas pelo guia de gadgets

@pytest.mark.parametrize("arma,custo", [("adaga", 2), ("espada_longa", 3), ("machado_batalha", 5),
                                        ("martelo_guerra", 4), ("maca", 3), ("bordao", 3), ("chicote", 5),
                                        ("arco_longo", 6), ("besta_leve", 6), ("funda", 2), ("rede", 3)])
def test_custo_das_armas_bate_com_o_guia_de_gadgets(fantasia, arma, custo):
    assert fantasia["equipamentos"][arma]["custo"] == custo


def test_armas_tem_descritor_e_critico_da_perigosa(fantasia):
    for item in fantasia["equipamentos"].values():
        ataque = item.get("ataque")
        if not ataque:
            continue
        assert ataque.get("descritor"), item["id"]
        perigosa = sum(int(q.partition(" ")[2] or 1) for q in ataque.get("qualidades", []) if q.startswith("Perigosa"))
        assert ataque["critico"] == 20 - perigosa, item["id"]
        for qualidade in ataque.get("qualidades", []):
            assert qualidade.split(" ")[0] in rules.QUALIDADES_DE_ARMA, (item["id"], qualidade)


@pytest.mark.parametrize("arma,dano", [("adaga", 1), ("espada_curta", 2), ("espada_longa", 3), ("espada_grande", 4),
                                       ("machado_grande", 4), ("arco_curto", 2), ("besta_pesada", 4)])
def test_dano_segue_o_dado_do_dnd(fantasia, arma, dano):
    assert fantasia["equipamentos"][arma]["ataque"]["efeito"] == dano


def test_ficha_mostra_tipo_de_dano_e_qualidades(fantasia):
    pj = gerar_pj(fantasia, "guerreiro", 6, equipamento={"modo": "manual", "ids": ["machado_batalha"]})
    machado = next(a for a in pj["validacao"]["valores"]["ataques"] if a["nome"] == "Machado de batalha")
    texto = formatter.texto_ataque(machado)
    assert "corte" in texto and "Perigosa, Quebrar" in texto and "crítico 19–20" in texto


def test_dinheiro_da_fantasia_em_pecas_de_ouro_prata_e_cobre():
    from core import formatter
    assert [formatter.dolares(v, "po") for v in (79.2, 79.25, 1500, 0.5, 0.04, 0, -2.3)] == \
        ["79 po e 2 pp", "79 po, 2 pp e 5 pc", "1.500 po", "5 pp", "4 pc", "0 po", "–2 po e 3 pp"]
    assert formatter.dolares(79.2, "$") == "$79,20"


def _media_das_habilidades(fantasia, arquetipo, foco, np, vezes=12):
    racas = list(fantasia["jogador"]["racas"])
    somas = {}
    for semente in range(vezes):
        pj = gerar_pj(fantasia, arquetipo, np, foco, semente=semente, raca=racas[semente % len(racas)])
        for habilidade, valor in pj["ficha"]["habilidades"].items():
            somas[habilidade] = somas.get(habilidade, 0) + valor / vezes
    return somas


@pytest.mark.parametrize("np", [5, 8])
def test_habilidades_combinam_com_a_classe(fantasia, np):
    # A sobra do orçamento não cai nas habilidades que a classe despreza (o Intelecto do bárbaro).
    barbaro = _media_das_habilidades(fantasia, "barbaro", "totemico", np)
    assert barbaro["For"] > barbaro["Pre"] > barbaro["Int"] and barbaro["Int"] < 1
    arqueiro = _media_das_habilidades(fantasia, "guerreiro", "arqueiro", np)
    assert arqueiro["Des"] > arqueiro["For"]
    paladino = _media_das_habilidades(fantasia, "paladino", "devocao", np)
    assert paladino["For"] > paladino["Pre"]
    cavaleiro_arcano = _media_das_habilidades(fantasia, "guerreiro", "cavaleiro_arcano", np)
    assert cavaleiro_arcano["For"] > cavaleiro_arcano["Int"]


def test_barbaro_treina_a_pericia_da_arma_que_carrega(fantasia):
    # O sorteio pode, raramente, gastar a sobra em vantagens opcionais; o que importa é a regra geral.
    fracos = []
    for semente in range(40):
        pj = gerar_pj(fantasia, "barbaro", 5, "totemico", semente=semente)
        principal = next(a for a in pj["validacao"]["valores"]["ataques"] if a["nome"] != "Desarmado")
        if principal["bonus"] < 2:
            fracos.append((semente, principal["nome"], principal["bonus"], principal["dano"]))
    assert len(fracos) <= 2, fracos


def test_halfling_e_pequeno_e_paga_o_saldo_do_tamanho(fantasia):
    halfling = fantasia["jogador"]["racas"]["halfling"]
    # Agilidade +1 (2 PP), Sorte (1 PP) e Pequeno (3 PP, o saldo dos traços; o Encolhimento 4 Inato custaria 9)
    assert player.custo_da_raca(fantasia, halfling, 5) == 6
    assert "tamanho_pequeno" in gerar_pj(fantasia, "ladino", 5, "ladrao", raca="halfling")["ficha"]["poderes"]
    pj = gerar_pj(fantasia, "ladino", 5, "ladrao", raca="halfling")
    valores, ficha = pj["validacao"]["valores"], pj["ficha"]
    assert pj["validacao"]["problemas"] == [] and pj["validacao"]["total_pp"] == 75
    assert valores["habilidades"]["For"] == ficha["habilidades"]["For"] - 1
    assert valores["defesas"]["Esquiva"] == (ficha["habilidades"]["Agi"] + ficha.get("defesas_compradas", {}).get("Esquiva", 0) + 2)
    furtividade = valores["pericias"]["Furtividade"]
    assert furtividade["circunstancia"] == 4
    assert furtividade["total"] == ficha["habilidades"]["Agi"] + ficha["pericias"].get("Furtividade", 0) + 4
    assert valores["pericias"]["Intimidação"]["circunstancia"] == -2
    # A circunstância não conta no limite de perícia do NP.
    limite = next(c for c in pj["validacao"]["limites"] if c["nome"] == "Perícia Furtividade")
    assert limite["valor"] == furtividade["total"] - 4
    humano = gerar_pj(fantasia, "ladino", 5, "ladrao", raca="humano")
    assert "circunstancia" not in str({k: v for k, v in humano["validacao"]["valores"]["pericias"].items()
                                       if v.get("circunstancia")})
def test_golias_e_minotauro_sao_grandes_e_pagam_o_saldo_do_tamanho(fantasia):
    golias = fantasia["jogador"]["racas"]["golias"]
    minotauro = fantasia["jogador"]["racas"]["minotauro"]
    # Golias: Vigor +1 (2 PP), Tolerância Maior (1 PP), Atletismo 2 (1 PP) e Grande (3 PP, saldo líquido: +8 For/Vig, -4 defesas, -2 Furtividade, +1 Intimidação = 3 PP)
    assert player.custo_da_raca(fantasia, golias, 5) == 7
    # Minotauro: Força +1 (2 PP), Ataque Poderoso (1 PP), Intimidação 2 (1 PP) e Grande (3 PP)
    assert player.custo_da_raca(fantasia, minotauro, 5) == 7

    assert "tamanho_grande" in gerar_pj(fantasia, "guerreiro", 5, "campeao", raca="golias")["ficha"]["poderes"]
    assert "tamanho_grande" in gerar_pj(fantasia, "barbaro", 5, "furioso", raca="minotauro")["ficha"]["poderes"]

    pj = gerar_pj(fantasia, "ladino", 5, "ladrao", raca="golias")
    valores, ficha = pj["validacao"]["valores"], pj["ficha"]
    assert pj["validacao"]["problemas"] == [] and pj["validacao"]["total_pp"] == 75
    assert valores["habilidades"]["For"] == ficha["habilidades"]["For"] + 2
    assert valores["habilidades"]["Vig"] == ficha["habilidades"]["Vig"] + 2
    assert valores["defesas"]["Esquiva"] == (ficha["habilidades"]["Agi"] + ficha.get("defesas_compradas", {}).get("Esquiva", 0) - 2)
    assert valores["defesas"]["Aparar"] == (ficha["habilidades"]["Lut"] + ficha.get("defesas_compradas", {}).get("Aparar", 0) - 2)
    furtividade = valores["pericias"]["Furtividade"]
    assert furtividade["circunstancia"] == -4
    assert valores["pericias"]["Intimidação"]["circunstancia"] == 2
    # A circunstância não conta no limite de perícia do NP.
    limite = next(c for c in pj["validacao"]["limites"] if c["nome"] == "Perícia Furtividade")
    assert limite["valor"] == furtividade["total"] + 4

    pj_m = gerar_pj(fantasia, "barbaro", 5, "furioso", raca="minotauro")
    assert pj_m["validacao"]["problemas"] == [] and pj_m["validacao"]["total_pp"] == 75
    valores_m, ficha_m = pj_m["validacao"]["valores"], pj_m["ficha"]
    assert valores_m["habilidades"]["For"] == ficha_m["habilidades"]["For"] + 2
    assert valores_m["habilidades"]["Vig"] == ficha_m["habilidades"]["Vig"] + 2


# ---------------------------------------------------------------- divindades

def _dominios_do_clerigo(fantasia):
    return [f["id"] for f in fantasia["jogador"]["arquetipos"]["clerigo"]["focos"]]


@pytest.mark.parametrize("np", [3, 5, 8])
def test_todas_as_divindades_do_clerigo_fecham_o_orcamento(fantasia, np):
    for divindade in fantasia["divindades"]["por_id"].values():
        for dominio in divindade["dominios"]:
            pj = gerar_pj(fantasia, "clerigo", np, dominio, divindade=divindade["id"])
            assert pj["validacao"]["problemas"] == [], (divindade["id"], dominio, pj["validacao"]["problemas"])
            assert pj["validacao"]["total_pp"] == rules.orcamento_de_jogador(np)


@pytest.mark.parametrize("np", [3, 5, 8])
def test_qualquer_classe_com_qualquer_divindade_fecha_o_orcamento(fantasia, np):
    for arquetipo in fantasia["jogador"]["arquetipos"].values():
        if arquetipo["id"] == "clerigo":
            continue
        for semente, divindade in enumerate(fantasia["divindades"]["por_id"]):
            pj = gerar_pj(fantasia, arquetipo["id"], np, semente=semente, divindade=divindade)
            assert pj["validacao"]["problemas"] == [], (arquetipo["id"], divindade, pj["validacao"]["problemas"])
            assert pj["validacao"]["total_pp"] == rules.orcamento_de_jogador(np)


def test_todo_panteao_tem_divindade_para_cada_dominio_do_clerigo(fantasia):
    for panteao in fantasia["divindades"]["panteoes"]:
        concedidos = {d for i in panteao["divindades"] for d in fantasia["divindades"]["por_id"][i]["dominios"]}
        # Domínios ausentes de propósito (o maia não tem deus da forja) ficam de fora, e só eles.
        faltam = set(_dominios_do_clerigo(fantasia)) - concedidos
        assert faltam == set(panteao["dominios_ausentes"]), panteao["id"]


def test_clerigo_sem_pedido_sorteia_divindade_do_dominio(fantasia):
    for semente in range(10):
        pj = gerar_pj(fantasia, "clerigo", 5, "tempestade", semente=semente, panteao="nordico")
        divindade = fantasia["divindades"]["por_id"][pj["divindade"]["id"]]
        assert "tempestade" in divindade["dominios"] and divindade["panteao"]["id"] == "nordico"


def test_clerigo_nao_fica_sem_divindade(fantasia):
    with pytest.raises(generator.GeneratorError, match="precisa de uma divindade"):
        gerar_pj(fantasia, "clerigo", 5, "vida", divindade="nenhuma")


def test_clerigo_so_tem_dominio_da_sua_divindade(fantasia):
    with pytest.raises(generator.GeneratorError, match="Thor não concede"):
        gerar_pj(fantasia, "clerigo", 5, "vida", divindade="thor")


def test_divindade_que_nao_existe(fantasia):
    with pytest.raises(generator.GeneratorError):
        gerar_pj(fantasia, "barbaro", 5, divindade="zeuz")


def test_outras_classes_ficam_sem_divindade_por_padrao(fantasia):
    pj = gerar_pj(fantasia, "barbaro", 5)
    assert pj["divindade"] is None
    assert not any(c["detalhe"].startswith("Dogma") for c in pj["complicacoes"])


def test_arma_do_deus_e_a_principal_do_clerigo(fantasia):
    pj = gerar_pj(fantasia, "clerigo", 5, "luz", divindade="apolo")
    assert pj["ficha"]["equipamento"][0] == "arco_longo"


@pytest.mark.parametrize("np", [3, 5, 8])
def test_clerigo_treina_a_arma_do_deus_e_a_magia(fantasia, np):
    for divindade, pericia in (("thor", "Combate Corpo-a-Corpo: Maças"), ("apolo", "Combate à Distância: Arcos"),
                               ("odin", "Combate Corpo-a-Corpo: Lanças")):
        info = fantasia["divindades"]["por_id"][divindade]
        pj = gerar_pj(fantasia, "clerigo", np, info["dominios"][0], divindade=divindade)
        pericias = pj["ficha"]["pericias"]
        # Treinada: tem graduações ou o ataque com ela já está no limite do NP (a vantagem Ataque à Distância do
        # clérigo pode bastar para o arco).
        arma = fantasia["equipamentos"][info["arma"]]["nome"]
        limite = next(l for l in pj["validacao"]["limites"] if l["nome"] == f"{arma}: ataque + dano")
        assert pericias.get(pericia, 0) > 0 or limite["valor"] == limite["maximo"], (divindade, pericias)


def test_barbaro_de_apolo_treina_o_arco_de_reserva(fantasia):
    pj = gerar_pj(fantasia, "barbaro", 5, divindade="apolo")
    assert pj["ficha"]["pericias"].get("Combate à Distância: Arcos", 0) > 0


def test_barbaro_de_apolo_leva_o_arco_de_reserva(fantasia):
    for semente in range(5):
        pj = gerar_pj(fantasia, "barbaro", 5, semente=semente, divindade="apolo")
        equipamento = pj["ficha"]["equipamento"]
        assert equipamento[0] in fantasia["jogador"]["arquetipos"]["barbaro"]["armas"]["principais"]
        assert "arco_longo" in equipamento


def test_barbaro_de_chaac_luta_com_o_machado_do_deus(fantasia):
    for semente in range(5):
        pj = gerar_pj(fantasia, "barbaro", 5, semente=semente, divindade="chaac")
        assert pj["ficha"]["equipamento"][0] == "machado_batalha"


def test_dogma_entra_nas_complicacoes_e_na_descricao(fantasia):
    pj = gerar_pj(fantasia, "paladino", 5, divindade="tyr")
    dogma = pj["complicacoes"][-1]
    assert dogma["nome"] == "Honra" and dogma["detalhe"].startswith("Dogma de Tyr:")
    assert "Serve a Tyr" in pj["descricao"]
    assert "de Tyr" in formatter.texto(pj)


def test_dominios_do_compendio_valem_para_o_clerigo(fantasia):
    assert fantasia["divindades"]["por_id"]["hefesto"]["dominios"] == ["forja"]
    assert fantasia["divindades"]["por_id"]["hades"]["dominios"] == ["sepultura", "morte"]
    pj = gerar_pj(fantasia, "clerigo", 5, "forja", divindade="hefesto")
    assert pj["ficha"]["equipamento"][0] == "martelo_guerra"


def test_divindade_com_dominio_desconhecido_e_erro(fantasia):
    bruto = {"classe_dos_dominios": "clerigo", "obrigatoria_para": ["clerigo"], "dominios_pendentes": [],
             "panteoes": [{"id": "x", "nome": "X", "descricao": "", "divindades": [
                 {"id": "deus", "nome": "Deus", "titulo": "T", "dominios": ["cozinha"], "arma": "maca",
                  "prioridades": [], "simbolo": "S", "dogma": {"nome": "Honra", "detalhe": "D"}}]}]}
    erros = []
    data_loader._conferir_divindades(bruto, fantasia["jogador"], fantasia["vantagens"], fantasia["equipamentos"],
                                     {"Honra"}, erros)
    assert any("domínio desconhecido 'cozinha'" in e for e in erros)
