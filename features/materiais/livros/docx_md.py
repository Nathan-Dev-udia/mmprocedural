"""Conversão de Markdown dos livros para documentos DOCX."""

import re

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

AZUL = RGBColor(0x00, 0x6F, 0xAE)
AZUL_ESCURO = RGBColor(0x1F, 0x4E, 0x78)
AZUL_MEDIO = RGBColor(0x2E, 0x75, 0xB6)
CINZA_TEXTO = RGBColor(0x22, 0x22, 0x22)
CINZA_MUTED = RGBColor(0x7F, 0x8C, 0x8D)

_INLINE = re.compile(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|`[^`]+`)")


def _texto_limpo(texto):
    return re.sub(r"\\([$*_|#`\\-])", r"\1", texto)


def _texto_sem_markdown(texto):
    limpo = re.sub(r"\*\*(.+?)\*\*", r"\1", texto)
    limpo = re.sub(r"\*([^*\s][^*]*?)\*", r"\1", limpo)
    limpo = re.sub(r"`([^`]+)`", r"\1", limpo)
    return _texto_limpo(limpo).strip()


def _envolver_com_bookmark(paragrafo, bm_id, bm_name):
    bm_start = OxmlElement("w:bookmarkStart")
    bm_start.set(qn("w:id"), str(bm_id))
    bm_start.set(qn("w:name"), bm_name)
    bm_end = OxmlElement("w:bookmarkEnd")
    bm_end.set(qn("w:id"), str(bm_id))
    p = paragrafo._p
    if p.pPr is not None:
        p.pPr.addnext(bm_start)
    else:
        p.insert(0, bm_start)
    p.append(bm_end)


def _inline(paragrafo, texto, negrito=False, cor=None):
    """Acrescenta texto com **negrito**, *itálico* e `código` ao parágrafo."""
    for pedaco in _INLINE.split(texto):
        if not pedaco:
            continue
        if pedaco.startswith("**") and pedaco.endswith("**") and len(pedaco) > 4:
            run = paragrafo.add_run(_texto_limpo(pedaco[2:-2]))
            run.bold = True
            if cor:
                run.font.color.rgb = cor
        elif pedaco.startswith("`") and pedaco.endswith("`"):
            run = paragrafo.add_run(pedaco[1:-1])
            run.font.name = "Consolas"
            run.bold = negrito
            if cor:
                run.font.color.rgb = cor
        elif pedaco.startswith("*") and pedaco.endswith("*") and len(pedaco) > 2:
            run = paragrafo.add_run(_texto_limpo(pedaco[1:-1]))
            run.italic = True
            run.bold = negrito
            if cor:
                run.font.color.rgb = cor
        else:
            run = paragrafo.add_run(_texto_limpo(pedaco))
            run.bold = negrito
            if cor:
                run.font.color.rgb = cor


def _celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def _tabela(doc, linhas):
    cabecalho = _celulas(linhas[0])
    corpo = [_celulas(l) for l in linhas[1:] if not re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", l.strip())]
    colunas = len(cabecalho)
    tabela = doc.add_table(rows=1 + len(corpo), cols=colunas)
    tabela.style = "Table Grid"

    # Margens internas das células (padding) para diagramação limpa
    tblPr = tabela._tbl.tblPr
    tblCellMar = OxmlElement("w:tblCellMar")
    for lado, valor in [("top", "100"), ("bottom", "100"), ("left", "140"), ("right", "140")]:
        m = OxmlElement(f"w:{lado}")
        m.set(qn("w:w"), valor)
        m.set(qn("w:type"), "dxa")
        tblCellMar.append(m)
    tblPr.append(tblCellMar)

    # Configuração das linhas: repetir cabeçalho nas quebras de página e não quebrar linha no meio
    for idx_linha, row in enumerate(tabela.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if idx_linha == 0:
            trPr.append(OxmlElement("w:tblHeader"))

    celulas = tabela._cells
    for i, linha in enumerate([cabecalho] + corpo):
        eh_cabecalho = (i == 0)
        eh_par = (i % 2 == 0)
        for j in range(colunas):
            celula = celulas[i * colunas + j]
            celula.text = ""
            tcPr = celula._tc.get_or_add_tcPr()
            if eh_cabecalho:
                fundo = OxmlElement("w:shd")
                fundo.set(qn("w:val"), "clear")
                fundo.set(qn("w:fill"), "1F4E78")  # Azul escuro clássico de M&M
                tcPr.append(fundo)
            elif eh_par:
                fundo = OxmlElement("w:shd")
                fundo.set(qn("w:val"), "clear")
                fundo.set(qn("w:fill"), "F4F7FA")  # Zebra striping suave para leitura
                tcPr.append(fundo)

            paragrafo = celula.paragraphs[0]
            paragrafo.paragraph_format.space_before = Pt(2)
            paragrafo.paragraph_format.space_after = Pt(2)
            cor_texto = RGBColor(0xFF, 0xFF, 0xFF) if eh_cabecalho else None
            _inline(paragrafo, linha[j] if j < len(linha) else "", negrito=eh_cabecalho, cor=cor_texto)
            for run in paragrafo.runs:
                run.font.size = Pt(8.5 if colunas >= 4 else 9)
                if eh_cabecalho:
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    doc.add_paragraph()


def markdown_para_docx(texto, doc, bookmarks_por_linha=None):
    """Converte o Markdown dos livros (títulos, listas, tabelas, citações, ênfase) para o documento."""
    linhas = texto.splitlines()
    i = 0
    while i < len(linhas):
        linha = linhas[i].rstrip()
        if not linha.strip():
            i += 1
            continue
        if linha.lstrip().startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].lstrip().startswith("|"):
                bloco.append(linhas[i])
                i += 1
            _tabela(doc, bloco)
            continue
        titulo = re.match(r"^(#{1,6})\s+(.*)$", linha)
        if titulo:
            nivel = min(len(titulo.group(1)), 4)
            paragrafo = doc.add_heading(level=0 if nivel == 1 else nivel - 1)
            paragrafo.paragraph_format.keep_with_next = True
            _inline(paragrafo, titulo.group(2))
            if bookmarks_por_linha and i in bookmarks_por_linha:
                bm_id, bm_name = bookmarks_por_linha[i]
                _envolver_com_bookmark(paragrafo, bm_id, bm_name)
        elif re.fullmatch(r"-{3,}|\*{3,}", linha.strip()):
            pass   # separadores: os títulos já dividem as seções
        elif linha.startswith(">"):
            paragrafo = doc.add_paragraph(style="Quote")
            pPr = paragrafo._p.get_or_add_pPr()
            pBdr = OxmlElement("w:pBdr")
            left = OxmlElement("w:left")
            left.set(qn("w:val"), "single")
            left.set(qn("w:sz"), "24")  # 3pt
            left.set(qn("w:space"), "10")
            left.set(qn("w:color"), "1F4E78")
            pBdr.append(left)
            pPr.append(pBdr)

            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:fill"), "F0F4F8")  # Fundo sutil azulado
            pPr.append(shd)

            paragrafo.paragraph_format.left_indent = Pt(12)
            paragrafo.paragraph_format.right_indent = Pt(12)
            paragrafo.paragraph_format.space_before = Pt(4)
            paragrafo.paragraph_format.space_after = Pt(4)
            _inline(paragrafo, linha.lstrip("> ").strip())
        elif re.match(r"^\s*[-*]\s+", linha):
            recuo = len(linha) - len(linha.lstrip())
            paragrafo = doc.add_paragraph(style="List Bullet 2" if recuo >= 2 else "List Bullet")
            paragrafo.paragraph_format.space_before = Pt(0)
            paragrafo.paragraph_format.space_after = Pt(2)
            _inline(paragrafo, re.sub(r"^\s*[-*]\s+", "", linha))
        elif re.match(r"^\s*\d+\.\s+", linha):
            paragrafo = doc.add_paragraph(style="List Number")
            paragrafo.paragraph_format.space_before = Pt(0)
            paragrafo.paragraph_format.space_after = Pt(2)
            _inline(paragrafo, re.sub(r"^\s*\d+\.\s+", "", linha))
        else:
            paragrafo = doc.add_paragraph()
            paragrafo.paragraph_format.space_after = Pt(4)
            _inline(paragrafo, linha.strip())
        i += 1
