"""Rolagem de eventos de viagem: categorias, prévia dos dados físicos e a rolagem."""

from flask import Blueprint, jsonify, request

from features.viagem import viagem

bp = Blueprint("viagem", __name__)


@bp.get("/api/viagem")
def categorias_de_viagem():
    return jsonify({"categorias": viagem.categorias()})


@bp.get("/api/viagem/<categoria>")
def opcoes_de_viagem(categoria):
    try:
        return jsonify(viagem.opcoes(categoria))
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 404


@bp.post("/api/viagem/previa")
def previa_da_viagem():
    """Enquanto o mestre digita os dados físicos: o próximo dado a rolar e os que não serão necessários."""
    corpo = request.get_json(silent=True) or {}
    try:
        return jsonify(viagem.previa(corpo.get("categoria"), corpo.get("situacao") or {}, corpo.get("dados"),
                                     corpo.get("clima_atual"), np_campanha=corpo.get("np_campanha"),
                                     tamanho_grupo=corpo.get("tamanho_grupo") or "grupo"))
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400


@bp.post("/api/viagem/rolar")
def rolar_viagem():
    corpo = request.get_json(silent=True) or {}
    try:
        resultado = viagem.rolar(corpo.get("categoria"), corpo.get("situacao") or {}, corpo.get("dados"),
                                 corpo.get("clima_atual"), bool(corpo.get("combate_hoje")),
                                 np_campanha=corpo.get("np_campanha"),
                                 tamanho_grupo=corpo.get("tamanho_grupo") or "grupo")
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400
    return jsonify(resultado)
