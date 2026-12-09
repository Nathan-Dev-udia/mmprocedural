"""Materiais de apoio por gênero: livros em .docx e planilhas em .xlsx."""

import io

from flask import Blueprint, jsonify, send_file

from features.materiais import livros, planilhas

from core.web import MIME_DOCX, MIME_XLSX, PASTA_DADOS, VERSAO, dados, nome_de_arquivo

bp = Blueprint("materiais", __name__)

# Planilhas feitas à mão; as dos gêneros em planilhas.GERADAS saem dos dados na hora.
PLANILHAS_POR_GENERO = {
    "fantasia": {"pocoes": PASTA_DADOS / "generos" / "fantasia" / "pocoes.xlsx"},
    "escola_de_magia": {"pocoes": PASTA_DADOS / "generos" / "escola_de_magia" / "pocoes.xlsx"},
}
NOMES_DAS_PLANILHAS = {"armas": "Armas", "itens": "Itens", "poderes": "Poderes", "pocoes": "Poções e Alquimia"}

# Livros já montados: {(gênero, tipo, data do texto): bytes}. Montar um livro leva alguns segundos.
_LIVROS_PRONTOS = {}


def planilhas_disponiveis(genero_id):
    tipos = []
    if genero_id in planilhas.GERADAS:
        tipos.extend(planilhas.GERADAS[genero_id])
    if genero_id in PLANILHAS_POR_GENERO:
        tipos.extend([tipo for tipo, caminho in PLANILHAS_POR_GENERO[genero_id].items() if caminho.is_file()])
    return tipos


def _chave_do_livro(genero_id, tipo, caminho):
    """O livro é remontado quando o texto (ou os dados que entram nele) muda."""
    extra = ()
    if tipo == "alquimia":
        arq_alq = PASTA_DADOS / "generos" / genero_id / "alquimia.json"
        if arq_alq.is_file():
            extra = (arq_alq.stat().st_mtime,)
    elif tipo == "bestiario":
        pasta_b = PASTA_DADOS / "bestiario" / genero_id
        if pasta_b.is_dir():
            mtimes = [p.stat().st_mtime for p in pasta_b.rglob("*.json")]
            if mtimes:
                extra = (max(mtimes), len(mtimes))
    return (genero_id, tipo, caminho.stat().st_mtime) + extra


@bp.get("/livros/<genero_id>/<tipo>.docx")
def baixar_livro(genero_id, tipo):
    DADOS = dados(genero_id)
    caminho = livros.caminho_do_texto(genero_id, tipo)
    if tipo not in livros.TIPOS or not caminho.is_file():
        return jsonify({"erro": "Livro não encontrado."}), 404
    chave = _chave_do_livro(genero_id, tipo, caminho)
    if chave not in _LIVROS_PRONTOS:
        _LIVROS_PRONTOS[chave] = livros.gerar_livro(DADOS, tipo, VERSAO)
    return send_file(io.BytesIO(_LIVROS_PRONTOS[chave]), mimetype=MIME_DOCX, as_attachment=True,
                     download_name=f"{nome_de_arquivo(livros.TIPOS[tipo])}_{genero_id}.docx")


@bp.get("/planilhas/<genero_id>/<tipo>.xlsx")
def baixar_planilha(genero_id, tipo):
    if tipo not in NOMES_DAS_PLANILHAS or tipo not in planilhas_disponiveis(genero_id):
        return jsonify({"erro": "Planilha não encontrada."}), 404
    nome = f"{tipo}_{genero_id}.xlsx"
    if genero_id in planilhas.GERADAS and tipo in planilhas.GERADAS[genero_id]:
        conteudo = planilhas.gerar(dados(genero_id), tipo)
        return send_file(io.BytesIO(conteudo), mimetype=MIME_XLSX, as_attachment=True, download_name=nome)
    return send_file(PLANILHAS_POR_GENERO[genero_id][tipo], mimetype=MIME_XLSX, as_attachment=True,
                     download_name=nome)
