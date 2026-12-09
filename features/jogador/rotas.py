"""Ficha de jogador: o personagem montado no passo a passo e o sorteio de complicações."""

from flask import Blueprint, jsonify, request

from core.geracao import generator, player

from core.web import dados, rng
from features.fichas.rotas import preparar

bp = Blueprint("jogador", __name__)


def _texto_ou_none(corpo, campo):
    return str(corpo.get(campo) or "") or None


@bp.post("/api/jogador/gerar")
def gerar_jogador():
    corpo = request.get_json(silent=True) or {}
    DADOS = dados(corpo.get("genero"))
    try:
        np = int(corpo["np"])
        arquetipo, foco = str(corpo["arquetipo"]), str(corpo["foco"])
        riqueza = str(corpo.get("riqueza") or "")
    except (KeyError, TypeError, ValueError):
        raise generator.GeneratorError("Informe arquétipo, NP, foco e condição financeira.")
    personagem = player.gerar_personagem(
        DADOS, arquetipo, np, foco, riqueza, corpo.get("complicacoes", []),
        nome=str(corpo.get("nome", "")).strip() or None, jogador=str(corpo.get("jogador", "")).strip(),
        rng=rng(corpo), equipamento=corpo.get("equipamento"), vantagens=corpo.get("vantagens"),
        implantes=corpo.get("implantes"), raca=_texto_ou_none(corpo, "raca"),
        variante=_texto_ou_none(corpo, "variante"),
        divindade=_texto_ou_none(corpo, "divindade"), panteao=_texto_ou_none(corpo, "panteao"),
        companheiro=_texto_ou_none(corpo, "companheiro"), parceiro=_texto_ou_none(corpo, "parceiro"),
        varinha=corpo.get("varinha"), quadribol=corpo.get("quadribol"))
    return jsonify({"personagem": preparar(personagem)})


@bp.post("/api/jogador/complicacoes")
def sortear_complicacoes():
    corpo = request.get_json(silent=True) or {}
    DADOS = dados(corpo.get("genero"))
    return jsonify({"complicacoes": player.sortear_complicacoes(DADOS, str(corpo.get("arquetipo", "")), rng(corpo),
                                                                foco_id=_texto_ou_none(corpo, "foco"),
                                                                variante_id=_texto_ou_none(corpo, "variante"))})
