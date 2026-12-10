"""Formas alternativas com ficha completa (livro básico, efeito Morfar com o extra Metamorfo).

Cada graduação do extra Metamorfo dá um conjunto alternativo completo de características: uma ficha nova, com o
mesmo total de pontos e os mesmos limites de NP, que também tem o efeito Morfar inteiro. O livro deixa o mestre
exigir traços em comum (a mente, por exemplo); aqui nada é herdado, nem as complicações [Casa].

Um arquétipo de jogador liga isso com o campo "formas":
    {"poder": id do poder do gênero (Morfar com Metamorfo), "arquetipo_por_raca": {id da raça: id do arquétipo}}
A graduação desse poder na ficha diz quantas formas existem. O foco pode ter "formas_preferidas" (ids de raça),
que entram antes das sorteadas.
"""

# Teto de fichas de forma por personagem (o PDF e o DOCX ganham uma ficha por forma).
MAX_FORMAS = 8


def quantas_formas(ficha, regra):
    """A graduação do poder de forma instalado na ficha (0 se o jogador não o escolheu)."""
    poder = ficha["poderes"].get(regra["poder"])
    return min(MAX_FORMAS, int(poder.get("graduacao") or 0)) if poder else 0


def racas_das_formas(regra, foco, quantidade, rng):
    """As raças das formas: as preferidas do foco primeiro, o resto sorteado entre as que a regra conhece."""
    todas = list(regra["arquetipo_por_raca"])
    preferidas = [r for r in foco.get("formas_preferidas", []) if r in todas][:quantidade]
    resto = [r for r in todas if r not in preferidas]
    return preferidas + rng.sample(resto, k=min(len(resto), quantidade - len(preferidas)))


def gerar_formas(dados, arquetipo, foco, ficha, np, riqueza_id, nome, jogador, rng):
    """As fichas das formas do personagem (lista vazia se o arquétipo não tem formas)."""
    from core.geracao.player.catalogo import _arquetipo, sortear_complicacoes
    from core.geracao.player.foco import conferir_np_minimo
    from core.geracao.player.gerador import gerar_personagem
    from core.geracao.generator import GeneratorError

    regra = arquetipo.get("formas")
    if not regra:
        return []
    quantidade = quantas_formas(ficha, regra)
    formas = []
    for raca_id in racas_das_formas(regra, foco, quantidade, rng):
        arquetipo_da_forma = _arquetipo(dados, regra["arquetipo_por_raca"][raca_id])
        focos = []
        for f in arquetipo_da_forma["focos"]:
            try:
                conferir_np_minimo(dados, arquetipo_da_forma, f, np)
                focos.append(f)
            except GeneratorError:
                pass
        foco_da_forma = rng.choice(focos)
        complicacoes = sortear_complicacoes(dados, arquetipo_da_forma["id"], rng, foco_id=foco_da_forma["id"])
        raca = dados["jogador"]["racas"][raca_id]
        forma = gerar_personagem(dados, arquetipo_da_forma["id"], np, foco_da_forma["id"], riqueza_id, complicacoes,
                                 nome=f"{nome}, forma {raca['nome']}", jogador=jogador, rng=rng, raca=raca_id,
                                 poder_da_forma=regra["poder"])
        forma["forma_de"] = nome
        formas.append(forma)
    return formas
