"""Testes do gênero Star Wars (Star Wars Edição Saga convertido para M&M 3e [Casa])."""

import json
import random
from pathlib import Path

import pytest

import app
from nucleo import data_loader, formatter, generator, lado_sombrio, player, poderes as poderes_mod

FONTE = Path(__file__).resolve().parent.parent / "dados" / "generos" / "star_wars" / "fonte" / "saga"


@pytest.fixture(scope="module")
def dados():
    return data_loader.carregar_genero("star_wars")


def test_genero_carrega_e_todo_poder_tem_custo(dados):
    assert "star_wars" in data_loader.generos_disponiveis()
    for poder_id in dados["poderes_do_genero"]:
        assert player.poder_do_genero(dados, poder_id, 6)["custo_informado"] is not None, poder_id


def test_extracao_do_saga_esta_completa():
    """Os JSON de fonte/saga batem com as contagens do sumário do livro (fonte da conversão)."""
    def lista(arquivo, chave):
        return json.loads((FONTE / arquivo).read_text(encoding="utf-8"))[chave]

    assert len(lista("especies.json", "especies")) == 17
    assert [c["nome"] for c in lista("classes_heroicas.json", "classes")] == ["Jedi", "Nobre", "Vigarista", "Batedor",
                                                                             "Soldado"]
    assert len(lista("classes_de_prestigio.json", "classes")) == 12
    assert len(lista("pericias.json", "pericias")) == 19
    assert len(lista("talentos.json", "talentos")) == 64
    assert len(lista("a_forca.json", "poderes")) == 16
    assert len(lista("veiculos.json", "veiculos")) == 18


def test_toda_especie_do_saga_tem_pacote_e_o_droide_tambem(dados):
    fonte = json.loads((FONTE / "especies.json").read_text(encoding="utf-8"))["especies"]
    especies = {r["id"] for r in player.racas(dados)}
    assert len(especies) == len(fonte) + 1
    assert "droide" in especies
    racas = dados["jogador"]["racas"]
    assert racas["wookiee"]["tamanho"] == "grande"
    assert racas["ewok"]["tamanho"] == "pequeno"
    assert "nao_vivo" in racas["droide"]["poderes"]


def test_cada_classe_heroica_tem_as_quatro_arvores_de_aptidoes_como_especializacoes(dados):
    fonte = json.loads((FONTE / "classes_heroicas.json").read_text(encoding="utf-8"))["classes"]
    for classe in fonte:
        arquetipo = dados["jogador"]["arquetipos"][player._arquetipo(dados, classe["id"])["id"]]
        assert len(arquetipo["focos"]) == 4, classe["id"]


def test_todas_as_classes_especializacoes_e_especies_geram_fichas_validas(dados):
    especies = [r["id"] for r in player.racas(dados)]
    for arquetipo in dados["jogador"]["arquetipos"].values():
        for foco in arquetipo["focos"]:
            for especie in especies:
                rng = random.Random(42)
                complicacoes = player.sortear_complicacoes(dados, arquetipo["id"], rng, foco_id=foco["id"])
                ficha = player.gerar_personagem(dados, arquetipo["id"], 6, foco_id=foco["id"],
                                                riqueza_id="classe_media", complicacoes=complicacoes, raca=especie,
                                                rng=rng)
                validacao = ficha["validacao"]
                rotulo = (arquetipo["id"], foco["id"], especie)
                assert not validacao.get("problemas"), (rotulo, validacao["problemas"])
                assert validacao["total_pp"] == validacao["orcamento"], rotulo
                assert ficha["dinheiro"]["inicial"] > 0


def test_o_jedi_tem_sabre_e_poderes_da_forca_e_o_lado_sombrio_fica_com_os_npcs(dados):
    rng = random.Random(1)
    complicacoes = player.sortear_complicacoes(dados, "jedi", rng, foco_id="guardiao")
    ficha = player.gerar_personagem(dados, "jedi", 6, foco_id="guardiao", riqueza_id="classe_media",
                                    complicacoes=complicacoes, raca="humano", rng=rng)
    assert "sabre_de_luz" in ficha["ficha"]["equipamento"]
    poderes = ficha["ficha"]["poderes"]
    assert {"sentido_do_perigo", "mover_objeto", "defletir_disparos"} <= set(poderes)
    assert all(p.get("arranjo") in (None, "A Força") for p in poderes.values())
    # O sabre vem do Mestre: paga só parte do preço.
    compra = next(c for c in ficha["dinheiro"]["compras"] if c["id"] == "sabre_de_luz")
    assert compra["preco"] < compra["preco_normal"]

    do_jogador = {p["id"] for p in player.implantes_do_jogador(dados)}
    assert not {"relampago_da_forca", "aperto_da_forca", "furia_sombria"} & do_jogador


def test_arranjo_da_forca_cobra_1_pp_por_poder_adicional(dados):
    p1 = player.poder_do_genero(dados, "mover_objeto", 6)
    p2 = player.poder_do_genero(dados, "empurrao_da_forca", 6)
    p3 = player.poder_do_genero(dados, "negar_energia", 6)
    dois = poderes_mod.custo_total({"mover_objeto": p1, "empurrao_da_forca": p2})
    tres = poderes_mod.custo_total({"mover_objeto": p1, "empurrao_da_forca": p2, "negar_energia": p3})
    assert tres - dois == 1


def test_armas_convertem_o_dano_do_saga_pela_media_dos_dados(dados):
    equipamentos = dados["equipamentos"]
    assert equipamentos["pistola_blaster"]["ataque"]["efeito"] == 4       # 3d6
    assert equipamentos["rifle_blaster"]["ataque"]["efeito"] == 5         # 3d8
    assert equipamentos["rifle_blaster_pesado"]["ataque"]["efeito"] == 6  # 3d10
    assert equipamentos["blaster_repetidora_e_web"]["ataque"]["efeito"] == 7  # 3d12
    assert equipamentos["pistola_blaster"]["preco"] == 500
    assert equipamentos["rifle_blaster"]["custo"] == 15  # Dano 5 à distância, Multiataque
    assert equipamentos["armadura_de_stormtrooper"]["protecao"] == 3  # +6 em Reflexo no Saga


def test_todos_os_npcs_e_modulos_geram_grupos_validos(dados):
    for arquetipo_id, arquetipo in dados["arquetipos"].items():
        np_minimo = min(f["np"] for f in arquetipo["faixas"])
        for np in range(np_minimo, arquetipo["np_maximo"] + 1):
            for estilo_id in dados["estilos"]:
                grupo = generator.gerar_grupo(dados, arquetipo_id, np, estilo_id, 2, random.Random(1))
                assert len(grupo["npcs"]) == 2, (arquetipo_id, np, estilo_id, grupo.get("avisos"))
                for npc in grupo["npcs"]:
                    assert not npc["validacao"].get("problemas"), (arquetipo_id, np, estilo_id)


def _naves():
    caminho = FONTE.parent.parent / "naves.json"
    return json.loads(caminho.read_text(encoding="utf-8"))


def test_tabela_de_naves_converte_todos_os_veiculos_do_saga():
    fonte = json.loads((FONTE / "veiculos.json").read_text(encoding="utf-8"))["veiculos"]
    naves = {n["id"]: n for n in _naves()["naves"]}
    assert set(naves) == {v["id"] for v in fonte}
    for nave in naves.values():
        assert nave["tamanho"] in ("Grande", "Enorme", "Descomunal", "Colossal", "Incrível"), nave["id"]
        assert nave["velocidade"] and nave["resistencia"] > 0 and nave["custo"] > 0, nave["id"]


def test_x_wing_bate_com_o_caca_espacial_do_livro_basico():
    """Âncoras da conversão: o caça espacial do livro básico tem Velocidade 14 e canhões de Dano 10."""
    x_wing = next(n for n in _naves()["naves"] if n["id"] == "x_wing_t65b")
    assert x_wing["velocidade"]["espaco"] == 14
    assert x_wing["armas"][0]["dano"] == 10
    assert x_wing["defesa"] == 6
    assert x_wing["escudos"] >= 1
    assert any(c["nome"] == "Hiperpropulsor" for c in x_wing["caracteristicas"])


def test_naves_capitais_tem_a_regra_de_escala_e_o_tie_nao_tem_escudos():
    naves = {n["id"]: n for n in _naves()["naves"]}
    for capital in ("corveta_corelliana", "destroier_estelar_imperial_i"):
        assert naves[capital]["tamanho"] == "Incrível"
        assert any("Escala de nave capital" in nota for nota in naves[capital]["notas"])
    assert naves["tie"]["escudos"] == 0


def test_regras_de_combate_de_naves_vem_do_mecha_e_manga_com_nomes_da_3e():
    regras = _naves()["regras"]
    assert "Mecha & Mangá" in regras["_fonte"]
    assert [c["cd"] for c in regras["testes_de_manobra"]["cds"]] == [5, 10, 15, 20, 25, 30]
    # O _fonte explica a troca de nomes; o resto das regras só usa os nomes da 3e.
    texto = json.dumps({k: v for k, v in regras.items() if k != "_fonte"}, ensure_ascii=False)
    for termo_da_2e in ("Pilotar", "Notar", "Computadores", "Ofício"):
        assert termo_da_2e not in texto


def test_speeders_do_equipamento_usam_a_ficha_da_tabela_de_naves(dados):
    naves = {n["id"]: n for n in _naves()["naves"]}
    for speeder in ("moto_speeder_74z", "landspeeder_x34"):
        item = dados["equipamentos"][speeder]
        assert item["custo"] == naves[speeder]["custo"]
        assert item["velocidade"] == naves[speeder]["velocidade"]["chao"]
        assert f"Resistência {naves[speeder]['resistencia']}" in item["descricao"]


def _escudo(dados, letalidade=None):
    from nucleo import escudo
    return escudo.montar("star_wars", dados, letalidade)


def _bloco_do_escudo(montado, titulo):
    return next(b for aba in montado["abas"] for b in aba["blocos"] if b.get("titulo") == titulo)


def test_escudo_tem_as_abas_e_a_letalidade_equilibrada(dados):
    from nucleo import escudo
    montado = _escudo(dados)
    assert escudo.conferir(montado) == []
    assert montado["letalidade_atual"] == "equilibrada"
    assert [a["id"] for a in montado["abas"]] == ["testes", "combate", "armas", "condicoes", "forca", "naves",
                                                  "viagem", "galaxia", "comercio"]
    texto = json.dumps(montado, ensure_ascii=False)
    for proibido in ("Transpassado", "Tiro Preciso", "Ataque Total", "Desprevenido"):
        assert proibido not in texto, proibido


def test_escudo_mostra_todas_as_naves_e_armas_do_gerador(dados):
    montado = _escudo(dados)
    nomes_das_naves = {linha[0] for titulo in ("Caças e transportes", "Naves capitais", "Veículos terrestres e speeders")
                       for linha in _bloco_do_escudo(montado, titulo)["linhas"]}
    assert nomes_das_naves == {n["nome"] for n in _naves()["naves"]}
    x_wing = next(l for l in _bloco_do_escudo(montado, "Caças e transportes")["linhas"] if "X-wing" in l[0])
    assert "espaço 14" in x_wing[2] and "Dano 10" in x_wing[5]
    armas_do_escudo = {linha[0] for titulo in ("Blasters e armas à distância", "Armas corpo a corpo",
                                               "Granadas e explosivos")
                       for linha in _bloco_do_escudo(montado, titulo)["linhas"]}
    assert armas_do_escudo == {i["nome"] for i in dados["equipamentos"].values() if i.get("ataque")}


def test_escudo_traz_a_trilha_do_lado_sombrio_do_saga(dados):
    montado = _escudo(dados)
    pontuacao = _bloco_do_escudo(montado, "Pontuação do Lado Sombrio (Saga, cap. 6)")
    assert [l[1] for l in pontuacao["linhas"]] == ["Na luz", "Manchado", "Sombrio"]
    assert "10 + 2 × Prontidão" in pontuacao["nota"]
    transgressoes = _bloco_do_escudo(montado, "Transgressões")["linhas"]
    assert ["Maior", "Usar um poder do Lado Sombrio", "+1"] in transgressoes
    lado_sombrio = {l[0] for l in _bloco_do_escudo(montado, "Poderes do Lado Sombrio")["linhas"]}
    assert lado_sombrio == {"Relâmpago da Força", "Aperto da Força", "Fúria Sombria"}


def _comercio():
    caminho = FONTE.parent.parent / "comercio.json"
    return json.loads(caminho.read_text(encoding="utf-8"))


def test_comercio_tem_mercadorias_coerentes_com_as_regioes_e_o_saga():
    comercio = _comercio()
    regioes = {r["id"] for r in comercio["regioes"]}
    assert set(comercio["restricoes"]) == {"Licenciada", "Restrita", "Militar", "Ilegal"}
    for m in comercio["mercadorias"]:
        assert m["produz"] and m["procura"], m["id"]
        assert set(m["produz"]) <= regioes and set(m["procura"]) <= regioes, m["id"]
        assert not set(m["produz"]) & set(m["procura"]), m["id"]
        assert m["restricao"] is None or m["restricao"] in comercio["restricoes"], m["id"]
    # Toda corrida da região que produz para a que procura dá lucro antes das despesas.
    assert comercio["fatores"]["produz"] < comercio["fatores"]["comum"] < comercio["fatores"]["procura"]


def test_comercio_usa_o_mercado_negro_do_saga_e_o_exemplo_fecha_a_conta():
    import importlib.util
    caminho = FONTE.parent.parent.parent.parent.parent / "ferramentas" / "criar_star_wars_comercio.py"
    spec = importlib.util.spec_from_file_location("criar_star_wars_comercio", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    mercadorias = {m["id"]: m for m in modulo.MERCADORIAS}
    assert modulo.preco_de_mercado(mercadorias["graos"], "orla_media") == 140
    assert modulo.preco_de_mercado(mercadorias["graos"], "orla_exterior") == 300
    assert modulo.preco_de_mercado(mercadorias["graos"], "expansao") == 200
    # Especiaria procurada na Orla Interior: 1.000 × 1,5 × 5 (Ilegal, Saga) ÷ 2.
    assert modulo.venda_no_mercado_negro(mercadorias["especiaria"], "orla_interior") == 3750
    assert modulo.distancia("nucleo", "orla_exterior") == 5
    assert modulo.distancia("orla_exterior", "espaco_hutt") == 1
    # O JSON gravado é o que o script gera.
    assert _comercio()["exemplo"] == modulo.COMERCIO["exemplo"]
    assert "Lucro de 7.250 cr" in modulo.COMERCIO["exemplo"][0]


def test_escudo_tem_a_aba_de_comercio_e_contrabando(dados):
    montado = _escudo(dados)
    comercio = _comercio()
    mercadorias = _bloco_do_escudo(montado, "Mercadorias")["linhas"]
    assert {l[0] for l in mercadorias} == {m["nome"] for m in comercio["mercadorias"]}
    regioes = _bloco_do_escudo(montado, "Regiões da galáxia")["linhas"]
    assert ["Mundos do Núcleo", "Coruscant, Corellia, Alderaan, Kuat", "20%", "+12", "100 cr/dia"] in regioes
    esconderijos = _bloco_do_escudo(montado, "Esconderijos na nave")["linhas"]
    assert [l[1] for l in esconderijos] == ["0", "15", "20", "25", "30"]
    pego = {l[0] for l in _bloco_do_escudo(montado, "Pego com a carga")["linhas"]}
    assert {"Licenciada", "Restrita", "Militar", "Ilegal"} <= pego


def test_escudo_aparece_no_site_e_baixa(dados):
    cliente = app.app.test_client()
    pagina = cliente.get("/?genero=star_wars").get_data(as_text=True)
    assert 'id="aba-escudo"' in pagina and "Escudo do Mestre — Star Wars" in pagina
    assert "Pontuação do Lado Sombrio" in pagina and "Caça Estelar X-wing" in pagina
    assert cliente.get("/escudo/star_wars.pdf").data.startswith(b"%PDF")
    assert cliente.get("/escudo/star_wars.xlsx").data.startswith(b"PK")


def test_pagina_do_genero_abre():
    resposta = app.app.test_client().get("/?genero=star_wars")
    assert resposta.status_code == 200
    assert "Star Wars" in resposta.get_data(as_text=True)


def test_mecanica_lado_sombrio_limites_e_estados():
    assert lado_sombrio.limite_lado_sombrio(0) == 10
    assert lado_sombrio.limite_lado_sombrio(3) == 16
    assert lado_sombrio.limite_lado_sombrio(-10) == 1

    assert lado_sombrio.estado_lado_sombrio(0, 10) == "Na luz"
    assert lado_sombrio.estado_lado_sombrio(3, 10) == "Manchado"
    assert lado_sombrio.estado_lado_sombrio(10, 10) == "Sombrio"

    pj_info = lado_sombrio.lado_sombrio_da_ficha(2, {"poderes": {"mover_objeto": {}}})
    assert pj_info == {"atual": 0, "limite": 14, "prontidao": 2, "estado": "Na luz"}

    sith_info = lado_sombrio.lado_sombrio_da_ficha(2, {"poderes": {"relampago_da_forca": {}}})
    assert sith_info == {"atual": 14, "limite": 14, "prontidao": 2, "estado": "Sombrio"}


def test_ficha_pj_e_npc_star_wars_incluem_lado_sombrio(dados):
    rng = random.Random(7)
    complicacoes = player.sortear_complicacoes(dados, "jedi", rng, foco_id="guardiao")
    pj = player.gerar_personagem(dados, "jedi", 6, foco_id="guardiao", riqueza_id="classe_media",
                                 complicacoes=complicacoes, raca="humano", rng=rng)
    pro_pj = pj["validacao"]["valores"]["habilidades"]["Pro"]
    assert pj["lado_sombrio"] == lado_sombrio.lado_sombrio_da_ficha(pro_pj, pj["ficha"])
    assert pj["lado_sombrio"]["atual"] == 0
    assert pj["lado_sombrio"]["estado"] == "Na luz"

    exib = formatter.exibicao(pj)
    assert exib["lado_sombrio"] == f"0 / {pj['lado_sombrio']['limite']} (Na luz)"
    assert f"Lado Sombrio: {exib['lado_sombrio']}." in formatter.texto(pj)

    grupo = generator.gerar_grupo(dados, "sith", 8, "aleatorio", 2, random.Random(3))
    for npc in grupo["npcs"]:
        pro_npc = npc["validacao"]["valores"]["habilidades"]["Pro"]
        esperado = lado_sombrio.lado_sombrio_da_ficha(pro_npc, npc["ficha"])
        assert npc["lado_sombrio"] == esperado
        assert npc["lado_sombrio"]["atual"] == npc["lado_sombrio"]["limite"]
        assert npc["lado_sombrio"]["estado"] == "Sombrio"


def test_exportacao_pdf_star_wars_inclui_lado_sombrio(dados):
    import io
    import pypdf
    from nucleo import lado_sombrio_pdf, pdf_export

    rng = random.Random(7)
    complicacoes = player.sortear_complicacoes(dados, "jedi", rng, foco_id="guardiao")
    pj = player.gerar_personagem(dados, "jedi", 6, foco_id="guardiao", riqueza_id="classe_media",
                                 complicacoes=complicacoes, raca="humano", rng=rng)
    relatorio = pj["validacao"]
    campos = pdf_export.valores_dos_campos(pj, relatorio, dados["genero"]["nome"])
    assert "Lado Sombrio:" in campos["Notas & Condições"]

    pagina_ls = lado_sombrio_pdf.gerar_pagina_lado_sombrio(pj)
    leitor_ls = pypdf.PdfReader(io.BytesIO(pagina_ls))
    assert len(leitor_ls.pages) == 1
    texto_ls = leitor_ls.pages[0].extract_text()
    assert "REGISTRO DO LADO SOMBRIO" in texto_ls
    assert "TRILHA DE PONTUAÇÃO DO LADO SOMBRIO" in texto_ls

    modelo = Path(__file__).parent.parent / "dados" / "comum" / "ficha_editavel.pdf"
    if modelo.is_file():
        pdf_bytes = pdf_export.gerar_pdf(str(modelo), pj, relatorio, dados["genero"]["nome"])
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        assert len(reader.pages) == 3
        assert "REGISTRO DO LADO SOMBRIO" in reader.pages[2].extract_text()
