"""Preenchimento e montagem final do arquivo PDF."""

import io
import logging
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, TextStringObject

from core.export.pdf_export.campos import CAMPOS_ROTULO, valores_dos_campos
from core.export.pdf_export.formulas import (
    FORMULAS_CORRIGIDAS,
    _aplicar_formulas,
    _corrigir_formula_do_combate_a_distancia,
    _formulas_que_mantem_texto,
    formulas_dos_campos,
)


def gerar_pdf(caminho_modelo, npc, relatorio, genero_nome, referencia=None):
    """Devolve os bytes de um PDF preenchido com o NPC.

    referencia: o que referencia.montar devolve; se vier, entra em páginas no fim (o que cada vantagem,
    poder e item faz).
    O companheiro (o animal do personagem) tem PDF próprio: referencia_pdf.gerar_pagina_do_companheiro.
    """
    paginas_extras = []
    if referencia:
        try:
            from core.export import referencia_pdf
            paginas = referencia_pdf.gerar_paginas(referencia)
            if paginas:
                paginas_extras.append(paginas)
        except Exception:
            # A ficha sai mesmo sem a referência, mas o erro fica registrado.
            logging.getLogger(__name__).exception("Falha ao gerar as páginas de referência da ficha.")
    return preencher_modelo(caminho_modelo, valores_dos_campos(npc, relatorio, genero_nome),
                            formulas=formulas_dos_campos(npc, relatorio), npc=npc, paginas_extras=paginas_extras)


def _inserir_imagem_do_personagem(writer, caminho_imagem):
    """Insere a imagem no quadro 'Desenho do Personagem' na página 1 da ficha PDF."""
    try:
        from PIL import Image
        import pypdf

        img = Image.open(caminho_imagem)
        img_w, img_h = img.size
        if not img_w or not img_h or not len(writer.pages):
            return

        # Coordenadas do campo "Desenho do Personagem" no modelo original (pt):
        x0, y0, x1, y1 = 400.814, 26.6932, 583.434, 319.725
        box_w = x1 - x0
        box_h = y1 - y0

        scale = min(box_w / img_w, box_h / img_h)
        final_w = img_w * scale
        final_h = img_h * scale
        offset_x = (box_w - final_w) / 2
        offset_y = (box_h - final_h) / 2

        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="PDF")
        buf.seek(0)

        img_reader = pypdf.PdfReader(buf)
        img_xobj_ref = img_reader.pages[0]["/Resources"]["/XObject"]["/image"]

        # 1. Configura o botão do formulário "Desenho do Personagem" com a imagem como aparência (/AP /N)
        for a in writer.pages[0].get("/Annots", []):
            annot_obj = a.get_object()
            if annot_obj.get("/T") == "Desenho do Personagem":
                # Remove o fundo branco opaco (/BG) que cobria a imagem
                mk = annot_obj.get("/MK")
                if mk:
                    mk_obj = mk.get_object()
                    if "/BG" in mk_obj:
                        del mk_obj[NameObject("/BG")]
                    mk_obj[NameObject("/TP")] = pypdf.generic.NumberObject(1)

                # Cria o Form XObject com a imagem desenhada nas dimensões exatas do botão
                stream_content = (
                    f"q\n0 0 {box_w:.3f} {box_h:.3f} re\nW\nn\n"
                    f"q\n{final_w:.3f} 0 0 {final_h:.3f} {offset_x:.3f} {offset_y:.3f} cm\n/Im0 Do\nQ\nQ\n"
                ).encode("latin-1")

                form_xobj = pypdf.generic.DecodedStreamObject()
                form_xobj.set_data(stream_content)
                form_xobj.update({
                    NameObject("/Type"): NameObject("/XObject"),
                    NameObject("/Subtype"): NameObject("/Form"),
                    NameObject("/BBox"): pypdf.generic.ArrayObject([
                        pypdf.generic.FloatObject(0),
                        pypdf.generic.FloatObject(0),
                        pypdf.generic.FloatObject(box_w),
                        pypdf.generic.FloatObject(box_h),
                    ]),
                    NameObject("/Resources"): pypdf.generic.DictionaryObject({
                        NameObject("/XObject"): pypdf.generic.DictionaryObject({
                            NameObject("/Im0"): img_xobj_ref
                        })
                    })
                })
                form_ref = writer._add_object(form_xobj)
                annot_obj[NameObject("/AP")] = pypdf.generic.DictionaryObject({
                    NameObject("/N"): form_ref
                })
                break

        # 2. Também mescla no conteúdo estático da página (para leitores que desativam formulários interativos)
        tx = x0 + offset_x
        ty = y0 + offset_y
        # A transformação é aplicada na mesclagem: alterar a página do leitor direto
        # (add_transformation) está obsoleto no pypdf e deixa de funcionar no pypdf 7.
        writer.pages[0].merge_transformed_page(
            img_reader.pages[0],
            pypdf.Transformation().scale(scale, scale).translate(tx, ty),
            over=False,
        )
    except Exception:
        pass


def preencher_modelo(caminho_modelo, campos, caminho_imagem=None, formulas=None, npc=None, paginas_extras=()):
    """Limpa o modelo e preenche os campos dados; devolve os bytes do PDF.

    formulas: {campo: JavaScript} de cálculos a acrescentar (além das correções do modelo, que entram sempre).
    npc: se fornecido e possuir Sanidade, anexa uma 3ª página com o Rastreador de Sanidade.
    paginas_extras: bytes de PDFs cujas páginas vão no fim (a referência do personagem).
    """
    leitor = PdfReader(caminho_modelo)
    writer = PdfWriter(clone_from=leitor)

    valores = {}
    for nome, campo in (leitor.get_fields() or {}).items():
        if campo.get("/FT") == "/Tx" and nome not in CAMPOS_ROTULO:
            valores[nome] = ""
    valores.update(campos)
    marcadores = {"Secreta": "/Off", "Pública": "/Off"}

    writer.update_page_form_field_values(None, valores, auto_regenerate=False)
    writer.update_page_form_field_values(None, marcadores, auto_regenerate=False)
    _ajustar_fonte_dos_poderes(writer)
    writer.set_need_appearances_writer(True)
    _corrigir_formula_do_combate_a_distancia(writer)
    _aplicar_formulas(writer, {**FORMULAS_CORRIGIDAS, **_formulas_que_mantem_texto(writer, campos),
                               **(formulas or {})})

    if caminho_imagem and Path(caminho_imagem).is_file():
        _inserir_imagem_do_personagem(writer, caminho_imagem)

    if npc and (npc.get("sanidade") or npc.get("ficha", {}).get("sanidade") or npc.get("genero") == "cthulhu"):
        try:
            from core.export import sanidade_pdf
            pagina_san_bytes = sanidade_pdf.gerar_pagina_sanidade(npc)
            leitor_san = PdfReader(io.BytesIO(pagina_san_bytes))
            for pagina in leitor_san.pages:
                writer.add_page(pagina)
        except Exception:
            # A ficha sai mesmo sem a página de Sanidade, mas o erro fica registrado.
            logging.getLogger(__name__).exception("Falha ao gerar a página de Sanidade da ficha.")

    if npc and (npc.get("lado_sombrio") or npc.get("ficha", {}).get("lado_sombrio") or npc.get("genero") == "star_wars"):
        try:
            from core.export import lado_sombrio_pdf
            pagina_ls_bytes = lado_sombrio_pdf.gerar_pagina_lado_sombrio(npc)
            leitor_ls = PdfReader(io.BytesIO(pagina_ls_bytes))
            for pagina in leitor_ls.pages:
                writer.add_page(pagina)
        except Exception:
            # A ficha sai mesmo sem a página do Lado Sombrio, mas o erro fica registrado.
            logging.getLogger(__name__).exception("Falha ao gerar a página do Lado Sombrio da ficha.")

    for extra in paginas_extras:
        for pagina in PdfReader(io.BytesIO(extra)).pages:
            writer.add_page(pagina)

    saida = io.BytesIO()
    writer.write(saida)
    return saida.getvalue()


def _ajustar_fonte_dos_poderes(writer):
    """Deixa o leitor ajustar o tamanho da fonte para caber em cada linha do PDF."""
    for pagina in writer.pages:
        for anotacao_ref in pagina.get("/Annots", []):
            anotacao = anotacao_ref.get_object()
            if str(anotacao.get("/T", "")).startswith("Poderes e Dispositivos "):
                anotacao[NameObject("/DA")] = TextStringObject("/Comi 0 Tf 0 g")
