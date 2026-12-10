"""O que a página precisa para montar os campos do formulário de um gênero (usado pela página inicial)."""

from core import bestiario, formatter, medidas
from core.geracao import companheiros, generator, player

from core.web import DADOS_POR_GENERO, lista_de_generos


def opcoes_da_interface(DADOS):
    """O que a página precisa para montar os campos do formulário de um gênero."""
    config = DADOS["configuracoes"]
    return {
        "genero": DADOS["genero"],
        "generos": lista_de_generos(),
        "arquetipos": [{"id": a["id"], "nome": a["nome"], "descricao": a["descricao"],
                        "nps": generator.nps_disponiveis(DADOS, a), "tipos": _tipos_para_a_tela(DADOS, a)}
                       for a in DADOS["arquetipos"].values()],
        "estilos": [{"id": e["id"], "nome": e["nome"], "descricao": e["descricao"]}
                    for e in DADOS["estilos"].values()],
        "quantidade_padrao": config.get("quantidade_padrao", 4),
        "quantidade_maxima": config["quantidade_maxima"],
        "pdf_disponivel": DADOS["ficha_pdf"] is not None,
        "jogador": _opcoes_do_jogador(DADOS, config),
        "bestiario": {
            "generos": bestiario.generos(),
            "tipos": bestiario.tipos(),
            "papeis": bestiario.papeis(),
            "faixas_np": bestiario.faixas_np(),
            "chefes": bestiario.chefes(),
        },
    }


def _opcoes_do_jogador(DADOS, config):
    """Campos do passo a passo da ficha de jogador."""
    return {
        "arquetipos": [_arquetipo_do_jogador(DADOS, a) for a in DADOS["jogador"]["arquetipos"].values()],
        "catalogo": [_item_para_a_tela(DADOS, i) for i in player.catalogo_do_jogador(DADOS)],
        "itens_basicos": player.itens_basicos(DADOS),
        "quantidade_maxima": player.QUANTIDADE_MAXIMA,
        # "dinheiro": itens pagos em dólares; "pontos": itens pagos com a vantagem Equipamento.
        "equipamento_modo": config.get("equipamento", "dinheiro"),
        "moeda": config.get("moeda", "$"),
        "implantes_em_dinheiro": player.implantes_em_dinheiro(DADOS),
        "rotulo_poderes": config.get("rotulo_poderes", "Poderes"),
        "rotulo_arquetipo": config.get("rotulo_arquetipo", "Arquétipo"),
        "rotulo_foco": config.get("rotulo_foco", "Foco"),
        "implantes": [_implante_para_a_tela(DADOS, config, i) for i in player.implantes_do_jogador(DADOS)],
        "racas": [{"id": r["id"], "nome": r["nome"], "descricao": r["descricao"],
                   "tracos": player.tracos_da_raca(DADOS, r),
                   # Poderes compráveis da raça (as aptidões das espécies do Ben 10), somados aos da classe.
                   "implantes": r.get("implantes", {"essenciais": [], "opcionais": []}),
                   "complicacao": r.get("complicacao"),
                   "custo_por_np": {np: player.custo_da_raca(DADOS, r, np) for np in config["nps_jogador"]}}
                  for r in player.racas(DADOS)],
        "quiz_raca": DADOS["jogador"].get("quiz_raca"),
        "varinhas": DADOS["jogador"].get("varinhas"),
        "quadribol": DADOS["jogador"].get("quadribol"),
        "divindades": _divindades_para_a_tela(DADOS),
        # Animais à venda neste gênero (o passo "Companheiro"); vazio em gêneros que pagam com pontos.
        "companheiros": [] if player.equipamento_em_pontos(DADOS) else companheiros.disponiveis(DADOS),
        # Animais que podem ser Parceiro (custam PP, não dinheiro), com a graduação da vantagem.
        "parceiros": companheiros.parceiros(DADOS["genero"]["id"]),
        "vantagens": [{"nome": v["nome"], "tipo": v["tipo"], "efeito": v["efeito"], "faroeste": v["faroeste"]}
                      for v in player.vantagens_do_jogador(DADOS)],
        "nps": config["nps_jogador"],
        "np_padrao": config.get("np_padrao_jogador", config["nps_jogador"][0]),
        "riqueza": [{"id": r["id"], "nome": r["nome"], "descricao": r["descricao"], "dinheiro": r["dinheiro"],
                     "beneficio": r["beneficio"], "ajuste_de_pontos": r["ajuste_de_pontos"]}
                    for r in DADOS["jogador"]["riqueza"]],
        "motivacoes": DADOS["complicacoes"]["motivacoes"],
        "complicacoes": DADOS["complicacoes"]["complicacoes"],
    }


def _arquetipo_do_jogador(DADOS, a):
    return {"id": a["id"], "nome": a["nome"], "conceito": a["conceito"],
            "focos": [{**_foco_para_a_tela(DADOS, a, f), "rotulo_variante": f.get("rotulo_variante", "Variante"),
                       # Variantes (ex.: as escolas do bruxo) já aplicadas sobre o foco.
                       "variantes": [{**_foco_para_a_tela(DADOS, a, player.foco_com_variante(a, f, v)),
                                      "id": v["id"], "nome_curto": v["nome"],
                                      "descricao_curta": v["descricao"]}
                                     for v in f.get("variantes", [])]}
                      for f in a["focos"]],
            "sugestoes": a["sugestoes"],
            "vantagens_essenciais": a["vantagens_essenciais"],
            "vantagens_opcionais": a["vantagens_opcionais"],
            "armas": a["armas"], "itens": a["itens"],
            "implantes": a.get("implantes", {"essenciais": [], "opcionais": []})}


def _implante_para_a_tela(DADOS, config, i):
    return {"id": i["id"], "nome": i["nome"], "descricao": i.get("descricao", ""),
            "categoria": i.get("categoria", ""), "custo": i["poder"]["custo_informado"],
            # Poderes que acompanham o NP mudam de graduação e de custo com ele.
            "por_np": {np: _poder_no_np(DADOS, i["id"], np) for np in config["nps_jogador"]},
            "arranjo": i.get("arranjo"),
            "preco": i.get("preco"), "preco_estimado": bool(i.get("preco_estimado")),
            "estatistica": i["poder"]["nome"]}


def _foco_para_a_tela(DADOS, arquetipo, foco):
    return {"id": foco["id"], "nome": foco["nome"], "descricao": foco["descricao"],
            "np_minimo": player.np_minimo(DADOS, arquetipo, foco),
            "vantagens": foco.get("vantagens", []), "armas": foco.get("armas", []),
            "itens": foco.get("itens", []), "implantes": foco.get("implantes", []),
            "implantes_da_escolha": player.implantes_da_escolha(arquetipo, foco),
            "substitui": foco.get("substitui", {}), "falhas": foco.get("falhas", [])}


def _divindades_para_a_tela(DADOS):
    """Panteões e divindades para os campos da classe (None nos gêneros sem divindades.json)."""
    info = DADOS.get("divindades")
    if not info:
        return None
    equipamentos = DADOS["equipamentos"]

    def divindade(d):
        return {"id": d["id"], "nome": d["nome"], "titulo": d["titulo"], "dominios": d["dominios"],
                "arma": d["arma"], "arma_nome": equipamentos[d["arma"]]["nome"], "simbolo": d["simbolo"],
                "pericias": [p.split(":", 1)[1] for p in d["prioridades"]],
                "dogma": d["dogma"]}
    return {"obrigatoria_para": info["obrigatoria_para"], "classe_dos_dominios": info["classe_dos_dominios"],
            "panteoes": [{"id": p["id"], "nome": p["nome"], "descricao": p["descricao"],
                          "divindades": [divindade(info["por_id"][i]) for i in p["divindades"]]}
                         for p in info["panteoes"]]}


def _tipos_para_a_tela(DADOS, arquetipo):
    """Tipos (módulos principais) do arquétipo de NPC, com os NPs em que cada um pode aparecer."""
    tipos = {}
    for np in generator.nps_disponiveis(DADOS, arquetipo):
        for mod in generator.tipos_do_arquetipo(DADOS, arquetipo["id"], np):
            tipos.setdefault(mod["id"], {"id": mod["id"], "nome": mod["nome"], "descricao": mod["descricao"],
                                         "nps": []})["nps"].append(np)
    return list(tipos.values())


def _poder_no_np(DADOS, implante_id, np):
    poder = player.poder_do_genero(DADOS, implante_id, np)
    return {"custo": poder["custo_informado"], "estatistica": poder["nome"]}


def _nome_no_kit(item_id, quantidade):
    for dados in DADOS_POR_GENERO.values():
        if item_id in dados["equipamentos"]:
            nome = dados["equipamentos"][item_id]["nome"]
            return f"{nome} ×{quantidade}" if quantidade > 1 else nome
    return item_id


def _resumo_do_item(DADOS, item):
    """Uma linha com o que o item faz: ataque, proteção, conteúdo do kit ou Velocidade, e o peso."""
    ataque = item.get("ataque")
    resumo = ""
    if ataque:
        efeito = ataque.get("efeito_nome", "Dano")
        if ataque["tipo"] == "area":
            resumo = f"{efeito} {ataque['efeito']} em área"
        else:
            forca = " + For" if ataque.get("soma_forca") else ""
            resumo = f"{efeito} {ataque['efeito']}{forca} · {ataque['pericia'].split(': ')[1]}"
        if item.get("classe"):
            resumo = f"{item['classe']} · {resumo}"
    elif item.get("protecao"):
        resumo = f"+{item['protecao']} Resistência"
    elif item.get("kit"):
        nomes = [_nome_no_kit(item_id, quantidade) for item_id, quantidade in player.conteudo_do_kit(item)]
        resumo = "Contém: " + ", ".join(nomes)
    if item.get("velocidade") is not None:
        resumo = f"Velocidade {item['velocidade']} ({medidas.km_por_hora(item['velocidade']):g} km/h)"
    kg = player.peso_do_item(DADOS, item)
    if kg:
        # Peso e graduação de massa (Tabela de Medidas), nos gêneros que pesam o equipamento.
        estimado = ", estimado" if item.get("peso_estimado") else ""
        massa = f"{formatter.peso(kg)} (massa {medidas.graduacao_de_massa(kg)}{estimado})"
        resumo = f"{resumo} · {massa}" if resumo else massa
    return resumo


def _item_para_a_tela(DADOS, item):
    """Resumo de um item do catálogo para a lista de compras da ficha de jogador."""
    return {"id": item["id"], "nome": item["nome"], "categoria": item["categoria"], "preco": item.get("preco"),
            "custo": item.get("custo"), "preco_estimado": bool(item.get("preco_estimado")),
            "categoria_de_preco": item.get("categoria_de_preco", ""),
            "resumo": _resumo_do_item(DADOS, item), "notas": item.get("notas", ""),
            "descricao": item.get("descricao", ""),
            "municao": item.get("municao"), "quantidade": player.tem_quantidade(item)}
