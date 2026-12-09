"""Preenche a ficha de personagem editável (PDF) com um NPC gerado.

O modelo fica em dados/comum/ficha_editavel.pdf. Ele tem campos de formulário com
cálculos automáticos (totais de perícias, defesas e custos). Por isso os
valores são preenchidos de forma coerente com essas fórmulas: se o leitor de
PDF recalcular, os números continuam certos.
"""

import re  # mantido no namespace para testes que usam pdf_export.re

from core.export.pdf_export.campos import (
    CAMPOS_ROTULO,
    CAMPO_DA_HABILIDADE,
    HABILIDADE_PADRAO_DA_LINHA,
    LARGURA_DA_LINHA,
    LINHAS,
    LINHAS_ESPECIALIZADAS,
    PREFIXO_DA_PERICIA,
    _preencher_linhas,
    valores_dos_campos,
)
from core.export.pdf_export.formulas import (
    FORMULAS_CORRIGIDAS,
    MANTER_O_VALOR,
    _texto_do_js,
    formula_da_iniciativa,
    formula_da_linha_de_pericia,
    formula_do_custo_das_habilidades,
    formulas_dos_campos,
)
from core.export.pdf_export.render import gerar_pdf, preencher_modelo
