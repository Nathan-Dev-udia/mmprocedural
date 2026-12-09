"""Leitura e carregamento dos arquivos JSON da pasta dados/."""

import json
from pathlib import Path

from core import poderes as poderes_mod
from core.caminhos import RAIZ
from core.data_loader.validacao import (
    MODOS_DE_ESTILO,
    PAPEIS,
    SECOES_ADICIONA,
    SECOES_REMOVE,
    SECOES_SUBSTITUI,
    STATUS_DADOS,
    _conferir_ataque,
    _conferir_divindades,
    _conferir_jogador,
    _conferir_passos,
    _conferir_tracos,
    _indexar,
    _resolver_poderes,
)

PASTA_DADOS = RAIZ / "dados"

# Arquivos comuns a todos os gêneros (dados/comum) e arquivos de cada gênero (dados/generos/<id>).
ARQUIVOS_COMUNS = ("styles", "vantagens")
ARQUIVOS_DO_GENERO = ("archetypes", "modules", "equipment", "names", "player", "complications")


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
