"""Livros do Jogador e do Mestre: texto de dados/livros + apêndice gerado dos dados."""

import io
import json
import re

import docx
import openpyxl
import pytest

import app
from core import web as comum
from core import data_loader
from core.geracao import player
from features.materiais import livros, planilhas


def _texto(conteudo):
    documento = docx.Document(io.BytesIO(conteudo))
    partes = [p.text for p in documento.paragraphs]
    partes += [c.text for tabela in documento.tables for linha in tabela.rows for c in linha.cells]
    return "\n".join(partes)


def test_markdown_vira_titulos_listas_e_tabelas():
    documento = docx.Document()
    livros.markdown_para_docx("# Título\n\n## Seção\n\nTexto com **negrito**.\n\n- item\n  - subitem\n\n"
                              "| A | B |\n|----|----|\n| 1 | \\$2 |\n\n> regra\n", documento)
    estilos = [p.style.name for p in documento.paragraphs if p.text]
    assert estilos[:2] == ["Title", "Heading 1"]
    assert "List Bullet" in estilos and "List Bullet 2" in estilos and "Quote" in estilos
    assert documento.tables[0].cell(1, 1).text == "$2"
    negrito = [r for p in documento.paragraphs for r in p.runs if r.bold]
    assert any(r.text == "negrito" for r in negrito)


@pytest.mark.parametrize("genero", data_loader.generos_disponiveis())
def test_apendice_traz_os_catalogos_do_genero(genero):
    dados = data_loader.carregar_genero(genero)
    jogador = livros.apendice(dados, "jogador")
    mestre = livros.apendice(dados, "mestre")
    for arquetipo in dados["jogador"]["arquetipos"].values():
        assert arquetipo["nome"] in jogador
    assert next(iter(dados["arquetipos"].values()))["nome"] in mestre    # NPCs, só no livro do mestre
    assert "NPCs e criaturas" not in jogador


def test_apendice_do_mestre_traz_as_fichas_e_as_regras():
    from core import bestiario
    dados = data_loader.carregar_genero("fantasia")
    texto = livros.apendice(dados, "mestre")
    # Uma ficha completa por faixa de cada arquétipo de NPC.
    faixas = [f for arq in dados["arquetipos"].values() for f in arq["faixas"]]
    assert texto.count("\n#### NP ") == len(faixas)
    assert "#### NP 9 · Dragão" in texto and "Sopro de fogo 12 +6 (Dano 12 à distância)" in texto
    # Índice compacto do bestiário no Livro do Mestre; fichas completas no Livro do Bestiário.
    assert "## Índice do Bestiário" in texto
    livro_bestiario = livros.apendice(dados, "bestiario")
    for criatura in bestiario.lista("fantasia"):
        assert f"| {criatura['nome']} |" in texto
        assert f"### {criatura['nome']} · NP {criatura['np']}" in livro_bestiario
    # As regras de consulta: vantagens, efeitos e modificadores do livro básico.
    for vantagem in dados["vantagens_detalhes"]:
        assert f"### {vantagem['nome']}\n" in texto
    for titulo in ("## Regras de poder: efeitos", "### Aflição", "## Regras de poder: modificadores",
                   "#### Área (", "#### Ativação ("):
        assert titulo in texto
    jogador = livros.apendice(dados, "jogador")
    assert "## Bestiário" not in jogador and "## Regras de poder" not in jogador
    assert "Livro das Classes e Subclasses" in jogador


def test_livro_do_mestre_da_fantasia_explica_os_tres_niveis_de_letalidade():
    """A seção 10.9 repete as tabelas de Dano que o Escudo do Mestre monta, e nenhum número de seção se repete."""
    from features.escudo import escudo
    dados = data_loader.carregar_genero("fantasia")
    texto = livros.caminho_do_texto("fantasia", "mestre").read_text(encoding="utf-8")
    secao = texto[texto.index("### 10.9 Níveis de letalidade"):texto.index("## 11. Equipamento e tesouro")]
    assert escudo.letalidade_padrao(escudo.montar("fantasia", dados)) == "equilibrada"
    assert "**Equilibrada** (padrão)" in secao
    config = escudo.montar("fantasia", dados)["letalidade"]
    for modo in escudo.LETALIDADES:
        assert f"#### {escudo.LETALIDADES[modo]}" in secao
        tabela = escudo._dano(config, modo)
        coluna = -1 if modo != "heroica" else 1                         # a coluna letal (na heroica, a única)
        for linha in tabela["linhas"][1:]:
            assert linha[coluna].rstrip(".") in secao, (modo, linha[coluna])
    titulos = re.findall(r"^### (\d+\.\d+) ", texto, re.M)
    assert len(titulos) == len(set(titulos))


def test_fantasia_explica_ataque_de_equipe_e_cenas_de_desafio():
    """Regras do Livro Básico (Ataque de Equipe) e do Guia do Mestre (cenas de desafio) nos livros e no Escudo."""
    from features.escudo import escudo
    mestre = livros.caminho_do_texto("fantasia", "mestre").read_text(encoding="utf-8")
    jogador = livros.caminho_do_texto("fantasia", "jogador").read_text(encoding="utf-8")
    assert "### 9.17 Ataque de equipe [Básico]" in mestre and "### 2.3.1 Cenas de desafio [Guia do Mestre]" in mestre
    for texto in (mestre, jogador):
        assert "5 graduações" in texto and "4 graus" in texto
        for escala in ("6 graus de sucesso", "10 graus de sucesso") if texto is mestre else ("6 antes de 3", "10 antes de 5"):
            assert escala in texto
    montado = json.dumps(escudo.montar("fantasia", data_loader.carregar_genero("fantasia")), ensure_ascii=False)
    assert "Cena de desafio" in montado and "até 5 graduações" in montado


@pytest.mark.parametrize("genero, secao", [
    ("fantasia", "### 9.2 Alcance de magias e armas [Básico]"),
    ("escola_de_magia", "### 8.8 Alcance dos feitiços [Básico]"),
])
def test_livros_do_mestre_explicam_o_alcance_das_magias(genero, secao):
    """Os livros do mestre dão o cálculo do alcance, a tabela por graduação e as regras de percepção e área."""
    mestre = livros.caminho_do_texto(genero, "mestre").read_text(encoding="utf-8")
    assert secao in mestre
    trecho = mestre.split(secao, 1)[1].split("\n### ", 1)[0]
    for faixa in ("graduação × 7,5 m | nenhuma", "graduação × 15 m | –2", "graduação × 30 m | –5"):
        assert faixa in trecho
    for grad in (1, 4, 10):
        assert f"| {grad} | até {grad * 7.5:g} m | até {grad * 15} m | até {grad * 30} m |".replace(".", ",") in trecho
    assert "Percepção não tem faixa" in trecho and "Áreas à distância" in trecho and "raio de 9 m" in trecho


@pytest.mark.parametrize("genero, inicio, fim, padrao", [
    ("faroeste", "### 6.5 Níveis de letalidade", "## 7. Cura e recuperação", "**Mortal** (padrão)"),
    ("cyberpunk", "### 6.5 Níveis de letalidade", "## 7. Cura e recuperação", "**Equilibrada** (padrão)"),
])
def test_livros_do_mestre_explicam_os_tres_niveis_de_letalidade(genero, inicio, fim, padrao):
    """Faroeste e Cyberpunk repetem as tabelas de Dano do Escudo do Mestre, com o padrão do gênero."""
    from features.escudo import escudo
    dados = data_loader.carregar_genero(genero)
    texto = livros.caminho_do_texto(genero, "mestre").read_text(encoding="utf-8")
    secao = texto[texto.index(inicio):texto.index(fim)]
    montado = escudo.montar(genero, dados)
    assert padrao in secao
    assert f"**{escudo.LETALIDADES[escudo.letalidade_padrao(montado)]}** (padrão)" == padrao
    for modo in escudo.LETALIDADES:
        assert f"#### {escudo.LETALIDADES[modo]}" in secao
        tabela = escudo._dano(montado["letalidade"], modo)
        coluna = -1 if modo != "heroica" else 1
        for linha in tabela["linhas"][1:]:
            assert linha[coluna].rstrip(".") in secao, (genero, modo, linha[coluna])
    titulos = re.findall(r"^### (\d+\.\d+) ", texto, re.M)
    assert len(titulos) == len(set(titulos))


def test_livros_disponiveis_e_download():
    cliente = app.app.test_client()
    for genero in data_loader.generos_disponiveis():
        for tipo in livros.livros_disponiveis(genero):
            resposta = cliente.get(f"/livros/{genero}/{tipo}.docx")
            assert resposta.status_code == 200
            texto = _texto(resposta.data)
            assert livros.TIPOS[tipo] in texto and "Apêndice: catálogo do gênero" in texto
    assert cliente.get("/livros/faroeste/inexistente.docx").status_code == 404


@pytest.mark.parametrize("genero", ["faroeste", "fantasia"])
@pytest.mark.parametrize("tipo", ["armas", "itens"])
def test_planilhas_de_equipamento_sao_baixaveis(genero, tipo):
    resposta = app.app.test_client().get(f"/planilhas/{genero}/{tipo}.xlsx")

    assert resposta.status_code == 200
    assert resposta.mimetype == comum.MIME_XLSX
    assert resposta.headers["Content-Disposition"].endswith(f"{tipo}_{genero}.xlsx")
    assert resposta.data.startswith(b"PK")


def test_pagina_mostra_planilhas_do_genero_selecionado():
    cliente = app.app.test_client()

    faroeste = cliente.get("/?genero=faroeste").get_data(as_text=True)
    fantasia = cliente.get("/?genero=fantasia").get_data(as_text=True)

    assert "/planilhas/faroeste/armas.xlsx" in faroeste
    assert "/planilhas/faroeste/itens.xlsx" in faroeste
    assert "/planilhas/fantasia/armas.xlsx" in fantasia
    assert "/planilhas/fantasia/itens.xlsx" in fantasia
    assert "/planilhas/fantasia/poderes.xlsx" in fantasia
    assert "/planilhas/fantasia/pocoes.xlsx" in fantasia
    assert "/planilhas/faroeste/poderes.xlsx" not in faroeste


def _linhas(conteudo, folha):
    import openpyxl
    return list(openpyxl.load_workbook(io.BytesIO(conteudo))[folha].iter_rows(min_row=2, values_only=True))


def test_planilhas_da_fantasia_saem_dos_dados():
    dados = data_loader.carregar_genero("fantasia")
    cliente = app.app.test_client()
    resposta = cliente.get("/planilhas/fantasia/poderes.xlsx")
    assert resposta.status_code == 200 and resposta.headers["Content-Disposition"].endswith("poderes_fantasia.xlsx")

    poderes = {linha[1]: linha for linha in _linhas(resposta.data, "Poderes")}
    assert len(poderes) == len(dados["poderes_do_genero"])
    igni = poderes["Igni"]
    assert igni[8 + dados["configuracoes"]["nps_jogador"].index(5)] == player.poder_do_genero(dados, "igni", 5)["custo_informado"]
    assert "Escola do Grifo" in poderes["Yrden"][7]
    assert "Raça: Anão" in poderes["Visão no escuro"][7]

    itens = {linha[1] for linha in _linhas(cliente.get("/planilhas/fantasia/itens.xlsx").data, "Itens")}
    armas = cliente.get("/planilhas/fantasia/armas.xlsx").data
    nomes_das_armas = {linha[0] for folha in ("Armas brancas", "Armas à distância", "Munição")
                       for linha in _linhas(armas, folha)}
    assert itens | nomes_das_armas == {i["nome"] for i in player.catalogo_do_jogador(dados)}
    acolchoada = next(l for l in _linhas(cliente.get("/planilhas/fantasia/itens.xlsx").data, "Itens")
                      if l[1] == "Armadura acolchoada")
    assert acolchoada[2] == "Alfaiate" and acolchoada[4] == "4 kg" and acolchoada[5] == -3
    assert acolchoada[7] == f"Proteção {dados['equipamentos']['acolchoada']['protecao']}"

    # Todo item tem um comércio, e a folha "Por comércio" junta armas e itens para filtrar pela loja
    assert all(i.get("comercio") for i in player.catalogo_do_jogador(dados))
    por_comercio = _linhas(cliente.get("/planilhas/fantasia/itens.xlsx").data, "Por comércio")
    assert len(por_comercio) == len(player.catalogo_do_jogador(dados))
    ferreiro = {linha[1] for linha in por_comercio if linha[0] == "Ferreiro"}
    taberna = {linha[1] for linha in por_comercio if linha[0] == "Taberna"}
    assert "Espada longa" in ferreiro and "Cota de malha" in ferreiro and "Cerveja (caneca)" in taberna


def test_planilhas_do_faroeste_saem_dos_dados():
    dados = data_loader.carregar_genero("faroeste")
    cliente = app.app.test_client()
    armas = cliente.get("/planilhas/faroeste/armas.xlsx").data
    itens = cliente.get("/planilhas/faroeste/itens.xlsx").data

    folhas = ("Armas de fogo", "Armas brancas", "Armas de arremesso", "Explosivos", "Munição")
    nomes_das_armas = {linha[0] for folha in folhas for linha in _linhas(armas, folha)}
    nomes_dos_itens = {linha[1] for linha in _linhas(itens, "Itens")}
    assert nomes_das_armas | nomes_dos_itens == {i["nome"] for i in player.catalogo_do_jogador(dados)}
    assert not nomes_das_armas & nomes_dos_itens

    navy = next(l for l in _linhas(armas, "Armas de fogo") if l[0] == "Revólver leve (Colt Navy)")
    assert navy[1:3] == ("Armeiro", "Pistola leve") and navy[7] == "$10" and navy[8] == "1,5 kg"
    assert navy[12] == "22,5 / 45 / 90 m"
    gatling = next(l for l in _linhas(armas, "Armas de fogo") if l[0] == "Rifle Gatling (.45)")
    assert gatling[4] == "Dano 5 à distância, Multiataque"
    assert {"Classes de armas", "Como ler"} <= set(openpyxl.load_workbook(io.BytesIO(armas)).sheetnames)

    por_comercio = _linhas(itens, "Por comércio")
    assert len(por_comercio) == len(player.catalogo_do_jogador(dados))
    saloon = {linha[1] for linha in por_comercio if linha[0] == "Saloon"}
    armeiro = {linha[1] for linha in por_comercio if linha[0] == "Armeiro"}
    assert "Cerveja (copo)" in saloon and "Revólver pesado (Colt Peacemaker)" in armeiro


def test_apendice_do_faroeste_mostra_o_peso():
    texto = livros._secao_equipamento(data_loader.carregar_genero("faroeste"))
    assert "| Item | Efeito | Preço | Peso / Velocidade |" in texto
    assert "Velocidade 4 (60 km/h), carga 220 kg" in texto and "## Tabela de Medidas" in texto


def test_preco_em_moedas():
    assert [planilhas.preco_em_moedas(v) for v in (1500, 5, 0.5, 0.04, 2.5, None)] ==         ["1.500 po", "5 po", "5 pp", "4 pc", "25 pp", "a combinar"]


def test_planilha_nao_disponivel_retorna_404():
    resposta = app.app.test_client().get("/planilhas/cyberpunk/armas.xlsx")

    assert resposta.status_code == 404


def test_livro_das_classes_explica_todas_as_classes_e_subclasses():
    dados = data_loader.carregar_genero("fantasia")
    texto = livros.caminho_do_texto("fantasia", "classes").read_text(encoding="utf-8")
    marcadores = [m.group(1) + ":" + m.group(2) for m in livros._MARCADOR.finditer(texto)]
    # Uma subclasse nova no gerador precisa do texto dela aqui (e de um marcador para o bloco "Na ficha").
    assert sorted(marcadores) == sorted(livros.marcadores_esperados(dados))

    expandido = livros.expandir_marcadores(texto, dados)
    assert "{{" not in expandido
    assert "- **Magias e dons:** Falar com animais (Compreender 2 (animais))." in expandido
    assert "- **Habilidades:** Destreza, Luta e Vigor" in expandido   # o arqueiro troca a Força pela Destreza

    resposta = app.app.test_client().get("/livros/fantasia/classes.docx")
    assert resposta.status_code == 200
    documento = _texto(resposta.data)
    assert "Livro das Classes e Subclasses" in documento and "Guerreiro totêmico" in documento


def test_livro_das_magias_explica_todos_os_poderes():
    dados = data_loader.carregar_genero("fantasia")
    texto = livros.caminho_do_texto("fantasia", "magias").read_text(encoding="utf-8")
    marcadores = [m.group(1) + ":" + m.group(2) for m in livros._MARCADOR.finditer(texto)]
    assert sorted(marcadores) == sorted(livros.marcadores_de_poderes(dados))

    expandido = livros.expandir_marcadores(texto, dados)
    assert "{{" not in expandido
    assert "- **Efeito:** Bola de fogo 4 (Dano à Distância, Área Explosão (fogo))." in expandido
    assert "- **Alcance e área (NP 5):** À Distância — 30 m (curto) · 60 m (médio, –2) · 120 m (longo, –5); Área Explosão (raio de 9 m)." in expandido
    assert "- **Testes e CD (NP 5):** Sem teste de ataque; alvos na área fazem Esquiva CD 14 para metade e resistem com Resistência CD 19 (CD 17 se passarem na Esquiva)." in expandido

    resposta = app.app.test_client().get("/livros/fantasia/magias.docx")
    assert resposta.status_code == 200
    documento = _texto(resposta.data)
    assert "Livro das Magias e Dons" in documento and "Bola de fogo" in documento


def test_livro_das_magias_escola_de_magia_cobre_todos_os_poderes():
    dados = data_loader.carregar_genero("escola_de_magia")
    texto = livros.caminho_do_texto("escola_de_magia", "magias").read_text(encoding="utf-8")
    marcadores = [m.group(1) + ":" + m.group(2) for m in livros._MARCADOR.finditer(texto)]
    assert sorted(marcadores) == sorted(livros.marcadores_de_poderes(dados))

    expandido = livros.expandir_marcadores(texto, dados)
    assert "{{" not in expandido
    assert "Expelliarmus" in expandido and "Sectumsempra" in expandido and "Metamorfomago" in expandido

    resposta = app.app.test_client().get("/livros/escola_de_magia/magias.docx")
    assert resposta.status_code == 200
    documento = _texto(resposta.data)
    assert "Livro das Magias e Dons" in documento and "Sectumsempra" in documento


def test_guia_de_pocoes_e_alquimia_docx():
    dados = data_loader.carregar_genero("fantasia")
    texto = livros.caminho_do_texto("fantasia", "alquimia").read_text(encoding="utf-8")
    expandido = livros.expandir_marcadores(texto, dados)
    assert "{{" not in expandido
    for trecho in ("Poção Andorinha", "Elixir Sangue Negro", "Óleo de Necrófago",
                   "Samum (Bomba de Clarão)", "Restos de Carniçal", "Regra de Toxicidade"):
        assert trecho in expandido

    resposta = app.app.test_client().get("/livros/fantasia/alquimia.docx")
    assert resposta.status_code == 200
    assert resposta.headers["Content-Disposition"].endswith("guia_de_pocoes_e_alquimia_fantasia.docx")
    documento = _texto(resposta.data)
    assert "Guia de Poções e Alquimia" in documento and "Poção Andorinha" in documento
    assert "Apêndice: catálogo do gênero" in documento and "Kit de bruxo" in documento


def test_todos_os_livros_tem_sumario_com_links():
    from docx.oxml.ns import qn

    for genero in data_loader.generos_disponiveis():
        dados = data_loader.carregar_genero(genero)
        for tipo in livros.livros_disponiveis(genero):
            doc = docx.Document(io.BytesIO(livros.gerar_livro(dados, tipo)))
            parags = [p.text for p in doc.paragraphs]
            assert "Sumário" in parags, (genero, tipo)

            update = doc.settings.element.find(qn("w:updateFields"))
            assert update is not None and update.get(qn("w:val")) == "true", (genero, tipo)

            anchors = [
                h.get(qn("w:anchor"))
                for h in doc.element.body.iter(qn("w:hyperlink"))
                if (h.get(qn("w:anchor")) or "").startswith("_toc_")
            ]
            bookmarks = {
                b.get(qn("w:name"))
                for b in doc.element.body.iter(qn("w:bookmarkStart"))
                if (b.get(qn("w:name")) or "").startswith("_toc_")
            }
            assert anchors and set(anchors) <= bookmarks, (genero, tipo)
            assert len(anchors) == len(set(anchors)), (genero, tipo)

            textos_links = [
                "".join(t.text or "" for t in h.iter(qn("w:t")))
                for h in doc.element.body.iter(qn("w:hyperlink"))
                if (h.get(qn("w:anchor")) or "").startswith("_toc_")
            ]
            assert any("Apêndice: catálogo do gênero" in t for t in textos_links), (genero, tipo)
            assert not any(t.startswith("Sumário") for t in textos_links), (genero, tipo)

            instrs = [i.text or "" for i in doc.element.body.iter(qn("w:instrText"))]
            assert any("PAGEREF _toc_" in s for s in instrs), (genero, tipo)


def test_faroeste_e_fantasia_tem_os_dois_livros():
    assert livros.livros_disponiveis("fantasia") == ["jogador", "mestre", "classes", "magias", "alquimia", "bestiario"]
    assert livros.livros_disponiveis("faroeste") == ["jogador", "mestre"]
    assert livros.livros_disponiveis("cyberpunk") == ["jogador", "mestre"]
    assert livros.livros_disponiveis("escola_de_magia") == ["jogador", "mestre", "magias"]
    assert livros.livros_disponiveis("cthulhu") == ["jogador", "mestre", "bestiario"]
    assert livros.livros_disponiveis("ben10") == ["mestre"]


def test_tabelas_de_equipamento_fantasia_incluem_precos_e_equivalentes():
    dados = data_loader.carregar_genero("fantasia")
    apendice = livros.apendice(dados, "jogador")

    assert "### Armas" in apendice and "### Itens" in apendice
    assert "| Arma | Efeito | Tipo de dano | Preço | Peso |" in apendice
    assert "### Qualidades das armas" in apendice and "| Perigosa |" in apendice
    assert "| Item | Preço | Peso / Velocidade | Equivalente no Manual dos Mecanismos |" in apendice
    assert ("| Adaga | Dano 1 + For; crítico 19–20; Perigosa; Leve; pode ser arremessada | perfuração | 2 po | "
            "500 g (massa -6) |") in apendice
    assert "| Espada de prata | Dano 3 + For; Versátil; fere monstros vulneráveis à prata | corte, prata |" in apendice
    assert "| Armadura de couro | 10 po | 5 kg (massa -2) | Couro (Proteção 1) |" in apendice
    assert "| Armadura de placas | 1500 po | 32,5 kg (massa 1) | Armadura completa articulada (Proteção 6) |" in apendice
    assert "| Escudo de torre | 30 po | 7,5 kg (massa -2, estimado) | Escudo grande (+3 em Esquiva e Aparar) |" in apendice
    assert "| Sela de montaria | 10 po | 12,5 kg (massa -1) | Característica de equipamento (1 graduação, 1 ponto) |" in apendice
    for item in livros.player.catalogo_do_jogador(dados):
        assert f"| {item['nome']} |" in apendice

    documento = _texto(livros.gerar_livro(dados, "jogador"))
    assert "Equivalente no Manual dos Mecanismos" in documento
    assert "Gadget Guide: Archaic Weapons" in documento


def test_chefe_goblinoide_nao_e_capanga():
    import random
    from core.geracao import generator
    dados = data_loader.carregar_genero("fantasia")
    grupo = generator.gerar_grupo(dados, "bugbear", 6, "aleatorio", 2, random.Random(1), tipo="bugbear_chefe")
    assert not any(n["capanga"] for n in grupo["npcs"])
    comuns = generator.gerar_grupo(dados, "bugbear", 6, "aleatorio", 2, random.Random(1), tipo="bugbear_emboscador")
    assert all(n["capanga"] for n in comuns["npcs"])


def test_planilha_de_pocoes_e_valida():
    resposta = app.app.test_client().get("/planilhas/fantasia/pocoes.xlsx")
    assert resposta.status_code == 200
    assert resposta.mimetype == comum.MIME_XLSX
    assert resposta.headers["Content-Disposition"].endswith("pocoes_fantasia.xlsx")
    assert resposta.data.startswith(b"PK")

    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(resposta.data))
    assert "Regras e Preparo" in wb.sheetnames
    assert "Poções e Elixires" in wb.sheetnames
    assert "Óleos para Lâminas" in wb.sheetnames
    assert "Ingredientes de Criaturas" in wb.sheetnames

    # Toda poção, óleo e reagente tem preço e peso, e é o mesmo item (mesmo preço e peso) na planilha de itens
    import json
    from pathlib import Path
    alquimia = json.loads(Path("dados/generos/fantasia/alquimia.json").read_text(encoding="utf-8"))
    equipamentos = data_loader.carregar_genero("fantasia")["equipamentos"]
    assert "Bombas" in wb.sheetnames and len(alquimia["bombas"]) >= 6
    for receita in alquimia["pocoes"] + alquimia["oleos"] + alquimia["bombas"] + alquimia["ingredientes"]:
        item = equipamentos[receita["id"]]
        assert receita["preco"] == f"{item['preco']} po" and receita["peso"] == item["peso"] > 0, receita["id"]
        assert item["comercio"] == "Alquimista"
    pesos = [linha[10] for linha in wb["Poções e Elixires"].iter_rows(min_row=3, values_only=True)]
    assert pesos and all(pesos)


def test_bloco_da_subclasse_mostra_o_np_minimo():
    dados = data_loader.carregar_genero("fantasia")
    texto = livros.expandir_marcadores("{{subclasse:bruxo:cacador_monstros}}\n\n{{escola:bruxo:cacador_monstros:lobo}}"
                                       "\n\n{{subclasse:guerreiro:campeao}}", dados)
    assert texto.count("**NP mínimo:** 4") == 1     # na subclasse; a escola pede o mesmo e não repete
    assert texto.count("NP mínimo") == 1             # o campeão vale desde o NP 2


def test_apendice_mostra_o_np_minimo_do_foco():
    apendice = livros.apendice(data_loader.carregar_genero("cyberpunk"), "jogador")
    linha = next(l for l in apendice.splitlines() if l.startswith("| Olho da rede"))
    assert "NP mínimo 3" in linha
