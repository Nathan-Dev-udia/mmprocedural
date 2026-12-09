"""Gerador de NPCs: um grupo inteiro ou a troca de um só."""

from flask import Blueprint, jsonify, request

from core.geracao import generator

from core.web import dados, rng
from features.fichas.rotas import preparar

bp = Blueprint("npcs", __name__)


def _parametros(corpo):
    try:
        return (str(corpo["arquetipo"]), int(corpo["np"]), str(corpo["estilo"]))
    except (KeyError, TypeError, ValueError):
        raise generator.GeneratorError("Informe arquétipo, NP e estilo válidos.")


def _tipo(corpo):
    """Tipo de NPC escolhido na tela (módulo principal); vazio = sortear."""
    return str(corpo.get("tipo") or "") or None


@bp.post("/api/gerar")
def gerar():
    corpo = request.get_json(silent=True) or {}
    DADOS = dados(corpo.get("genero"))
    arquetipo, np, estilo = _parametros(corpo)
    try:
        quantidade = int(corpo.get("quantidade", 1))
    except (TypeError, ValueError):
        raise generator.GeneratorError("A quantidade precisa ser um número.")
    resultado = generator.gerar_grupo(DADOS, arquetipo, np, estilo, quantidade, rng(corpo), tipo=_tipo(corpo))
    resultado["npcs"] = [preparar(npc) for npc in resultado["npcs"]]
    return jsonify(resultado)


@bp.post("/api/regerar")
def regerar():
    """Troca um único NPC do grupo, evitando as combinações e nomes que já estão na tela."""
    corpo = request.get_json(silent=True) or {}
    DADOS = dados(corpo.get("genero"))
    arquetipo, np, estilo = _parametros(corpo)
    usadas = {frozenset(c) for c in corpo.get("combinacoes", [])}
    nomes = set(corpo.get("nomes", []))
    npc, motivo = generator.gerar_npc(DADOS, arquetipo, np, estilo, rng(corpo),
                                      combinacoes_usadas=usadas, nomes_usados=nomes, tipo=_tipo(corpo))
    if npc is None:
        return jsonify({"erro": motivo}), 422
    return jsonify({"npc": preparar(npc)})
