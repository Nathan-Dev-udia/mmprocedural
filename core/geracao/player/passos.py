"""Passos de distribuição de pontos e opções específicas do PJ (varinha, quadribol)."""

from core import escalar
from core import rules
from core import validator
from core.geracao.player.catalogo import PERICIAS_DE_RESERVA

# Parte dos PP (sem contar poderes) que as perícias podem levar. Os arquétipos do livro básico gastam ~20%
# (de 13% no Guerreiro a 32% no Mestre de Armas); personagens sem superpoderes vivem mais de perícia.
PARTE_DAS_PERICIAS = 0.30

# Habilidades que recebem a sobra do orçamento, na ordem de preferência (Força por último: só ajuda quem bate).
HABILIDADES_DE_RESERVA = ["Vig", "Agi", "Pro", "Des", "Lut", "Int", "Pre", "For"]


def _pericias_das_armas(dados, ficha):
    """Perícias de ataque que o personagem treina: as dos poderes, se ele ataca com poderes (um mago treina a
    magia, não o bordão que carrega); senão, as das armas que ele de fato carrega (não adianta treinar fuzil
    sem fuzil)."""
    def pericias(ataques):
        return list(dict.fromkeys(a["pericia"] for a in ataques if a and a.get("pericia")))
    dos_poderes = pericias(p.get("ataque") for p in ficha["poderes"].values())
    return dos_poderes or pericias(dados["equipamentos"][i].get("ataque") for i in ficha["equipamento"])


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
