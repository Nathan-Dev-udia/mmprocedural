"""Sumário automático com links internos e números de página para o DOCX."""

import re

from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

from features.materiais.livros.docx_md import AZUL_ESCURO, CINZA_MUTED, _texto_sem_markdown


def _coletar_entradas_sumario(corpo_md, apendice_md):
    """Coleta títulos de capítulos/seções para o Sumário e mapeia índices de linha para bookmarks."""
    entradas = []
    bm_corpo = {}
    bm_apendice = {}
    bm_id = 0

    for i, linha in enumerate(corpo_md.splitlines()):
        m = re.match(r"^(#{1,6})\s+(.*)$", linha.rstrip())
        if not m:
            continue
        nivel_md = len(m.group(1))
        if nivel_md in (2, 3):
            bm_id += 1
            bm_name = f"_toc_{bm_id}"
            entradas.append((1 if nivel_md == 2 else 2, _texto_sem_markdown(m.group(2)), bm_id, bm_name))
            bm_corpo[i] = (bm_id, bm_name)

    for i, linha in enumerate(apendice_md.splitlines()):
        m = re.match(r"^(#{1,6})\s+(.*)$", linha.rstrip())
        if not m:
            continue
        nivel_md = len(m.group(1))
        if nivel_md in (1, 2):
            bm_id += 1
            bm_name = f"_toc_{bm_id}"
            entradas.append((1 if nivel_md == 1 else 2, _texto_sem_markdown(m.group(2)), bm_id, bm_name))
            bm_apendice[i] = (bm_id, bm_name)

    return entradas, bm_corpo, bm_apendice


def _habilitar_atualizacao_campos(doc):
    """Marca updateFields=true para Word/LibreOffice atualizarem os números de página do sumário ao abrir."""
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)


def _run_xml(texto="", negrito=False, tamanho_pt=9, cor_hex="222222"):
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    rPr.append(rFonts)
    if negrito:
        rPr.append(OxmlElement("w:b"))
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(tamanho_pt * 2)))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(tamanho_pt * 2)))
    rPr.append(sz)
    rPr.append(szCs)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), cor_hex)
    rPr.append(color)
    r.append(rPr)
    if texto:
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = texto
        r.append(t)
    return r


def _adicionar_sumario(doc, entradas):
    """Insere Sumário clicável com tabulação pontilhada e campos PAGEREF."""
    if not entradas:
        return
    p_tit = doc.add_paragraph()
    p_tit.paragraph_format.space_before = Pt(6)
    p_tit.paragraph_format.space_after = Pt(2)
    p_tit.paragraph_format.keep_with_next = True
    r_tit = p_tit.add_run("Sumário")
    r_tit.font.name = "Calibri"
    r_tit.font.size = Pt(15)
    r_tit.bold = True
    r_tit.font.color.rgb = AZUL_ESCURO

    p_dica = doc.add_paragraph()
    p_dica.paragraph_format.space_after = Pt(8)
    r_dica = p_dica.add_run(
        "Clique em qualquer título para ir direto à seção. No Word ou LibreOffice, os números de página são "
        "atualizados automaticamente ao abrir (ou com botão direito → Atualizar campo)."
    )
    r_dica.font.name = "Calibri"
    r_dica.font.size = Pt(8.5)
    r_dica.italic = True
    r_dica.font.color.rgb = CINZA_MUTED

    secao = doc.sections[0]
    largura_util = secao.page_width - secao.left_margin - secao.right_margin

    for nivel, titulo, _, bm_name in entradas:
        p = doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(largura_util, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if nivel == 1:
            p.paragraph_format.left_indent = Pt(0)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(1)
            tam, neg, cor_hex = 9.5, True, "1F4E78"
        else:
            p.paragraph_format.left_indent = Pt(14)
            p.paragraph_format.space_before = Pt(0.5)
            p.paragraph_format.space_after = Pt(0.5)
            tam, neg, cor_hex = 9, False, "222222"

        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("w:anchor"), bm_name)
        hyperlink.set(qn("w:history"), "1")

        hyperlink.append(_run_xml(titulo, negrito=neg, tamanho_pt=tam, cor_hex=cor_hex))

        r_tab = _run_xml(negrito=neg, tamanho_pt=tam, cor_hex=cor_hex)
        r_tab.append(OxmlElement("w:tab"))
        hyperlink.append(r_tab)

        r_beg = OxmlElement("w:r")
        fc_beg = OxmlElement("w:fldChar")
        fc_beg.set(qn("w:fldCharType"), "begin")
        r_beg.append(fc_beg)
        hyperlink.append(r_beg)

        r_ins = OxmlElement("w:r")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = f" PAGEREF {bm_name} \\h "
        r_ins.append(instr)
        hyperlink.append(r_ins)

        r_sep = OxmlElement("w:r")
        fc_sep = OxmlElement("w:fldChar")
        fc_sep.set(qn("w:fldCharType"), "separate")
        r_sep.append(fc_sep)
        hyperlink.append(r_sep)

        hyperlink.append(_run_xml("·", negrito=False, tamanho_pt=9, cor_hex="7F8C8D"))

        r_end = OxmlElement("w:r")
        fc_end = OxmlElement("w:fldChar")
        fc_end.set(qn("w:fldCharType"), "end")
        r_end.append(fc_end)
        hyperlink.append(r_end)

        p._p.append(hyperlink)

    doc.add_page_break()
