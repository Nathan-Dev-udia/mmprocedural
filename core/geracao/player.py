"""Geração de fichas de personagem de jogador (PJ).

Diferenças em relação aos NPCs (livro básico, cap. 2):
- o personagem tem exatamente 15 PP por NP para gastar (mais o ajuste da Riqueza);
- precisa de pelo menos duas complicações, uma delas a Motivação;
- no faroeste, o equipamento é pago em dólares (regra de equipamento gratuito do Guia do Mestre);
  em gêneros com "equipamento": "pontos" (cyberpunk), é pago com a vantagem Equipamento
  (5 pontos de equipamento por graduação, livro básico cap. 7);
- gêneros com poderes do gênero (powers.json) dão implantes/poderes ao arquétipo, sorteados ou escolhidos.

Armas, itens e vantagens podem ser escolhidos pelo jogador ("manual") ou sorteados ("auto")
a partir das listas do arquétipo e do foco.

Fluxo: vantagens -> compras com o dinheiro inicial -> distribuição dos pontos restantes por
prioridade (escalar.py) até fechar o orçamento.
"""

import copy
import math
import random

from core.geracao import companheiros as companheiros_mod
from core import escalar
from core import formatter
from core.geracao import lado_sombrio
from core import poderes as poderes_mod
from core import rules
from core.geracao import sanidade
from core import validator
from core.geracao.generator import GeneratorError

OPCOES_DE_VALIDACAO = {"equipamento_gratuito": True}

# Vantagens que o gerador de PJ não oferece: o equipamento é pago em dólares, e capangas/parceiros
# exigem fichas próprias.
VANTAGENS_FORA_DO_PJ = {"Equipamento", "Capanga", "Parceiro", "Benefício"}

# Perícias úteis a qualquer personagem do Oeste, usadas só para fechar o orçamento.
PERICIAS_DE_RESERVA = ["Percepção", "Atletismo", "Intuição", "Furtividade", "Acrobacia", "Persuasão",
                       "Enganação", "Intimidação", "Investigação", "Especialidade: Cavalgar"]

# Itens que o jogador pode levar em mais de uma unidade (cada unidade é o pacote do catálogo).
CATEGORIAS_COM_QUANTIDADE = {"Comida", "Munição", "Bebida", "Poções", "Óleos", "Bombas", "Ingredientes"}
QUANTIDADE_MAXIMA = 99

# No sorteio, o personagem não gasta tudo em equipamento: os extras (outras armas, opcionais) não descem abaixo da
# PARTE_GUARDADA do dinheiro inicial, e nem os itens essenciais descem abaixo da PARTE_MINIMA.
PARTE_GUARDADA = 0.15
PARTE_MINIMA = 0.05
# Item "de_origem" (o kit da escola do bruxo): no sorteio, ele vem com o personagem, que deixa esta parte do
# dinheiro inicial no lugar do preço (nunca mais que o preço do item).
PARTE_PAGA_PELA_ORIGEM = 0.5


def _arquetipo(dados, arquetipo_id):
    arquetipo = dados["jogador"]["arquetipos"].get(arquetipo_id)
    if arquetipo is None:
        raise GeneratorError(f"Arquétipo de jogador '{arquetipo_id}' não existe.")
    return arquetipo


def catalogo_do_jogador(dados):
    """Itens que um PJ pode comprar: tudo que tem categoria no catálogo."""
    return [item for item in dados["equipamentos"].values() if item.get("categoria")]


def tem_quantidade(item):
    return item.get("categoria") in CATEGORIAS_COM_QUANTIDADE


def itens_basicos(dados):
    """Itens que todo PJ do gênero leva (comida, no faroeste): entram no sorteio e vêm marcados na escolha."""
    return list(dados["configuracoes"].get("itens_basicos", []))


def _conferir_quantidades(dados, ids, quantidades):
    """Quantidades pedidas pelo jogador, só para os itens que aceitam mais de uma unidade."""
    if not isinstance(quantidades, dict):
        raise GeneratorError("As quantidades dos itens precisam vir como um dicionário.")
    conferidas = {}
    for item_id in ids:
        if item_id not in quantidades or not tem_quantidade(dados["equipamentos"][item_id]):
            continue
        try:
            quantidade = int(quantidades[item_id])
        except (TypeError, ValueError):
            raise GeneratorError(f"Quantidade inválida para '{dados['equipamentos'][item_id]['nome']}'.")
        if not 1 <= quantidade <= QUANTIDADE_MAXIMA:
            raise GeneratorError(f"A quantidade de '{dados['equipamentos'][item_id]['nome']}' "
                                 f"deve ficar entre 1 e {QUANTIDADE_MAXIMA}.")
        if quantidade > 1:
            conferidas[item_id] = quantidade
    return conferidas


def vantagens_do_jogador(dados):
    """Vantagens que fazem sentido numa ficha de PJ (no faroeste/cthulhu, só as que combinam com o gênero)."""
    realista = dados["genero"]["id"] in ("faroeste", "cthulhu")
    return [v for v in dados["vantagens_detalhes"]
            if v["nome"] not in VANTAGENS_FORA_DO_PJ and not (realista and v.get("faroeste") == "Não combina")]


def equipamento_em_pontos(dados):
    """True se o gênero paga o equipamento com a vantagem Equipamento em vez de dinheiro."""
    return dados["configuracoes"].get("equipamento", "dinheiro") == "pontos"


def opcoes_de_validacao(dados):
    return {} if equipamento_em_pontos(dados) else dict(OPCOES_DE_VALIDACAO)


def moeda(dados):
    return dados["configuracoes"].get("moeda", "$")


def implantes_em_dinheiro(dados):
    """True se os implantes também custam dinheiro (o preço do cyberware), além dos PP do poder."""
    return bool(dados["configuracoes"].get("implantes_em_dinheiro")) and not equipamento_em_pontos(dados)


def preco_do_implante(dados, implante_id):
    if not implantes_em_dinheiro(dados):
        return 0
    return dados["poderes_do_genero"][implante_id].get("preco") or 0


def implantes_do_jogador(dados):
    """Poderes do gênero (implantes no cyberpunk) que um PJ pode escolher."""
    return [i for i in dados.get("poderes_do_genero", {}).values()
            if not i.get("so_racial") and not i.get("so_npc")]


# ---------------------------------------------------------------- raças (gêneros com "racas" no player.json)

def racas(dados):
    return list(dados["jogador"].get("racas", {}).values())


def _animal_comprado(dados, companheiro_id):
    """(ficha do companheiro, id do item de equipamento que o paga) para o animal pedido; (None, None) sem pedido.

    O animal comprado custa dinheiro e nenhum PP: o mestre o controla e a ficha dele é a do livro."""
    if not companheiro_id:
        return None, None
    if equipamento_em_pontos(dados):
        raise GeneratorError("Neste gênero o equipamento é pago com pontos; não há animais à venda.")
    disponiveis = {c["id"]: c for c in companheiros_mod.disponiveis(dados)}
    if companheiro_id not in disponiveis:
        raise GeneratorError(f"O companheiro '{companheiro_id}' não está à venda neste gênero.")
    return companheiros_mod.carregar(companheiro_id), disponiveis[companheiro_id]["item"]


def _raca(dados, raca_id):
    """A raça pedida; sem pedido, a primeira da lista. None em gêneros sem raças."""
    todas = dados["jogador"].get("racas", {})
    if not todas:
        return None
    if not raca_id:
        return next(iter(todas.values()))
    if raca_id not in todas:
        raise GeneratorError(f"Raça '{raca_id}' não existe.")
    return todas[raca_id]


def _aplicar_raca(dados, ficha, raca, np):
    """Põe na ficha os traços da raça: ajustes de habilidade, vantagens, perícias e poderes raciais."""
    for habilidade, valor in raca.get("habilidades", {}).items():
        ficha["habilidades"][habilidade] += valor
    for nome, graduacao in raca.get("vantagens", {}).items():
        ficha["vantagens"][nome] = max(ficha["vantagens"].get(nome, 0), graduacao)
    for nome, graduacao in raca.get("pericias", {}).items():
        ficha["pericias"][nome] = ficha["pericias"].get(nome, 0) + graduacao
    for poder_id in raca.get("poderes", []):
        ficha["poderes"][poder_id] = poder_do_genero(dados, poder_id, np)
    if raca.get("tamanho"):
        # Os efeitos do tamanho o validador aplica (rules.TAMANHOS); o custo entra como um poder racial, para
        # aparecer na lista de poderes da ficha.
        ficha["tamanho"] = raca["tamanho"]
        tamanho = rules.TAMANHOS[raca["tamanho"]]
        ficha["poderes"][f"tamanho_{raca['tamanho']}"] = {
            "nome": f"{texto_do_tamanho(raca['tamanho'])} [Casa: custo de raça]",
            "nome_curto": tamanho["nome"], "custo_informado": tamanho["custo_racial"], "ajustes": {},
            "descricao": "Tamanho natural (Encolhimento 4, Permanente, Inato), com o custo do saldo dos traços.",
            "fonte": "Livro básico, p. 106 (Encolhimento); custo de raça da casa"}


def custo_da_raca(dados, raca, np):
    """PP que os traços da raça custam no NP pedido."""
    ficha = {"habilidades": {h: 0 for h in rules.HABILIDADES}, "vantagens": {}, "pericias": {}, "poderes": {}}
    _aplicar_raca(dados, ficha, raca, np)
    _, _, total = validator.calcular_custos(ficha)
    return total


def tracos_da_raca(dados, raca):
    """Lista legível dos traços da raça, para a tela."""
    nomes = {"For": "Força", "Vig": "Vigor", "Agi": "Agilidade", "Des": "Destreza", "Lut": "Luta",
             "Int": "Intelecto", "Pro": "Prontidão", "Pre": "Presença"}
    tracos = [f"{nomes[h]} {v:+d}" for h, v in raca.get("habilidades", {}).items()]
    tracos += [nome if grad == 1 else f"{nome} {grad}" for nome, grad in raca.get("vantagens", {}).items()]
    tracos += [f"{nome} {grad}" for nome, grad in raca.get("pericias", {}).items()]
    tracos += [f"{dados['poderes_do_genero'][p]['nome']}: {dados['poderes_do_genero'][p].get('descricao', '')}"
               for p in raca.get("poderes", [])]
    if raca.get("tamanho"):
        tracos.append(texto_do_tamanho(raca["tamanho"]))
    return tracos


def texto_do_tamanho(tamanho_id):
    """"Pequeno (3 PP): Furtividade +4, Intimidação –2, Esquiva e Aparar +2, Força –1"."""
    tamanho = rules.TAMANHOS[tamanho_id]
    defesas = tamanho["defesas"]
    partes = [f"{nome} {valor:+d}" for nome, valor in tamanho["pericias"].items()]
    if len(set(defesas.values())) == 1:
        partes.append(f"{' e '.join(defesas)} {next(iter(defesas.values())):+d}")
    else:
        partes += [f"{nome} {valor:+d}" for nome, valor in defesas.items()]
    nomes = {"For": "Força", "Vig": "Vigor", "Agi": "Agilidade"}
    partes += [f"{nomes.get(h, h)} {valor:+d}" for h, valor in tamanho["habilidades"].items()]
    return (f"{tamanho['nome']} ({tamanho['custo_racial']} PP): " + ", ".join(partes)).replace("-", "–")


def poder_do_genero(dados, implante_id, np):
    """O poder pronto para a ficha; os que têm "graduacao_np" são refeitos na graduação do NP pedido."""
    item = dados["poderes_do_genero"][implante_id]
    if "graduacao_np" in item:
        entrada = dict(item, graduacao=poderes_mod.graduacao_no_np(item, np))
        poder = poderes_mod.resolver(entrada, dados["poderes"])
    else:
        poder = copy.deepcopy(item["poder"])
    poder["nome_curto"] = item["nome"]
    poder["descricao"] = item.get("descricao", "")
    return poder


# ---------------------------------------------------------------- complicações

def sortear_complicacoes(dados, arquetipo_id, rng, foco_id=None, variante_id=None):
    """Uma motivação e duas complicações coerentes com o arquétipo (às vezes uma surpresa da lista geral).

    Complicações sugeridas com "fixa" sempre entram (ex.: o bruxo caçador de monstros é um mutante odiado
    pela aparência). Com foco_id, valem as sugestões que o foco (e a variante dele, se pedida) põe no lugar
    das da classe.
    """
    arquetipo = _arquetipo(dados, arquetipo_id)
    foco = next((f for f in arquetipo["focos"] if f["id"] == foco_id), None)
    if foco:
        if variante_id:
            foco = escolher_variante(arquetipo, foco, variante_id, rng)
        arquetipo = arquetipo_com_foco(arquetipo, foco)
    sugestoes = arquetipo["sugestoes"]
    escolhidas = [{"categoria": "motivacao", "nome": rng.choice(sugestoes["motivacoes"]), "detalhe": ""}]
    fixas = [c for c in sugestoes["complicacoes"] if c.get("fixa")]
    # Uma complicação da variante (ex.: a fama de assassino da escola do Gato) entra antes das sorteadas.
    da_variante = [c for c in sugestoes["complicacoes"] if c.get("da_variante")][:max(0, 2 - len(fixas))][:1]
    livres = [c for c in sugestoes["complicacoes"] if not c.get("fixa") and c not in da_variante]
    fixas = fixas + da_variante
    outras = fixas + rng.sample(livres, k=max(0, min(2 - len(fixas), len(livres))))
    if rng.random() < 0.3 and len(outras) > len(fixas):
        surpresa = rng.choice(dados["complicacoes"]["complicacoes"])
        if surpresa["nome"] not in {c["nome"] for c in outras}:
            outras[-1] = {"nome": surpresa["nome"], "detalhe": surpresa["exemplo"]}
    escolhidas += [{"categoria": "complicacao", "nome": c["nome"], "detalhe": c["detalhe"]} for c in outras]
    return escolhidas


def _conferir_complicacoes(complicacoes):
    if not isinstance(complicacoes, list):
        raise GeneratorError("As complicações precisam vir como uma lista.")
    motivacoes = [c for c in complicacoes if c.get("categoria") == "motivacao" and c.get("nome")]
    validas = [c for c in complicacoes if c.get("nome")]
    if not motivacoes:
        raise GeneratorError("Escolha uma Motivação: todo personagem precisa de uma.")
    if len(validas) < 2:
        raise GeneratorError("Escolha pelo menos duas complicações no total (a Motivação conta como uma).")
    return [{"categoria": c.get("categoria", "complicacao"), "nome": str(c["nome"]),
             "detalhe": str(c.get("detalhe", "")).strip()} for c in validas]


# ---------------------------------------------------------------- vantagens

def _vantagens_automaticas(arquetipo, foco, rng):
    """Essenciais do arquétipo e do foco, mais 0 a 2 opcionais do arquétipo."""
    vantagens = {nome: 1 for nome in arquetipo["vantagens_essenciais"] + foco.get("vantagens", [])}
    opcionais = [v for v in arquetipo["vantagens_opcionais"] if v not in vantagens]
    for nome in rng.sample(opcionais, k=min(len(opcionais), rng.randint(0, 2))):
        vantagens[nome] = 1
    return vantagens


def _vantagens_escolhidas(dados, nomes, orcamento):
    if not isinstance(nomes, list):
        raise GeneratorError("As vantagens escolhidas precisam vir como uma lista.")
    vantagens = {}
    for nome in nomes:
        nome = str(nome).strip()
        if rules.nome_base(nome) not in dados["vantagens"]:
            raise GeneratorError(f"Vantagem desconhecida: '{nome}'.")
        vantagens[nome] = 1
    if len(vantagens) > orcamento:
        raise GeneratorError(f"As vantagens escolhidas custam {len(vantagens)} PP, mais que o orçamento de {orcamento} PP.")
    return vantagens


# ---------------------------------------------------------------- equipamento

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


VANTAGEM_PARCEIRO = "Parceiro"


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


CATEGORIAS_DE_MONTARIA = ("Montaria", "Transporte")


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


# Limites que uma armadura ou um escudo podem estourar.
LIMITES_DE_DEFESA = {"Esquiva + Resistência", "Aparar + Resistência"}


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


# Campos do arquétipo que um foco pode trocar inteiros com "substitui".
CAMPOS_SUBSTITUIVEIS = {"conceito", "vantagens_essenciais", "vantagens_opcionais", "prioridades", "armas", "itens",
                        "implantes", "sugestoes", "habilidades_de_reserva"}


def arquetipo_com_foco(arquetipo, foco):
    """O arquétipo com os campos que o foco substitui.

    Ex.: o bruxo caçador de monstros (estilo The Witcher) não fez pacto. Ele troca as prioridades, as vantagens,
    as armas, os itens e as magias de pacto da classe pelos dele (Sinais, mutações, espada de prata).
    """
    return {**arquetipo, **foco.get("substitui", {})}


# Listas do foco a que a variante acrescenta itens (os dela vêm antes).
CAMPOS_DA_VARIANTE = ("vantagens", "prioridades", "armas", "itens", "implantes", "implantes_opcionais")


def foco_com_variante(arquetipo, foco, variante):
    """O foco com uma das variantes dele aplicada por cima.

    Ex.: as escolas do bruxo caçador de monstros (Lobo, Gato, Víbora...). A variante põe as prioridades, as
    vantagens e os itens dela na frente dos do foco, troca campos da classe com "substitui" (como o foco faz) e
    pode trazer complicações sugeridas, que entram antes das outras.
    """
    resultado = {**foco, "nome": f"{foco['nome']} · {variante['nome']}",
                 "descricao": f"{foco['descricao']} {variante['descricao']}",
                 "variante": {"id": variante["id"], "nome": variante["nome"]}}
    for campo in CAMPOS_DA_VARIANTE:
        resultado[campo] = list(dict.fromkeys(variante.get(campo, []) + foco.get(campo, [])))
    substitui = {**foco.get("substitui", {}), **variante.get("substitui", {})}
    if variante.get("complicacoes"):
        sugestoes = substitui.get("sugestoes", arquetipo["sugestoes"])
        novas = {c["nome"] for c in variante["complicacoes"]}
        substitui["sugestoes"] = {**sugestoes, "complicacoes": [{**c, "da_variante": True} for c in variante["complicacoes"]]
                                  + [c for c in sugestoes["complicacoes"] if c["nome"] not in novas]}
    resultado["substitui"] = substitui
    if variante.get("np_minimo"):
        resultado["np_minimo"] = max(foco.get("np_minimo", 0), variante["np_minimo"])
    resultado.pop("variantes", None)
    return resultado


def escolher_variante(arquetipo, foco, variante_id, rng, dados=None, np=None):
    """O foco com a variante pedida; sem pedido, uma sorteada. Focos sem variantes voltam como estão.

    Com dados e np, o sorteio só escolhe entre as variantes que cabem nesse NP (veja np_minimo).
    """
    variantes = foco.get("variantes", [])
    if not variantes:
        return foco
    if not variante_id:
        if dados is not None and np is not None:
            variantes = [v for v in variantes
                         if np_minimo(dados, arquetipo, foco_com_variante(arquetipo, foco, v)) <= np] or variantes
        return foco_com_variante(arquetipo, foco, rng.choice(variantes))
    variante = next((v for v in variantes if v["id"] == variante_id), None)
    if variante is None:
        raise GeneratorError(f"A opção '{variante_id}' não existe para {foco['nome']}.")
    return foco_com_variante(arquetipo, foco, variante)


# ---------------------------------------------------------------- NP mínimo da subclasse

# Parte do orçamento (em %) que os poderes sorteados podem usar; o resto fica para habilidades, perícias e defesas.
PERCENTUAL_DOS_PODERES = 35
TETO_MINIMO_DOS_PODERES = 4

# {(gênero, classe, subclasse, variante): NP mínimo}. Depende só dos dados, que não mudam com o programa aberto.
_NP_MINIMO = {}


def teto_dos_poderes(orcamento):
    """Quantos PP os poderes sorteados podem usar num orçamento."""
    return max(TETO_MINIMO_DOS_PODERES, orcamento * PERCENTUAL_DOS_PODERES // 100)


def essenciais_que_faltam(dados, arquetipo, foco, np):
    """Os poderes essenciais da subclasse que não cabem no NP: passam da parte do orçamento dos poderes
    (PERCENTUAL_DOS_PODERES) ou dos limites do NP. Lista vazia: cabem todos."""
    essenciais, _ = implantes_da_escolha(arquetipo_com_foco(arquetipo, foco), foco)
    if not essenciais:
        return []
    ficha = {"habilidades": {h: 0 for h in rules.HABILIDADES}, "defesas_compradas": {}, "pericias": {},
             "vantagens": {}, "equipamento": [], "quantidades": {}, "ataque_desarmado": True, "poderes": {},
             "fontes": []}
    # O dinheiro do cyberware não entra aqui: ele depende da condição financeira, não do NP.
    instalados, _, _ = _instalar_implantes(dados, ficha, essenciais, np, opcoes_de_validacao(dados),
                                           teto_de_pontos=teto_dos_poderes(rules.orcamento_de_jogador(np)),
                                           dinheiro=float("inf") if implantes_em_dinheiro(dados) else None)
    return [i for i in essenciais if i not in instalados]


def np_minimo(dados, arquetipo, foco):
    """O menor NP de jogador em que a subclasse sai inteira: dali para cima, todos os poderes essenciais cabem.

    Abaixo disso o personagem sairia sem o que define a subclasse (ex.: o bruxo caçador de monstros sem os
    Sinais). Classe, subclasse e variante podem pedir um NP mínimo maior com "np_minimo" no JSON (para não sair
    fraco demais, por exemplo); vale o maior. Num foco com variantes ainda não aplicadas, vale a variante que
    entra mais cedo.
    """
    if foco.get("variantes"):
        return min(np_minimo(dados, arquetipo, foco_com_variante(arquetipo, foco, v)) for v in foco["variantes"])
    chave = (dados["genero"]["id"], arquetipo["id"], foco["id"], (foco.get("variante") or {}).get("id"))
    if chave not in _NP_MINIMO:
        nps = dados["configuracoes"]["nps_jogador"]
        minimo = nps[-1]
        for np in reversed(nps):
            if essenciais_que_faltam(dados, arquetipo, foco, np):
                break
            minimo = np
        declarado = max(arquetipo.get("np_minimo", 0), foco.get("np_minimo", 0),
                        foco.get("substitui", {}).get("np_minimo", 0))
        _NP_MINIMO[chave] = max(minimo, declarado)
    return _NP_MINIMO[chave]


def conferir_np_minimo(dados, arquetipo, foco, np):
    """Erro claro se a subclasse (já com a variante) não cabe no NP pedido."""
    minimo = np_minimo(dados, arquetipo, foco)
    if np >= minimo:
        return
    faltam = essenciais_que_faltam(dados, arquetipo, foco, np)
    nomes = ", ".join(dados["poderes_do_genero"][i]["nome"] for i in faltam)
    motivo = (f"no NP {np} não cabem {nomes}" if faltam else "a subclasse pede mais pontos")
    raise GeneratorError(f"{foco['nome']} precisa de NP {minimo} ou mais: {motivo}. Suba o NP ou escolha outra "
                         f"{dados['configuracoes'].get('rotulo_foco', 'foco').lower()}.")


# ---------------------------------------------------------------- divindades

SEM_DIVINDADE = "nenhuma"
SORTEAR_DIVINDADE = "sortear"


def escolher_divindade(dados, arquetipo, foco, pedido=None, panteao=None, rng=None):
    """A divindade do personagem, ou None.

    pedido: id da divindade, "sortear" ou "nenhuma". Sem pedido, as classes de obrigatoria_para (o clérigo)
    sorteiam uma e as outras ficam sem. O clérigo só pode ter uma divindade que conceda o domínio dele, e o
    sorteio só escolhe entre essas. panteao (id) limita o sorteio.
    """
    info = dados.get("divindades")
    if not info:
        return None
    obrigatoria = arquetipo["id"] in info["obrigatoria_para"]
    dos_dominios = arquetipo["id"] == info["classe_dos_dominios"]
    pedido = pedido or (SORTEAR_DIVINDADE if obrigatoria else SEM_DIVINDADE)
    if pedido == SEM_DIVINDADE:
        if obrigatoria:
            raise GeneratorError(f"{arquetipo['nome']} precisa de uma divindade.")
        return None
    if pedido == SORTEAR_DIVINDADE:
        panteoes = [p for p in info["panteoes"] if not panteao or p["id"] == panteao]
        if not panteoes:
            raise GeneratorError(f"O panteão '{panteao}' não existe.")
        candidatas = [info["por_id"][i] for p in panteoes for i in p["divindades"]]
        if dos_dominios:
            candidatas = [d for d in candidatas if foco["id"] in d["dominios"]]
        if not candidatas:
            raise GeneratorError(f"Nenhuma divindade{' desse panteão' if panteao else ''} concede {foco['nome']}.")
        return (rng or random.Random()).choice(candidatas)
    divindade = info["por_id"].get(pedido)
    if divindade is None:
        raise GeneratorError(f"A divindade '{pedido}' não existe.")
    if dos_dominios and foco["id"] not in divindade["dominios"]:
        nomes = {f["id"]: f["nome"] for f in arquetipo["focos"]}
        concede = ", ".join(nomes[d] for d in divindade["dominios"]) or "nenhum domínio que já exista no gerador"
        raise GeneratorError(f"{divindade['nome']} não concede {foco['nome']}. Domínios de {divindade['nome']}: "
                             f"{concede}.")
    return divindade


def foco_com_divindade(dados, arquetipo, foco, divindade):
    """O foco com as perícias e a arma da divindade.

    A divindade não dá pontos: as perícias dela entram no fim das prioridades da classe (contam como perícias da
    classe, mas não tiram pontos das que a classe precisa), e a arma muda só o que o gerador compra. No clérigo, a arma do deus é a principal. Nas outras classes, ela é a principal só se já estiver entre
    as principais da classe (o bárbaro de Chaac luta de machado de batalha); se não, vem de reserva (o bárbaro de
    Apolo continua com o machado grande e leva um arco).
    """
    if not divindade:
        return foco
    arma = divindade["arma"]
    prioridades = list(dict.fromkeys(arquetipo["prioridades"] + divindade["prioridades"]))
    resultado = {**foco, "substitui": {**foco.get("substitui", {}), "prioridades": prioridades}}
    if arquetipo["id"] == dados["divindades"]["classe_dos_dominios"] or arma in arquetipo["armas"]["principais"]:
        resultado["arma_principal"] = arma
    else:
        resultado["arma_secundaria"] = arma
    return resultado


def dogma_da_divindade(divindade):
    """O dogma da divindade como complicação da ficha."""
    return {"categoria": "complicacao", "nome": divindade["dogma"]["nome"],
            "detalhe": f"Dogma de {divindade['nome']}: {divindade['dogma']['detalhe']}"}


def resumo_da_divindade(divindade):
    titulo = divindade["titulo"]
    return {"id": divindade["id"], "nome": divindade["nome"], "titulo": titulo,
            "panteao": divindade["panteao"], "simbolo": divindade["simbolo"],
            "texto": f"Serve a {divindade['nome']} ({titulo[0].lower()}{titulo[1:]}, {divindade['panteao']['nome'].lower()}). "
                     f"Símbolo sagrado: {divindade['simbolo'][0].lower()}{divindade['simbolo'][1:]}."}


def implantes_da_escolha(arquetipo, foco):
    """(essenciais, opcionais) de implantes/magias para o arquétipo com esse foco: os do arquétipo (ou os que o
    foco põe no lugar) mais os do foco."""
    da_classe = arquetipo_com_foco(arquetipo, foco).get("implantes", {})
    essenciais = da_classe.get("essenciais", []) + foco.get("implantes", [])
    opcionais = da_classe.get("opcionais", []) + foco.get("implantes_opcionais", [])
    essenciais = list(dict.fromkeys(essenciais))
    return essenciais, [i for i in dict.fromkeys(opcionais) if i not in essenciais]


def _implantes_automaticos(arquetipo, foco, rng):
    lista, opcionais = implantes_da_escolha(arquetipo, foco)
    return lista + rng.sample(opcionais, k=min(len(opcionais), rng.randint(0, 2)))


def _aplicar_falhas_do_foco(ficha, foco):
    """Falhas do foco que barateiam um arranjo inteiro (livro básico, cap. 6: Ativação custa –1 ou –2 PP fixos).

    Ex.: o mago rúnico só conjura desenhando runas (Ativação, ação padrão: –2 PP). A falha só vale se o
    personagem tiver alguma magia daquele arranjo.
    """
    for falha in foco.get("falhas", []):
        if any(p.get("arranjo") == falha["arranjo"] for p in ficha["poderes"].values()):
            ficha["poderes"][f"falha_{falha['id']}"] = {
                "nome": f"{falha['nome']} (falha do arranjo {falha['arranjo']}: {falha['custo']} PP)",
                "nome_curto": falha["nome"], "descricao": falha.get("descricao", ""),
                "custo_informado": falha["custo"], "ajustes": {}, "falha": True}


def _instalar_implantes(dados, ficha, ids, np, opcoes, teto_de_pontos=None, dinheiro=None):
    """Põe os poderes do gênero na ficha, um por um; os que estouram o NP (ou o teto de PP) ficam de fora.

    dinheiro: quanto há para pagar o cyberware (gêneros com implantes_em_dinheiro). No sorteio, o implante
    que não cabe no dinheiro é pulado; na escolha do jogador, fica anotado como de fora.
    Devolve (instalados, fora, compras).
    """
    instalados, fora, compras = [], [], []
    gasto, restante = 0, dinheiro
    for implante_id in ids:
        item = dados["poderes_do_genero"][implante_id]
        poder = poder_do_genero(dados, implante_id, np)
        preco = preco_do_implante(dados, implante_id)
        if restante is not None and preco > restante + 1e-9:
            if teto_de_pontos is None:
                fora.append(f"{item['nome']} (custa {formatter.dolares(preco, moeda(dados))}; não coube no dinheiro)")
            continue
        # Custo marginal: num arranjo, um efeito alternativo custa só 1 PP.
        antes = poderes_mod.custo_total(ficha["poderes"]) or 0
        ficha["poderes"][implante_id] = poder
        custo = (poderes_mod.custo_total(ficha["poderes"]) or 0) - antes
        if teto_de_pontos is not None and gasto + custo > teto_de_pontos:
            del ficha["poderes"][implante_id]
            continue
        estourados, _ = _limites_estourados(dados, ficha, np, opcoes)
        if estourados:
            del ficha["poderes"][implante_id]
            fora.append(f"{item['nome']} ({estourados[0]['nome']} passaria de {estourados[0]['maximo']})")
            continue
        gasto += custo
        instalados.append(implante_id)
        if preco:
            compras.append({"id": implante_id, "nome": item["nome"], "preco": preco, "implante": True})
            restante -= preco
    return instalados, fora, compras


# ---------------------------------------------------------------- distribuição dos pontos

def _pericias_das_armas(dados, ficha):
    """Perícias de ataque que o personagem treina: as dos poderes, se ele ataca com poderes (um mago treina a
    magia, não o bordão que carrega); senão, as das armas que ele de fato carrega (não adianta treinar fuzil
    sem fuzil)."""
    def pericias(ataques):
        return list(dict.fromkeys(a["pericia"] for a in ataques if a and a.get("pericia")))
    dos_poderes = pericias(p.get("ataque") for p in ficha["poderes"].values())
    return dos_poderes or pericias(dados["equipamentos"][i].get("ataque") for i in ficha["equipamento"])


# Parte dos PP (sem contar poderes) que as perícias podem levar. Os arquétipos do livro básico gastam ~20%
# (de 13% no Guerreiro a 32% no Mestre de Armas); personagens sem superpoderes vivem mais de perícia.
PARTE_DAS_PERICIAS = 0.30

# Habilidades que recebem a sobra do orçamento, na ordem de preferência (Força por último: só ajuda quem bate).
HABILIDADES_DE_RESERVA = ["Vig", "Agi", "Pro", "Des", "Lut", "Int", "Pre", "For"]


def teto_de_pericia_fora_da_classe(np):
    """Graduações máximas de uma perícia que não é da especialidade do personagem (ex.: Atletismo num mago)."""
    return max(2, np // 2)


def teto_de_habilidade_de_reserva(np):
    """Graduações máximas de uma habilidade que só recebe a sobra do orçamento (fora das prioridades da classe)."""
    return max(2, (np + 1) // 2)


def _pericias_de_ataque_que_usa(dados, ficha):
    """Todas as perícias de ataque das armas e dos poderes que o personagem tem."""
    ataques = [p.get("ataque") for p in ficha["poderes"].values()]
    ataques += [dados["equipamentos"][i].get("ataque") for i in ficha["equipamento"]]
    return {a["pericia"] for a in ataques if a and a.get("pericia")}


def _sem_ataques_que_nao_usa(prioridades, usadas):
    """Tira as perícias de ataque de armas que o personagem não carrega: um bárbaro que sorteou um malho não
    treina Machados (os pontos iriam para uma perícia sem uso e o malho ficaria com +0 de ataque)."""
    if not usadas:
        return prioridades
    return [p for p in prioridades if not (p["tipo"] == "pericia" and p["nome"].startswith("Combate")
                                           and p["nome"] not in usadas)]


def _aplicar_forca_minima(dados, arquetipo, ficha, np, orcamento, opcoes):
    """Sobe a Força até o mínimo do gênero ("forca_minima" nas configurações; o arquétipo pode trocar), se couber no
    orçamento e nos limites do NP (com Força, a baioneta do veterano NP 2 passaria do teto de ataque + dano).
    No faroeste, Força 0 deixava a sela e os mantimentos acima da carga leve."""
    minimo = arquetipo.get("forca_minima", dados["configuracoes"].get("forca_minima"))
    if minimo is None:
        return
    while ficha["habilidades"]["For"] < minimo:
        ficha["habilidades"]["For"] += 1
        relatorio = validator.validar(ficha, np, dados["equipamentos"], opcoes)
        if relatorio["problemas"] or (relatorio["total_pp"] or 0) > orcamento:
            ficha["habilidades"]["For"] -= 1
            return


def _pericia_da_arma_da_divindade(dados, foco, ficha):
    """Perícia de ataque da arma da divindade (ver foco_com_divindade), se o personagem a carrega."""
    arma = foco.get("arma_principal") or foco.get("arma_secundaria")
    if not ficha or not arma or arma not in ficha["equipamento"]:
        return None
    return dados["equipamentos"][arma].get("ataque", {}).get("pericia")


def _passos(dados, arquetipo, foco, vantagens_extras, so_vantagens_escolhidas, vantagens, ficha=None, np=6):
    reserva = dados["configuracoes"].get("pericias_de_reserva", PERICIAS_DE_RESERVA)
    teto = teto_de_pericia_fora_da_classe(np)
    usadas = _pericias_de_ataque_que_usa(dados, ficha) if ficha else set()
    de_ataque = _pericias_das_armas(dados, ficha) if ficha else []
    # A arma da divindade é sempre treinada, mesmo por quem ataca com magia (o clérigo de Thor treina Maças, o
    # grupo do martelo de guerra), logo depois da perícia de ataque principal.
    da_divindade = _pericia_da_arma_da_divindade(dados, foco, ficha)
    if da_divindade:
        usadas = set(usadas) | {da_divindade}
        de_ataque = [p for p in de_ataque if p != da_divindade]
        de_ataque.insert(min(1, len(de_ataque)), da_divindade)
    passos = _sem_ataques_que_nao_usa([escalar.ler_passo(p) for p in foco.get("prioridades", [])], usadas)
    # As perícias de ataque vêm logo depois do foco.
    passos += [{"tipo": "pericia", "nome": p} for p in de_ataque][:2]
    passos += _sem_ataques_que_nao_usa([escalar.ler_passo(p) for p in arquetipo["prioridades"]], usadas)
    da_classe = {p["nome"] for p in passos if p["tipo"] == "pericia"}

    def com_teto(passo):
        if passo["tipo"] == "pericia" and passo["nome"] not in da_classe:
            return dict(passo, teto=teto)
        return passo

    passos += [com_teto(escalar.ler_passo(p)) for p in dados["configuracoes"].get("prioridades_gerais", [])]
    passos += [{"tipo": "vantagem", "nome": v} for v in vantagens_extras]
    # A sobra vai primeiro para as habilidades (como nos arquétipos do livro), e só depois para perícias.
    # O arquétipo pode trocar a lista (ex.: o bruxo caçador de monstros não põe sobra em Presença). As que não estão
    # nas prioridades param no teto da reserva (as das prioridades já entraram antes, sem teto).
    principais = [p["nome"] for p in passos if p["tipo"] == "habilidade"]
    passos += [{"tipo": "habilidade", "nome": h, "teto": teto_de_habilidade_de_reserva(np), "abaixo_de": principais}
               for h in arquetipo.get("habilidades_de_reserva", HABILIDADES_DE_RESERVA)]
    passos += [com_teto({"tipo": "pericia", "nome": p}) for p in reserva]
    if so_vantagens_escolhidas:
        # Com vantagens escolhidas pelo jogador, o gerador só sobe graduações das que ele marcou.
        passos = [p for p in passos if p["tipo"] != "vantagem" or p["nome"] in vantagens]
    return escalar.sem_repetidos(passos)


def _resolver_varinha(dados, pedido):
    """Resolve a personalização opcional da varinha (0 PP) sem alterar o orçamento nem o sorteio principal."""
    catalogo = dados["jogador"].get("varinhas")
    if not catalogo or not isinstance(pedido, dict):
        return None
    nucleo_id = str(pedido.get("nucleo") or "").strip()
    if not nucleo_id:
        return None
    nucleos = {n["id"]: n for n in catalogo.get("nucleos", [])}
    nucleo = nucleos.get(nucleo_id)
    if not nucleo:
        return None
    madeiras = {m["id"]: m for m in catalogo.get("madeiras", [])}
    madeira = madeiras.get(str(pedido.get("madeira") or "").strip())
    comprimento = str(pedido.get("comprimento") or "").strip()
    flexibilidade = str(pedido.get("flexibilidade") or "").strip()
    escolas = catalogo.get("escolas", [])
    escola_bonus = str(pedido.get("escola_bonus") or "").strip()
    if escola_bonus not in escolas:
        escola_bonus = nucleo.get("escola_padrao") or (escolas[0] if escolas else "")
    escola_redutor = str(pedido.get("escola_redutor") or "").strip()
    if escola_redutor not in escolas or escola_redutor == escola_bonus:
        escola_redutor = next((e for e in escolas if e != escola_bonus), "")

    if nucleo_id == "veela":
        efeito = nucleo["regra"]
    elif nucleo.get("usa_redutor") and escola_redutor:
        efeito = f"+2 em {escola_bonus}, –2 em {escola_redutor}"
        if nucleo_id == "serpente_rios":
            efeito += " (anula –2 junto de outro núcleo de serpente)"
    elif nucleo_id == "unicornio":
        efeito = f"+2 em {escola_bonus}; usar Artes das Trevas / Mácula pode matar o núcleo"
    elif nucleo_id == "dragao":
        efeito = f"+2 em {escola_bonus}; falhas críticas geram acidente grave e muda lealdade se derrotado"
    elif nucleo_id == "fenix":
        efeito = f"+2 em {escola_bonus}; começa Não familiar (–2) até se provar digno"
    else:
        efeito = nucleo.get("regra", "")

    partes = []
    if madeira:
        partes.append(madeira["nome"])
    partes.append(nucleo["nome"])
    if comprimento:
        partes.append(comprimento)
    if flexibilidade:
        partes.append(flexibilidade)
    resumo = f"{', '.join(partes)} — {efeito}" if efeito else ", ".join(partes)
    return {
        "nucleo": nucleo["nome"],
        "madeira": madeira["nome"] if madeira else "",
        "comprimento": comprimento,
        "flexibilidade": flexibilidade,
        "escola_bonus": escola_bonus if nucleo.get("usa_bonus") else "",
        "escola_redutor": escola_redutor if nucleo.get("usa_redutor") else "",
        "efeito": efeito,
        "texto_resumo": resumo,
    }


def _resolver_quadribol(dados, pedido):
    """Resolve a posição opcional de Quadribol (0 PP) sem alterar o orçamento nem o sorteio principal."""
    catalogo = dados["jogador"].get("quadribol")
    if not catalogo or not pedido:
        return None
    pos_id = pedido.get("posicao") if isinstance(pedido, dict) else pedido
    pos_id = str(pos_id or "").strip()
    if not pos_id:
        return None
    pos = next((p for p in catalogo.get("posicoes", []) if p.get("id") == pos_id), None)
    if not pos:
        return None
    return {
        "id": pos["id"],
        "nome": pos["nome"],
        "papel": pos.get("papel", ""),
        "pericias": pos.get("pericias", ""),
        "resumo": pos.get("resumo", ""),
        "manobras": pos.get("manobras", ""),
        "texto_resumo": f"{pos['nome']} — {pos['papel']}" if pos.get("papel") else pos["nome"],
    }


def gerar_personagem(dados, arquetipo_id, np, foco_id, riqueza_id, complicacoes,
                     nome=None, jogador="", rng=None, equipamento=None, vantagens=None, implantes=None,
                     raca=None, variante=None, divindade=None, panteao=None, companheiro=None,
                     parceiro=None, varinha=None, quadribol=None):
    """Gera uma ficha de PJ.

    equipamento: {"modo": "auto"} (padrão) ou {"modo": "manual", "ids": [...], "excesso": "pontos" | "divida"}.
                 Com equipamento em dinheiro, se os itens escolhidos passarem do dinheiro: "pontos" (padrão)
                 sobe a condição financeira comprando Benefício (Riqueza); "divida" gera a ficha com a dívida
                 anotada. Com equipamento em pontos, os itens viram graduações da vantagem Equipamento.
    vantagens:   {"modo": "auto"} (padrão) ou {"modo": "manual", "nomes": [...]}.
    implantes:   {"modo": "auto"} (padrão) ou {"modo": "manual", "ids": [...]} (só em gêneros com powers.json).
    raca:        id da raça (só em gêneros com "racas" no player.json; sem pedido, vale a primeira).
    variante:    id da variante do foco (ex.: a escola do bruxo); sem pedido, uma sorteada.
    divindade:   id da divindade, "sortear" ou "nenhuma" (só em gêneros com divindades.json; ver
                 escolher_divindade). O dogma dela entra nas complicações.
    panteao:     id do panteão que limita o sorteio da divindade.
    companheiro: id de um animal comprado (companheiros.disponiveis). Custa dinheiro, não pontos de poder, e é o
                 primeiro item pago. Sem pedido, o equipamento não muda. Em qualquer caso, todo animal com ficha
                 que acabar no equipamento (o pedido, o do kit ou o marcado em "Escolher") entra em "companheiros".
    parceiro:    id de um animal (companheiros.parceiros) que vira a vantagem Parceiro: custa PP (graduação = PP
                 de ficha do animal ÷ 5, arredondado para cima), não dinheiro. O gerador não sobe essa graduação.
    """
    arquetipo = _arquetipo(dados, arquetipo_id)
    config = dados["configuracoes"]
    em_pontos = equipamento_em_pontos(dados)
    if np not in config["nps_jogador"]:
        raise GeneratorError(f"NP {np} não está disponível. Escolha entre {config['nps_jogador']}.")
    foco = next((f for f in arquetipo["focos"] if f["id"] == foco_id), None)
    if foco is None:
        raise GeneratorError(f"O foco '{foco_id}' não existe para {arquetipo['nome']}.")
    rng = rng or random.Random()
    foco = escolher_variante(arquetipo, foco, variante, rng, dados=dados, np=np)
    conferir_np_minimo(dados, arquetipo, foco, np)
    arquetipo = arquetipo_com_foco(arquetipo, foco)
    divindade = escolher_divindade(dados, arquetipo, foco, divindade, panteao, rng)
    foco = foco_com_divindade(dados, arquetipo, foco, divindade)
    arquetipo = arquetipo_com_foco(arquetipo, foco)
    riqueza = next((r for r in dados["jogador"]["riqueza"] if r["id"] == riqueza_id), None)
    if riqueza is None and em_pontos:
        riqueza = dados["jogador"]["riqueza"][0]
    if riqueza is None:
        raise GeneratorError(f"Opção de riqueza '{riqueza_id}' não existe.")
    complicacoes = _conferir_complicacoes(complicacoes)
    if divindade:
        dogma = dogma_da_divindade(divindade)
        if not any(c["nome"] == dogma["nome"] and c["detalhe"] == dogma["detalhe"] for c in complicacoes):
            complicacoes.append(dogma)
    equipamento = equipamento or {"modo": "auto"}
    vantagens_pedidas = vantagens or {"modo": "auto"}
    implantes_pedidos = implantes or {"modo": "auto"}
    opcoes = opcoes_de_validacao(dados)
    rotulo = config.get("rotulo_poderes", "Poderes")
    tem_implantes = bool(implantes_do_jogador(dados))
    raca = _raca(dados, raca)
    animal, item_do_animal = _animal_comprado(dados, companheiro)
    animal_parceiro, graduacao_parceiro = _parceiro(dados, parceiro, np)

    # Equipamento escolhido: confere os itens e, se passar do dinheiro, decide como pagar.
    manual_equipamento = equipamento.get("modo") == "manual"
    riqueza_escolhida, divida, quantidades = riqueza, 0, {}
    if manual_equipamento:
        ids = [str(i) for i in equipamento.get("ids", [])]
        if item_do_animal and item_do_animal not in ids:
            ids.append(item_do_animal)
        desconhecidos = [i for i in ids if i not in dados["equipamentos"]
                         or not dados["equipamentos"][i].get("categoria")]
        if desconhecidos:
            raise GeneratorError(f"Itens desconhecidos: {', '.join(desconhecidos)}.")
        quantidades = _conferir_quantidades(dados, ids, equipamento.get("quantidades") or {})
        total = round(sum(_preco_total(dados, i, quantidades) or 0 for i in ids), 2)
        if implantes_pedidos.get("modo") == "manual" and tem_implantes:
            total += sum(preco_do_implante(dados, i) for i in implantes_pedidos.get("ids", [])
                         if i in dados["poderes_do_genero"])
        if not em_pontos and total > riqueza["dinheiro"]:
            if equipamento.get("excesso", "pontos") == "divida":
                divida = round(total - riqueza["dinheiro"], 2)
            else:
                riqueza = riqueza_que_paga(dados, riqueza, total)

    orcamento = rules.orcamento_de_jogador(np) + riqueza["ajuste_de_pontos"]

    # Vantagens
    manual_vantagens = vantagens_pedidas.get("modo") == "manual"
    if manual_vantagens:
        vantagens = _vantagens_escolhidas(dados, vantagens_pedidas.get("nomes", []), orcamento - riqueza["beneficio"])
        extras = []
    else:
        vantagens = _vantagens_automaticas(arquetipo, foco, rng)
        extras = [v for v in arquetipo["vantagens_opcionais"] if v not in vantagens]
    if riqueza["beneficio"]:
        vantagens["Benefício (Riqueza)"] = riqueza["beneficio"]
    # O animal escolhido como Parceiro fixa a graduação (e o gerador não a sobe; ver os passos abaixo).
    if animal_parceiro:
        vantagens[VANTAGEM_PARCEIRO] = graduacao_parceiro
    if rules.VANTAGEM_SORTE in vantagens:
        vantagens[rules.VANTAGEM_SORTE] = min(vantagens[rules.VANTAGEM_SORTE], max(1, rules.limite_de_sorte(np)))

    ficha = {
        "habilidades": {h: 0 for h in rules.HABILIDADES},
        "defesas_compradas": {},
        "pericias": {},
        "vantagens": vantagens,
        "equipamento": [],
        "quantidades": quantidades,
        "ataque_desarmado": True,
        "poderes": {},
        "fontes": [],
    }
    if raca:
        _aplicar_raca(dados, ficha, raca, np)

    # Equipamento
    compras, troco, sem_dinheiro, fora_do_np, pontos_de_equipamento = [], 0, [], [], None
    if em_pontos:
        if manual_equipamento:
            lista = ids
        else:
            # Sorteado: no máximo ~1/6 do orçamento vai para a vantagem Equipamento.
            lista = _equipamento_automatico(dados, arquetipo, foco, np, vantagens, rng)
            lista = _cortar_equipamento(dados, lista, max(1, orcamento // 6))
        ficha["equipamento"] = _abrir_kits(dados, lista, ficha["quantidades"])
        fora_do_np = _tirar_itens_acima_do_np(dados, ficha, np, opcoes)
        usados, graduacao = _sincronizar_equipamento(dados, ficha)
        pontos_de_equipamento = {
            "usados": usados, "graduacao": graduacao,
            "disponiveis": graduacao * rules.PONTOS_DE_EQUIPAMENTO_POR_GRADUACAO,
            "itens": [{"id": i, "nome": dados["equipamentos"][i]["nome"], "custo": dados["equipamentos"][i].get("custo")}
                      for i in ficha["equipamento"]],
            "fora_do_np": fora_do_np,
        }
    else:
        if manual_equipamento:
            compras, troco, sem_dinheiro = _comprar(dados, ids, riqueza["dinheiro"] + divida, obrigatorio=True,
                                                    quantidades=quantidades)
        else:
            prioritarios, itens_extras = _equipamento_automatico_em_partes(dados, arquetipo, foco, np, vantagens, rng)
            # O animal escolhido é pago primeiro; o resto do sorteio divide o dinheiro que sobrar.
            compra_do_animal, caixa = [], riqueza["dinheiro"]
            if item_do_animal:
                compra_do_animal, caixa, _ = _comprar(dados, [item_do_animal], caixa, obrigatorio=True)
                prioritarios = [i for i in prioritarios if i != item_do_animal]
                itens_extras = [i for i in itens_extras if i != item_do_animal]
            # O que vem da origem entra primeiro. Os prioritários usam tudo menos a parte mínima; os extras, só o que
            # passa da parte guardada (se os prioritários já comeram essa parte, não entra extra nenhum).
            origem = precos_de_origem(dados, prioritarios + itens_extras, caixa)
            prioritarios = list(origem) + [i for i in prioritarios if i not in origem]
            itens_extras = [i for i in itens_extras if i not in origem]
            minimo = round(caixa * PARTE_MINIMA, 2)
            compras, troco, sem_dinheiro = _comprar(dados, prioritarios, caixa - minimo,
                                                    precos_de_origem=origem)
            troco = round(troco + minimo, 2)
            guardado = min(troco, round(caixa * PARTE_GUARDADA, 2))
            mais, troco, faltou = _comprar(dados, itens_extras, troco - guardado)
            compras, sem_dinheiro, troco = compras + mais, sem_dinheiro + faltou, round(troco + guardado, 2)
            compras, troco = _devolver_municao_sem_arma(dados, compra_do_animal + compras, troco)
            compras, troco = _devolver_arreios_sem_montaria(dados, compras, troco)
        ficha["equipamento"] = _abrir_kits(dados, [c["id"] for c in compras], ficha["quantidades"])
        compras, troco, fora_do_np = _tirar_armas_acima_do_np(dados, ficha, compras, troco, np)

    # Implantes / poderes do gênero (no cyberpunk, pagos também com o dinheiro que sobrou dos itens)
    manual_implantes = implantes_pedidos.get("modo") == "manual"
    instalados, implantes_fora, compras_de_implantes = [], [], []
    caixa = troco if implantes_em_dinheiro(dados) else None
    if tem_implantes:
        if manual_implantes:
            pedidos = list(dict.fromkeys(str(i) for i in implantes_pedidos.get("ids", [])))
            desconhecidos = [i for i in pedidos if i not in dados["poderes_do_genero"]]
            if desconhecidos:
                raise GeneratorError(f"{rotulo} desconhecidos: {', '.join(desconhecidos)}.")
            instalados, implantes_fora, compras_de_implantes = _instalar_implantes(
                dados, ficha, pedidos, np, opcoes, dinheiro=caixa)
        else:
            sorteados = _implantes_automaticos(arquetipo, foco, rng)
            instalados, implantes_fora, compras_de_implantes = _instalar_implantes(
                dados, ficha, sorteados, np, opcoes, teto_de_pontos=teto_dos_poderes(orcamento), dinheiro=caixa)
    _aplicar_falhas_do_foco(ficha, foco)
    if compras_de_implantes:
        compras = compras + compras_de_implantes
        troco = round(troco - sum(c["preco"] for c in compras_de_implantes), 2)

    _aplicar_forca_minima(dados, arquetipo, ficha, np, orcamento, opcoes)
    inicial = validator.validar(ficha, np, dados["equipamentos"], opcoes)["total_pp"] or 0
    if inicial > orcamento:
        raise GeneratorError(
            f"As escolhas já custam {inicial} PP (vantagens, equipamento e {rotulo.lower()}), mais que o "
            f"orçamento de {orcamento} PP do NP {np}. Tire alguma coisa ou suba o NP.")

    passos = _passos(dados, arquetipo, foco, extras, manual_vantagens, vantagens, ficha, np)
    passos = [p for p in passos if not (p["tipo"] == "vantagem" and rules.nome_base(p["nome"]) == VANTAGEM_PARCEIRO)]
    sem_poderes = orcamento - (poderes_mod.custo_total(ficha["poderes"]) or 0)
    ficha = escalar.subir(
        ficha, np, passos, dados["equipamentos"], rng,
        objetivo=lambda _f, relatorio: (relatorio["total_pp"] or 0) >= orcamento,
        opcoes_validacao=opcoes, orcamento=orcamento, max_passos=800,
        teto_pericias=round(sem_poderes * PARTE_DAS_PERICIAS),
    )
    regras = dict(opcoes, orcamento=orcamento)
    relatorio = validator.validar(ficha, np, dados["equipamentos"], regras)

    sanidade_info = None
    if dados["configuracoes"].get("sanidade"):
        sanidade_info = sanidade.sanidade_da_ficha(relatorio["valores"]["defesas"]["Vontade"], ficha)
        ficha["sanidade"] = sanidade_info

    lado_sombrio_info = None
    if dados["configuracoes"].get("lado_sombrio"):
        lado_sombrio_info = lado_sombrio.lado_sombrio_da_ficha(relatorio["valores"]["habilidades"]["Pro"], ficha)
        ficha["lado_sombrio"] = lado_sombrio_info

    if not nome:
        lista_de_nomes = dados["nomes"].get((raca or {}).get("nomes", "humano"), dados["nomes"]["humano"])
        nome = rng.choice(lista_de_nomes["nomes"])
        if lista_de_nomes.get("sobrenomes"):  # Wookiees e dróides, por exemplo, não têm sobrenome
            nome = f"{nome} {rng.choice(lista_de_nomes['sobrenomes'])}"

    if em_pontos:
        dinheiro = None
        observacao_do_equipamento = "Equipamento pago com a vantagem Equipamento (5 pontos por graduação). "
    else:
        # `troco` saiu de dinheiro + dívida; o saldo real é troco - dívida (negativo = ainda devendo).
        saldo = round(troco - divida, 2)
        gasto = round(riqueza["dinheiro"] - saldo, 2)
        dinheiro = {"riqueza": riqueza["riqueza"], "condicao": riqueza["nome"], "inicial": riqueza["dinheiro"],
                    "gasto": gasto, "restante": max(saldo, 0), "compras": compras, "sem_dinheiro": sem_dinheiro,
                    "fora_do_np": fora_do_np, "divida": max(-saldo, 0),
                    "subiu_de": riqueza_escolhida["nome"] if riqueza is not riqueza_escolhida else None,
                    "pontos_da_riqueza": custo_em_pontos(riqueza) - custo_em_pontos(riqueza_escolhida),
                    "moeda": moeda(dados)}
        observacao_do_equipamento = ("Equipamento e cyberware pagos em eurobucks (preços do Cyberpunk RED). "
                                     if implantes_em_dinheiro(dados) else "Equipamento pago em dólares. ")
    observacao = (f"Orçamento de {orcamento} PP (15 × NP {np}"
                  + (f" + {riqueza['ajuste_de_pontos']} pela Riqueza baixa" if riqueza["ajuste_de_pontos"] else "")
                  + "). " + observacao_do_equipamento
                  + f"Armas e itens: {'escolhidos pelo jogador' if manual_equipamento else 'sorteados pelo arquétipo'}. "
                  + f"Vantagens: {'escolhidas pelo jogador' if manual_vantagens else 'sorteadas pelo arquétipo'}.")
    if raca:
        observacao += f" Raça: {raca['nome']}."
    fichas_dos_animais = _fichas_dos_animais(dados, [] if em_pontos else ficha["equipamento"], animal,
                                             animal_parceiro, graduacao_parceiro, _invocados(dados, ficha, np))
    if fichas_dos_animais:
        def posse(a):
            if a["origem"] == "parceiro":
                return f"Parceiro, {a['custo_pp']} PP"
            if a["origem"] == "poder":
                return f"invocado pelo poder {a['poder']}"
            return "animal comprado, sem custo em PP"
        posses = ", ".join(f"{a['nome']} ({posse(a)})" for a in fichas_dos_animais)
        observacao += f" {'Companheiros' if len(fichas_dos_animais) > 1 else 'Companheiro'}: {posses}."
    divindade_resumo = resumo_da_divindade(divindade) if divindade else None
    if divindade:
        observacao += f" Divindade: {divindade['nome']} ({divindade['panteao']['nome'].lower()})."
    varinha_resumo = _resolver_varinha(dados, varinha)
    if varinha_resumo:
        observacao += f" Varinha: {varinha_resumo['texto_resumo']}."
    quadribol_resumo = _resolver_quadribol(dados, quadribol)
    if quadribol_resumo:
        observacao += f" Quadribol: {quadribol_resumo['nome']} ({quadribol_resumo['papel']})."
    escolhas = {"equipamento": "manual" if manual_equipamento else "auto",
                "vantagens": "manual" if manual_vantagens else "auto"}
    if tem_implantes:
        observacao += f" {rotulo}: {'escolhidos pelo jogador' if manual_implantes else 'sorteados pelo arquétipo'}."
        escolhas["implantes"] = "manual" if manual_implantes else "auto"
    return {
        "genero": dados["genero"]["id"],
        "rotulo_poderes": rotulo,
        "tipo": "jogador",
        "uid": f"{rng.getrandbits(32):08x}",
        "nome": nome,
        "jogador": jogador,
        "arquetipo": {"id": arquetipo["id"], "nome": arquetipo["nome"]},
        "raca": {"id": raca["id"], "nome": raca["nome"]} if raca else None,
        "divindade": divindade_resumo,
        "varinha": varinha_resumo,
        "quadribol": quadribol_resumo,
        "capanga": False,
        "np_pretendido": np,
        "faixa": {"np": np, "nome": arquetipo["nome"],
                  "fonte": "Arquétipo de jogador do gênero; pontos distribuídos pelo gerador",
                  "observacao": observacao},
        "estilo": {"id": foco["id"], "nome": foco["nome"]},
        "modulos": [{"id": foco["id"], "nome": foco["nome"], "papel": "foco", "descricao": foco["descricao"],
                     "tatica": "", "tags": [], "status_dados": "validado", "fonte": "Foco do arquétipo"}],
        "combinacao": [foco["id"]],
        "repetida": False,
        "descricao": f"{arquetipo['conceito']} {foco['descricao']}"
                     + (f" {divindade_resumo['texto']}" if divindade_resumo else ""),
        "tatica": foco["descricao"],
        "complicacoes": complicacoes,
        "sanidade": sanidade_info,
        "lado_sombrio": lado_sombrio_info,
        "dinheiro": dinheiro,
        "pontos_de_equipamento": pontos_de_equipamento,
        "implantes": {"instalados": instalados, "fora": implantes_fora} if tem_implantes else None,
        "escolhas": escolhas,
        "companheiros": fichas_dos_animais,
        "regras_validacao": regras,
        "ficha": ficha,
        "validacao": relatorio,
    }
