"""Catálogo do Bestiário (dados/bestiario): fichas prontas de criaturas, feras e monstros por gênero.

Organiza as criaturas em gêneros (Fantasia, etc.), famílias (ex.: Goblin, Lobo, Esqueleto) e variantes
(ex.: Saqueador, Guerreiro, De Areia, Elétrico), com suporte a filtros por gênero, família, tipo, papel de
combate (Lacaio, Soldado, Bruto, Emboscador, Conjurador, Chefe) e faixa de NP, busca em tempo real e geração de PDF.
"""

from core.bestiario.catalogo import (
    NOMES_DOS_GENEROS,
    PASTA,
    PASTA_IMAGENS,
    PASTA_STATIC,
    _catalogo,
    arquivo_de_imagem,
    carregar,
    chefes,
    e_chefe_pelo_papel,
    faixas_np,
    familias,
    generos,
    limpar_cache,
    lista,
    papeis,
    papeis_de,
    texto_da_sanidade,
    texto_das_pericias,
    tipos,
    url_da_imagem,
)
from core.bestiario.escala import (
    DEFESAS_QUE_ESCALAM,
    HABILIDADES_QUE_ESCALAM,
    NP_MAXIMO,
    NP_MINIMO,
    ficha,
    no_np,
)
