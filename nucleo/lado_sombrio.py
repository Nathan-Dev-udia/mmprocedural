"""Mecânica da Pontuação do Lado Sombrio adaptada de Star Wars Edição Saga para Mutantes & Malfeitores [Casa].

Não é uma habilidade nem defesa do M&M; é um medidor à parte (de 0 até o limite 10 + 2 × Prontidão),
análogo à Sabedoria do Saga.
"""

PODERES_LADO_SOMBRIO = {"relampago_da_forca", "aperto_da_forca", "furia_sombria"}


def limite_lado_sombrio(prontidao):
    """Limite de Pontuação do Lado Sombrio: 10 + 2 × Prontidão (mínimo 1)."""
    return max(1, 10 + 2 * prontidao)


def estado_lado_sombrio(atual, limite):
    """Estado atual do personagem na trilha: Na luz, Manchado ou Sombrio."""
    if atual <= 0:
        return "Na luz"
    if atual >= limite:
        return "Sombrio"
    return "Manchado"


def _usa_lado_sombrio(ficha):
    if not ficha:
        return False
    poderes = ficha.get("poderes") or {}
    return any(pid in PODERES_LADO_SOMBRIO for pid in poderes)


def lado_sombrio_da_ficha(prontidao, ficha=None):
    """Calcula Pontuação do Lado Sombrio inicial, limite e estado da ficha."""
    limite = limite_lado_sombrio(prontidao)
    atual = limite if _usa_lado_sombrio(ficha) else 0
    return {
        "atual": atual,
        "limite": limite,
        "prontidao": prontidao,
        "estado": estado_lado_sombrio(atual, limite),
    }


# ---------------------------------------------------------------- textos de regra (fonte única do escudo e do PDF)

ESTADOS_LADO_SOMBRIO = [
    ("0", "Na luz", "Nenhum."),
    ("1 ou mais", "Manchado", "Ainda pode voltar pela penitência. O Mestre pode usar a tentação como complicação "
                              "(e dar o ponto heroico)."),
    ("Igual ao limite", "Sombrio", "Perdido no lado sombrio: vira personagem do Mestre, a menos que a mesa aceite "
                                   "um anti-herói. Só volta com heroísmo dramático."),
]

NOTA_LIMITE = "**Limite [Casa]:** 10 + 2 × Prontidão (no Saga, o valor de Sabedoria). Começa em 0."

TRANSGRESSOES = [
    ("Maior", "Ato maligno óbvio: matar ou ferir quem não fez nada errado ou quem busca redenção", "+1"),
    ("Maior", "Usar um poder do Lado Sombrio", "+1"),
    ("Maior", "Usar a Força com medo, raiva, ódio, inveja ou vingança (quando o jogador declara)", "+1"),
    ("Moderada", "Usar a Força para causar dano indevido a seres vivos", "+1, se o Mestre decidir"),
    ("Moderada", "Ato questionavelmente maligno (matar um inimigo rendido e indefeso)", "+1, se o Mestre decidir"),
    ("Menor", "Ato duvidosamente maligno; só conta se virar um hábito", "normalmente nada"),
]

VOLTANDO_PARA_A_LUZ = [
    "**Penitência:** gastar 1 ponto heroico (meditação e reflexão, entre aventuras) baixa a Pontuação em 1. "
    "Não funciona para quem já está Sombrio.",
    "**Heroísmo dramático:** um ato heroico, altruísta e de grande custo pessoal, sem usar o lado sombrio, baixa a "
    "Pontuação em 1. Para quem está Sombrio, é o único caminho: a Pontuação cai para 1 e ele perde todos os pontos "
    "heroicos.",
    "**Campanha:** o Mestre decide se a Pontuação sobe só com as transgressões maiores ou também com as menores.",
]
