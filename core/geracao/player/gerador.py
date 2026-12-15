"""Orquestração da geração de ficha de personagem de jogador (PJ)."""

import random

from core import escalar
from core import poderes as poderes_mod
from core import rules
from core import validator
from core.geracao import lado_sombrio
from core.geracao import sanidade
from core.geracao.generator import GeneratorError
from core.geracao.player.catalogo import (
    PARTE_GUARDADA,
    PARTE_MINIMA,
    _animal_comprado,
    _aplicar_raca,
    _arquetipo,
    _conferir_complicacoes,
    _conferir_quantidades,
    _raca,
    _vantagens_automaticas,
    _vantagens_escolhidas,
    equipamento_em_pontos,
    implantes_do_jogador,
    implantes_em_dinheiro,
    moeda,
    opcoes_de_validacao,
    preco_do_implante,
)
from core.geracao.player.equipamento import (
    VANTAGEM_PARCEIRO,
    _abrir_kits,
    _comprar,
    _cortar_equipamento,
    _devolver_arreios_sem_montaria,
    _devolver_municao_sem_arma,
    _equipamento_automatico,
    _equipamento_automatico_em_partes,
    _fichas_dos_animais,
    _invocados,
    _parceiro,
    _preco_total,
    _sincronizar_equipamento,
    _tirar_armas_acima_do_np,
    _tirar_itens_acima_do_np,
    custo_em_pontos,
    precos_de_origem,
    riqueza_que_paga,
)
from core.geracao.player.foco import (
    _aplicar_falhas_do_foco,
    _implantes_automaticos,
    _instalar_implantes,
    arquetipo_com_foco,
    conferir_np_minimo,
    dogma_da_divindade,
    escolher_divindade,
    escolher_variante,
    foco_com_divindade,
    resumo_da_divindade,
    teto_dos_poderes,
)
from core.geracao.player.formas import escolher_formas, gerar_formas
from core.geracao.player.passos import (
    PARTE_DAS_PERICIAS,
    _aplicar_forca_minima,
    _passos,
    _resolver_quadribol,
    _resolver_varinha,
)


def gerar_personagem(dados, arquetipo_id, np, foco_id, riqueza_id, complicacoes,
                     nome=None, jogador="", rng=None, equipamento=None, vantagens=None, implantes=None,
                     raca=None, variante=None, divindade=None, panteao=None, companheiro=None,
                     parceiro=None, varinha=None, quadribol=None, poder_da_forma=None):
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
    poder_da_forma: uso interno de formas.gerar_forma. A ficha é uma forma alternativa (Morfar com Metamorfo) de
                 ficha fixa. O poder de forma é um Dispositivo pago na ficha do portador: a forma não o compra
                 de novo e não gera formas próprias.

    Se o arquétipo tem "formas" (o Portador do Omnitrix), o resultado traz em "formas" uma ficha fixa por
    graduação do poder de forma, entre as liberadas pelo NP (ver core/geracao/player/formas.py).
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
    # A complicação da biologia da raça (ex.: o Pyronite que se apaga na água) entra como a do dogma.
    complicacao_da_raca = (raca or {}).get("complicacao")
    if complicacao_da_raca and not any(c["nome"] == complicacao_da_raca["nome"]
                                       and c["detalhe"] == complicacao_da_raca["detalhe"] for c in complicacoes):
        complicacoes.append({"categoria": "complicacao", **complicacao_da_raca})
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
                dados, ficha, pedidos, np, opcoes, dinheiro=caixa, graduacao_extra=foco.get("graduacao_extra"))
        else:
            sorteados = _implantes_automaticos(arquetipo, foco, rng, raca)
            if poder_da_forma:
                sorteados = [i for i in sorteados if i != poder_da_forma]
            instalados, implantes_fora, compras_de_implantes = _instalar_implantes(
                dados, ficha, sorteados, np, opcoes, teto_de_pontos=teto_dos_poderes(orcamento), dinheiro=caixa,
                graduacao_extra=foco.get("graduacao_extra"))
    _aplicar_falhas_do_foco(ficha, foco)
    # As formas (o Omnitrix) saem antes do resto do orçamento: o preço do poder depende de quais aliens são.
    racas_das_formas = [] if poder_da_forma else escolher_formas(dados, arquetipo, foco, ficha, rng)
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
    formas = gerar_formas(dados, arquetipo, racas_das_formas, riqueza["id"], nome, jogador)
    if formas:
        modelo = ficha["poderes"][arquetipo["formas"]["poder"]]["modelo"]
        observacao += (f" {modelo['nome']} (aliens até NP {modelo['np_maximo']}). Formas ({len(formas)}, uma ficha "
                       "fixa cada, com NP próprio): "
                       + ", ".join(f"{f['raca']['nome']} (NP {f['np_pretendido']})" for f in formas) + ".")
    if poder_da_forma:
        nome_do_poder = dados["poderes_do_genero"][poder_da_forma]["nome"]
        observacao += f" Forma alternativa: o {nome_do_poder} é um dispositivo pago na ficha do portador."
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
        "formas": formas,
        "regras_validacao": regras,
        "ficha": ficha,
        "validacao": relatorio,
    }
