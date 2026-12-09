"""Leitura e conferência dos arquivos JSON da pasta dados/.

Se algo estiver errado (campo faltando, ID repetido, referência quebrada,
perícia ou vantagem que não existe), levanta DataError com a lista completa
de problemas, para você corrigir tudo de uma vez.
"""

from core.data_loader.carregamento import (
    ARQUIVOS_COMUNS,
    ARQUIVOS_DO_GENERO,
    PASTA_DADOS,
    DataError,
    carregar_genero,
    carregar_todos,
    catalogos_disponiveis,
    generos_disponiveis,
)
from core.data_loader.validacao import (
    CAMPOS_DA_DIVINDADE,
    MODOS_DE_ESTILO,
    PAPEIS,
    SECOES_ADICIONA,
    SECOES_REMOVE,
    SECOES_SUBSTITUI,
    STATUS_DADOS,
    TIPOS_DE_ATAQUE,
    _conferir_divindades,
)
