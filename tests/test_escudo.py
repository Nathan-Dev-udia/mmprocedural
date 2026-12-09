"""Escudo do Mestre: dados, tabelas geradas, página e PDF."""

import io
import json

import openpyxl
import pypdf
import pytest

import app
from core import data_loader, medidas
from features.escudo import escudo, escudo_pdf, escudo_xlsx


@pytest.fixture(scope="module")
def montado():
    return escudo.montar("fantasia", data_loader.carregar_genero("fantasia"))


def _bloco(montado, titulo):
    return next(b for aba in montado["abas"] for b in aba["blocos"] if b.get("titulo") == titulo)


def test_todos_os_escudos_tem_estrutura_valida():
    assert escudo.generos_com_escudo() == ["cthulhu", "cyberpunk", "escola_de_magia", "fantasia", "faroeste",
                                         "star_wars"]
    for genero in escudo.generos_com_escudo():
        assert escudo.conferir(escudo.montar(genero, data_loader.carregar_genero(genero))) == []


def test_gerados_viram_tabelas(montado):
    tipos = {b["tipo"] for aba in montado["abas"] for b in aba["blocos"]}
    assert "gerado" not in tipos


def test_queda_segue_a_regra_do_livro():
    # Livro básico e Livro do Mestre: 4 m é Dano 2, 30 m é Dano 8, máximo 16; até 2 m não machuca.
    assert medidas.dano_de_queda(2) == 0
    assert medidas.dano_de_queda(4) == 2
    assert medidas.dano_de_queda(30) == 8
    assert medidas.dano_de_queda(10_000) == 16


@pytest.mark.parametrize("genero", ["fantasia", "faroeste", "cthulhu", "cyberpunk", "escola_de_magia", "star_wars"])
def test_tempo_de_viagem_usa_as_velocidades_do_catalogo(genero):
    dados = data_loader.carregar_genero(genero)
    montado_genero = escudo.montar(genero, dados)
    tabela = _bloco(montado_genero, "Tempo de viagem (velocidade máxima contínua)")
    linha_60km = next(l for l in tabela["linhas"] if l[0].startswith("60 km"))
    # 60 km é distância 13: a pé 16 horas, ritmo normal 1,5 dia.
    assert linha_60km[1] == "16 horas"
    assert linha_60km[-1] == "1,5 dia"
    if genero in ("fantasia", "faroeste"):
        assert linha_60km[4] == "1 hora"
    elif genero == "cthulhu":
        # Ford T (Velocidade 4) é 1 hora; Packard (Velocidade 5) é 30 minutos
        assert linha_60km[2] == "1 hora"
        assert linha_60km[3] == "30 minutos"
    elif genero == "cyberpunk":
        # Velocidades fixas do Livro do Mestre (seção 16.1): metrô 3 é 2 horas; carro compacto 5, 30 minutos.
        assert linha_60km[2:6] == ["2 horas", "30 minutos", "15 minutos", "8 minutos"]
    elif genero == "escola_de_magia":
        # Vassoura escolar (Velocidade 3) é 2 horas; vassoura de corrida (Velocidade 5) é 30 minutos.
        assert linha_60km[2:5] == ["2 horas", "1 hora", "30 minutos"]
    elif genero == "star_wars":
        # Landspeeder X-34 (Velocidade 6) é 15 minutos; moto speeder 74-Z (Velocidade 7), 8 minutos.
        assert linha_60km[2:4] == ["15 minutos", "8 minutos"]


def test_carga_bate_com_o_validador(montado):
    tabela = _bloco(montado, "Carga [Casa]")
    forca_2 = next(l for l in tabela["linhas"] if l[0] == "+2")
    cap = medidas.capacidade_de_carga(2)
    assert forca_2[1:] == [f"{cap['leve']} kg", f"{cap['maxima']} kg"]


def test_aflicao_tem_os_graus(montado):
    tabela = _bloco(montado, "Aflição: condição por grau de falha")
    assert [l[0].split(" (")[0] for l in tabela["linhas"]][:3] == ["1º grau", "2º grau", "3º grau"]


def test_negrito_vira_partes():
    assert escudo.partes_do_texto("**Teste** = d20") == [("Teste", True), (" = d20", False)]


@pytest.mark.parametrize("genero", ["fantasia", "faroeste", "cthulhu", "cyberpunk", "escola_de_magia", "star_wars"])
def test_pdf_tem_uma_pagina_por_aba(genero):
    dados = data_loader.carregar_genero(genero)
    montado_genero = escudo.montar(genero, dados)
    leitor = pypdf.PdfReader(io.BytesIO(escudo_pdf.gerar_pdf(montado_genero, "teste")))
    texto = "\n".join(p.extract_text() for p in leitor.pages)
    assert len(leitor.pages) >= len(montado_genero["abas"])
    for aba in montado_genero["abas"]:
        assert aba["nome"] in texto


@pytest.mark.parametrize("genero", ["fantasia", "faroeste", "cthulhu", "cyberpunk", "escola_de_magia", "star_wars"])
def test_planilha_tem_uma_folha_por_aba(genero):
    dados = data_loader.carregar_genero(genero)
    montado_genero = escudo.montar(genero, dados)
    livro = openpyxl.load_workbook(io.BytesIO(escudo_xlsx.gerar_xlsx(montado_genero)))
    assert livro.sheetnames == [aba["nome"] for aba in montado_genero["abas"]]
    viagem = livro[next(aba["nome"] for aba in montado_genero["abas"] if aba["id"] == "viagem")]
    valores = [c for linha in viagem.iter_rows(values_only=True) for c in linha if c is not None]
    assert "Tempo de viagem (velocidade máxima contínua)" in valores and "1,5 dia" in valores
    assert viagem.page_setup.orientation == "landscape"


def test_pagina_e_download():
    cliente = app.app.test_client()
    for genero in ("fantasia", "faroeste", "cthulhu", "cyberpunk", "escola_de_magia", "star_wars"):
        pagina = cliente.get(f"/?genero={genero}").get_data(as_text=True)
        assert 'id="aba-escudo"' in pagina and "<strong>Teste</strong>" in pagina
        resposta = cliente.get(f"/escudo/{genero}.pdf")
        assert resposta.status_code == 200 and resposta.data.startswith(b"%PDF")
        planilha = cliente.get(f"/escudo/{genero}.xlsx")
        assert planilha.status_code == 200 and planilha.data.startswith(b"PK")
    assert cliente.get("/escudo/herois.pdf").status_code == 404
    assert cliente.get("/escudo/fantasia.docx").status_code == 404


def test_escudo_cthulhu_usa_regras_do_mm_e_a_fonte_unica_de_sanidade():
    from core.geracao import sanidade
    dados = data_loader.carregar_genero("cthulhu")
    montado_c = escudo.montar("cthulhu", dados)
    dano = _bloco(montado_c, "Dano")
    assert [l[0].split(" (")[0] for l in dano["linhas"]] == ["Sucesso", "1º grau", "2º grau", "3º grau", "4º grau"]
    cds = _bloco(montado_c, "Classes de dificuldade")
    assert [l[:2] for l in cds["linhas"]][-3:] == [["30", "Heroico"], ["35", "Super-heroico"], ["40", "Quase impossível"]]
    acessos = _bloco(montado_c, "Acessos de loucura (d10)")
    assert [l[1] for l in acessos["linhas"]] == [nome for _, nome, _ in sanidade.ACESSOS_DE_LOUCURA]
    perdas = _bloco(montado_c, "Perda típica de Sanidade")
    assert ["Encontrar um cadáver comum", "0", "1D3", "—"] in perdas["linhas"]
    assert ["Encontrar um cadáver humano mutilado", "1", "1D4+1", "—"] in perdas["linhas"]
    texto = json.dumps(montado_c, ensure_ascii=False)
    for proibido in ("Forçar a montaria", "Sela e alforjes", "permanente.", "Histérico", "não-", "New York"):
        assert proibido not in texto, proibido
    assert [a["id"] for a in montado_c["abas"]].count("objetos") == 1


def test_escudo_cyberpunk_segue_o_livro_do_mestre():
    dados = data_loader.carregar_genero("cyberpunk")
    montado_c = escudo.montar("cyberpunk", dados, "mortal")
    # Uma página de PDF por aba (o combate não transborda).
    leitor = pypdf.PdfReader(io.BytesIO(escudo_pdf.gerar_pdf(montado_c, "teste")))
    assert len(leitor.pages) == len(montado_c["abas"])
    dano = _bloco(montado_c, "Dano")
    assert [l[0].split(" (")[0] for l in dano["linhas"]] == ["Sucesso", "1º grau", "2º grau", "3º grau", "4º grau"]
    assert "tonto" in dano["linhas"][2][1] and "moribundo" in dano["linhas"][4][2]
    assert [l[0] for l in _bloco(montado_c, "Lesões no corpo (2d6)")["linhas"]] == [str(n) for n in range(2, 13)]
    assert [l[2] for l in _bloco(montado_c, "Arquiteturas da NET")["linhas"]] == ["15", "20", "25", "30"]
    texto = json.dumps(montado_c, ensure_ascii=False)
    for proibido in ("Forçar a montaria", "Sela e alforjes", "saloon", "taverna", "Indefeso, atordoado e desatento; cai"):
        assert proibido not in texto, proibido


@pytest.mark.parametrize("genero", ["faroeste", "cthulhu", "cyberpunk"])
def test_regras_gerais_seguem_o_livro_basico(genero):
    """Regressão: os escudos tinham condições e manobras de outros sistemas e o 2º grau de dano como atordoado."""
    montado_g = escudo.montar(genero, data_loader.carregar_genero(genero))
    dano = _bloco(montado_g, "Dano")
    assert "tonto" in dano["linhas"][2][1] and "atordoado" not in dano["linhas"][2][1].lower()
    combinadas = {l[0] for l in _bloco(montado_g, "Condições combinadas")["linhas"]}
    assert {"Abatido", "Caído", "Incapacitado", "Moribundo"} <= combinadas
    texto = json.dumps(montado_g, ensure_ascii=False)
    for proibido in ("Transpassado", "Cambaleando", "Dominado", "Tiro Preciso", "Ataque Total", "Desengajar",
                     "Imobilizar", "Desprevenido", "1/cena", "pelo resto da cena"):
        assert proibido not in texto, proibido
    # Uma página de PDF por aba.
    leitor = pypdf.PdfReader(io.BytesIO(escudo_pdf.gerar_pdf(montado_g, "teste")))
    assert len(leitor.pages) == len(montado_g["abas"])


@pytest.mark.parametrize("genero", ["fantasia", "faroeste", "cthulhu", "cyberpunk", "escola_de_magia", "star_wars"])
def test_letalidade_muda_dano_aflicao_e_recuperacao(genero):
    dados = data_loader.carregar_genero(genero)
    heroica, equilibrada, mortal = (escudo.montar(genero, dados, m) for m in ("heroica", "equilibrada", "mortal"))
    # Heroica: tabela única do livro básico; ninguém fica moribundo no 4º grau.
    assert _bloco(heroica, "Dano")["colunas"] == ["Grau de falha", "Efeito (todos os ataques)"]
    assert _bloco(heroica, "Dano")["linhas"][4][1] == "Incapacitado."
    # Equilibrada: letal sem desabilitado e sem moribundo direto.
    assert "desabilitado" not in _bloco(equilibrada, "Dano")["linhas"][3][2]
    assert "moribundo" not in _bloco(equilibrada, "Dano")["linhas"][4][2]
    # Mortal: o 4º grau letal já deixa moribundo.
    assert _bloco(mortal, "Dano")["linhas"][4][2].startswith("Incapacitado e moribundo")
    # O 4º grau [Casa] da Aflição só aparece no modo mortal.
    for montado in (heroica, equilibrada):
        assert len(_bloco(montado, "Aflição: condição por grau de falha")["linhas"]) == 3
    assert "na hora" in _bloco(mortal, "Moribundo e recuperação")["itens"][0]
    assert "falha de novo" in _bloco(heroica, "Moribundo e recuperação")["itens"][0]
    assert "minuto" in " ".join(_bloco(heroica, "Moribundo e recuperação")["itens"])
    assert heroica["titulo"].endswith("Letalidade heroica")


def test_letalidade_padrao_e_pagina_com_seletor():
    for genero in ("fantasia", "cthulhu", "cyberpunk"):
        assert escudo.montar(genero, data_loader.carregar_genero(genero))["letalidade_atual"] == "equilibrada"
    assert escudo.montar("faroeste", data_loader.carregar_genero("faroeste"))["letalidade_atual"] == "mortal"
    todas = escudo.montar("faroeste", data_loader.carregar_genero("faroeste"), "todas")
    danos = [b for aba in todas["abas"] for b in aba["blocos"] if b.get("titulo") == "Dano"]
    assert [b["letalidade"] for b in danos] == ["heroica", "equilibrada", "mortal"]
    cliente = app.app.test_client()
    pagina = cliente.get("/?genero=faroeste").get_data(as_text=True)
    assert 'id="escudo-letalidade"' in pagina and 'data-letalidade="heroica" hidden' in pagina
    assert "Mortal (padrão do gênero)" in pagina
    resposta = cliente.get("/escudo/faroeste.pdf?letalidade=heroica")
    assert resposta.status_code == 200 and "heroica" in resposta.headers["Content-Disposition"]
    texto = "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(resposta.data)).pages)
    assert "Letalidade heroica" in texto
    # Valor desconhecido cai na padrão do gênero.
    assert "mortal" in cliente.get("/escudo/faroeste.xlsx?letalidade=xyz").headers["Content-Disposition"]
