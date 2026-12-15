"""Catálogo, raças, complicações e vantagens para geração de PJ."""

import copy

from core import poderes as poderes_mod
from core import rules
from core import validator
from core.geracao import companheiros as companheiros_mod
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
    """Poderes do gênero (implantes no cyberpunk) que um PJ pode escolher.

    Os com "so_variante" vêm só com a variante (ex.: o Axii da Escola da Víbora) e não aparecem soltos."""
    return [i for i in dados.get("poderes_do_genero", {}).values()
            if not i.get("so_racial") and not i.get("so_npc") and not i.get("so_variante")]


# ---------------------------------------------------------------- raças (gêneros com "racas" no player.json)

def racas(dados):
    return list(dados["jogador"].get("racas", {}).values())


def _animal_comprado(dados, companheiro_id):
    """(ficha do companheiro, id do item de equipamento que o paga) para o animal pedido; (None, None) sem pedido.

    O animal comprado custa dinheiro e nenhum PP: o mestre o controla e a ficha dele é a do livro.
    """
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


def poder_do_genero(dados, implante_id, np, mais=0):
    """O poder pronto para a ficha; os que têm "graduacao_np" são refeitos na graduação do NP pedido.

    mais: graduações a mais que a escolha dá (ex.: os Sinais da Escola do Grifo); só vale para "graduacao_np"."""
    item = dados["poderes_do_genero"][implante_id]
    if "graduacao_np" in item:
        entrada = dict(item, graduacao=poderes_mod.graduacao_no_np(item, np) + mais)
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
    from core.geracao.player.foco import arquetipo_com_foco, escolher_variante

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
