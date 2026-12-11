"""Formas alternativas de ficha fixa (livro básico, efeito Morfar com o extra Metamorfo, num Dispositivo) [Casa].

Cada graduação do extra Metamorfo dá um conjunto alternativo completo de características. Aqui cada forma é uma
ficha fixa da espécie: NP, arquétipo e estilo vêm dos dados, e o sorteio usa uma semente que depende só do gênero
e da espécie. Assim a mesma forma sai igual para qualquer portador (Quatro Braços é sempre o mesmo Tetramand).

O poder é do aparelho, não do portador. Quem limita o NP das formas é o modelo do aparelho (a variante do estilo
do portador), e não o NP dele. Como a forma pode passar dos PP do portador (o livro não deixa), cada forma custa
metade do NP dela em PP, e não 1 PP; o modelo soma o custo dele. O poder de forma é pago na ficha do portador: a
forma não o paga de novo. Nada é herdado do portador, nem as complicações.

Um arquétipo de jogador liga isso com o campo "formas":
    {"poder": id do poder do gênero (Morfar com Metamorfo),
     "custo_base": PP do Morfar sem as formas,
     "modelos": {id da variante: {"nome", "np_maximo", "custo"}},
     "por_raca": {id da raça: {"arquetipo": id, "foco": id do estilo, "np": NP fixo da forma}}}
A graduação desse poder na ficha diz quantas formas o portador tem. O foco do portador pode ter
"formas_preferidas" (ids de raça), que entram antes das sorteadas, se o modelo aguenta o NP delas.
"""

import math
import random

from core import poderes as poderes_mod

# Teto de fichas de forma por personagem (o PDF e o DOCX ganham uma ficha por forma).
MAX_FORMAS = 8


def quantas_formas(ficha, regra):
    """A graduação do poder de forma instalado na ficha (0 se o jogador não o escolheu)."""
    poder = ficha["poderes"].get(regra["poder"])
    return min(MAX_FORMAS, int(poder.get("graduacao") or 0)) if poder else 0


def modelo_do_foco(regra, foco):
    """O modelo do aparelho: o da variante do estilo; sem variante, o primeiro (o mais simples)."""
    modelos = regra["modelos"]
    modelo_id = (foco.get("variante") or {}).get("id")
    modelo_id = modelo_id if modelo_id in modelos else next(iter(modelos))
    return {"id": modelo_id, **modelos[modelo_id]}


def formas_liberadas(regra, np_maximo):
    """As raças cujas formas o modelo aguenta: as de NP fixo até o NP máximo dele."""
    return [r for r, forma in regra["por_raca"].items() if forma["np"] <= np_maximo]


def racas_das_formas(regra, foco, quantidade, np_maximo, rng):
    """As raças das formas: as preferidas do foco primeiro, o resto sorteado entre as liberadas pelo modelo."""
    liberadas = formas_liberadas(regra, np_maximo)
    preferidas = [r for r in foco.get("formas_preferidas", []) if r in liberadas][:quantidade]
    resto = [r for r in liberadas if r not in preferidas]
    return preferidas + rng.sample(resto, k=min(len(resto), quantidade - len(preferidas)))


def custo_das_formas(regra, modelo, racas):
    """PP do poder de forma: Morfar + modelo + metade do NP de cada forma, com a falha Removível."""
    total = regra["custo_base"] + modelo["custo"] + sum(math.ceil(regra["por_raca"][r]["np"] / 2) for r in racas)
    return poderes_mod.custo_removivel(total)


def escolher_formas(dados, arquetipo, foco, ficha, rng):
    """Escolhe as formas do portador e refaz o preço e o nome do poder de forma na ficha (antes de distribuir o
    resto do orçamento). Devolve os ids das raças (lista vazia se não há formas)."""
    regra = arquetipo.get("formas")
    quantidade = quantas_formas(ficha, regra) if regra else 0
    if not quantidade:
        return []
    modelo = modelo_do_foco(regra, foco)
    racas = racas_das_formas(regra, foco, quantidade, modelo["np_maximo"], rng)
    poder = ficha["poderes"][regra["poder"]]
    nome = dados["poderes_do_genero"][regra["poder"]]["nome"]
    poder["custo_informado"] = custo_das_formas(regra, modelo, racas)
    poder["graduacao"] = len(racas)
    poder["nome"] = (f"{nome} {len(racas)} (Morfar 2, Metamorfo {len(racas)}: uma ficha fixa por alien; "
                     f"{modelo['nome']}, aliens até NP {modelo['np_maximo']}; Removível)")
    poder["modelo"] = modelo
    return racas


def gerar_forma(dados, regra, raca_id, riqueza_id, nome, jogador):
    """A ficha fixa de uma forma: mesma semente, NP, arquétipo e estilo, seja quem for o portador."""
    from core.geracao.player.catalogo import sortear_complicacoes
    from core.geracao.player.gerador import gerar_personagem

    forma = regra["por_raca"][raca_id]
    rng = random.Random(f"forma:{dados['genero']['id']}:{regra['poder']}:{raca_id}")
    complicacoes = sortear_complicacoes(dados, forma["arquetipo"], rng, foco_id=forma["foco"])
    raca = dados["jogador"]["racas"][raca_id]
    ficha = gerar_personagem(dados, forma["arquetipo"], forma["np"], forma["foco"], riqueza_id, complicacoes,
                             nome=f"{nome}, forma {raca['nome']}", jogador=jogador, rng=rng, raca=raca_id,
                             poder_da_forma=regra["poder"])
    ficha["forma_de"] = nome
    return ficha


def gerar_formas(dados, arquetipo, racas, riqueza_id, nome, jogador):
    """As fichas das formas escolhidas por escolher_formas."""
    regra = arquetipo.get("formas")
    return [gerar_forma(dados, regra, raca_id, riqueza_id, nome, jogador) for raca_id in racas] if regra else []
