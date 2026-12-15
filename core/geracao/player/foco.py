"""Focos, variantes, NP mínimo, divindades e poderes/implantes do PJ."""

import random

from core import formatter
from core import poderes as poderes_mod
from core import rules
from core.geracao.generator import GeneratorError
from core.geracao.player.catalogo import (
    implantes_em_dinheiro,
    moeda,
    opcoes_de_validacao,
    poder_do_genero,
    preco_do_implante,
)
from core.geracao.player.equipamento import _limites_estourados

# Campos do arquétipo que um foco pode trocar inteiros com "substitui".
CAMPOS_SUBSTITUIVEIS = {"conceito", "vantagens_essenciais", "vantagens_opcionais", "prioridades", "armas", "itens",
                        "implantes", "sugestoes", "habilidades_de_reserva"}

# Listas do foco a que a variante acrescenta itens (os dela vêm antes).
CAMPOS_DA_VARIANTE = ("vantagens", "prioridades", "armas", "itens", "implantes", "implantes_opcionais")

# Parte do orçamento (em %) que os poderes sorteados podem usar; o resto fica para habilidades, perícias e defesas.
PERCENTUAL_DOS_PODERES = 35
TETO_MINIMO_DOS_PODERES = 4

# {(gênero, classe, subclasse, variante): NP mínimo}. Depende só dos dados, que não mudam com o programa aberto.
_NP_MINIMO = {}

SEM_DIVINDADE = "nenhuma"
SORTEAR_DIVINDADE = "sortear"


def arquetipo_com_foco(arquetipo, foco):
    """O arquétipo com os campos que o foco substitui.

    Ex.: o bruxo caçador de monstros (estilo The Witcher) não fez pacto. Ele troca as prioridades, as vantagens,
    as armas, os itens e as magias de pacto da classe pelos dele (Sinais, mutações, espada de prata).
    """
    return {**arquetipo, **foco.get("substitui", {})}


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
    if variante.get("graduacao_extra"):
        resultado["graduacao_extra"] = variante["graduacao_extra"]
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


def implantes_da_escolha(arquetipo, foco, raca=None):
    """(essenciais, opcionais) de implantes/magias para o arquétipo com esse foco: os do arquétipo (ou os que o
    foco põe no lugar) mais os do foco.

    raca: a raça pode trazer poderes compráveis ("implantes" na raça, como as aptidões evolutivas das espécies do
    Ben 10). Os essenciais dela entram depois dos da classe e do foco: se o teto de PP dos poderes apertar, o que
    define a classe (o arranjo do Omnitrix, por exemplo) entra primeiro.
    """
    da_classe = arquetipo_com_foco(arquetipo, foco).get("implantes", {})
    da_raca = (raca or {}).get("implantes", {})
    essenciais = da_classe.get("essenciais", []) + foco.get("implantes", []) + da_raca.get("essenciais", [])
    opcionais = (da_classe.get("opcionais", []) + foco.get("implantes_opcionais", [])
                 + da_raca.get("opcionais", []))
    essenciais = list(dict.fromkeys(essenciais))
    return essenciais, [i for i in dict.fromkeys(opcionais) if i not in essenciais]


def _implantes_automaticos(arquetipo, foco, rng, raca=None):
    lista, opcionais = implantes_da_escolha(arquetipo, foco, raca)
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


def _subir_pela_escolha(dados, ficha, implante_id, np, opcoes, graduacao_extra):
    """Troca o poder recém-instalado pela versão com as graduações extras da escolha, se couber no NP e se
    não mudar quem é o principal do arranjo. True se trocou."""
    extra = graduacao_extra or {}
    if implante_id not in extra.get("ids", []) or "graduacao_np" not in dados["poderes_do_genero"][implante_id]:
        return False
    normal = ficha["poderes"][implante_id]
    papeis_antes = poderes_mod.papeis_no_arranjo(ficha["poderes"])
    subido = poder_do_genero(dados, implante_id, np, mais=extra.get("mais", 1))
    if extra.get("motivo"):
        subido["descricao"] = (f"{subido['descricao']} {extra['motivo']}: "
                               f"{extra.get('mais', 1)} graduação acima do normal.").strip()
    ficha["poderes"][implante_id] = subido
    estourados, _ = _limites_estourados(dados, ficha, np, opcoes)
    if estourados or poderes_mod.papeis_no_arranjo(ficha["poderes"]) != papeis_antes:
        ficha["poderes"][implante_id] = normal
        return False
    return True


def _instalar_implantes(dados, ficha, ids, np, opcoes, teto_de_pontos=None, dinheiro=None, graduacao_extra=None):
    """Põe os poderes do gênero na ficha, um por um; os que estouram o NP (ou o teto de PP) ficam de fora.

    graduacao_extra: {"ids": [...], "mais": n, "motivo": "Escola do Grifo"} da escolha. Esses poderes entram n
    graduações acima; se assim estourarem um limite do NP, entram na graduação normal.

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
        if not estourados and _subir_pela_escolha(dados, ficha, implante_id, np, opcoes, graduacao_extra):
            custo = (poderes_mod.custo_total(ficha["poderes"]) or 0) - antes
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
