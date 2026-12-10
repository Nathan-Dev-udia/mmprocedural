"""Testes do gênero Ben 10 (playtest do Ben 10 Beyond RPG convertido para M&M 3e [Casa])."""

import random

import pytest

from core import data_loader, poderes as poderes_mod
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
    arquetipo = dados["jogador"]["arquetipos"]["portador_do_omnitrix"]
    foco = arquetipo["focos"][0]
    raca = dados["jogador"]["racas"]["pyronite"]
    essenciais, opcionais = player.implantes_da_escolha(arquetipo, foco, raca)
    assert essenciais[:3] == ["omni_pyronite", "omni_tetramand", "omni_kineceleran"]
    assert "jato_de_plasma" in essenciais and "voo_de_chamas" in opcionais
    # Sem raça, nada muda para os outros gêneros.
    assert player.implantes_da_escolha(arquetipo, foco) == (
        ["omni_pyronite", "omni_tetramand", "omni_kineceleran"],
        [i for i in arquetipo["implantes"]["opcionais"]])


def test_omnitrix_e_um_arranjo_com_a_falha_da_recarga(dados):
    ficha = _gerar(dados, "portador_do_omnitrix", "heroi_impulsivo", "humano")
    poderes = ficha["ficha"]["poderes"]
    formas = {i: p for i, p in poderes.items() if p.get("arranjo") == "Omnitrix"}
    assert len(formas) >= 3
    papeis = poderes_mod.papeis_no_arranjo(formas)
    assert list(papeis.values()).count("principal") == 1
    assert poderes["falha_recarga_do_omnitrix"]["custo_informado"] == -1
    # As formas não sobem habilidades nem defesas de forma permanente.
    assert all(not p["ajustes"] for p in formas.values())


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
