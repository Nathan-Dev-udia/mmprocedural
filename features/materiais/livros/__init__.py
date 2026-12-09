"""Livros do Jogador e do Mestre de cada gênero, em .docx.

O texto vem de dados/livros/<gênero>_<tipo>.md (Markdown). No fim, o programa acrescenta um apêndice montado
a partir dos JSON do gênero (classes, raças, poderes, equipamento, dinheiro, complicações e, no livro do mestre,
as regras de vantagens, efeitos e modificadores de dados/comum, as fichas-base dos NPCs e o bestiário), para os
catálogos nunca ficarem desatualizados em relação ao gerador.
"""

from core.geracao import player  # mantido no namespace para testes que usam livros.player
from features.materiais.livros.docx_md import markdown_para_docx
from features.materiais.livros.gerador import (
    PASTA_LIVROS,
    TIPOS,
    caminho_do_texto,
    gerar_livro,
    livros_disponiveis,
)
from features.materiais.livros.secoes_base import _secao_equipamento
from features.materiais.livros.secoes_extras import (
    _MARCADOR,
    apendice,
    expandir_marcadores,
    marcadores_de_poderes,
    marcadores_esperados,
)
