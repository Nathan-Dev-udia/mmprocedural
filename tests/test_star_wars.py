"""Testes do gênero Star Wars (Star Wars Edição Saga convertido para M&M 3e [Casa])."""

import json
import random
from pathlib import Path

import pytest

import app
from core import data_loader, formatter, poderes as poderes_mod
from core.geracao import generator, lado_sombrio, player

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


def test_regras_de_combate_de_naves_seguem_mm_3e_oficial():
    regras = _naves()["regras"]
    assert "Manual dos Mecanismos" in regras["_fonte"]
    assert [c["cd"] for c in regras["testes_de_manobra"]["cds"]] == [5, 10, 15, 20, 25]
    texto = json.dumps(regras, ensure_ascii=False)
    for termo_da_2e in ("Pilotar", "Notar", "Computadores", "Ofício"):
        assert termo_da_2e not in texto
    for termo_3e in ("Manobra Evasiva", "Aumentar a Aposta", "Capangas", "Durável"):
        assert termo_3e in texto
    assert "Veículos CD 15" in regras["controle"]
    assert "[Opcional]" in regras["criticos"]["texto"] and "[Opcional]" in regras["conserto"]


def test_speeders_do_equipamento_usam_a_ficha_da_tabela_de_naves(dados):
    naves = {n["id"]: n for n in _naves()["naves"]}
    for speeder in ("moto_speeder_74z", "landspeeder_x34"):
        item = dados["equipamentos"][speeder]
        assert item["custo"] == naves[speeder]["custo"]
        assert item["velocidade"] == naves[speeder]["velocidade"]["chao"]
        assert f"Resistência {naves[speeder]['resistencia']}" in item["descricao"]


def _escudo(dados, letalidade=None):
    from features.escudo import escudo
    return escudo.montar("star_wars", dados, letalidade)


def _bloco_do_escudo(montado, titulo):
    return next(b for aba in montado["abas"] for b in aba["blocos"] if b.get("titulo") == titulo)


def test_escudo_tem_as_abas_e_a_letalidade_equilibrada(dados):
    from features.escudo import escudo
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
    from core.export import lado_sombrio_pdf, pdf_export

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


def test_hiperespaco_e_astronavegacao_nas_naves_e_escudo(dados):
    import importlib.util
    caminho = FONTE.parent.parent.parent.parent.parent / "ferramentas" / "criar_star_wars_naves.py"
    spec = importlib.util.spec_from_file_location("criar_star_wars_naves", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)

    hiper = _naves()["hiperespaco"]
    assert [t["distancia"] for t in hiper["tempos"]] == [0, 1, 2, 3, 4, 5]
    assert modulo.tempo_hiperespaco(0, classe=1) == "6 h"
    assert modulo.tempo_hiperespaco(1, classe=2) == "1 dia"
    assert modulo.tempo_hiperespaco(3, classe=2) == "4 dias"
    assert modulo.tempo_hiperespaco(3, classe=2, rota="hipervia") == "2 dias"
    assert modulo.tempo_hiperespaco(5, classe=1) == "4 dias"

    montado = _escudo(dados)
    tempos = _bloco_do_escudo(montado, "Tempos de viagem no hiperespaço [Casa]")
    assert len(tempos["linhas"]) == 6
    assert tempos["linhas"][1][3] == "12 h" and tempos["linhas"][1][4] == "1 dia"
    astro = _bloco_do_escudo(montado, "Astronavegação (Saga, Tabela 13-1)")
    assert astro["linhas"][0][1] == "CD 15"
    assert "2º teste" in astro["nota"]


def test_comercio_usa_saltos_e_tempo_de_hiperespaco():
    import importlib.util
    caminho = FONTE.parent.parent.parent.parent.parent / "ferramentas" / "criar_star_wars_comercio.py"
    spec = importlib.util.spec_from_file_location("criar_star_wars_comercio", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)

    assert modulo.saltos("orla_media", "orla_exterior") == 1
    assert modulo.saltos("orla_exterior", "orla_interior") == 2
    assert modulo.saltos("nucleo", "orla_exterior") == 3
    assert modulo.saltos("nucleo", "orla_exterior", hipervia=True) == 1
    assert modulo.tempo_hiperespaco("orla_media", "orla_exterior", classe=2) == "1 dia"
    assert modulo.tempo_hiperespaco("orla_exterior", "orla_interior", classe=2) == "4 dias"
    comercio = _comercio()
    assert "1 dia" in comercio["exemplo"][0]
    assert "4 dias" in comercio["exemplo"][1]


def test_planilhas_de_star_wars_saem_dos_dados(dados):
    import io
    import openpyxl

    cliente = app.app.test_client()
    pagina = cliente.get("/?genero=star_wars").get_data(as_text=True)
    for tipo in ("armas", "itens", "poderes"):
        assert f"/planilhas/star_wars/{tipo}.xlsx" in pagina
        resp = cliente.get(f"/planilhas/star_wars/{tipo}.xlsx")
        assert resp.status_code == 200
        assert resp.headers["Content-Disposition"].endswith(f"{tipo}_star_wars.xlsx")
        assert resp.data.startswith(b"PK")

    armas_wb = openpyxl.load_workbook(io.BytesIO(cliente.get("/planilhas/star_wars/armas.xlsx").data))
    assert armas_wb.sheetnames == ["Blasters e à distância", "Corpo a corpo e sabres", "Granadas e explosivos",
                                   "Como ler"]
    nomes_armas = {row[0] for folha in armas_wb.sheetnames[:-1]
                   for row in armas_wb[folha].iter_rows(min_row=2, values_only=True) if row[0]}

    itens_wb = openpyxl.load_workbook(io.BytesIO(cliente.get("/planilhas/star_wars/itens.xlsx").data))
    nomes_itens = {row[1] for row in itens_wb["Itens"].iter_rows(min_row=2, values_only=True) if row[1]}
    assert nomes_armas | nomes_itens == {i["nome"] for i in player.catalogo_do_jogador(dados)}

    poderes_wb = openpyxl.load_workbook(io.BytesIO(cliente.get("/planilhas/star_wars/poderes.xlsx").data))
    tipos_poder = {row[0] for row in poderes_wb["Poderes"].iter_rows(min_row=2, values_only=True) if row[0]}
    assert "Feitiço de cura" not in tipos_poder
    assert "A Força · Cura" in tipos_poder and "Lado Sombrio (NPC)" in tipos_poder


def test_livros_de_star_wars_disponiveis_e_baixam_com_apendices(dados):
    import io
    import docx
    from features.materiais import livros

    assert livros.livros_disponiveis("star_wars") == ["jogador", "mestre"]
    cliente = app.app.test_client()

    def ler_docx(data):
        doc = docx.Document(io.BytesIO(data))
        partes = [p.text for p in doc.paragraphs]
        partes += [c.text for t in doc.tables for l in t.rows for c in l.cells]
        return "\n".join(partes)

    resp_j = cliente.get("/livros/star_wars/jogador.docx")
    assert resp_j.status_code == 200
    txt_j = ler_docx(resp_j.data)
    assert "Livro do Jogador — Star Wars" in txt_j
    assert "Crix Varth" in txt_j
    assert "Apêndice: catálogo do gênero" in txt_j

    resp_m = cliente.get("/livros/star_wars/mestre.docx")
    assert resp_m.status_code == 200
    txt_m = ler_docx(resp_m.data)
    assert "Livro do Mestre — Star Wars" in txt_m
    assert "Naves, veículos e hiperespaço" in txt_m
    assert "Comércio galáctico e contrabando" in txt_m
    assert "Caça Estelar X-wing T-65B Incom" in txt_m
    assert "Compartimento profissional" in txt_m
