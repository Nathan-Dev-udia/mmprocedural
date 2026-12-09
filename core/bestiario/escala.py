"""Escala de NP e montagem de ficha do Bestiário."""

import copy
import re

from core import rules
from core.bestiario.catalogo import (
    _texto_de,
    carregar,
    texto_da_sanidade,
    texto_das_pericias,
    url_da_imagem,
)

NP_MINIMO, NP_MAXIMO = 1, 20

# Habilidades que acompanham o NP: combate, defesas ativas, Resistência e Vontade. Intelecto e Presença ficam.
HABILIDADES_QUE_ESCALAM = ("For", "Vig", "Agi", "Des", "Lut", "Pro")
DEFESAS_QUE_ESCALAM = ("Esquiva", "Aparar", "Fortitude", "Vontade", "Resistencia", "Resistência")
# Graduações de efeito que entram nos limites do NP (ataque + efeito, área até o NP) e as CDs escritas no texto.
_EFEITO = re.compile(r"\b(Dano|Aflição|Enfraquecer \w+|Anular|CD|DC) (\d+)")
_PROTECAO = re.compile(r"\bProteção (\d+)")


def _sem_vigor(habilidades):
    """Mortos-vivos e construtos: Vigor ausente (null, ou -5 nas fichas antigas)."""
    return habilidades.get("Vig") in (None, -5)


def _mudar_graduacoes(texto, delta):
    return _EFEITO.sub(lambda m: f"{m.group(1)} {max(1, int(m.group(2)) + delta)}", texto)


def _caber_nos_limites(f, np):
    """Na descida, os pisos (defesa 0, bônus 1, dano 1) podem deixar uma soma acima de 2 × NP: tira a sobra.

    Ex.: o Shoggoth (NP 9, Esquiva 4, Resistência 14) no NP 3 ficaria com Esquiva 0 e Resistência 8. A sobra sai
    da Resistência (e, se não bastar, da defesa ativa); em Fortitude + Vontade, da maior; no ataque, do dano.
    """
    teto = 2 * np
    defesas = f.get("defesas", {})
    chave_res = "Resistencia" if "Resistencia" in defesas else "Resistência"
    numero = lambda nome: defesas.get(nome) if isinstance(defesas.get(nome), int) else None

    for ativa in ("Esquiva", "Aparar"):
        if numero(ativa) is None or numero(chave_res) is None:
            continue
        sobra = numero(ativa) + numero(chave_res) - teto
        if sobra > 0:
            tirar = min(sobra, numero(chave_res))
            defesas[chave_res] -= tirar
            defesas[ativa] = max(0, numero(ativa) - (sobra - tirar))

    fort, von = numero("Fortitude"), numero("Vontade")
    if fort is not None and von is not None and fort + von > teto:
        sobra = fort + von - teto
        maior = "Fortitude" if fort >= von else "Vontade"
        defesas[maior] = max(0, defesas[maior] - sobra)
        if defesas["Fortitude"] + defesas["Vontade"] > teto:
            menor = "Vontade" if maior == "Fortitude" else "Fortitude"
            defesas[menor] = max(0, teto - defesas[maior])

    for ataque in f.get("ataques", []):
        bonus, dano = ataque.get("bonus"), ataque.get("dano")
        if not (isinstance(bonus, int) and isinstance(dano, int)):
            continue
        if bonus:
            sobra = bonus + dano - teto
            if sobra > 0:
                novo_dano = max(1, dano - sobra)
                ataque["dano"] = novo_dano
                ataque["bonus"] = max(1, teto - novo_dano)
        elif dano > np:
            ataque["dano"] = np


def no_np(dados, np):
    """Cópia da criatura levada a outro NP, sem mexer no arquivo.

    Cada NP a mais (ou a menos) vale +1 (–1) em Força, Vigor, Agilidade, Destreza, Luta e Prontidão, nas defesas,
    nos bônus de ataque e nas graduações de Dano, Aflição, Enfraquecer e Anular (e nas CDs do texto). Assim os
    limites do NP (ataque + efeito, defesa + Resistência, Fortitude + Vontade: 2 × NP) andam junto com ele.
    Sem Vigor, a Resistência vem da Proteção, que sobe no lugar dele. As perícias guardam as graduações; o total
    acompanha a habilidade.
    """
    padrao = dados.get("nivel_poder", 1)
    np = max(NP_MINIMO, min(int(np), NP_MAXIMO))
    delta = np - padrao
    escalada = copy.deepcopy(dados)
    if delta == 0:
        return escalada
    f = escalada.setdefault("ficha", {})
    hab = f.setdefault("habilidades", {})
    sem_vigor = _sem_vigor(hab)

    for sigla in HABILIDADES_QUE_ESCALAM:
        valor = hab.get(sigla)
        if not isinstance(valor, int) or valor == -5:
            continue  # habilidade ausente continua ausente
        # Não desce a –5: nas fichas, –5 marca a habilidade ausente.
        hab[sigla] = max(rules.HABILIDADE_MINIMA + 1, valor + delta)

    defesas = f.setdefault("defesas", {})
    for nome in DEFESAS_QUE_ESCALAM:
        valor = defesas.get(nome)
        if not isinstance(valor, int) or (nome == "Fortitude" and sem_vigor):
            continue  # "Imune", ou a Fortitude de quem não tem Vigor
        defesas[nome] = max(0, valor + delta)

    for ataque in f.get("ataques", []):
        if isinstance(ataque.get("bonus"), int) and ataque["bonus"]:
            # Bônus 0 marca o efeito de área: um ataque com teste nunca desce a 0.
            ataque["bonus"] = max(1, ataque["bonus"] + delta)
        if isinstance(ataque.get("dano"), int) and ataque["dano"]:
            ataque["dano"] = max(1, ataque["dano"] + delta)
        if ataque.get("descricao"):
            ataque["descricao"] = _mudar_graduacoes(ataque["descricao"], delta)

    protecao_ajustada = not sem_vigor
    for poder in f.get("poderes", []):
        chave = "construcao" if "construcao" in poder else "efeito"
        texto = _mudar_graduacoes(poder.get(chave, ""), delta)
        if not protecao_ajustada and _PROTECAO.search(texto):
            texto = _PROTECAO.sub(lambda m: f"Proteção {max(0, int(m.group(1)) + delta)}", texto, count=1)
            protecao_ajustada = True
        poder[chave] = texto

    if delta < 0:
        _caber_nos_limites(f, np)

    escalada["nivel_poder"] = np
    escalada["np_padrao"] = padrao
    escalada["aviso_de_escala"] = (
        f"Ficha levada do NP {padrao} (padrão) ao NP {np} pelo gerador: {delta:+d} em Força, Vigor, Agilidade, "
        f"Destreza, Luta e Prontidão, nas defesas, nos ataques e nas graduações dos efeitos. "
        f"As perícias guardam as graduações.")
    return escalada


def ficha(criatura_id, np=None):
    """Retorna os dados completos e seções formatadas de uma criatura para a interface (no NP pedido)."""
    dados, resumo = carregar(criatura_id, np)
    if dados is None:
        return None
    f = dados.get("ficha", {})

    ataques = []
    for a in f.get("ataques", []):
        nome = a.get("nome", "Ataque")
        bonus = a.get("bonus", 0)
        dano = a.get("dano", 0)
        crit = a.get("critico", 20)
        desc = a.get("descricao", "")
        extra_crit = f", Crítico {crit}-20" if crit and crit < 20 else ""
        extra_desc = f" ({desc})" if desc else ""
        sinal = f"{bonus:+d}" if isinstance(bonus, int) else str(bonus)
        ataques.append(f"{nome} {sinal}, Dano {dano}{extra_crit}{extra_desc}")

    poderes = []
    for p in f.get("poderes", []):
        nome = p.get("nome", "")
        cons = p.get("construcao", p.get("efeito", ""))
        poderes.append(f"{nome}: {cons}" if nome and cons else (nome or cons))

    secoes = [
        {"titulo": "Defesas", "itens": [_texto_de(f.get("defesas", {}))]},
        {"titulo": "Ataques", "itens": ataques or ["Nenhum ataque registrado."]},
    ]

    if poderes:
        secoes.append({"titulo": "Poderes & Traços Especiais", "itens": poderes})

    pericias = texto_das_pericias(f)
    if pericias:
        secoes.append({"titulo": "Perícias", "itens": pericias})

    vantagens = f.get("vantagens", [])
    if vantagens:
        secoes.append({"titulo": "Vantagens", "itens": vantagens})

    if dados.get("sanidade"):
        secoes.append({"titulo": "Sanidade", "itens": [texto_da_sanidade(dados["sanidade"])]})

    if dados.get("complicacoes"):
        secoes.append({"titulo": "Complicações", "itens": dados["complicacoes"]})

    equipamento = f.get("equipamento", [])
    if equipamento:
        secoes.append({"titulo": "Equipamento", "itens": equipamento})

    if dados.get("tatica"):
        secoes.append({"titulo": "Táticas de Combate", "itens": [dados["tatica"]]})

    # Lista de variantes com marcador 'atual'
    variantes = [
        {**v, "atual": bool(v["id"] == criatura_id)}
        for v in resumo.get("variantes", [])
    ]

    return {
        "id": criatura_id,
        "genero": resumo["genero"],
        "genero_nome": resumo["genero_nome"],
        "familia": resumo["familia"],
        "variante": resumo["variante"],
        "variantes": variantes,
        "total_variantes": len(variantes),
        "nome": dados.get("nome", resumo["nome"]),
        "tipo": dados.get("tipo", resumo["tipo"]),
        "subtipo": dados.get("subtipo", resumo["subtipo"]),
        "papel": dados.get("papel", resumo["papel"]),
        "chefe": resumo["chefe"],
        "tamanho": dados.get("tamanho", resumo["tamanho"]),
        "np": dados.get("nivel_poder", resumo["np"]),
        "np_padrao": resumo["np"],
        "aviso_de_escala": dados.get("aviso_de_escala", ""),
        "ambientes": dados.get("ambientes", resumo["ambientes"]),
        "descricao": dados.get("descricao", resumo["descricao"]),
        "tatica": dados.get("tatica", ""),
        "sanidade": dados.get("sanidade", ""),
        "habilidades": f.get("habilidades", {}),
        "pericias": pericias,
        "defesas": f.get("defesas", {}),
        "secoes": secoes,
        "fonte": dados.get("fonte", "Guia do Mestre de Jogo / D&D 5e"),
        "imagem": resumo.get("imagem") or url_da_imagem(criatura_id, dados),
    }
