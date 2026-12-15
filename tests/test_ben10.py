"""Testes do gênero Ben 10 (playtest do Ben 10 Beyond RPG convertido para M&M 3e [Casa])."""

import random

import pytest

from core import data_loader
from core.geracao import generator, player

ESPECIES_DO_PLAYTEST = {"auguraviano", "galvan", "humano", "kineceleran", "necrofriggiano", "pyronite", "tetramand"}
ARQUETIPOS_DO_PLAYTEST = {"brigao", "fora_da_lei", "prodigio", "protetor", "tecnocerebro"}


@pytest.fixture(scope="module")
def dados():
    return data_loader.carregar_genero("ben10")


def _gerar(dados, arquetipo, foco, raca, np=6, semente=42, **kwargs):
    rng = random.Random(semente)
    complicacoes = player.sortear_complicacoes(dados, arquetipo, rng, foco_id=foco)
    return player.gerar_personagem(dados, arquetipo, np, foco, "encanador", complicacoes, raca=raca, rng=rng,
                                   **kwargs)


def test_genero_carrega_com_tiers_como_np_e_todo_poder_tem_custo(dados):
    assert "ben10" in data_loader.generos_disponiveis()
    assert dados["configuracoes"]["nps_jogador"] == [6, 8, 10, 12, 14]   # Tiers D, C, B, A, S
    assert dados["configuracoes"]["equipamento"] == "pontos"
    for poder_id in dados["poderes_do_genero"]:
        for np in dados["configuracoes"]["nps_jogador"]:
            assert player.poder_do_genero(dados, poder_id, np)["custo_informado"] is not None, poder_id


def test_especies_e_arquetipos_do_playtest_estao_todos_la(dados):
    especies = {r["id"] for r in player.racas(dados)}
    assert ESPECIES_DO_PLAYTEST <= especies
    assert len(especies) > len(ESPECIES_DO_PLAYTEST)        # mais as espécies [Casa] da série
    assert ARQUETIPOS_DO_PLAYTEST | {"portador_do_omnitrix"} == set(dados["jogador"]["arquetipos"])
    for raca in player.racas(dados):
        assert raca["complicacao"]["nome"] and raca["complicacao"]["detalhe"], raca["id"]
        assert raca["implantes"]["essenciais"] or raca["implantes"]["opcionais"], raca["id"]
    assert dados["jogador"]["racas"]["galvan"]["tamanho"] == "pequeno"


@pytest.mark.parametrize("np", [6, 10, 14])
def test_todos_os_arquetipos_estilos_e_especies_geram_fichas_validas(dados, np):
    for arquetipo in dados["jogador"]["arquetipos"].values():
        for foco in arquetipo["focos"]:
            for especie in dados["jogador"]["racas"]:
                ficha = _gerar(dados, arquetipo["id"], foco["id"], especie, np=np)
                validacao = ficha["validacao"]
                rotulo = (arquetipo["id"], foco["id"], especie, np)
                assert not validacao.get("problemas"), (rotulo, validacao["problemas"])
                assert validacao["total_pp"] == validacao["orcamento"], rotulo
                assert "distintivo" in ficha["ficha"]["equipamento"], rotulo


def test_a_especie_traz_a_aptidao_dela_e_a_complicacao_da_biologia(dados):
    ficha = _gerar(dados, "brigao", "agarrador", "pyronite")
    poderes = ficha["ficha"]["poderes"]
    assert {"r_imune_fogo", "r_visao_termica", "jato_de_plasma"} <= set(poderes)
    assert any(c["nome"] == "Fraqueza" and "água" in c["detalhe"] for c in ficha["complicacoes"])
    # A Falha do arquétipo é uma complicação fixa.
    assert any(c["nome"] == "Pavio curto" for c in ficha["complicacoes"])
    # Um Tetramand não sai com aptidões de outra espécie.
    tetramand = _gerar(dados, "brigao", "agarrador", "tetramand")
    assert "jato_de_plasma" not in tetramand["ficha"]["poderes"]
    assert {"r_quatro_bracos", "golpe_brutal"} <= set(tetramand["ficha"]["poderes"])


def test_aptidoes_da_especie_entram_depois_das_da_classe(dados):
    arquetipo = dados["jogador"]["arquetipos"]["protetor"]
    foco = next(f for f in arquetipo["focos"] if f["id"] == "guarda_costas")
    raca = dados["jogador"]["racas"]["pyronite"]
    da_classe, opcionais_da_classe = player.implantes_da_escolha(arquetipo, foco)
    essenciais, opcionais = player.implantes_da_escolha(arquetipo, foco, raca)
    assert essenciais[:len(da_classe)] == da_classe
    assert "jato_de_plasma" in essenciais and "voo_de_chamas" in opcionais
    assert opcionais[:len(opcionais_da_classe)] == [i for i in opcionais_da_classe if i not in essenciais]


@pytest.mark.parametrize("np, formas, modelo", [(6, 3, "prototipo"), (10, 5, "omnitrix"), (14, 7, "supremo")])
def test_omnitrix_e_um_dispositivo_com_uma_ficha_fixa_por_forma(dados, np, formas, modelo):
    """Morfar 2 com Metamorfo num Dispositivo (Removível): uma ficha fixa por graduação, limitada pelo modelo."""
    from core.poderes import custo_removivel
    portador = _gerar(dados, "portador_do_omnitrix", "heroi_impulsivo", "humano", np=np, variante=modelo)
    regra = dados["jogador"]["arquetipos"]["portador_do_omnitrix"]["formas"]
    teto = regra["modelos"][modelo]["np_maximo"]
    omnitrix = portador["ficha"]["poderes"]["omnitrix"]
    racas = [f["raca"]["id"] for f in portador["formas"]]
    # 10 (Morfar 2) + o modelo + metade do NP de cada alien, menos 1 a cada 5 PP pela falha Removível.
    custo = 10 + regra["modelos"][modelo]["custo"] + sum(regra["por_raca"][r]["np"] // 2 for r in racas)
    assert omnitrix["graduacao"] == formas and omnitrix["custo_informado"] == custo_removivel(custo)
    assert len(portador["formas"]) == formas
    # As preferidas do estilo entram primeiro; nenhuma espécie se repete; o humano não é forma.
    assert racas[:3] == ["pyronite", "tetramand", "kineceleran"]
    assert len(set(racas)) == formas and "humano" not in racas
    for forma in portador["formas"]:
        fixa = regra["por_raca"][forma["raca"]["id"]]
        validacao = forma["validacao"]
        assert not validacao["problemas"], (forma["nome"], validacao["problemas"])
        assert forma["np_pretendido"] == fixa["np"] <= teto                            # NP fixo, até o modelo
        assert forma["arquetipo"]["id"] == fixa["arquetipo"] and forma["estilo"]["id"] == fixa["foco"]
        assert "omnitrix" not in forma["ficha"]["poderes"]                              # pago pelo portador
        assert forma["forma_de"] == portador["nome"] and not forma["formas"]
    # Nada é herdado: a forma Tetramand é um Brigão com a força e o temperamento dela.
    tetramand = next(f for f in portador["formas"] if f["raca"]["id"] == "tetramand")
    assert "r_quatro_bracos" in tetramand["ficha"]["poderes"]
    assert any(c["nome"] == "Pavio curto" for c in tetramand["complicacoes"])
    assert any(c["nome"] == "Recarga do Omnitrix" for c in portador["complicacoes"])


def test_o_modelo_limita_os_aliens_e_nao_o_np_do_portador(dados):
    """Um humano comum de NP 6 pode virar um alien mais forte que ele, se o relógio aguenta."""
    forte = _gerar(dados, "portador_do_omnitrix", "estrategista", "humano", np=6, variante="omnitrix")
    necro = next(f for f in forte["formas"] if f["raca"]["id"] == "necrofriggiano")      # preferida, NP 10
    assert necro["np_pretendido"] == 10 and necro["validacao"]["total_pp"] > forte["validacao"]["total_pp"]
    fraco = _gerar(dados, "portador_do_omnitrix", "estrategista", "humano", np=14, variante="prototipo")
    assert all(f["np_pretendido"] <= 8 for f in fraco["formas"])
    assert "necrofriggiano" not in [f["raca"]["id"] for f in fraco["formas"]]


def test_a_mesma_forma_sai_igual_para_qualquer_portador(dados):
    """Ficha fixa: Quatro Braços é sempre o mesmo Tetramand, não importa o portador, o NP dele ou a semente."""
    def tetramand(np, semente, foco):
        portador = _gerar(dados, "portador_do_omnitrix", foco, "humano", np=np, semente=semente)
        forma = next(f for f in portador["formas"] if f["raca"]["id"] == "tetramand")
        return forma["ficha"], [c["nome"] for c in forma["complicacoes"]]
    assert tetramand(6, 1, "heroi_impulsivo") == tetramand(14, 99, "heroi_impulsivo")


def test_todas_as_formas_fixas_geram_fichas_validas(dados):
    from core.geracao.player.formas import gerar_forma
    regra = dados["jogador"]["arquetipos"]["portador_do_omnitrix"]["formas"]
    for modelo in regra["modelos"].values():      # até o Protótipo tem 6 aliens para escolher
        assert len([r for r, f in regra["por_raca"].items() if f["np"] <= modelo["np_maximo"]]) >= 6, modelo
    for raca_id, fixa in regra["por_raca"].items():
        forma = gerar_forma(dados, regra, raca_id, "encanador", "Ben", "")
        validacao = forma["validacao"]
        assert not validacao["problemas"], (raca_id, validacao["problemas"])
        assert validacao["total_pp"] == validacao["orcamento"], raca_id
        assert forma["np_pretendido"] == fixa["np"], raca_id


def test_sem_o_omnitrix_nao_ha_formas(dados):
    sem = _gerar(dados, "portador_do_omnitrix", "estrategista", "humano",
                 implantes={"modo": "manual", "ids": []})
    assert "omnitrix" not in sem["ficha"]["poderes"] and sem["formas"] == []
    # Outros arquétipos não geram formas.
    assert _gerar(dados, "brigao", "agarrador", "tetramand")["formas"] == []


def test_formas_vao_para_o_docx_e_o_txt(dados):
    from app import app
    from features.fichas import rotas
    portador = _gerar(dados, "portador_do_omnitrix", "estrategista", "humano")
    with app.test_request_context():
        rotas.preparar(portador)
        assert all(f["texto"] for f in portador["formas"])
        texto = rotas._texto_completo(portador)
    for forma in portador["formas"]:
        assert forma["nome"] in texto
    resposta = app.test_client().post("/api/ficha.docx", json={"npc": portador})
    assert resposta.status_code == 200


def test_o_prodigio_ganha_sorte_como_o_ponto_heroico_extra(dados):
    ficha = _gerar(dados, "prodigio", "heroi_nato", "kineceleran")
    assert ficha["ficha"]["vantagens"].get("Sorte", 0) >= 1
    assert "supervelocidade" in ficha["ficha"]["poderes"]


def test_ameacas_do_playtest_geram_grupos_validos(dados):
    assert {"capanga", "brutamontes", "general", "cacador"} <= set(dados["arquetipos"])
    for arquetipo_id, arquetipo in dados["arquetipos"].items():
        for np in generator.nps_disponiveis(dados, arquetipo):
            for estilo_id in dados["estilos"]:
                grupo = generator.gerar_grupo(dados, arquetipo_id, np, estilo_id, 2, random.Random(1))
                assert len(grupo["npcs"]) == 2, (arquetipo_id, np, estilo_id, grupo.get("avisos"))
                for npc in grupo["npcs"]:
                    assert not npc["validacao"].get("problemas"), (arquetipo_id, np, estilo_id)


def test_poderes_so_de_npc_nao_aparecem_para_o_jogador(dados):
    do_jogador = {p["id"] for p in player.implantes_do_jogador(dados)}
    assert "propulsores" not in do_jogador
    assert not {p for p in do_jogador if p.startswith("r_")}


def test_custos_e_arranjo_corrigidos_pela_conferencia_mm(dados):
    from core import poderes

    assert player.poder_do_genero(dados, "onda_de_choque", 6)["custo_informado"] == 3
    assert player.poder_do_genero(dados, "rajada_de_golpes", 6)["custo_informado"] == 4
    assert dados["equipamentos"]["distintivo"]["custo"] == 7
    assert dados["equipamentos"]["holovisor"]["custo"] == 4
    assert dados["equipamentos"]["relogio_cronossalto"]["custo"] == 4

    # No NP 6, Fase molecular cabe no teto de 35% (31 PP) em arranjo com Sopro congelante (21 PP juntos).
    necro = _gerar(dados, "fora_da_lei", "cacador_de_recompensas", "necrofriggiano", np=6,
                   implantes={"modo": "manual", "ids": ["sopro_congelante", "fase_molecular"]})
    assert not necro["validacao"].get("problemas")
    assert {"sopro_congelante", "fase_molecular"} <= set(necro["ficha"]["poderes"])
    arranjo = {k: v for k, v in necro["ficha"]["poderes"].items()
               if v.get("arranjo") == "Fisiologia Necrofriggiana"}
    assert poderes.custo_total(arranjo) == 21
