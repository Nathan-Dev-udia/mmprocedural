"""Geração do arquivo .docx dos livros com diagramação e estilos."""

import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

from core.caminhos import RAIZ
from features.materiais.livros.docx_md import (
    AZUL_ESCURO,
    AZUL_MEDIO,
    CINZA_MUTED,
    CINZA_TEXTO,
    markdown_para_docx,
)
from features.materiais.livros.secoes_extras import apendice, expandir_marcadores
from features.materiais.livros.sumario import (
    _adicionar_sumario,
    _coletar_entradas_sumario,
    _habilitar_atualizacao_campos,
)

PASTA_LIVROS = RAIZ / "dados" / "livros"
TIPOS = {
    "jogador": "Livro do Jogador",
    "mestre": "Livro do Mestre",
    "classes": "Livro das Classes e Subclasses",
    "magias": "Livro das Magias e Dons",
    "alquimia": "Guia de Poções e Alquimia",
    "bestiario": "Livro do Bestiário",
}


def caminho_do_texto(genero_id, tipo):
    return PASTA_LIVROS / f"{genero_id}_{tipo}.md"


def livros_disponiveis(genero_id):
    """Tipos de livro ("jogador", "mestre") que têm texto para o gênero."""
    return [tipo for tipo in TIPOS if caminho_do_texto(genero_id, tipo).is_file()]


def gerar_livro(dados, tipo, versao=""):
    """.docx do livro com diagramação e estilos profissionais de livro de RPG."""
    genero_id = dados["genero"]["id"]
    caminho = caminho_do_texto(genero_id, tipo)
    if tipo not in TIPOS or not caminho.is_file():
        raise FileNotFoundError(f"Não há {TIPOS.get(tipo, tipo)} para o gênero {dados['genero']['nome']}.")
    doc = Document()

    # 1. Margens de 2 cm (~56 pt) e cabeçalhos/rodapés
    secao = doc.sections[0]
    secao.top_margin = Pt(56)
    secao.bottom_margin = Pt(56)
    secao.left_margin = Pt(56)
    secao.right_margin = Pt(56)
    secao.different_first_page_header_footer = True

    # Cabeçalho nas páginas seguintes
    cabecalho = secao.header
    p_cab = cabecalho.paragraphs[0]
    p_cab.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_cab = p_cab.add_run(f"{TIPOS[tipo]} — {dados['genero']['nome']} | Mutantes & Malfeitores 3ª Ed.")
    run_cab.font.name = "Calibri"
    run_cab.font.size = Pt(8.5)
    run_cab.font.color.rgb = CINZA_MUTED

    # Rodapé nas páginas seguintes com numeração dinâmica de página
    rodape_sec = secao.footer
    p_rod = rodape_sec.paragraphs[0]
    p_rod.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_rod = p_rod.add_run(f"{TIPOS[tipo]} · Página ")
    run_rod.font.name = "Calibri"
    run_rod.font.size = Pt(8.5)
    run_rod.font.color.rgb = CINZA_MUTED
    run_pag = p_rod.add_run()
    run_pag.font.name = "Calibri"
    run_pag.font.size = Pt(8.5)
    run_pag.font.color.rgb = CINZA_MUTED
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run_pag._r.append(fld)

    # 2. Tipografia e hierarquia de estilos
    estilo_normal = doc.styles["Normal"]
    estilo_normal.font.name = "Calibri"
    estilo_normal.font.size = Pt(10)
    estilo_normal.font.color.rgb = CINZA_TEXTO
    estilo_normal.paragraph_format.line_spacing = 1.15
    estilo_normal.paragraph_format.space_after = Pt(4)

    hierarquia_titulos = {
        "Title": (Pt(20), AZUL_ESCURO, Pt(14), Pt(6)),
        "Heading 1": (Pt(15), AZUL_ESCURO, Pt(12), Pt(4)),
        "Heading 2": (Pt(12.5), AZUL_MEDIO, Pt(9), Pt(3)),
        "Heading 3": (Pt(11), AZUL_ESCURO, Pt(6), Pt(2)),
    }
    for nome_h, (tam, cor, antes, depois) in hierarquia_titulos.items():
        if nome_h in doc.styles:
            h = doc.styles[nome_h]
            h.font.name = "Calibri"
            h.font.size = tam
            h.font.bold = True
            h.font.color.rgb = cor
            h.paragraph_format.space_before = antes
            h.paragraph_format.space_after = depois
            h.paragraph_format.keep_with_next = True

    for nome_lista in ["List Bullet", "List Bullet 2", "List Number"]:
        if nome_lista in doc.styles:
            l_style = doc.styles[nome_lista]
            l_style.paragraph_format.space_before = Pt(0)
            l_style.paragraph_format.space_after = Pt(2)
            l_style.paragraph_format.line_spacing = 1.1

    # 3. Cabeçalho de capa do livro
    capa = doc.add_paragraph()
    capa.alignment = WD_ALIGN_PARAGRAPH.CENTER
    capa.paragraph_format.space_before = Pt(12)
    capa.paragraph_format.space_after = Pt(2)

    run_pre = capa.add_run("MUTANTES & MALFEITORES 3ª EDIÇÃO\n")
    run_pre.font.size = Pt(9.5)
    run_pre.bold = True
    run_pre.font.color.rgb = AZUL_MEDIO

    run = capa.add_run(f"{TIPOS[tipo]} · {dados['genero']['nome']}")
    run.bold = True
    run.font.size = Pt(20)
    run.font.color.rgb = AZUL_ESCURO

    rodape = doc.add_paragraph()
    rodape.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rodape.paragraph_format.space_after = Pt(16)
    r_rod = rodape.add_run(f"Mutantes & Malfeitores 3ª edição · Gerador de fichas{f' versão {versao}' if versao else ''} · Consulta Rápida")
    r_rod.italic = True
    r_rod.font.size = Pt(9)
    r_rod.font.color.rgb = CINZA_MUTED

    # 4. Sumário, Conteúdo do livro e Apêndice
    corpo_md = expandir_marcadores(caminho.read_text(encoding="utf-8"), dados)
    apendice_md = apendice(dados, tipo)
    entradas_sumario, bm_corpo, bm_apendice = _coletar_entradas_sumario(corpo_md, apendice_md)
    _habilitar_atualizacao_campos(doc)
    _adicionar_sumario(doc, entradas_sumario)

    markdown_para_docx(corpo_md, doc, bm_corpo)
    doc.add_page_break()
    markdown_para_docx(apendice_md, doc, bm_apendice)

    saida = io.BytesIO()
    doc.save(saida)
    return saida.getvalue()
