"""Seções base do apêndice (arquétipos, raças, poderes, equipamento, medidas, dinheiro e complicações)."""

from core import formatter
from core import medidas
from core import rules
from core.geracao import player


def _celula(texto):
    return str(texto).replace("|", "/").replace("\n", " ")


def _tabela_md(cabecalho, linhas):
    saida = ["| " + " | ".join(cabecalho) + " |", "|" + "----|" * len(cabecalho)]
    saida += ["| " + " | ".join(_celula(c) for c in linha) + " |" for linha in linhas]
    return "\n".join(saida) + "\n"


def _nomes(dados, ids, campo="equipamentos"):
    return ", ".join(dados[campo][i]["nome"] for i in ids if i in dados[campo]) or "—"


def _resumo_do_item(dados, item):
    ataque = item.get("ataque")
    partes = []
    if ataque:
        efeito = ataque.get("efeito_nome", "Dano")
        if ataque["tipo"] == "area":
            partes.append(f"{efeito} {ataque['efeito']} em área")
        else:
            forca = " + For" if ataque.get("soma_forca") else ""
            alcance = " à distância" if ataque["tipo"] == "distancia" else ""
            partes.append(f"{efeito} {ataque['efeito']}{forca}{alcance}")
        if ataque.get("critico", 20) < 20:
            partes.append(f"crítico {ataque['critico']}–20")
        if ataque.get("qualidades"):
            partes.append(", ".join(ataque["qualidades"]))
    if item.get("protecao"):
        partes.append(f"Proteção {item['protecao']}" + (f" (só {item['limitada_a']})" if item.get("limitada_a") else ""))
    if item.get("defesas_ativas"):
        partes.append(f"+{item['defesas_ativas']} em Esquiva e Aparar")
    if item.get("kit"):
        conteudo = []
        for item_id, quantidade in player.conteudo_do_kit(item):
            nome = dados["equipamentos"][item_id]["nome"]
            conteudo.append(f"{nome} ×{quantidade}" if quantidade > 1 else nome)
        partes.append("Contém: " + ", ".join(conteudo))
    if item.get("notas"):
        partes.append(item["notas"])
    if not partes and item.get("descricao"):
        partes.append(item["descricao"])
    return "; ".join(partes) or "—"


def _preco(dados, valor):
    return "a combinar" if valor is None else formatter.dolares(valor, player.moeda(dados))


def _preco_fantasia(valor):
    if valor is None:
        return "a combinar"
    centavos = round(valor * 100)
    if centavos % 100 == 0:
        return f"{centavos // 100} po"
    if centavos % 10 == 0:
        return f"{centavos // 10} pp"
    return f"{centavos} pc"


def _entre_parenteses(fonte):
    """O que vem entre parênteses no começo da fonte: "Manual dos Mecanismos Lite, armaduras (couro); preço..."."""
    inicio = fonte.find("(")
    if inicio < 0 or ";" in fonte[:inicio]:
        return ""
    profundidade = 0
    for fim in range(inicio, len(fonte)):
        profundidade += {"(": 1, ")": -1}.get(fonte[fim], 0)
        if profundidade == 0:
            return fonte[inicio + 1:fim]
    return ""


def _equivalente_no_manual(item):
    categoria = item.get("categoria")
    item_id = item.get("id")
    if categoria == "Armadura":
        modelo = _entre_parenteses(item.get("fonte", ""))
        return f"{modelo[:1].upper()}{modelo[1:]} (Proteção {item['protecao']})" if modelo else \
            f"Proteção {item['protecao']}"
    if categoria == "Escudo":
        return {
            1: "Escudo pequeno (+1 em Esquiva e Aparar)",
            2: "Escudo médio (+2 em Esquiva e Aparar)",
            3: "Escudo grande (+3 em Esquiva e Aparar)",
        }.get(item.get("defesas_ativas"), "Escudo; equivalência de gênero")
    if categoria == "Montaria" and item_id in {"ponei", "cavalo_montaria", "cavalo_guerra"}:
        return "Montaria tratada como NPC, não como equipamento"
    if item.get("kit"):
        return "Pacote de equipamento; os itens internos mantêm suas estatísticas"
    if item_id == "espada_prata":
        return "Espada (prateada; usa a estatística de espada)"
    fonte = item.get("fonte", "")
    inicio = fonte.find("cap. 7 (")
    if inicio >= 0:
        fim = fonte.find(")", inicio)
        if fim > inicio:
            return fonte[inicio + len("cap. 7 ("):fim].capitalize()
    return "Característica de equipamento (1 graduação, 1 ponto)"


NOMES_DAS_HABILIDADES = {"For": "Força", "Vig": "Vigor", "Agi": "Agilidade", "Des": "Destreza", "Lut": "Luta",
                         "Int": "Intelecto", "Pro": "Prontidão", "Pre": "Presença"}
# Como o apêndice chama os campos que uma subclasse troca da classe.
ROTULOS_DO_QUE_TROCA = {"conceito": "conceito", "vantagens_essenciais": "vantagens essenciais",
                        "vantagens_opcionais": "vantagens opcionais", "prioridades": "prioridades", "armas": "armas",
                        "itens": "itens", "implantes": "magias", "sugestoes": "sugestões"}


def _habilidades(arquetipo, foco=None):
    """"Força, Vigor e Luta; a sobra vai para Agilidade e Presença": as habilidades que o gerador sobe."""
    prioridades = (foco or {}).get("prioridades", []) + arquetipo["prioridades"]
    principais = list(dict.fromkeys(NOMES_DAS_HABILIDADES[p.split(":", 1)[1]] for p in prioridades
                                    if p.startswith("habilidade:")))
    reserva = [NOMES_DAS_HABILIDADES[h] for h in arquetipo.get("habilidades_de_reserva", [])
               if NOMES_DAS_HABILIDADES[h] not in principais]

    def lista(nomes):
        return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]

    texto = lista(principais) if principais else "—"
    if reserva:
        texto += f"; a sobra vai para {lista(reserva)}"
    return texto


def _plural(palavra):
    return palavra[:-2] + "ões" if palavra.endswith("ão") else palavra + "s"


def _secao_arquetipos_resumo(dados):
    config = dados["configuracoes"]
    rotulo, rotulo_foco = config.get("rotulo_arquetipo", "Arquétipo"), config.get("rotulo_foco", "Foco")
    linhas = []
    for arq in dados["jogador"]["arquetipos"].values():
        focos = ", ".join(f["nome"] for f in arq["focos"])
        linhas.append([arq["nome"], arq["conceito"], _habilidades(arq), focos])
    return (f"## {_plural(rotulo)} e {_plural(rotulo_foco.lower())}\n\n"
            "*O detalhamento completo de cada classe, subclasse e variante está no **Livro das Classes e Subclasses**.*\n\n"
            + _tabela_md([rotulo, "Conceito", "Habilidades", _plural(rotulo_foco)], linhas))


def _secao_arquetipos(dados):
    from features.materiais.livros.secoes_extras import _np_minimo

    config = dados["configuracoes"]
    rotulo, rotulo_foco = config.get("rotulo_arquetipo", "Arquétipo"), config.get("rotulo_foco", "Foco")
    rotulo_poderes = config.get("rotulo_poderes", "Poderes")
    md = [f"## {_plural(rotulo)} e {_plural(rotulo_foco.lower())}\n"]
    for arq in dados["jogador"]["arquetipos"].values():
        md.append(f"### {arq['nome']}\n")
        md.append(f"*{arq['conceito']}*\n")
        md.append(f"- **Habilidades:** {_habilidades(arq)}")
        md.append(f"- **Vantagens essenciais:** {', '.join(arq['vantagens_essenciais']) or '—'}")
        md.append(f"- **Vantagens opcionais:** {', '.join(arq['vantagens_opcionais']) or '—'}")
        md.append(f"- **Armas:** {_nomes(dados, arq['armas'].get('principais', []))}; "
                  f"secundárias: {_nomes(dados, arq['armas'].get('secundarias', []))}")
        md.append(f"- **Itens essenciais:** {_nomes(dados, arq['itens'].get('essenciais', []))}")
        if arq.get("implantes", {}).get("essenciais") or arq.get("implantes", {}).get("opcionais"):
            md.append(f"- **{rotulo_poderes} essenciais:** "
                      f"{_nomes(dados, arq['implantes'].get('essenciais', []), 'poderes_do_genero')}; "
                      f"opcionais: {_nomes(dados, arq['implantes'].get('opcionais', []), 'poderes_do_genero')}")
        md.append("")
        linhas = []
        for foco in arq["focos"]:
            essenciais, _ = player.implantes_da_escolha(arq, foco)
            extras = []
            minimo = _np_minimo(dados, arq, foco)
            if minimo:
                extras.append(f"NP mínimo {minimo}")
            if foco.get("vantagens"):
                extras.append("vantagens: " + ", ".join(foco["vantagens"]))
            if foco.get("implantes"):
                extras.append(rotulo_poderes.lower() + ": " + _nomes(dados, foco["implantes"], "poderes_do_genero"))
            if foco.get("armas") or foco.get("itens"):
                extras.append("itens: " + _nomes(dados, foco.get("armas", []) + foco.get("itens", [])))
            trocados = [ROTULOS_DO_QUE_TROCA[c] for c in sorted(foco.get("substitui", {})) if c in ROTULOS_DO_QUE_TROCA]
            if "implantes" in foco.get("substitui", {}):
                extras.append(f"troca da {rotulo.lower()}: " + ", ".join(trocados)
                              + f" ({rotulo_poderes.lower()}: {_nomes(dados, essenciais, 'poderes_do_genero')})")
            elif trocados:
                extras.append(f"troca da {rotulo.lower()}: " + ", ".join(trocados))
            if ({"prioridades", "habilidades_de_reserva"} & set(foco.get("substitui", {}))
                    or any(p.startswith("habilidade:") for p in foco.get("prioridades", []))):
                extras.append("habilidades: " + _habilidades(player.arquetipo_com_foco(arq, foco), foco))
            for falha in foco.get("falhas", []):
                extras.append(f"falha: {falha['nome']} ({falha['custo']} PP no arranjo {falha['arranjo']})")
            linhas.append([foco["nome"], foco["descricao"], "; ".join(extras) or "—"])
            # Variantes do foco (ex.: as escolas do bruxo), cada uma na linha logo abaixo.
            for variante in foco.get("variantes", []):
                extras = []
                if variante.get("vantagens"):
                    extras.append("vantagens: " + ", ".join(variante["vantagens"]))
                if variante.get("implantes"):
                    extras.append(rotulo_poderes.lower() + ": "
                                  + _nomes(dados, variante["implantes"], "poderes_do_genero"))
                armas = variante.get("substitui", {}).get("armas", {}).get("principais", [])
                if variante.get("armas") or variante.get("itens") or armas:
                    extras.append("itens: " + _nomes(dados, armas + variante.get("armas", []) + variante.get("itens", [])))
                linhas.append([f"{foco['nome']}: {variante['nome']}", variante["descricao"], "; ".join(extras) or "—"])
        md.append(_tabela_md([rotulo_foco, "Descrição", "O que acrescenta"], linhas))
    return "\n".join(md)


def _secao_racas(dados):
    racas = player.racas(dados)
    if not racas:
        return ""
    np = dados["configuracoes"].get("np_padrao_jogador", 6)
    linhas = [[r["nome"], r["descricao"], "; ".join(player.tracos_da_raca(dados, r)) or "nenhum",
               f"{player.custo_da_raca(dados, r, np)} PP"] for r in racas]
    return (f"## Raças\n\nOs traços raciais custam PP do orçamento. Custo no NP {np}:\n\n"
            + _tabela_md(["Raça", "Descrição", "Traços", "Custo"], linhas))


def _secao_poderes(dados):
    poderes = [p for p in dados.get("poderes_do_genero", {}).values() if not p.get("so_racial")]
    if not poderes:
        return ""
    config = dados["configuracoes"]
    np = config.get("np_padrao_jogador", 6)
    em_dinheiro = player.implantes_em_dinheiro(dados)
    linhas = []
    for item in sorted(poderes, key=lambda p: (p.get("arranjo") or "~", p["nome"])):
        poder = player.poder_do_genero(dados, item["id"], np)
        linha = [item["nome"], poder["nome"], f"{poder['custo_informado']} PP", item.get("arranjo") or "—",
                 "acompanha o NP" if "graduacao_np" in item else "fixa"]
        if em_dinheiro:
            linha.append(_preco(dados, item.get("preco")))
        linhas.append(linha)
    cabecalho = ["Nome", "Estatística", f"Custo (NP {np})", "Arranjo", "Graduação"]
    if em_dinheiro:
        cabecalho.append("Preço")
    texto = (f"## {config.get('rotulo_poderes', 'Poderes')}\n\nNum arranjo, só o efeito mais caro paga o custo cheio; "
             "cada outro custa 1 PP. Os que acompanham o NP mudam de graduação e de custo com ele.\n\n")
    return texto + _tabela_md(cabecalho, linhas)


def _peso_e_velocidade(dados, item):
    """"1,5 kg (massa –4)", "desprezível" ou, numa montaria, "Velocidade 4 (60 km/h), carga 220 kg"."""
    if item.get("carga"):
        return (f"Velocidade {item['velocidade']} ({medidas.km_por_hora(item['velocidade']):g} km/h), "
                f"carga {item['carga']} kg")
    kg = player.peso_do_item(dados, item)
    texto = formatter.peso(kg)
    if kg:
        texto += f" (massa {medidas.graduacao_de_massa(kg)}{', estimado' if item.get('peso_estimado') else ''})"
    if item.get("velocidade") is not None:
        texto += f"; Velocidade {item['velocidade']} ({medidas.km_por_hora(item['velocidade']):g} km/h)"
    return texto


def _secao_medidas():
    linhas = [[str(g), m["massa"], m["tempo"], m["distancia"], m["volume"]]
              for g, m in medidas.tabela().items() if g <= 20]
    return ("## Tabela de Medidas\n\nDo livro básico de M&M. Um valor pertence à menor graduação que o "
            "alcança: um objeto de 1,5 kg tem massa –4 (2 kg). Abaixo de –5, cada graduação divide a anterior pela "
            "metade (–6 = 500 g, –7 = 250 g). **Distância = Tempo + Velocidade:** em uma hora (tempo 9), um cavalo "
            "com Velocidade 4 anda 60 km. **Arremesso = Força – Massa:** com Força 3, uma carga de 27,5 kg "
            "(massa 0) voa 60 m.\n\n" + _tabela_md(["Graduação", "Massa", "Tempo", "Distância", "Volume"], linhas))


def _secao_equipamento(dados):
    catalogo = player.catalogo_do_jogador(dados)
    if dados["genero"]["id"] == "fantasia":
        armas = [item for item in catalogo
                 if item.get("categoria") in ("Arma branca", "Arma à distância")]
        itens = [item for item in catalogo if item not in armas]
        md = ["## Equipamento\n",
              "Os preços estão em peças de ouro, prata ou cobre (10 pp = 1 po; 10 pc = 1 pp). "
              "A equivalência indica o item mais próximo "
              "do *Manual dos Mecanismos Lite*; quando não há um modelo próprio, o equipamento comum usa "
              "uma Característica de 1 graduação (1 ponto). O peso vem do Livro do Jogador (D&D 5e), com a "
              "graduação de massa da Tabela de Medidas (no fim deste apêndice); \"desprezível\" é o que o livro "
              "nem pesa.\n",
              "### Armas\n"]
        md.append("As armas seguem o *Gadget Guide: Archaic Weapons*: o Dano vem do dado do Livro do Jogador "
                  "(d4 → 1, d6 → 2, d8 → 3, d10, d12 ou 2d6 → 4), o tipo de dano vira descritor e cada família de "
                  "arma tem as suas qualidades (veja **Qualidades das armas**, logo abaixo).\n")
        linhas_armas = [[item["nome"], _resumo_do_item(dados, item), item["ataque"].get("descritor", "—"),
                         _preco_fantasia(item.get("preco")), _peso_e_velocidade(dados, item)] for item in armas]
        md.append(_tabela_md(["Arma", "Efeito", "Tipo de dano", "Preço", "Peso"], linhas_armas))
        md.append("\n### Qualidades das armas\n")
        md.append(_tabela_md(["Qualidade", "O que faz"],
                             [[nome, texto] for nome, texto in rules.QUALIDADES_DE_ARMA.items()]))
        md.append("\n### Itens\n")
        linhas_itens = [[item["nome"], _preco_fantasia(item.get("preco")), _peso_e_velocidade(dados, item),
                         _equivalente_no_manual(item)] for item in itens]
        md.append(_tabela_md(["Item", "Preço", "Peso / Velocidade", "Equivalente no Manual dos Mecanismos"],
                             linhas_itens))
        md.append("\n" + _secao_medidas())
        return "\n".join(md)

    por_categoria = {}
    for item in catalogo:
        por_categoria.setdefault(item["categoria"], []).append(item)
    md = ["## Equipamento\n"]
    if dados["configuracoes"].get("itens_basicos"):
        md.append("Todo personagem leva: " + _nomes(dados, dados["configuracoes"]["itens_basicos"]) + ".\n")
    # Peso e Velocidade só nos gêneros que pesam os itens (o faroeste; o cyberpunk não).
    com_peso = any(player.peso_do_item(dados, i) is not None for i in catalogo)
    for categoria in sorted(por_categoria):
        md.append(f"### {categoria}\n")
        linhas = [[i["nome"], _resumo_do_item(dados, i), _preco(dados, i.get("preco"))]
                  + ([_peso_e_velocidade(dados, i)] if com_peso else [])
                  for i in sorted(por_categoria[categoria], key=lambda i: (i.get("preco") or 0, i["nome"]))]
        md.append(_tabela_md(["Item", "Efeito", "Preço"] + (["Peso / Velocidade"] if com_peso else []), linhas))
    if com_peso:
        md.append("\n" + _secao_medidas())
    return "\n".join(md)


def _secao_dinheiro(dados):
    linhas = [[r["nome"], _preco(dados, r["dinheiro"]),
               f"{r['beneficio']} PP" if r["beneficio"] else ("+1 PP" if r["ajuste_de_pontos"] else "—"),
               r["descricao"]] for r in dados["jogador"]["riqueza"]]
    return "## Condição financeira e dinheiro inicial\n\n" + _tabela_md(["Condição", "Dinheiro", "Custo", "Notas"], linhas)


def _secao_complicacoes(dados):
    comp = dados["complicacoes"]
    return ("## Motivações e complicações\n\n### Motivações\n\n"
            + _tabela_md(["Motivação", "Exemplo"], [[m["nome"], m["exemplo"]] for m in comp["motivacoes"]])
            + "\n### Complicações\n\n"
            + _tabela_md(["Complicação", "Exemplo"], [[c["nome"], c["exemplo"]] for c in comp["complicacoes"]]))
