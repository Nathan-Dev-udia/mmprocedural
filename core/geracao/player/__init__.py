"""Geração de fichas de personagem de jogador (PJ).

Diferenças em relação aos NPCs (livro básico, cap. 2):
- o personagem tem exatamente 15 PP por NP para gastar (mais o ajuste da Riqueza);
- precisa de pelo menos duas complicações, uma delas a Motivação;
- no faroeste, o equipamento é pago em dólares (regra de equipamento gratuito do Guia do Mestre);
  em gêneros com "equipamento": "pontos" (cyberpunk), é pago com a vantagem Equipamento
  (5 pontos de equipamento por graduação, livro básico cap. 7);
- gêneros com poderes do gênero (powers.json) dão implantes/poderes ao arquétipo, sorteados ou escolhidos.
"""

from core.geracao.generator import GeneratorError
from core.geracao.player.catalogo import (
    CATEGORIAS_COM_QUANTIDADE,
    OPCOES_DE_VALIDACAO,
    PARTE_GUARDADA,
    PARTE_MINIMA,
    PARTE_PAGA_PELA_ORIGEM,
    PERICIAS_DE_RESERVA,
    QUANTIDADE_MAXIMA,
    VANTAGENS_FORA_DO_PJ,
    _arquetipo,
    catalogo_do_jogador,
    custo_da_raca,
    equipamento_em_pontos,
    implantes_do_jogador,
    implantes_em_dinheiro,
    itens_basicos,
    moeda,
    opcoes_de_validacao,
    poder_do_genero,
    preco_do_implante,
    racas,
    sortear_complicacoes,
    tem_quantidade,
    texto_do_tamanho,
    tracos_da_raca,
    vantagens_do_jogador,
)
from core.geracao.player.equipamento import (
    CATEGORIAS_DE_MONTARIA,
    LIMITES_DE_DEFESA,
    VANTAGEM_PARCEIRO,
    conteudo_do_kit,
    custo_em_pontos,
    peso_do_item,
    precos_de_origem,
    riqueza_que_paga,
)
from core.geracao.player.foco import (
    CAMPOS_DA_VARIANTE,
    CAMPOS_SUBSTITUIVEIS,
    PERCENTUAL_DOS_PODERES,
    SEM_DIVINDADE,
    SORTEAR_DIVINDADE,
    TETO_MINIMO_DOS_PODERES,
    arquetipo_com_foco,
    conferir_np_minimo,
    dogma_da_divindade,
    escolher_divindade,
    escolher_variante,
    essenciais_que_faltam,
    foco_com_divindade,
    foco_com_variante,
    implantes_da_escolha,
    np_minimo,
    resumo_da_divindade,
    teto_dos_poderes,
)
from core.geracao.player.gerador import gerar_personagem
from core.geracao.player.passos import (
    HABILIDADES_DE_RESERVA,
    PARTE_DAS_PERICIAS,
    teto_de_habilidade_de_reserva,
    teto_de_pericia_fora_da_classe,
)
