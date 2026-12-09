"""A página inicial (gerador, escudo e bestiário de um gênero, ou o catálogo de heróis) e o rodapé."""

from flask import Blueprint, render_template, request

from features.escudo import escudo
from features.herois import herois
from features.materiais import livros

from core.web import CATALOGOS, COMMIT, DADOS_POR_GENERO, ERROS_POR_GENERO, GENERO_PADRAO, VERSAO, lista_de_generos
from features.materiais.rotas import NOMES_DAS_PLANILHAS, planilhas_disponiveis
from features.pagina.opcoes import opcoes_da_interface

bp = Blueprint("pagina", __name__)


@bp.app_context_processor
def versao_do_programa():
    # Livros (do Jogador e do Mestre) de cada gênero, para os botões de download e o rodapé.
    todos_os_livros = [{"genero": g, "nome": d["genero"]["nome"], "tipos": livros.livros_disponiveis(g)}
                       for g, d in DADOS_POR_GENERO.items()]
    todas_as_planilhas = [{"genero": g, "nome": d["genero"]["nome"], "tipos": planilhas_disponiveis(g)}
                          for g, d in DADOS_POR_GENERO.items()]
    return {"versao": VERSAO, "commit": COMMIT, "livros": [l for l in todos_os_livros if l["tipos"]],
            "nomes_dos_livros": livros.TIPOS, "planilhas": [p for p in todas_as_planilhas if p["tipos"]],
            "nomes_das_planilhas": NOMES_DAS_PLANILHAS}


@bp.get("/")
def pagina_inicial():
    genero_id = request.args.get("genero") or GENERO_PADRAO
    erros = [m for mensagens in ERROS_POR_GENERO.values() for m in mensagens]
    if genero_id in CATALOGOS and not erros:
        contagem = {e: sum(1 for h in herois.lista() if h["editora"] == e) for e in herois.EDITORAS}
        return render_template("herois.html", opcoes={"genero": CATALOGOS[genero_id], "generos": lista_de_generos(),
                                                      "editoras": [{"id": e, "nome": n, "quantidade": contagem[e]}
                                                                   for e, n in herois.EDITORAS.items()]})
    if genero_id not in DADOS_POR_GENERO:
        return render_template("index.html", opcoes=None,
                               erros=erros or [f"Gênero '{genero_id}' não encontrado."]), 500
    return render_template("index.html", opcoes=opcoes_da_interface(DADOS_POR_GENERO[genero_id]), erros=erros,
                           escudo=escudo.montar(genero_id, DADOS_POR_GENERO[genero_id], letalidade="todas"))
