"""Heróis conhecidos: fichas prontas da Marvel, DC e outras, para buscar, consultar e baixar."""

import io

from flask import Blueprint, jsonify, send_file

from features.herois import herois, herois_pdf

from core.web import MIME_PDF, PASTA_DADOS

bp = Blueprint("herois", __name__)


@bp.get("/api/herois")
def lista_de_herois():
    return jsonify({"herois": herois.lista()})


@bp.get("/api/herois/<path:ficha_id>")
def ficha_de_heroi(ficha_id):
    ficha = herois.ficha(ficha_id)
    if ficha is None:
        return jsonify({"erro": "Ficha não encontrada."}), 404
    return jsonify({"ficha": ficha})


@bp.get("/herois/<path:ficha_id>.pdf")
def baixar_pdf_de_heroi(ficha_id):
    modelo = PASTA_DADOS / "comum" / "ficha_editavel.pdf"
    conteudo = herois_pdf.gerar_pdf(modelo, ficha_id) if modelo.is_file() else None
    if conteudo is None:
        return jsonify({"erro": "Ficha não encontrada."}), 404
    return send_file(io.BytesIO(conteudo), mimetype=MIME_PDF, as_attachment=True,
                     download_name=f"{ficha_id.rsplit('/', 1)[-1]}.pdf")
