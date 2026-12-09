"""Escudo do Mestre: download em PDF ou planilha, e o filtro que mostra o **negrito** do texto na página."""

import io

from flask import Blueprint, jsonify, request, send_file
from markupsafe import Markup, escape

from features.escudo import escudo, escudo_pdf, escudo_xlsx

from core.web import DADOS_POR_GENERO, MIME_PDF, MIME_XLSX, VERSAO

bp = Blueprint("escudo", __name__)


@bp.app_template_filter("negrito")
def _negrito(texto):
    """Texto do escudo com **negrito** em HTML (o resto escapado)."""
    return Markup("".join(f"<strong>{escape(t)}</strong>" if forte else str(escape(t))
                          for t, forte in escudo.partes_do_texto(str(texto))))


@bp.get("/escudo/<genero_id>.<formato>")
def baixar_escudo(genero_id, formato):
    """Escudo do Mestre em PDF (A4 deitado) ou em planilha (uma folha por aba), na letalidade de ?letalidade=
    (heroica, equilibrada ou mortal; sem ela, a padrão do gênero)."""
    if genero_id not in DADOS_POR_GENERO or formato not in ("pdf", "xlsx"):
        return jsonify({"erro": "Escudo não encontrado."}), 404
    montado = escudo.montar(genero_id, DADOS_POR_GENERO[genero_id], letalidade=request.args.get("letalidade"))
    if montado is None:
        return jsonify({"erro": "Este gênero ainda não tem Escudo do Mestre."}), 404
    if formato == "pdf":
        conteudo, mime = escudo_pdf.gerar_pdf(montado, VERSAO), MIME_PDF
    else:
        conteudo, mime = escudo_xlsx.gerar_xlsx(montado), MIME_XLSX
    return send_file(io.BytesIO(conteudo), mimetype=mime, as_attachment=True,
                     download_name=f"escudo_do_mestre_{genero_id}_{montado['letalidade_atual']}.{formato}")
