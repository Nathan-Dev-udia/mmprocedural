"""Funcionalidades do site, uma pasta por aba. Cada uma tem rotas.py (o Blueprint) e o que só ela usa.

| Pasta       | O que atende                                                              |
|-------------|---------------------------------------------------------------------------|
| pagina/     | Página inicial e rodapé (opcoes.py monta os campos do formulário)         |
| npcs/       | /api/gerar, /api/regerar                                                  |
| jogador/    | /api/jogador/...                                                          |
| fichas/     | Downloads da ficha gerada: PDF, DOCX, companheiro e .zip                  |
| escudo/     | Escudo do Mestre: montagem, PDF e planilha                                |
| materiais/  | Livros (.docx) e planilhas (.xlsx) por gênero                             |
| bestiario/  | Bestiário: rotas, PDF e DOCX (o catálogo fica em core/bestiario.py)       |
| herois/     | Heróis conhecidos                                                         |
| viagem/     | Rolagem de eventos de viagem                                              |

O que mais de uma aba usa fica em core/. Uma aba não importa arquivos de outra; a exceção é pagina/, que monta a
tela inteira e usa o módulo principal das outras (escudo.montar, herois.lista).
"""

from flask import jsonify

from core.geracao import generator
from features.bestiario import rotas as bestiario
from features.escudo import rotas as escudo
from features.fichas import rotas as fichas
from features.herois import rotas as herois
from features.jogador import rotas as jogador
from features.materiais import rotas as materiais
from features.npcs import rotas as npcs
from features.pagina import rotas as pagina
from features.viagem import rotas as viagem

BLUEPRINTS = (pagina.bp, npcs.bp, jogador.bp, fichas.bp, escudo.bp, materiais.bp, bestiario.bp, herois.bp, viagem.bp)


def _erro_de_geracao(erro):
    return jsonify({"erro": str(erro)}), 400


def registrar(app):
    """Liga todos os Blueprints e o tratamento de erro de geração ao app."""
    for bp in BLUEPRINTS:
        app.register_blueprint(bp)
    app.register_error_handler(generator.GeneratorError, _erro_de_geracao)
