"""Compra e validação de equipamento, kits, animais e riqueza do PJ."""

import math

from core import formatter
from core import rules
from core import validator
from core.geracao import companheiros as companheiros_mod
from core.geracao.generator import GeneratorError
from core.geracao.player.catalogo import (
    OPCOES_DE_VALIDACAO,
    PARTE_PAGA_PELA_ORIGEM,
    itens_basicos,
    moeda,
)

VANTAGEM_PARCEIRO = "Parceiro"
CATEGORIAS_DE_MONTARIA = ("Montaria", "Transporte")
# Limites que uma armadura ou um escudo podem estourar.
LIMITES_DE_DEFESA = {"Esquiva + Resistência", "Aparar + Resistência"}


def _cabe_no_np(item, np, vantagens):
    """Uma arma cabe no NP se o efeito, somado só ao bônus das vantagens de ataque, não passa do limite."""
    ataque = item.get("ataque")
    if not ataque:
        return True
    teto = rules.limites_do_np(np)
    if ataque["tipo"] == "area":
        return ataque["efeito"] <= teto["efeito_sem_ataque"]
    bonus = vantagens.get(rules.VANTAGEM_ATAQUE[ataque["tipo"]], 0)
    return bonus + ataque["efeito"] <= teto["ataque_mais_efeito"]


def _equipamento_automatico(dados, arquetipo, foco, np, vantagens, rng):
    """Lista de compras coerente com o arquétipo e o foco, na ordem de prioridade."""
    prioritarios, extras = _equipamento_automatico_em_partes(dados, arquetipo, foco, np, vantagens, rng)
    return prioritarios + extras


def _equipamento_automatico_em_partes(dados, arquetipo, foco, np, vantagens, rng):
    """(prioritários, extras): a primeira arma, a munição, os itens básicos, os essenciais e os do foco; depois as
    outras armas e os opcionais, que só entram com o dinheiro que não fica guardado."""
    catalogo = dados["equipamentos"]
    cabe = [i for i in arquetipo["armas"]["principais"] if _cabe_no_np(catalogo[i], np, vantagens)]
    # A arma da divindade (ver foco_com_divindade) toma o lugar da principal sorteada, se couber no NP.
    da_divindade = foco.get("arma_principal")
    if da_divindade and _cabe_no_np(catalogo[da_divindade], np, vantagens):
        cabe = [da_divindade]
    lista = []
    armas_do_foco = [i for i in foco.get("armas", []) if _cabe_no_np(catalogo[i], np, vantagens)]
    if armas_do_foco:
        lista.append(rng.choice(armas_do_foco))
    # Se o foco já deu uma arma do mesmo tipo (ex.: um rifle de precisão), não compra outra principal igual.
    pericias_do_foco = {catalogo[i].get("ataque", {}).get("pericia") for i in lista}
    cabe = [i for i in cabe if catalogo[i].get("ataque", {}).get("pericia") not in pericias_do_foco]
    if cabe:
        lista.append(rng.choice(cabe))
    secundarias = [i for i in arquetipo["armas"]["secundarias"]
                   if i not in lista and _cabe_no_np(catalogo[i], np, vantagens)]
    secundaria = rng.choice(secundarias) if secundarias and rng.random() < 0.6 else None
    reserva = foco.get("arma_secundaria")
    if reserva and reserva not in lista and _cabe_no_np(catalogo[reserva], np, vantagens):
        secundaria = reserva

    def municoes(armas):
        return list(dict.fromkeys(catalogo[a]["municao"] for a in armas if catalogo[a].get("municao")))

    opcionais = rng.sample(arquetipo["itens"]["opcionais"], k=min(len(arquetipo["itens"]["opcionais"]),
                                                                    rng.randint(1, 3)))
    # Ordem de compra (o dinheiro pode acabar no meio): a primeira arma e a munição dela, itens básicos,
    # essenciais (armadura...), itens do foco, as outras armas com a munição e, por último, os opcionais.
    primeira, outras = lista[:1], lista[1:] + ([secundaria] if secundaria else [])
    prioritarios = list(dict.fromkeys(primeira + municoes(primeira) + itens_basicos(dados)
                                      + arquetipo["itens"]["essenciais"] + foco.get("itens", [])))
    extras = [i for i in dict.fromkeys(outras + municoes(outras) + opcionais) if i not in prioritarios]
    return prioritarios, extras


def _preco_total(dados, item_id, quantidades):
    preco = dados["equipamentos"][item_id].get("preco")
    return None if preco is None else round(preco * quantidades.get(item_id, 1), 2)


def _comprar(dados, itens, dinheiro, obrigatorio=False, quantidades=None, precos_de_origem=None):
    """Compra os itens na ordem da lista. Itens sem preço entram como 'a combinar'.

    obrigatorio=True (escolha do jogador): se o dinheiro não der, é erro em vez de pular o item.
    quantidades: {id: n} para itens comprados em mais de uma unidade (o preço da compra é o total).
    precos_de_origem: {id: preço} dos itens que vêm da origem do personagem, pagos por esse preço.
    """
    quantidades, precos_de_origem = quantidades or {}, precos_de_origem or {}
    compras, restante, sem_dinheiro = [], dinheiro, []
    for item_id in itens:
        item = dados["equipamentos"][item_id]
        preco = precos_de_origem.get(item_id, _preco_total(dados, item_id, quantidades))
        quantidade = quantidades.get(item_id, 1)
        if preco is None:
            compras.append({"id": item_id, "nome": item["nome"], "preco": None, "quantidade": quantidade})
        elif preco <= restante + 1e-9:
            compras.append({"id": item_id, "nome": item["nome"], "preco": preco, "quantidade": quantidade})
            if item_id in precos_de_origem:
                compras[-1]["preco_normal"] = item["preco"]
            restante -= preco
        else:
            sem_dinheiro.append(item["nome"])
    if obrigatorio and sem_dinheiro:
        total = sum(_preco_total(dados, i, quantidades) or 0 for i in itens)
        raise GeneratorError(f"Os itens escolhidos custam {formatter.dolares(total, moeda(dados))}, mas o personagem "
                             f"só tem {formatter.dolares(dinheiro, moeda(dados))}.")
    return compras, round(restante, 2), sem_dinheiro


def precos_de_origem(dados, itens, dinheiro):
    """{id: preço} dos itens "de_origem" da lista: a parte do dinheiro inicial, no máximo o preço do item."""
    return {i: round(min(dados["equipamentos"][i]["preco"], dinheiro * PARTE_PAGA_PELA_ORIGEM), 2)
            for i in itens if dados["equipamentos"][i].get("de_origem")}


def conteudo_do_kit(item):
    """[(id, quantidade)] dos itens dentro de um kit. Cada entrada é um id ou {"id": ..., "quantidade": n}."""
    return [(e, 1) if isinstance(e, str) else (e["id"], e.get("quantidade", 1)) for e in item.get("kit", [])]


def peso_do_item(dados, item):
    """Peso em kg (0: desprezível); um kit pesa a soma do que leva. None para o que não tem peso de item, como uma
    montaria, ou nos gêneros que não pesam o equipamento."""
    if item.get("kit"):
        pesos = [(peso_do_item(dados, dados["equipamentos"][i]), q) for i, q in conteudo_do_kit(item)]
        return None if all(p is None for p, _ in pesos) else round(sum((p or 0) * q for p, q in pesos), 2)
    # Só o peso numérico (kg) conta; o faroeste ainda guarda textos da planilha antiga, como "2,5 (cheio)/1 (vazio)".
    peso = item.get("peso")
    return peso if isinstance(peso, (int, float)) and not isinstance(peso, bool) else None


def _abrir_kits(dados, ids, quantidades):
    """Lista do equipamento com o conteúdo de cada kit logo depois dele (o kit fica na lista, para aparecer na
    ficha; ele não tem estatística, quem ataca e protege são os itens de dentro)."""
    saida = []
    for item_id in ids:
        saida.append(item_id)
        for dentro, quantidade in conteudo_do_kit(dados["equipamentos"][item_id]):
            saida.append(dentro)
            if quantidade > 1:
                quantidades[dentro] = quantidades.get(dentro, 0) + quantidade
    return saida


def _devolver_municao_sem_arma(dados, compras, troco):
    """No sorteio, devolve a munição cuja arma não coube no dinheiro."""
    catalogo = dados["equipamentos"]
    usadas = {catalogo[c["id"]].get("municao") for c in compras}
    municoes = {catalogo[i].get("municao") for i in catalogo} - {None}
    sobra = [c for c in compras if c["id"] in municoes and c["id"] not in usadas]
    for compra in sobra:
        troco = round(troco + (compra["preco"] or 0), 2)
    return [c for c in compras if c not in sobra], troco


def _invocados(dados, ficha, np):
    """[(criatura, poder instalado), ...] para os poderes de Invocar da ficha que trazem uma criatura."""
    saida = []
    for poder_id, poder in ficha["poderes"].items():
        entrada = dados.get("poderes_do_genero", {}).get(poder_id) or {}
        if entrada.get("companheiros"):
            criatura = companheiros_mod.invocado_do_poder(entrada, poder.get("graduacao"), np)
            if criatura:
                saida.append((criatura, poder))
    return saida


def _fichas_dos_animais(dados, equipamento, pedido=None, parceiro=None, graduacao=0, invocados=()):
    """As fichas dos animais comprados (companheiros.bloco + posse), o pedido no passo Companheiro primeiro.

    O animal que veio no kit do arquétipo ou foi marcado em "Escolher" também ganha a página: o cavalo do
    pistoleiro, do xerife e do cavaleiro. A barda do dono vai só na montaria."""
    genero_id = dados["genero"]["id"]
    catalogo = dados["equipamentos"]
    animais = companheiros_mod.do_equipamento(equipamento, genero_id)
    if pedido:
        animais = [pedido] + [a for a in animais if a["id"] != pedido["id"]]
    saida = []
    for animal in animais:
        item = companheiros_mod.item_de_compra(animal, genero_id)
        barda = companheiros_mod.barda_do_equipamento(equipamento, catalogo, animal)
        saida.append({**companheiros_mod.bloco(animal, barda), "posse": "Animal comprado", "custo_pp": 0,
                      "item": item, "preco": catalogo[item]["preco"],
                      "origem": "passo" if pedido and animal["id"] == pedido["id"] else "equipamento"})
    if parceiro:
        barda = companheiros_mod.barda_do_equipamento(equipamento, catalogo, parceiro)
        saida.append({**companheiros_mod.bloco(parceiro, barda, "parceiro"), "custo_pp": graduacao, "item": None, "preco": None,
                      "posse": f"Parceiro, {graduacao} graduaç{'ões' if graduacao > 1 else 'ão'}",
                      "origem": "parceiro"})
    for criatura, poder in invocados:
        saida.append({**companheiros_mod.bloco(criatura, None, "invocado"), "custo_pp": poder["custo_informado"], "item": None,
                      "preco": None, "posse": f"Invocado, {poder['nome_curto']}", "origem": "poder",
                      "poder": poder["nome_curto"]})
    return saida


def _parceiro(dados, parceiro_id, np):
    """(ficha do animal, graduações de Parceiro) para o animal pedido como Parceiro; (None, 0) sem pedido.

    Regras do Livro Básico (vantagem Parceiro, p. 85-86): 5 PP de ficha por graduação, o parceiro respeita o
    nível de poder da série (aqui, o NP do personagem) e tem menos PP que o herói. Ele é um personagem completo
    (não segue as regras de capanga), não tem pontos heroicos e só melhora com os PP do dono."""
    if not parceiro_id:
        return None, 0
    animal = next((c for c in companheiros_mod.lista(dados["genero"]["id"]) if c["id"] == parceiro_id), None)
    if animal is None:
        raise GeneratorError(f"O animal '{parceiro_id}' não pode ser Parceiro neste gênero.")
    if animal["nivel_poder"] > np:
        raise GeneratorError(f"{animal['nome']} é NP {animal['nivel_poder']}: como Parceiro, ele precisa caber no NP "
                             f"do personagem (NP {np}). Suba o NP ou escolha outro animal.")
    total = companheiros_mod.relatorio(animal)["total_pp"]
    if total >= rules.orcamento_de_jogador(np):
        raise GeneratorError(f"{animal['nome']} tem {total} PP: o Parceiro precisa ter menos PP que o personagem.")
    return animal, companheiros_mod.graduacao_da_vantagem(total, "parceiro")


def _e_arreio(item):
    """Sela, alforjes: vão presos no animal e não servem sem ele."""
    return bool(item.get("vai_na_montaria")) and item.get("categoria") in CATEGORIAS_DE_MONTARIA


def _devolver_arreios_sem_montaria(dados, compras, troco):
    """No sorteio, devolve a sela e os alforjes quando o animal não coube no dinheiro."""
    catalogo = dados["equipamentos"]
    if any(catalogo[c["id"]].get("carga") and catalogo[c["id"]].get("categoria") in CATEGORIAS_DE_MONTARIA
           for c in compras):
        return compras, troco
    sobra = [c for c in compras if _e_arreio(catalogo[c["id"]])]
    for compra in sobra:
        troco = round(troco + (compra["preco"] or 0), 2)
    return [c for c in compras if c not in sobra], troco


def custo_em_pontos(riqueza):
    """Quanto uma condição financeira custa em PP (Benefício comprado menos o ponto devolvido pela Riqueza baixa)."""
    return riqueza["beneficio"] - riqueza["ajuste_de_pontos"]


def riqueza_que_paga(dados, atual, total):
    """A condição financeira mais barata, sem descer da atual, cujo dinheiro cobre o total."""
    opcoes = [r for r in dados["jogador"]["riqueza"]
              if r["dinheiro"] >= total and custo_em_pontos(r) >= custo_em_pontos(atual)]
    if not opcoes:
        maior = max(dados["jogador"]["riqueza"], key=lambda r: r["dinheiro"])
        raise GeneratorError(f"Os itens escolhidos custam {formatter.dolares(total, moeda(dados))}, mais que o "
                             f"dinheiro da maior condição financeira ({maior['nome']}: "
                             f"{formatter.dolares(maior['dinheiro'], moeda(dados))}).")
    return min(opcoes, key=lambda r: (custo_em_pontos(r), r["dinheiro"]))


def _protecao_culpada(dados, ids, estourados):
    """Se uma defesa passou do NP, o escudo (ou, sem escudo, a armadura) que mais contribui para isso."""
    if not any(c["nome"].startswith(limite) for c in estourados for limite in LIMITES_DE_DEFESA):
        return None

    def peso(item_id):
        item = dados["equipamentos"][item_id]
        return (item.get("defesas_ativas", 0) > 0, item.get("defesas_ativas", 0) + item.get("protecao", 0))

    candidatos = [i for i in ids if dados["equipamentos"][i].get("defesas_ativas") or dados["equipamentos"][i].get("protecao")]
    return max(candidatos, key=peso, default=None)


def _tirar_armas_acima_do_np(dados, ficha, compras, troco, np):
    """Remove (e devolve o dinheiro de) armas que já passam do limite do NP só com as vantagens iniciais,
    e escudos ou armaduras que estouram as defesas."""
    fora_do_np = []
    while True:
        relatorio = validator.validar(ficha, np, dados["equipamentos"], OPCOES_DE_VALIDACAO)
        estourados = [c for c in relatorio["limites"] if not c["ok"]]
        nomes_com_problema = {c["nome"].split(":")[0] for c in estourados}
        culpado = next((i for i in ficha["equipamento"] if dados["equipamentos"][i]["nome"] in nomes_com_problema),
                       None) or _protecao_culpada(dados, ficha["equipamento"], estourados)
        if culpado is None:
            return compras, troco, fora_do_np
        ficha["equipamento"].remove(culpado)
        compra = next((c for c in compras if c["id"] == culpado), None)
        if compra is not None:
            compras = [c for c in compras if c is not compra]
            troco = round(troco + (compra["preco"] or 0), 2)
        fora_do_np.append(dados["equipamentos"][culpado]["nome"])


def _sincronizar_equipamento(dados, ficha):
    """Graduação da vantagem Equipamento que cobre os itens da ficha (5 pontos por graduação)."""
    quantidades = ficha.get("quantidades", {})
    usados = sum((dados["equipamentos"][i].get("custo") or 0) * quantidades.get(i, 1) for i in ficha["equipamento"])
    graduacao = math.ceil(usados / rules.PONTOS_DE_EQUIPAMENTO_POR_GRADUACAO)
    if graduacao:
        ficha["vantagens"][rules.VANTAGEM_EQUIPAMENTO] = graduacao
    else:
        ficha["vantagens"].pop(rules.VANTAGEM_EQUIPAMENTO, None)
    return usados, graduacao


def _cortar_equipamento(dados, lista, teto_de_graduacoes):
    """Corta itens do fim da lista (os menos importantes) até a vantagem Equipamento caber no teto."""
    lista = list(lista)
    while lista:
        usados = sum(dados["equipamentos"][i].get("custo") or 0 for i in lista)
        if math.ceil(usados / rules.PONTOS_DE_EQUIPAMENTO_POR_GRADUACAO) <= teto_de_graduacoes:
            break
        lista.pop()
    return lista


def _limites_estourados(dados, ficha, np, opcoes):
    relatorio = validator.validar(ficha, np, dados["equipamentos"], opcoes)
    return [c for c in relatorio["limites"] if not c["ok"]], relatorio


def _tirar_itens_acima_do_np(dados, ficha, np, opcoes):
    """Versão para equipamento em pontos: tira armas que passam do NP e devolve os nomes."""
    fora = []
    while True:
        estourados, _ = _limites_estourados(dados, ficha, np, opcoes)
        nomes = {c["nome"].split(":")[0] for c in estourados}
        culpado = next((i for i in ficha["equipamento"] if dados["equipamentos"][i]["nome"] in nomes), None)
        if culpado is None:
            culpado = _protecao_culpada(dados, ficha["equipamento"], estourados)
        if culpado is None:
            return fora
        ficha["equipamento"].remove(culpado)
        fora.append(dados["equipamentos"][culpado]["nome"])
