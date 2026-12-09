"""Bestiário: lista de criaturas, ficha num NP escolhido e downloads em PDF (ou .zip com cópias) e DOCX."""

import io
import zipfile

from flask import Blueprint, jsonify, redirect, request, send_file

from core import bestiario
from features.bestiario import bestiario_docx, bestiario_pdf

from core.web import MIME_DOCX, MIME_PDF, MIME_ZIP, PASTA_DADOS

bp = Blueprint("bestiario", __name__)


def _np_pedido():
    """?np=12 -> 12 (de 1 a 20); sem ?np, ou inválido, a criatura fica no NP padrão dela."""
    try:
        return max(bestiario.NP_MINIMO, min(int(request.args["np"]), bestiario.NP_MAXIMO))
    except (KeyError, ValueError):
        return None


def _nome_do_download(criatura_id, np):
    """'carnical' no NP padrão; 'carnical_np12' em outro NP."""
    arquivo = criatura_id.rsplit("/", 1)[-1]
    return f"{arquivo}_np{np}" if np is not None else arquivo


def _quantidade_de_copias():
    """?quantidade=3 -> 3, limitado de 1 a bestiario_docx.COPIAS_MAXIMAS."""
    try:
        quantidade = int(request.args.get("quantidade", 1))
    except ValueError:
        quantidade = 1
    return max(1, min(quantidade, bestiario_docx.COPIAS_MAXIMAS))


@bp.get("/bestiario")
def pagina_bestiario():
    return redirect("/?aba=bestiario")


@bp.get("/api/bestiario")
def lista_de_criaturas():
    return jsonify({"criaturas": bestiario.lista()})


@bp.get("/api/bestiario/<path:criatura_id>")
def ficha_de_criatura(criatura_id):
    ficha = bestiario.ficha(criatura_id, _np_pedido())
    if ficha is None:
        return jsonify({"erro": "Criatura não encontrada."}), 404
    return jsonify({"ficha": ficha})


@bp.get("/bestiario/<path:criatura_id>.pdf")
def baixar_pdf_de_criatura(criatura_id):
    """Uma cópia: o PDF. Várias: um .zip com um PDF numerado por cópia (cada um com os seus campos)."""
    modelo = PASTA_DADOS / "comum" / "ficha_editavel.pdf"
    entrada = bestiario._catalogo().get(criatura_id)
    if entrada is None or not modelo.is_file():
        return jsonify({"erro": "Criatura não encontrada."}), 404
    np = _np_pedido()
    arquivo = _nome_do_download(criatura_id, np)
    quantidade = _quantidade_de_copias()
    if quantidade == 1:
        return send_file(io.BytesIO(bestiario_pdf.gerar_pdf(modelo, criatura_id, np=np)), mimetype=MIME_PDF,
                         as_attachment=True, download_name=f"{arquivo}.pdf")
    pacote = io.BytesIO()
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as arquivo_zip:
        for n, nome in enumerate(bestiario_docx.nomes_das_copias(entrada[1]["nome"], quantidade), start=1):
            arquivo_zip.writestr(f"{arquivo}_{n}.pdf", bestiario_pdf.gerar_pdf(modelo, criatura_id, nome, np))
    pacote.seek(0)
    return send_file(pacote, mimetype=MIME_ZIP, as_attachment=True,
                     download_name=f"{arquivo}_x{quantidade}.zip")


@bp.get("/bestiario/<path:criatura_id>.docx")
def baixar_docx_de_criatura(criatura_id):
    """Um .docx com uma ficha por página; com várias cópias, elas saem numeradas."""
    quantidade = _quantidade_de_copias()
    np = _np_pedido()
    conteudo = bestiario_docx.gerar_docx(criatura_id, quantidade, np)
    if conteudo is None:
        return jsonify({"erro": "Criatura não encontrada."}), 404
    sufixo = f"_x{quantidade}" if quantidade > 1 else ""
    return send_file(io.BytesIO(conteudo), mimetype=MIME_DOCX, as_attachment=True,
                     download_name=f"{_nome_do_download(criatura_id, np)}{sufixo}.docx")
