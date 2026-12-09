"""Leitura e conferência dos arquivos JSON da pasta data/.

Se algo estiver errado (campo faltando, ID repetido, referência quebrada,
perícia ou vantagem que não existe), levanta DataError com a lista completa
de problemas, para você corrigir tudo de uma vez.
"""

import json
from pathlib import Path

from core import poderes as poderes_mod
from core import rules
from core.caminhos import RAIZ

PASTA_DADOS = RAIZ / "dados"

# Arquivos comuns a todos os gêneros (dados/comum) e arquivos de cada gênero (dados/generos/<id>).
ARQUIVOS_COMUNS = ("styles", "vantagens")
ARQUIVOS_DO_GENERO = ("archetypes", "modules", "equipment", "names", "player", "complications")

STATUS_DADOS = {"validado", "ilustrativo", "pendente", "conceitual"}
PAPEIS = {"principal", "extra", "ambos"}
MODOS_DE_ESTILO = {"uniforme", "preferencia", "tematico"}
TIPOS_DE_ATAQUE = {"corpo", "distancia", "area", "percepcao"}
SECOES_ADICIONA = {"habilidades", "defesas_compradas", "pericias", "vantagens", "equipamento", "poderes"}
SECOES_SUBSTITUI = {"equipamento", "poderes"}
SECOES_REMOVE = {"pericias", "vantagens", "equipamento", "poderes"}


class DataError(Exception):
    """Erro nos arquivos de dados. Guarda todas as mensagens encontradas."""

    def __init__(self, mensagens):
        self.mensagens = mensagens
        super().__init__("Problemas nos arquivos de dados:\n- " + "\n- ".join(mensagens))


def _ler_json(pasta, nome, erros):
    caminho = Path(pasta) / nome
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except FileNotFoundError:
        erros.append(f"{nome}: arquivo não encontrado em {caminho}.")
    except json.JSONDecodeError as e:
        erros.append(f"{nome}: JSON inválido (linha {e.lineno}, coluna {e.colno}): {e.msg}.")
    return None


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
        if raca.get("tamanho") and raca["tamanho"] not in rules.TAMANHOS:
            erros.append(f"{rotulo}: tamanho desconhecido '{raca['tamanho']}' (use {', '.join(rules.TAMANHOS)}).")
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


CAMPOS_DA_DIVINDADE = ("id", "nome", "titulo", "dominios", "arma", "prioridades", "simbolo", "dogma")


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


def _generos_com_tipo(pasta, catalogo):
    raiz = Path(pasta) / "generos"
    if not raiz.is_dir():
        return []
    ids = []
    for p in sorted(raiz.iterdir()):
        arquivo = p / "genero.json"
        if arquivo.is_file():
            e_catalogo = json.loads(arquivo.read_text(encoding="utf-8")).get("tipo") == "catalogo"
            if e_catalogo == catalogo:
                ids.append(p.name)
    return ids


def generos_disponiveis(pasta=PASTA_DADOS):
    """IDs dos gêneros com gerador: cada subpasta de dados/generos que tem um genero.json (menos os catálogos)."""
    return _generos_com_tipo(pasta, catalogo=False)


def catalogos_disponiveis(pasta=PASTA_DADOS):
    """Gêneros que são só catálogos de fichas prontas ("tipo": "catalogo" no genero.json), como os heróis."""
    return _generos_com_tipo(pasta, catalogo=True)


def carregar_todos(pasta=PASTA_DADOS):
    """Carrega todos os gêneros. Devolve ({id: dados}, {id: [erros]})."""
    dados, erros = {}, {}
    for genero_id in generos_disponiveis(pasta):
        try:
            dados[genero_id] = carregar_genero(genero_id, pasta)
        except DataError as erro:
            erros[genero_id] = erro.mensagens
    return dados, erros


def _carregar_poderes(pasta_comum, genero, erros):
    """Catálogo de poderes (dados/comum/poderes/*.json), filtrado pelos perfis que o gênero aceita."""
    permitidos = genero.get("perfis_de_poder", [])
    if not permitidos:
        return {}
    poderes = {}
    for arquivo in sorted((Path(pasta_comum) / "poderes").glob("*.json")):
        conteudo = _ler_json(arquivo.parent, arquivo.name, erros) or {}
        for poder in conteudo.get("poderes", []):
            if permitidos == "todos" or poder.get("perfil") in permitidos:
                poderes[poder["id"]] = dict(poder, arquivo=arquivo.name)
    return poderes


def carregar_genero(genero_id, pasta=PASTA_DADOS):
    """Lê os arquivos comuns e os do gênero e devolve um dicionário pronto para o gerador."""
    erros = []
    pasta_comum = Path(pasta) / "comum"
    pasta_genero = Path(pasta) / "generos" / genero_id
    if not pasta_genero.is_dir():
        raise DataError([f"Gênero '{genero_id}' não existe em {Path(pasta) / 'generos'}."])
    configuracoes = _ler_json(pasta_comum, "settings.json", erros)
    genero = _ler_json(pasta_genero, "genero.json", erros)
    bruto = {nome: _ler_json(pasta_comum, f"{nome}.json", erros) for nome in ARQUIVOS_COMUNS}
    bruto.update({nome: _ler_json(pasta_genero, f"{nome}.json", erros) for nome in ARQUIVOS_DO_GENERO})
    if erros:
        raise DataError([f"[{genero_id}] {e}" for e in erros])
    configuracoes = {**configuracoes, **genero.get("configuracoes", {})}
    for campo in ("id", "nome", "descricao"):
        if campo not in genero:
            erros.append(f"genero.json: falta o campo '{campo}'.")
    catalogo_de_poderes = _carregar_poderes(pasta_comum, genero, erros)
    poderes_do_genero = {}
    if (pasta_genero / "powers.json").is_file():
        lista = _ler_json(pasta_genero, "powers.json", erros) or []
        poderes_do_genero = _indexar(lista, "powers.json", ["id", "nome", "descricao", "catalogo"], erros)
        np_de_referencia = configuracoes.get("np_padrao_jogador", 6)
        for item in poderes_do_genero.values():
            try:
                # Poderes que acompanham o NP ficam resolvidos no NP padrão; o gerador refaz no NP pedido.
                entrada = (dict(item, graduacao=poderes_mod.graduacao_no_np(item, np_de_referencia))
                           if "graduacao_np" in item else item)
                item["poder"] = poderes_mod.resolver(entrada, catalogo_de_poderes)
            except poderes_mod.PoderInvalido as erro:
                erros.append(f"powers.json ({item['id']}): {erro}")

    for campo in ("nps_disponiveis", "nps_jogador", "quantidade_maxima", "tentativas_maximas",
                  "modulos_extras_maximos"):
        if campo not in configuracoes:
            erros.append(f"settings.json: falta o campo '{campo}'.")

    vantagens_validas = {v["nome"] for v in bruto["vantagens"].get("vantagens", [])}
    if not vantagens_validas:
        erros.append("vantagens.json: nenhuma vantagem cadastrada.")

    equipamentos = _indexar(bruto["equipment"], "equipment.json", ["id", "nome"], erros)
    for item in equipamentos.values():
        if "ataque" in item:
            _conferir_ataque(f"equipment.json ({item['id']})", item["ataque"], erros)
        if item.get("municao") and item["municao"] not in [e.get("id") for e in bruto["equipment"]]:
            erros.append(f"equipment.json ({item['id']}): munição desconhecida '{item['municao']}'.")

    for item in equipamentos.values():
        for entrada in item.get("kit", []):
            dentro = entrada if isinstance(entrada, str) else entrada.get("id")
            if dentro not in equipamentos or equipamentos[dentro].get("kit"):
                erros.append(f"equipment.json ({item['id']}): o kit contém um item desconhecido ou outro kit '{dentro}'.")

    for item_id in configuracoes.get("itens_basicos", []):
        if item_id not in equipamentos:
            erros.append(f"genero.json: item básico desconhecido '{item_id}'.")

    estilos = _indexar(bruto["styles"], "styles.json", ["id", "nome", "descricao", "modo"], erros)
    for estilo in estilos.values():
        if estilo["modo"] not in MODOS_DE_ESTILO:
            erros.append(f"styles.json ({estilo['id']}): modo '{estilo['modo']}' inválido.")

    arquetipos = _indexar(bruto["archetypes"], "archetypes.json",
                          ["id", "nome", "nomes", "descricao", "faixas", "np_maximo"], erros)
    for arq in arquetipos.values():
        if arq["nomes"] not in bruto["names"]:
            erros.append(f"archetypes.json ({arq['id']}): lista de nomes '{arq['nomes']}' não existe em names.json.")
        if not arq["faixas"]:
            erros.append(f"archetypes.json ({arq['id']}): precisa de pelo menos uma faixa de NP.")
        nps_vistos = set()
        for faixa in arq["faixas"]:
            rotulo = f"archetypes.json ({arq['id']}, faixa NP {faixa.get('np')})"
            faltando = [c for c in ("np", "nome", "fonte", "status_dados", "ficha") if c not in faixa]
            if faltando:
                erros.append(f"{rotulo}: faltam os campos {', '.join(faltando)}.")
                continue
            if faixa["np"] in nps_vistos:
                erros.append(f"{rotulo}: duas faixas com o mesmo NP.")
            nps_vistos.add(faixa["np"])
            if faixa["status_dados"] not in STATUS_DADOS:
                erros.append(f"{rotulo}: status_dados '{faixa['status_dados']}' inválido.")
            ficha = faixa["ficha"]
            if "habilidades" not in ficha:
                erros.append(f"{rotulo}: a ficha não tem habilidades.")
            _resolver_poderes(rotulo, ficha.get("poderes", {}), catalogo_de_poderes, poderes_do_genero, erros)
            _conferir_tracos(rotulo, ficha, vantagens_validas, equipamentos, erros)
            for ataque in ficha.get("ataques_naturais", []):
                _conferir_ataque(rotulo, ataque, erros)
        _conferir_passos(f"archetypes.json ({arq['id']})", arq.get("prioridades", []), vantagens_validas, erros)

    modulos = _indexar(bruto["modules"], "modules.json",
                       ["id", "nome", "descricao", "tags", "estilos", "arquetipos", "status_dados"], erros)
    for mod in modulos.values():
        rotulo = f"modules.json ({mod['id']})"
        for arq_id in mod["arquetipos"]:
            if arq_id not in arquetipos:
                erros.append(f"{rotulo}: arquétipo inexistente '{arq_id}'.")
        for estilo_id in mod["estilos"]:
            if estilo_id not in estilos:
                erros.append(f"{rotulo}: estilo inexistente '{estilo_id}'.")
        for outro in mod.get("incompativel_com", []):
            if outro not in modulos:
                erros.append(f"{rotulo}: incompatível com módulo inexistente '{outro}'.")
        if mod["status_dados"] not in STATUS_DADOS:
            erros.append(f"{rotulo}: status_dados '{mod['status_dados']}' inválido.")
        if mod.get("papel", "ambos") not in PAPEIS:
            erros.append(f"{rotulo}: papel '{mod.get('papel')}' inválido.")
        for secao, permitidas in (("adiciona", SECOES_ADICIONA), ("substitui", SECOES_SUBSTITUI),
                                  ("remove", SECOES_REMOVE)):
            for chave in mod.get(secao, {}):
                if chave not in permitidas:
                    erros.append(f"{rotulo}: '{secao}' não aceita a seção '{chave}'.")
        _resolver_poderes(rotulo, mod.get("adiciona", {}).get("poderes", {}), catalogo_de_poderes,
                          poderes_do_genero, erros)
        _conferir_tracos(rotulo, mod.get("adiciona", {}), vantagens_validas, equipamentos, erros)
        for antigo, novo in mod.get("substitui", {}).get("equipamento", {}).items():
            for item in (antigo, novo):
                if item not in equipamentos:
                    erros.append(f"{rotulo}: substitui equipamento desconhecido '{item}'.")
        _conferir_passos(rotulo, mod.get("prioridades", []), vantagens_validas, erros)

    _conferir_passos("settings.json (prioridades_gerais)", configuracoes.get("prioridades_gerais", []),
                     vantagens_validas, erros)
    jogador = _conferir_jogador(bruto, vantagens_validas, equipamentos, erros, poderes_do_genero)

    # Divindades são opcionais (só a fantasia tem): direcionam a arma, as perícias, o dogma e os domínios do clérigo.
    divindades = None
    if (pasta_genero / "divindades.json").is_file():
        bruto_divindades = _ler_json(pasta_genero, "divindades.json", erros)
        if bruto_divindades is not None:
            nomes_de_complicacao = {c["nome"] for c in bruto["complications"].get("complicacoes", [])}
            divindades = _conferir_divindades(bruto_divindades, jogador, vantagens_validas, equipamentos,
                                              nomes_de_complicacao, erros)

    if erros:
        raise DataError([f"[{genero_id}] {e}" for e in erros])

    # O modelo de PDF é opcional: sem ele, a página só oferece o download em texto.
    ficha_pdf = pasta_comum / configuracoes.get("ficha_pdf", "")
    ficha_pdf = str(ficha_pdf) if configuracoes.get("ficha_pdf") and ficha_pdf.is_file() else None

    return {
        "genero": {"id": genero["id"], "nome": genero["nome"], "descricao": genero["descricao"],
                   "perfis_de_poder": genero.get("perfis_de_poder", [])},
        "poderes": catalogo_de_poderes,
        "poderes_do_genero": poderes_do_genero,
        "configuracoes": configuracoes,
        "ficha_pdf": ficha_pdf,
        "estilos": estilos,
        "arquetipos": arquetipos,
        "modulos": modulos,
        "equipamentos": equipamentos,
        "nomes": bruto["names"],
        "vantagens": vantagens_validas,
        "vantagens_detalhes": bruto["vantagens"].get("vantagens", []),
        "jogador": jogador,
        "divindades": divindades,
        "complicacoes": bruto["complications"],
    }
