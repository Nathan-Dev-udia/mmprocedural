"""Gera a página extra do PDF para Star Wars:
Registro da Pontuação do Lado Sombrio, trilha visual, tabela de transgressões e regras de redenção [Casa].
"""

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.geracao import lado_sombrio

# Paleta temática (tons espaciais escuros, azul da luz e vermelho carmesim do lado sombrio)
ESCURO = colors.HexColor("#18202c")
AZUL_LUZ = colors.HexColor("#1d4ed8")
VERMELHO_SOMBRIO = colors.HexColor("#8b1a1a")
CINZA_FUNDO = colors.HexColor("#f4f6f8")
CINZA_CLARO = colors.HexColor("#e7ecf0")
BORDA_SUAVE = colors.HexColor("#c5cdd5")
TINTA = colors.HexColor("#111827")
TINTA_SUAVE = colors.HexColor("#4b5563")

ESTILO_BASE = ParagraphStyle("ls_base", fontName="Helvetica", fontSize=7, leading=8.5, textColor=TINTA)
ESTILO_TITULO = ParagraphStyle("ls_titulo", parent=ESTILO_BASE, fontName="Helvetica-Bold", fontSize=13, leading=15,
                               textColor=ESCURO, alignment=TA_CENTER)
ESTILO_SUB = ParagraphStyle("ls_sub", parent=ESTILO_BASE, fontName="Helvetica-Oblique", fontSize=7.5, leading=9.5,
                            textColor=TINTA_SUAVE, alignment=TA_CENTER)
ESTILO_CAB = ParagraphStyle("ls_cab", parent=ESTILO_BASE, fontName="Helvetica-Bold", fontSize=7, leading=8.5,
                            textColor=ESCURO)
ESTILO_SEC = ParagraphStyle("ls_sec", parent=ESTILO_BASE, fontName="Helvetica-Bold", fontSize=8, leading=10,
                            textColor=ESCURO)
ESTILO_TEXTO = ParagraphStyle("ls_txt", parent=ESTILO_BASE, fontSize=6.5, leading=8)
ESTILO_NUMERO = ParagraphStyle("ls_num", parent=ESTILO_BASE, fontName="Helvetica", fontSize=6.5, leading=7.5,
                               alignment=TA_CENTER)
ESTILO_CARTAO_ROTULO = ParagraphStyle("ls_cartao_rotulo", parent=ESTILO_BASE, fontSize=6, leading=7.5,
                                      alignment=TA_CENTER)
ESTILO_CARTAO_VALOR = ParagraphStyle("ls_cartao_valor", parent=ESTILO_BASE, fontName="Helvetica-Bold", fontSize=14,
                                     leading=17, alignment=TA_CENTER)
ESTILO_CARTAO_NOTA = ParagraphStyle("ls_cartao_nota", parent=ESTILO_BASE, fontSize=5.5, leading=7,
                                    alignment=TA_CENTER, textColor=TINTA_SUAVE)

ALTURA_LINHA_EM_BRANCO = 16


def _negrito(texto):
    """'**Penitência:** ...' -> '<b>Penitência:</b> ...', com o resto escapado."""
    partes = escape(texto).split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(partes))


def _cartao(rotulo, valor, nota, cor=None):
    abre, fecha = (f"<font color='{cor}'>", "</font>") if cor else ("", "")
    return [
        Paragraph(rotulo, ESTILO_CARTAO_ROTULO),
        Paragraph(f"{abre}{valor}{fecha}", ESTILO_CARTAO_VALOR),
        Paragraph(f"{abre}{nota}{fecha}", ESTILO_CARTAO_NOTA),
    ]


def _tabela_de_anotacao(cabecalho, larguras, linhas_em_branco):
    linhas = [[Paragraph(f"<b>{c}</b>", ESTILO_CAB) for c in cabecalho]]
    linhas += [[""] * len(cabecalho) for _ in range(linhas_em_branco)]
    alturas = [None] + [ALTURA_LINHA_EM_BRANCO] * linhas_em_branco
    tabela = Table(linhas, colWidths=larguras, rowHeights=alturas)
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), CINZA_CLARO),
        ("BOX", (0, 0), (-1, -1), 0.6, ESCURO),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, BORDA_SUAVE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return tabela


def _lado_sombrio_do_personagem(npc):
    ls = npc.get("lado_sombrio") or npc.get("ficha", {}).get("lado_sombrio") or {}
    val = npc.get("validacao", {}).get("valores", {})
    prontidao = val.get("habilidades", {}).get("Pro", 0)
    calculado = lado_sombrio.lado_sombrio_da_ficha(prontidao, npc.get("ficha", {}))
    limite = ls.get("limite", calculado["limite"])
    atual = ls.get("atual", calculado["atual"])
    return {
        "atual": atual,
        "limite": limite,
        "prontidao": ls.get("prontidao", prontidao),
        "estado": ls.get("estado", lado_sombrio.estado_lado_sombrio(atual, limite)),
    }


def gerar_pagina_lado_sombrio(npc, largura=603, altura=783):
    """Gera os bytes de um PDF de página única com o registro do Lado Sombrio."""
    ls = _lado_sombrio_do_personagem(npc)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=(largura, altura),
        leftMargin=20,
        rightMargin=20,
        topMargin=18,
        bottomMargin=18,
    )

    largura_util = largura - 40
    elementos = []

    nome = escape(npc.get("nome", "Personagem"))
    classe = escape(npc.get("arquetipo", {}).get("nome", "Viajante"))
    jogador = escape(npc.get("jogador") or "") or "____________________"
    np_valor = npc.get("np_pretendido", 6)

    elementos.append(Paragraph("REGISTRO DO LADO SOMBRIO", ESTILO_TITULO))
    elementos.append(Paragraph(
        "Star Wars · Era da Rebelião · Pontuação do Lado Sombrio em Mutantes &amp; Malfeitores 3ª Ed. [Casa]",
        ESTILO_SUB,
    ))
    elementos.append(Spacer(1, 4))

    dados_cab = [[
        Paragraph(f"<b>Personagem:</b> {nome}", ESTILO_CAB),
        Paragraph(f"<b>Classe:</b> {classe}", ESTILO_CAB),
        Paragraph(f"<b>Jogador:</b> {jogador}", ESTILO_CAB),
        Paragraph(f"<b>Nível de Poder:</b> NP {np_valor}", ESTILO_CAB),
    ]]
    tab_cab = Table(dados_cab, colWidths=[largura_util * 0.32, largura_util * 0.28,
                                          largura_util * 0.23, largura_util * 0.17])
    tab_cab.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CINZA_FUNDO),
        ("BOX", (0, 0), (-1, -1), 0.8, ESCURO),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    elementos.append(tab_cab)
    elementos.append(Spacer(1, 5))

    vermelho = "#8b1a1a"
    dados_stats = [[
        _cartao("PONTUAÇÃO ATUAL", ls["atual"], ls["estado"]),
        _cartao("LIMITE SOMBRIO", ls["limite"], f"10 + 2×Pro ({ls['prontidao']:+d})"),
        _cartao("PONTO DE QUEDA", ls["limite"], "Ao atingir o limite, vira Sombrio", vermelho),
        _cartao("PENITÊNCIA", "1 PH", "Baixa 1 ponto entre aventuras"),
    ]]
    tab_stats = Table(dados_stats, colWidths=[largura_util / 4] * 4)
    tab_stats.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CINZA_CLARO),
        ("BACKGROUND", (2, 0), (2, 0), colors.HexColor("#faeeee")),
        ("BOX", (0, 0), (-1, -1), 0.8, ESCURO),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDA_SUAVE),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elementos.append(tab_stats)
    elementos.append(Spacer(1, 6))

    larg_col = (largura_util - 12) / 2

    # --- Coluna Esquerda ---
    bloco_esq = [
        Paragraph("<b>TRILHA DE PONTUAÇÃO DO LADO SOMBRIO</b>", ESTILO_SEC),
        Paragraph("<font size=5.5 color='#4b5563'>Começa em 00 (Na luz). Marque cada transgressão; ao atingir "
                  "o limite marcado entre colchetes, o personagem cai para o Lado Sombrio.</font>", ESTILO_TEXTO),
        Spacer(1, 2),
    ]

    ultimo_num = max(20, ((ls["limite"] + 9) // 10) * 10)
    total_linhas = (ultimo_num + 10) // 10
    larg_celula = larg_col / 10
    grade_dados = []
    estilos_grade = [
        ("BOX", (0, 0), (-1, -1), 0.8, ESCURO),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, BORDA_SUAVE),
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#dbeafe")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]

    for linha_idx in range(total_linhas):
        linha = []
        for col_idx in range(10):
            n = linha_idx * 10 + col_idx
            if n > ultimo_num:
                linha.append("")
                continue
            if n == ls["limite"]:
                estilos_grade.append(("BACKGROUND", (col_idx, linha_idx), (col_idx, linha_idx),
                                      colors.HexColor("#fed7d7")))
            if n == ls["atual"] and n == ls["limite"]:
                texto_cel = f"<font color='#8b1a1a'><b><u>[{n:02d}]</u></b></font>"
            elif n == ls["limite"]:
                texto_cel = f"<font color='#8b1a1a'><b>[{n:02d}]</b></font>"
            elif n == ls["atual"] and n == 0:
                texto_cel = f"<font color='#1d4ed8'><b><u>{n:02d}</u></b></font>"
            elif n == 0:
                texto_cel = f"<font color='#1d4ed8'><b>{n:02d}</b></font>"
            elif n > ls["limite"]:
                texto_cel = f"<font color='#9ca3af'><s>{n:02d}</s></font>"
            elif n == ls["atual"]:
                texto_cel = f"<b><u>{n:02d}</u></b>"
            else:
                texto_cel = f"{n:02d}"
            linha.append(Paragraph(texto_cel, ESTILO_NUMERO))
        grade_dados.append(linha)

    tab_grade = Table(grade_dados, colWidths=[larg_celula] * 10, rowHeights=[17] * total_linhas)
    tab_grade.setStyle(TableStyle(estilos_grade))
    bloco_esq.append(tab_grade)
    bloco_esq.append(Spacer(1, 6))

    bloco_esq.append(Paragraph("<b>ESTADOS DA PONTUAÇÃO (SAGA, CAP. 6)</b>", ESTILO_SEC))
    bloco_esq.append(Spacer(1, 2))
    linhas_estados = [[
        Paragraph("<b>Pontuação</b>", ESTILO_CAB),
        Paragraph("<b>Estado</b>", ESTILO_CAB),
        Paragraph("<b>Efeito na mesa</b>", ESTILO_CAB),
    ]]
    for pts, est, efeito in lado_sombrio.ESTADOS_LADO_SOMBRIO:
        linhas_estados.append([
            Paragraph(f"<b>{escape(pts)}</b>", ESTILO_TEXTO),
            Paragraph(f"<b>{escape(est)}</b>", ESTILO_TEXTO),
            Paragraph(escape(efeito), ESTILO_TEXTO),
        ])
    tab_estados = Table(linhas_estados, colWidths=[larg_col * 0.23, larg_col * 0.21, larg_col * 0.56])
    tab_estados.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), CINZA_CLARO),
        ("BOX", (0, 0), (-1, -1), 0.6, ESCURO),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, BORDA_SUAVE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    bloco_esq.append(tab_estados)
    bloco_esq.append(Spacer(1, 6))

    bloco_esq.append(Paragraph("<b>VOLTANDO PARA A LUZ</b>", ESTILO_SEC))
    bloco_esq.append(Spacer(1, 2))
    itens_luz = [_negrito(lado_sombrio.NOTA_LIMITE)] + [_negrito(i) for i in lado_sombrio.VOLTANDO_PARA_A_LUZ]
    texto_luz = "<br/>".join(f"• {item}" for item in itens_luz)
    quadro_luz = Table([[Paragraph(texto_luz, ESTILO_TEXTO)]], colWidths=[larg_col])
    quadro_luz.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CINZA_FUNDO),
        ("BOX", (0, 0), (-1, -1), 0.6, ESCURO),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    bloco_esq.append(quadro_luz)

    # --- Coluna Direita ---
    bloco_dir = [
        Paragraph("<b>TRANSGRESSÕES (SAGA, CAP. 6)</b>", ESTILO_SEC),
        Spacer(1, 2),
    ]
    linhas_transg = [[
        Paragraph("<b>Gravidade</b>", ESTILO_CAB),
        Paragraph("<b>Ato</b>", ESTILO_CAB),
        Paragraph("<b>Pts</b>", ESTILO_CAB),
    ]]
    for grav, ato, pts in lado_sombrio.TRANSGRESSOES:
        linhas_transg.append([
            Paragraph(f"<b>{escape(grav)}</b>", ESTILO_TEXTO),
            Paragraph(escape(ato), ESTILO_TEXTO),
            Paragraph(escape(pts), ESTILO_TEXTO),
        ])
    tab_transg = Table(linhas_transg, colWidths=[larg_col * 0.20, larg_col * 0.59, larg_col * 0.21])
    tab_transg.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), CINZA_CLARO),
        ("BOX", (0, 0), (-1, -1), 0.6, ESCURO),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, BORDA_SUAVE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    bloco_dir.append(tab_transg)
    bloco_dir.append(Spacer(1, 6))

    bloco_dir.append(Paragraph("<b>DIÁRIO DE TRANSGRESSÕES &amp; PENITÊNCIAS</b>", ESTILO_SEC))
    bloco_dir.append(Spacer(1, 2))
    bloco_dir.append(_tabela_de_anotacao(
        ["Sessão / Data", "Ato ou Poder Usado", "Δ", "Total"],
        [larg_col * 0.25, larg_col * 0.49, larg_col * 0.12, larg_col * 0.14],
        9,
    ))
    bloco_dir.append(Spacer(1, 6))

    bloco_dir.append(Paragraph("<b>TENTAÇÕES &amp; HEROÍSMO DRAMÁTICO</b>", ESTILO_SEC))
    bloco_dir.append(Spacer(1, 2))
    bloco_dir.append(_tabela_de_anotacao(
        ["Situação / Complicação", "Escolha &amp; Efeito"],
        [larg_col * 0.44, larg_col * 0.56],
        4,
    ))

    tab_duas_colunas = Table([[bloco_esq, bloco_dir]], colWidths=[larg_col + 12, larg_col])
    tab_duas_colunas.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 12),
        ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    elementos.append(tab_duas_colunas)

    doc.build(elementos)
    return buf.getvalue()
