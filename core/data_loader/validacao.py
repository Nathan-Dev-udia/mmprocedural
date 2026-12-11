"""Validação e indexação dos arquivos JSON de dados."""

from core import poderes as poderes_mod
from core import rules

STATUS_DADOS = {"validado", "ilustrativo", "pendente", "conceitual"}
PAPEIS = {"principal", "extra", "ambos"}
MODOS_DE_ESTILO = {"uniforme", "preferencia", "tematico"}
TIPOS_DE_ATAQUE = {"corpo", "distancia", "area", "percepcao"}
SECOES_ADICIONA = {"habilidades", "defesas_compradas", "pericias", "vantagens", "equipamento", "poderes"}
SECOES_SUBSTITUI = {"equipamento", "poderes"}
SECOES_REMOVE = {"pericias", "vantagens", "equipamento", "poderes"}
CAMPOS_DA_DIVINDADE = ("id", "nome", "titulo", "dominios", "arma", "prioridades", "simbolo", "dogma")


def _indexar(lista, nome_arquivo, campos_obrigatorios, erros):
    """Transforma a lista em {id: item}, conferindo campos obrigatórios e IDs repetidos."""
    indice = {}
    if not isinstance(lista, list):
        erros.append(f"{nome_arquivo}: o arquivo deve conter uma lista.")
        return indice
    for posicao, item in enumerate(lista, start=1):
        rotulo = f"{nome_arquivo}, item {posicao} ({item.get('id', 'sem id')})"
        faltando = [c for c in campos_obrigatorios if c not in item]
        if faltando:
            erros.append(f"{rotulo}: faltam os campos {', '.join(faltando)}.")
            continue
        if item["id"] in indice:
            erros.append(f"{nome_arquivo}: o id '{item['id']}' aparece mais de uma vez.")
            continue
        indice[item["id"]] = item
    return indice


def _conferir_tracos(rotulo, secoes, vantagens_validas, equipamentos, erros):
    """Confere habilidades, perícias, vantagens e equipamento citados numa ficha ou módulo."""
    for hab in secoes.get("habilidades", {}):
        if hab not in rules.HABILIDADES:
            erros.append(f"{rotulo}: habilidade desconhecida '{hab}'.")
    for defesa in secoes.get("defesas_compradas", {}):
        if defesa not in rules.DEFESAS_COMPRAVEIS:
            erros.append(f"{rotulo}: defesa '{defesa}' não pode ser comprada (Resistência só sobe com vantagem, "
                         "armadura ou poder).")
    for pericia in secoes.get("pericias", {}):
        if not rules.pericia_valida(pericia):
            erros.append(f"{rotulo}: perícia desconhecida ou sem especialização: '{pericia}'.")
    for vantagem in secoes.get("vantagens", {}):
        if rules.nome_base(vantagem) not in vantagens_validas:
            erros.append(f"{rotulo}: vantagem desconhecida '{vantagem}'.")
    for item in secoes.get("equipamento", []):
        if item not in equipamentos:
            erros.append(f"{rotulo}: equipamento desconhecido '{item}'.")
    for poder_id, poder in secoes.get("poderes", {}).items():
        if "nome" not in poder:
            erros.append(f"{rotulo}: o poder '{poder_id}' não tem nome.")


def _resolver_poderes(rotulo, poderes, catalogo, do_genero, erros):
    """Troca, no lugar, as referências pelo poder pronto:
    {"catalogo": id, "graduacao": n} (catálogo dos livros) ou {"do_genero": id} (powers.json do gênero)."""
    for poder_id, poder in list(poderes.items()):
        if "do_genero" in poder:
            if poder["do_genero"] not in do_genero or "poder" not in do_genero[poder["do_genero"]]:
                erros.append(f"{rotulo}: poder do gênero desconhecido '{poder['do_genero']}'.")
            else:
                poderes[poder_id] = dict(do_genero[poder["do_genero"]]["poder"])
        elif "catalogo" in poder:
            try:
                poderes[poder_id] = poderes_mod.resolver(poder, catalogo)
            except poderes_mod.PoderInvalido as erro:
                erros.append(f"{rotulo}: {erro}")


def _conferir_ataque(rotulo, ataque, erros):
    if ataque.get("tipo") not in TIPOS_DE_ATAQUE:
        erros.append(f"{rotulo}: tipo de ataque inválido '{ataque.get('tipo')}'.")
    if "efeito" not in ataque:
        erros.append(f"{rotulo}: ataque sem 'efeito'.")
    if ataque.get("tipo") in ("corpo", "distancia") and not rules.pericia_valida(ataque.get("pericia", "")):
        erros.append(f"{rotulo}: ataque com perícia inválida '{ataque.get('pericia')}'.")
    defesas_de_salvamento = set(rules.DEFESAS_COMPRAVEIS) | {"Resistência"}
    if ataque.get("resistido_por", "Resistência") not in defesas_de_salvamento:
        erros.append(f"{rotulo}: 'resistido_por' deve ser uma defesa ({', '.join(sorted(defesas_de_salvamento))}).")


def _conferir_passos(rotulo, passos, vantagens_validas, erros):
    """Prioridades no formato 'tipo:nome' (ex.: 'pericia:Percepção', 'habilidade:Des')."""
    for texto in passos:
        tipo, _, nome = texto.partition(":")
        tipo, nome = tipo.strip(), nome.strip()
        if tipo not in rules.TIPOS_DE_PASSO:
            erros.append(f"{rotulo}: prioridade '{texto}' tem tipo inválido (use {', '.join(sorted(rules.TIPOS_DE_PASSO))}).")
        elif tipo == "habilidade" and nome not in rules.HABILIDADES:
            erros.append(f"{rotulo}: prioridade com habilidade desconhecida '{nome}'.")
        elif tipo == "pericia" and not rules.pericia_valida(nome):
            erros.append(f"{rotulo}: prioridade com perícia desconhecida '{nome}'.")
        elif tipo == "defesa" and nome not in rules.DEFESAS_COMPRAVEIS:
            erros.append(f"{rotulo}: prioridade com defesa que não pode ser comprada '{nome}'.")
        elif tipo == "vantagem" and rules.nome_base(nome) not in vantagens_validas:
            erros.append(f"{rotulo}: prioridade com vantagem desconhecida '{nome}'.")


def _conferir_foco(rotulo_foco, foco, vantagens_validas, equipamentos, poderes_do_genero, erros):
    """Vantagens, prioridades, trocas da classe, falhas e itens de um foco (ou de uma variante dele)."""
    for vantagem in foco.get("vantagens", []):
        if rules.nome_base(vantagem) not in vantagens_validas:
            erros.append(f"{rotulo_foco}: vantagem desconhecida '{vantagem}'.")
    _conferir_passos(rotulo_foco, foco.get("prioridades", []), vantagens_validas, erros)
    substitui = foco.get("substitui", {})
    for campo in substitui:
        if campo not in ("conceito", "vantagens_essenciais", "vantagens_opcionais", "prioridades", "armas",
                         "itens", "implantes", "sugestoes", "habilidades_de_reserva"):
            erros.append(f"{rotulo_foco}: 'substitui' não aceita o campo '{campo}'.")
    for vantagem in substitui.get("vantagens_essenciais", []) + substitui.get("vantagens_opcionais", []):
        if rules.nome_base(vantagem) not in vantagens_validas:
            erros.append(f"{rotulo_foco}: vantagem desconhecida '{vantagem}'.")
    _conferir_passos(rotulo_foco, substitui.get("prioridades", []), vantagens_validas, erros)
    for habilidade in substitui.get("habilidades_de_reserva", []):
        if habilidade not in rules.HABILIDADES:
            erros.append(f"{rotulo_foco}: habilidade de reserva desconhecida '{habilidade}'.")
    itens_trocados = (substitui.get("armas", {}).get("principais", []) + substitui.get("armas", {}).get("secundarias", [])
                      + substitui.get("itens", {}).get("essenciais", []) + substitui.get("itens", {}).get("opcionais", []))
    for item in itens_trocados:
        if item not in equipamentos or not equipamentos[item].get("categoria"):
            erros.append(f"{rotulo_foco}: item desconhecido ou sem categoria '{item}'.")
    implantes_trocados = substitui.get("implantes", {})
    for implante in implantes_trocados.get("essenciais", []) + implantes_trocados.get("opcionais", []):
        if implante not in (poderes_do_genero or {}):
            erros.append(f"{rotulo_foco}: implante/poder desconhecido '{implante}'.")
    for falha in foco.get("falhas", []):
        faltando = [c for c in ("id", "nome", "arranjo", "custo") if c not in falha]
        if faltando or not isinstance(falha.get("custo"), int) or falha["custo"] >= 0:
            erros.append(f"{rotulo_foco}: falha precisa de id, nome, arranjo e custo negativo ({falha}).")
    for item in foco.get("armas", []) + foco.get("itens", []):
        if item not in equipamentos or not equipamentos[item].get("categoria"):
            erros.append(f"{rotulo_foco}: item desconhecido ou sem categoria '{item}'.")


def _conferir_jogador(bruto, vantagens_validas, equipamentos, erros, poderes_do_genero=None):
    """Confere player.json e complications.json; devolve os arquétipos de jogador indexados."""
    jogador = bruto["player"]
    nomes_de_complicacao = {c["nome"] for c in bruto["complications"].get("complicacoes", [])}
    nomes_de_motivacao = {m["nome"] for m in bruto["complications"].get("motivacoes", [])}
    for opcao in jogador.get("riqueza", []):
        for campo in ("id", "nome", "riqueza", "dinheiro", "beneficio", "ajuste_de_pontos"):
            if campo not in opcao:
                erros.append(f"player.json (riqueza {opcao.get('id')}): falta o campo '{campo}'.")
    arquetipos = _indexar(jogador.get("arquetipos", []), "player.json",
                          ["id", "nome", "conceito", "vantagens_essenciais", "vantagens_opcionais",
                           "prioridades", "armas", "itens", "sugestoes", "focos"], erros)
    for arq in arquetipos.values():
        rotulo = f"player.json ({arq['id']})"
        for vantagem in arq["vantagens_essenciais"] + arq["vantagens_opcionais"]:
            if rules.nome_base(vantagem) not in vantagens_validas:
                erros.append(f"{rotulo}: vantagem desconhecida '{vantagem}'.")
        _conferir_passos(rotulo, arq["prioridades"], vantagens_validas, erros)
        listas = [arq["armas"].get("principais", []), arq["armas"].get("secundarias", []),
                  arq["itens"].get("essenciais", []), arq["itens"].get("opcionais", [])]
        if not arq["armas"].get("principais"):
            erros.append(f"{rotulo}: precisa de pelo menos uma arma principal.")
        for item in [i for lista in listas for i in lista]:
            if item not in equipamentos or not equipamentos[item].get("categoria"):
                erros.append(f"{rotulo}: item desconhecido ou sem categoria '{item}'.")
        for motivacao in arq["sugestoes"].get("motivacoes", []):
            if motivacao not in nomes_de_motivacao:
                erros.append(f"{rotulo}: motivação sugerida '{motivacao}' não existe em complications.json.")
        for complicacao in arq["sugestoes"].get("complicacoes", []):
            if complicacao.get("nome") not in nomes_de_complicacao:
                erros.append(f"{rotulo}: complicação sugerida '{complicacao.get('nome')}' não existe em complications.json.")
        implantes = arq.get("implantes", {})
        for implante in (implantes.get("essenciais", []) + implantes.get("opcionais", [])
                         + [i for foco in arq["focos"] for opcao in [foco] + foco.get("variantes", [])
                            for i in opcao.get("implantes", []) + opcao.get("implantes_opcionais", [])]):
            if implante not in (poderes_do_genero or {}):
                erros.append(f"{rotulo}: implante/poder desconhecido '{implante}' (não está em powers.json).")
        if not arq["focos"]:
            erros.append(f"{rotulo}: precisa de pelo menos um foco.")
        focos_vistos = set()
        for foco in arq["focos"]:
            rotulo_foco = f"{rotulo}, foco {foco.get('id')}"
            for campo in ("id", "nome", "descricao"):
                if campo not in foco:
                    erros.append(f"{rotulo_foco}: falta o campo '{campo}'.")
            if foco.get("id") in focos_vistos:
                erros.append(f"{rotulo_foco}: id de foco repetido.")
            focos_vistos.add(foco.get("id"))
            _conferir_foco(rotulo_foco, foco, vantagens_validas, equipamentos, poderes_do_genero, erros)
            variantes_vistas = set()
            for variante in foco.get("variantes", []):
                rotulo_variante = f"{rotulo_foco}, variante {variante.get('id')}"
                for campo in ("id", "nome", "descricao"):
                    if campo not in variante:
                        erros.append(f"{rotulo_variante}: falta o campo '{campo}'.")
                if variante.get("id") in variantes_vistas:
                    erros.append(f"{rotulo_variante}: id de variante repetido.")
                variantes_vistas.add(variante.get("id"))
                _conferir_foco(rotulo_variante, variante, vantagens_validas, equipamentos, poderes_do_genero, erros)
                for complicacao in variante.get("complicacoes", []):
                    if complicacao.get("nome") not in nomes_de_complicacao:
                        erros.append(f"{rotulo_variante}: complicação sugerida '{complicacao.get('nome')}' "
                                     "não existe em complications.json.")
    racas = _indexar(jogador.get("racas", []), "player.json (racas)", ["id", "nome", "descricao"], erros)
    for raca in racas.values():
        rotulo = f"player.json (raça {raca['id']})"
        _conferir_tracos(rotulo, {"habilidades": raca.get("habilidades", {}), "pericias": raca.get("pericias", {}),
                                  "vantagens": raca.get("vantagens", {})}, vantagens_validas, equipamentos, erros)
        for poder in raca.get("poderes", []):
            if poder not in (poderes_do_genero or {}):
                erros.append(f"{rotulo}: poder racial desconhecido '{poder}' (não está em powers.json).")
        implantes = raca.get("implantes", {})
        for poder in implantes.get("essenciais", []) + implantes.get("opcionais", []):
            if poder not in (poderes_do_genero or {}):
                erros.append(f"{rotulo}: aptidão desconhecida '{poder}' (não está em powers.json).")
        complicacao = raca.get("complicacao")
        if complicacao is not None and not (complicacao.get("nome") and complicacao.get("detalhe")):
            erros.append(f"{rotulo}: a complicação da raça precisa de 'nome' e 'detalhe'.")
        if raca.get("tamanho") and raca["tamanho"] not in rules.TAMANHOS:
            erros.append(f"{rotulo}: tamanho desconhecido '{raca['tamanho']}' (use {', '.join(rules.TAMANHOS)}).")
    # Formas alternativas (Morfar com Metamorfo; ver core/geracao/player/formas.py).
    for arq in arquetipos.values():
        regra = arq.get("formas")
        if regra is None:
            continue
        rotulo = f"player.json ({arq['id']}, formas)"
        if regra.get("poder") not in (poderes_do_genero or {}):
            erros.append(f"{rotulo}: poder de forma desconhecido '{regra.get('poder')}' (não está em powers.json).")
        if not regra.get("por_raca"):
            erros.append(f"{rotulo}: falta 'por_raca'.")
        for raca_id, forma in (regra.get("por_raca") or {}).items():
            if raca_id not in racas:
                erros.append(f"{rotulo}: raça desconhecida '{raca_id}'.")
            arquetipo_id = forma.get("arquetipo")
            if arquetipo_id not in arquetipos or arquetipos[arquetipo_id].get("formas"):
                erros.append(f"{rotulo}: '{arquetipo_id}' não é um arquétipo de jogador sem formas.")
            elif not any(f["id"] == forma.get("foco") for f in arquetipos[arquetipo_id]["focos"]):
                erros.append(f"{rotulo}: o estilo '{forma.get('foco')}' não existe em '{arquetipo_id}'.")
            if not isinstance(forma.get("np"), int) or forma["np"] < 1:
                erros.append(f"{rotulo}: a forma {raca_id} precisa de um 'np' fixo (inteiro).")
        for foco in arq["focos"]:
            for raca_id in foco.get("formas_preferidas", []):
                if raca_id not in (regra.get("por_raca") or {}):
                    erros.append(f"{rotulo}: forma preferida '{raca_id}' do foco {foco.get('id')} não está na regra.")
    quiz_raca = jogador.get("quiz_raca")
    if quiz_raca is not None:
        perguntas = quiz_raca.get("perguntas") if isinstance(quiz_raca, dict) else None
        if not isinstance(perguntas, list) or not perguntas:
            erros.append("player.json (quiz_raca): 'perguntas' precisa ser uma lista não vazia.")
        else:
            for idx, p in enumerate(perguntas, start=1):
                opcoes = p.get("opcoes") if isinstance(p, dict) else None
                if not isinstance(opcoes, list) or not opcoes:
                    erros.append(f"player.json (quiz_raca pergunta {idx}): falta lista 'opcoes'.")
                    continue
                for op in opcoes:
                    if not isinstance(op, dict) or not op.get("texto") or op.get("raca") not in racas:
                        erros.append(f"player.json (quiz_raca pergunta {idx}): opção precisa de 'texto' e 'raca' válida ({op}).")
    varinhas = jogador.get("varinhas")
    if varinhas is not None:
        if not isinstance(varinhas, dict) or not varinhas.get("nucleos") or not varinhas.get("madeiras"):
            erros.append("player.json (varinhas): precisa de listas não vazias 'nucleos' e 'madeiras'.")
        else:
            for grupo in ("nucleos", "madeiras"):
                for item in varinhas[grupo]:
                    if not isinstance(item, dict) or not item.get("id") or not item.get("nome"):
                        erros.append(f"player.json (varinhas.{grupo}): cada item precisa de 'id' e 'nome' ({item}).")
    quadribol = jogador.get("quadribol")
    if quadribol is not None:
        posicoes = quadribol.get("posicoes") if isinstance(quadribol, dict) else None
        if not isinstance(posicoes, list) or not posicoes:
            erros.append("player.json (quadribol): precisa de lista não vazia 'posicoes'.")
        else:
            for item in posicoes:
                if not isinstance(item, dict) or not item.get("id") or not item.get("nome"):
                    erros.append(f"player.json (quadribol.posicoes): cada item precisa de 'id' e 'nome' ({item}).")
    return {"riqueza": jogador.get("riqueza", []), "arquetipos": arquetipos, "racas": racas,
            "quiz_raca": quiz_raca, "varinhas": varinhas, "quadribol": quadribol}


def _conferir_divindades(bruto, jogador, vantagens_validas, equipamentos, nomes_de_complicacao, erros):
    """Confere divindades.json (opcional) e devolve as divindades prontas para o gerador.

    Os domínios são ids das subclasses da classe_dos_dominios (o clérigo). Os que ainda não existem precisam
    estar em dominios_pendentes, e somem da divindade até entrarem no gerador.
    """
    arquetipos = jogador["arquetipos"]
    classe = bruto.get("classe_dos_dominios")
    if classe not in arquetipos:
        erros.append(f"divindades.json: classe_dos_dominios '{classe}' não é uma classe de jogador.")
        return None
    for obrigatoria in bruto.get("obrigatoria_para", []):
        if obrigatoria not in arquetipos:
            erros.append(f"divindades.json: obrigatoria_para tem a classe desconhecida '{obrigatoria}'.")
    existentes = {f["id"] for f in arquetipos[classe]["focos"]}
    pendentes = set(bruto.get("dominios_pendentes", []))
    for dominio in pendentes & existentes:
        erros.append(f"divindades.json: o domínio '{dominio}' já existe no gerador; tire-o de dominios_pendentes.")
    panteoes, por_id = [], {}
    for panteao in bruto.get("panteoes", []):
        faltando = [c for c in ("id", "nome", "descricao", "divindades") if c not in panteao]
        if faltando:
            erros.append(f"divindades.json (panteão {panteao.get('id')}): faltam os campos {', '.join(faltando)}.")
            continue
        ids = []
        for divindade in panteao["divindades"]:
            rotulo = f"divindades.json ({panteao['id']}, {divindade.get('id')})"
            faltando = [c for c in CAMPOS_DA_DIVINDADE if c not in divindade]
            if faltando:
                erros.append(f"{rotulo}: faltam os campos {', '.join(faltando)}.")
                continue
            if divindade["id"] in por_id:
                erros.append(f"{rotulo}: id de divindade repetido.")
            for dominio in divindade["dominios"]:
                if dominio not in existentes | pendentes:
                    erros.append(f"{rotulo}: domínio desconhecido '{dominio}'.")
            arma = equipamentos.get(divindade["arma"])
            if not arma or not arma.get("ataque"):
                erros.append(f"{rotulo}: arma desconhecida '{divindade['arma']}'.")
            _conferir_passos(rotulo, divindade["prioridades"], vantagens_validas, erros)
            if divindade["dogma"].get("nome") not in nomes_de_complicacao or not divindade["dogma"].get("detalhe"):
                erros.append(f"{rotulo}: o dogma precisa de um tipo de complicação válido e de um detalhe.")
            por_id[divindade["id"]] = {**divindade, "panteao": {"id": panteao["id"], "nome": panteao["nome"]},
                                       "dominios": [d for d in divindade["dominios"] if d in existentes]}
            ids.append(divindade["id"])
        ausentes = panteao.get("dominios_ausentes", [])
        for dominio in ausentes:
            if dominio not in existentes | pendentes:
                erros.append(f"divindades.json (panteão {panteao['id']}): domínio ausente desconhecido '{dominio}'.")
        panteoes.append({"id": panteao["id"], "nome": panteao["nome"], "descricao": panteao["descricao"],
                         "divindades": ids, "dominios_ausentes": ausentes})
    return {"classe_dos_dominios": classe, "obrigatoria_para": bruto.get("obrigatoria_para", []),
            "panteoes": panteoes, "por_id": por_id}
