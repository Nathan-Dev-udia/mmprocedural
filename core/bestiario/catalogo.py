"""Catálogo do Bestiário (dados/bestiario): leitura, filtros e texto das criaturas."""

import json
import re
from collections import defaultdict
from functools import lru_cache

from core import rules
from core.caminhos import RAIZ


PASTA = RAIZ / "dados" / "bestiario"
PASTA_STATIC = RAIZ / "static"
PASTA_IMAGENS = PASTA_STATIC / "img" / "bestiario"

NOMES_DOS_GENEROS = {
    "fantasia": "Fantasia",
    "faroeste": "Faroeste",
    "cyberpunk": "Cyberpunk",
    "cthulhu": "Chamado de Cthulhu",
}


def arquivo_de_imagem(criatura_id, dados=None):
    """Retorna o Path da imagem da criatura no disco se existir, ou None."""
    if not PASTA_IMAGENS.is_dir():
        return None
    if dados and dados.get("imagem"):
        candidato = PASTA_IMAGENS / dados["imagem"]
        if candidato.is_file():
            return candidato
    # 1. Busca por criatura_id (.webp, .png, .jpg)
    for ext in (".webp", ".png", ".jpg", ".jpeg"):
        arq = PASTA_IMAGENS / f"{criatura_id}{ext}"
        if arq.is_file():
            return arq
    # 2. Fallback por família
    partes = criatura_id.split("/")
    if len(partes) >= 3:
        genero, categoria = partes[0], partes[1]
        if dados:
            familia = dados.get("familia") or ""
            slug = re.sub(r"[^a-z0-9]+", "_", familia.lower()).strip("_")
            for ext in (".webp", ".png", ".jpg"):
                arq = PASTA_IMAGENS / genero / categoria / f"{slug}{ext}"
                if arq.is_file():
                    return arq
        # 3. Fallback por categoria
        for ext in (".webp", ".png", ".jpg"):
            arq = PASTA_IMAGENS / genero / categoria / f"padrao{ext}"
            if arq.is_file():
                return arq
    return None


def url_da_imagem(criatura_id, dados=None):
    """URL web (/static/img/bestiario/...) se a imagem existir no disco, senão None."""
    arq = arquivo_de_imagem(criatura_id, dados)
    if not arq:
        return None
    try:
        rel = arq.relative_to(PASTA_STATIC).as_posix()
        return f"/static/{rel}"
    except ValueError:
        return None


def papeis_de(papel):
    """'Bruto / Guardião (Solo)' -> ['Bruto', 'Guardião']: cada parte do papel vale como filtro."""
    return [parte.strip() for parte in re.sub(r"\(.*?\)", "", papel or "").split("/") if parte.strip()]


def e_chefe_pelo_papel(papel):
    """Fichas sem o campo "chefe": o papel decide ("Chefe / Líder", "Bruto (Solo)", "Líder / Soldado")."""
    return "Solo" in (papel or "") or any(p in ("Chefe", "Líder") for p in papeis_de(papel))


@lru_cache(maxsize=1)
def _catalogo():
    """Retorna {id: (caminho, resumo)} de todas as criaturas cadastradas."""
    catalogo = {}
    if not PASTA.is_dir():
        return catalogo

    # 1. Carrega todas as criaturas
    por_familia = defaultdict(list)
    dados_carregados = {}

    for caminho in sorted(PASTA.glob("*/*/*.json")):
        try:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
            genero = dados.get("genero") or caminho.parent.parent.name
            categoria = caminho.parent.name
            criatura_id = f"{genero}/{categoria}/{caminho.stem}"
            familia = dados.get("familia") or dados.get("subtipo") or dados.get("nome", caminho.stem)
            variante = dados.get("variante") or dados.get("nome", caminho.stem)
            padrao = bool(dados.get("padrao", False))
            chefe = bool(dados.get("chefe", e_chefe_pelo_papel(dados.get("papel", ""))))

            ficha = dados.get("ficha", {})
            termos = (
                [genero, NOMES_DOS_GENEROS.get(genero, genero), dados.get("tipo", ""),
                 dados.get("subtipo", ""), familia, variante, dados.get("papel", ""), dados.get("tamanho", "")]
                + dados.get("ambientes", [])
                + [p.get("nome", "") for p in ficha.get("poderes", [])]
                + [a.get("nome", "") for a in ficha.get("ataques", [])]
                + list(ficha.get("vantagens", []))
                + dados.get("complicacoes", [])
                + (["chefe"] if chefe else [])
            )

            resumo = {
                "id": criatura_id,
                "genero": genero,
                "genero_nome": NOMES_DOS_GENEROS.get(genero, genero.capitalize()),
                "categoria": categoria,
                "familia": familia,
                "variante": variante,
                "padrao": padrao,
                "nome": dados.get("nome", caminho.stem),
                "tipo": dados.get("tipo", "Monstro"),
                "subtipo": dados.get("subtipo", ""),
                "papel": dados.get("papel", "Monstro"),
                "papeis": papeis_de(dados.get("papel", "Monstro")),
                "chefe": chefe,
                "tamanho": dados.get("tamanho", "Médio"),
                "np": dados.get("nivel_poder", 1),
                "ambientes": dados.get("ambientes", []),
                "descricao": dados.get("descricao", ""),
                "termos": [t for t in termos if t],
                "imagem": url_da_imagem(criatura_id, dados),
            }

            dados_carregados[criatura_id] = (caminho, resumo)
            por_familia[(genero, familia)].append(resumo)
        except (json.JSONDecodeError, OSError):
            continue

    # 2. Vincula a lista de variantes em cada resumo
    for criatura_id, (caminho, resumo) in dados_carregados.items():
        genero = resumo["genero"]
        familia = resumo["familia"]
        parentes = por_familia.get((genero, familia), [])

        # Ordena variantes por NP e nome
        parentes_ordenados = sorted(parentes, key=lambda p: (p["np"], p["nome"]))
        resumo["total_variantes"] = len(parentes_ordenados)
        resumo["variantes"] = [
            {
                "id": p["id"],
                "nome": p["nome"],
                "variante": p["variante"],
                "np": p["np"],
                "papel": p["papel"],
                "padrao": p["padrao"],
                "chefe": p["chefe"],
            }
            for p in parentes_ordenados
        ]
        catalogo[criatura_id] = (caminho, resumo)

    return dict(sorted(catalogo.items(), key=lambda par: (
        par[1][1]["genero"],
        par[1][1]["tipo"],
        par[1][1]["familia"],
        0 if par[1][1]["padrao"] else 1,
        par[1][1]["np"],
        par[1][1]["nome"],
    )))


def limpar_cache():
    _catalogo.cache_clear()


def lista(genero=None):
    """Lista de resumos de criaturas (filtrando opcionalmente por gênero)."""
    todas = [resumo for _, resumo in _catalogo().values()]
    if genero and genero != "todos":
        return [r for r in todas if r["genero"] == genero]
    return todas


def generos():
    """Gêneros disponíveis no bestiário com as contagens."""
    todas = lista()
    contagem = {}
    for r in todas:
        g = r["genero"]
        contagem[g] = contagem.get(g, 0) + 1
    itens = [{"id": g, "nome": NOMES_DOS_GENEROS.get(g, g.capitalize()), "quantidade": c}
             for g, c in sorted(contagem.items())]
    return [{"id": "todos", "nome": "Todos os gêneros", "quantidade": len(todas)}] + itens


def tipos(genero=None):
    """Tipos de criaturas e contagem (filtrando opcionalmente por gênero)."""
    contagem = {}
    for r in lista(genero):
        t = r["tipo"]
        contagem[t] = contagem.get(t, 0) + 1
    return [{"id": t, "nome": t, "quantidade": c} for t, c in sorted(contagem.items(), key=lambda kv: (-kv[1], kv[0]))]


def familias(genero=None):
    """Famílias de criaturas (ex.: Goblin, Hobgoblin, Lobo, Dragão)."""
    contagem = {}
    for r in lista(genero):
        f = r["familia"]
        contagem[f] = contagem.get(f, 0) + 1
    return [{"id": f, "nome": f, "quantidade": c} for f, c in sorted(contagem.items(), key=lambda kv: (-kv[1], kv[0]))]


def papeis(genero=None):
    """Papéis de combate e contagem (filtrando opcionalmente por gênero). "Bruto / Chefe" conta nos dois."""
    contagem = {}
    for r in lista(genero):
        for p in r["papeis"]:
            contagem[p] = contagem.get(p, 0) + 1
    return [{"id": p, "nome": p, "quantidade": c} for p, c in sorted(contagem.items(), key=lambda kv: (-kv[1], kv[0]))]


def faixas_np(genero=None):
    """Faixas de NP com contagem de criaturas."""
    faixas = [
        {"id": "todos", "nome": "Todos os NPs", "min": 0, "max": 99},
        {"id": "1-3", "nome": "NP 1–3 (Lacaios / Fracos)", "min": 1, "max": 3},
        {"id": "4-6", "nome": "NP 4–6 (Médios / Soldados)", "min": 4, "max": 6},
        {"id": "7-9", "nome": "NP 7–9 (Fortes / Bruxas)", "min": 7, "max": 9},
        {"id": "10+", "nome": "NP 10+ (Chefes / Dragões)", "min": 10, "max": 99},
    ]
    todas = lista(genero)
    for f in faixas:
        f["quantidade"] = sum(1 for r in todas if f["min"] <= (r.get("np") or 0) <= f["max"])
    return faixas


def chefes(genero=None):
    """Quantas criaturas servem de chefe (luta principal da sessão)."""
    return sum(1 for r in lista(genero) if r["chefe"])


def texto_das_pericias(ficha_da_criatura):
    """'Furtividade 6 (+8)': graduações e total (habilidade + graduações), como nas fichas de NPC."""
    habilidades = ficha_da_criatura.get("habilidades", {})
    textos = []
    for nome, graduacoes in ficha_da_criatura.get("pericias", {}).items():
        sigla = rules.habilidade_da_pericia(nome)
        if not isinstance(graduacoes, int) or sigla is None:
            textos.append(f"{nome} {graduacoes}")
            continue
        total = (habilidades.get(sigla) or 0) + graduacoes
        textos.append(f"{nome} {graduacoes} ({total:+d})")
    return textos


def texto_da_sanidade(perda):
    """'0/1D6' -> texto da perda de Sanidade ao ver a criatura (sucesso/fracasso no teste de d100)."""
    return f"Perda ao ver a criatura: {perda} (sucesso/fracasso no teste de Sanidade)"


def _texto_de(valor):
    if isinstance(valor, dict):
        return ", ".join(f"{k} {'—' if v is None else v}" for k, v in valor.items())
    if isinstance(valor, list):
        return "; ".join(_texto_de(v) for v in valor)
    return str(valor)


def carregar(criatura_id, np=None):
    """(dados, resumo) da criatura, já no NP pedido (None ou o padrão: a ficha como está no arquivo)."""
    entrada = _catalogo().get(criatura_id)
    if not entrada:
        return None, None
    caminho, resumo = entrada
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if np is not None and int(np) != dados.get("nivel_poder"):
        from core.bestiario.escala import no_np
        dados = no_np(dados, np)
    return dados, resumo
