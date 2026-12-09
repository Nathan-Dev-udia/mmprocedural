"""Rolagem de eventos de viagem (dados/viagem): clima, se algo acontece, tipo, evento, criatura e intensidade.

Cada gênero é uma categoria: um arquivo dados/viagem/<genero>.json com as mesmas tabelas (fantasia
medieval, com a planilha dados/viagem/fantasia.xlsx, e escola de magia). Cada rolagem pode vir
do jogador (dado físico) ou ser sorteada aqui; o resultado lista só as etapas que de fato foram roladas.
"""

import json
import random
from functools import lru_cache
from pathlib import Path
from core.caminhos import RAIZ

PASTA = RAIZ / "dados" / "viagem"

# Etapas na ordem em que são roladas: (chave, nome na tela, faces do dado).
DADOS = {
    "clima": ("Clima", 100),
    "mudanca_clima": ("Clima muda?", 6),
    "evento": ("Acontece algo?", 20),
    "tipo": ("Tipo de evento", 100),
    "qual": ("Qual evento", 6),
    "criatura": ("Criatura", 100),
    "intensidade": ("Intensidade", 6),
}
ROTULOS_PADRAO = {
    "area": "Área",
    "periodo": "Período",
    "estacao": "Estação",
    "terreno": "Terreno",
    "situacao": "Situação do grupo",
    "clima": "Clima",
    "mudanca_clima": "Clima muda?",
    "criatura": "Criatura",
}
PISTA = "Pista / presságio"
INTENSIDADE_DE_COMBATE = 3  # de "Encontro menor" para cima a criatura chega a lutar

CATEGORIAS_BESTIARIO = {
    "Fera": {"Besta"},
    "Monstro": {"Goblinoide", "Humanoide", "Monstruosidade", "Dragão", "Planta"},
    "Sobrenatural": {"Morto-Vivo", "Aberração", "Construto", "Demônio", "Extraplanar", "Fada", "Elemental"},
}

TERRENO_AMBIENTES = {
    "Estrada": ("estrada", "estradas", "campo", "campos", "planície", "planícies", "colina", "colinas",
                "acampamento", "bosque"),
    "Floresta": ("floresta", "florestas", "bosque", "bosques", "selva", "selvas", "mata", "mato"),
    "Pântano": ("pântano", "pântanos", "brejo", "rio", "rios", "lago", "lagos", "costa", "costas", "mar"),
    "Montanha": ("montanha", "montanhas", "penhasco", "penhascos", "caverna", "cavernas", "canyon", "tundra",
                 "geleira", "colina"),
    "Ruínas": ("ruína", "ruínas", "masmorra", "masmorras", "cripta", "criptas", "tumba", "tumbas", "catacumba",
               "esgoto", "subterrâneo"),
}


@lru_cache(maxsize=1)
def _arquivos():
    return {caminho.stem: caminho for caminho in sorted(PASTA.glob("*.json"))}


def categorias():
    """Categorias disponíveis, uma por gênero que tem tabelas."""
    return [{"id": c, "nome": tabelas(c)["nome"], "descricao": tabelas(c)["descricao"]} for c in _arquivos()]


@lru_cache(maxsize=None)
def tabelas(categoria):
    caminho = _arquivos().get(categoria)
    if caminho is None:
        raise ValueError(f"Categoria de rolagem desconhecida: {categoria!r}.")
    return json.loads(caminho.read_text(encoding="utf-8"))


def opcoes(categoria):
    """O que a tela precisa para montar os campos da situação."""
    t = tabelas(categoria)
    return {
        "id": categoria,
        "nome": t["nome"],
        "descricao": t["descricao"],
        "rotulos": {**ROTULOS_PADRAO, **t.get("rotulos", {})},
        "areas": [{"id": a["id"], "descricao": f'{a["quando"]}. Evento com d20 ≥ {a["limiar"]}; {a["np"]}.'}
                  for a in t["areas"]],
        "periodos": [{"id": p["id"], "descricao": f'{p["horario"]}. {p["notas"]}'} for p in t["periodos"]],
        "estacoes": [{"id": e, "descricao": "Define a tabela de clima."} for e in t["estacoes"]],
        "terrenos": [{"id": x["id"], "descricao": x["inclui"]} for x in t["terrenos"]],
        "situacoes": [{"id": s["id"], "descricao": s["descricao"]} for s in t["situacoes"]],
        "climas": [c["nome"] for c in t["climas"]],
    }


def _por_id(lista, valor, campo, chave="id"):
    for item in lista:
        if item[chave] == valor:
            return item
    raise ValueError(f"{campo} desconhecido: {valor!r}.")


def _sinal(n):
    return f"+{n}" if n >= 0 else str(n)


def _escolher(itens, pesos, d100):
    """Escolhe proporcionalmente ao peso: o d100 vira uma fração do peso total."""
    alvo = d100 / 100 * sum(pesos)
    acumulado = 0
    for item, peso in zip(itens, pesos):
        acumulado += peso
        if peso > 0 and acumulado >= alvo - 1e-9:
            return item
    return next(i for i, p in zip(reversed(itens), reversed(pesos)) if p > 0)


def _faixa(itens, pesos, escolhido):
    """Faixa do d100 que corresponde ao item, quando os pesos somam 100 (ex.: "39–50")."""
    inicio = 1
    for item, peso in zip(itens, pesos):
        if item is escolhido:
            return f"{inicio}–{inicio + peso - 1}"
        inicio += peso
    return ""


def peso_da_criatura(t, criatura, area, periodo, terreno):
    fator_terreno = 1 if ("Qualquer" in criatura["terrenos"] or terreno in criatura["terrenos"]) else t["fator_fora_do_terreno"]
    return criatura["pesos"][area] * t["atividade"][criatura["atividade"]][periodo] * fator_terreno


def _normalizar_np_campanha(np_campanha):
    if np_campanha in (None, ""):
        return None
    if isinstance(np_campanha, bool):
        raise ValueError("NP da campanha precisa ser um número entre 1 e 20.")
    try:
        valor = int(np_campanha)
    except (TypeError, ValueError):
        raise ValueError("NP da campanha precisa ser um número entre 1 e 20.") from None
    if not 1 <= valor <= 20:
        raise ValueError(f"NP da campanha vai de 1 a 20 (veio {valor}).")
    return valor


def _normalizar_tamanho_grupo(tamanho_grupo):
    valor = (tamanho_grupo or "grupo").strip().lower()
    if valor not in ("grupo", "solo"):
        raise ValueError(f"Tamanho do grupo desconhecido: {tamanho_grupo!r}.")
    return valor


def _resumo_ficha_bestiario(criatura_id, np_alvo):
    from core import bestiario
    f = bestiario.ficha(criatura_id, np_alvo)
    if not f:
        return ""
    d = f["defesas"]
    defesas = (f"Esq {d.get('Esquiva', '—')}, Apa {d.get('Aparar', '—')}, "
               f"Fort {d.get('Fortitude', '—')}, Res {d.get('Resistencia', '—')}, Von {d.get('Vontade', '—')}")
    ataques = next((s["itens"] for s in f["secoes"] if s["titulo"] == "Ataques"), [])
    return f"NP {f['np']} · {defesas}" + (f" · {'; '.join(ataques[:2])}" if ataques else "")


def _candidatas_do_bestiario(t, categoria, categoria_tipo, area_id, terreno, np_campanha, tamanho_grupo, e_pista=False):
    """Monta candidatas diretamente do Bestiário, filtradas por tipo, terreno e NP da campanha."""
    from core import bestiario
    tipos_validos = CATEGORIAS_BESTIARIO.get(categoria_tipo)
    if not tipos_validos:
        return None
    genero = t.get("genero", categoria)
    elegiveis = [c for c in bestiario.lista(genero) if c.get("tipo") in tipos_validos]
    if not elegiveis:
        return None

    ajuste_grupo = -2 if tamanho_grupo == "solo" else 0
    ajuste_area = {"Tranquila": -1, "Média": 0, "Perigosa": 1, "Mortal": 2}.get(area_id, 0)
    chaves_terreno = TERRENO_AMBIENTES.get(terreno, ())

    preparadas = []
    for c in elegiveis:
        papeis = set(c.get("papeis", []))
        e_chefe = bool(c.get("chefe"))
        e_lacaio = "Lacaio" in papeis and not e_chefe
        if e_lacaio:
            alvo = max(1, min(20, np_campanha - 2 + ajuste_grupo + (1 if area_id == "Mortal" else 0)))
            grupo_txt = "2–3 (capangas)" if tamanho_grupo == "solo" else "4–8 (capangas)"
        elif e_chefe:
            alvo = max(1, min(20, np_campanha + 2 + ajuste_grupo + (1 if area_id == "Mortal" or e_pista else 0)))
            grupo_txt = "1 (chefe solo)"
        else:
            alvo = max(1, min(20, np_campanha + ajuste_grupo + max(-1, min(1, ajuste_area))))
            grupo_txt = "1" if tamanho_grupo == "solo" else ("2–3" if c["np"] < np_campanha else "1–2")

        dados_c, _ = bestiario.carregar(c["id"])
        ambs = [a.lower() for a in dados_c.get("ambientes", [])]
        casa_terreno = not ambs or any(ch in amb for amb in ambs for ch in chaves_terreno)
        fator_terreno = 1.0 if casa_terreno else t["fator_fora_do_terreno"]
        diff = abs(c["np"] - alvo)
        preparadas.append((c, dados_c, alvo, grupo_txt, fator_terreno, diff))

    na_faixa = [item for item in preparadas if item[5] <= 2]
    escolhidas = na_faixa if na_faixa else preparadas

    candidatas, pesos = [], []
    for c, dados_c, alvo, grupo_txt, fator_terreno, diff in escolhidas:
        np_sugerido = c["np"] if na_faixa else alvo
        nota = " ".join(p for p in (dados_c.get("descricao", ""), dados_c.get("tatica", "")) if p)
        candidatas.append({
            "categoria": categoria_tipo,
            "nome": c["nome"],
            "ficha_base": f"{c['nome']} ({c['tipo']})",
            "bestiario_id": c["id"],
            "np": str(c["np"]),
            "np_sugerido": np_sugerido,
            "grupo": grupo_txt,
            "nota": nota,
            "resumo_ficha": _resumo_ficha_bestiario(c["id"], np_sugerido),
        })
        peso_base = (4.0 if na_faixa else 1.0) / (1.0 + diff)
        pesos.append(peso_base * fator_terreno)
    return candidatas, pesos


class _FaltaDado(Exception):
    """Na prévia, o próximo dado necessário ainda não foi informado."""

    def __init__(self, chave, etapas):
        super().__init__(chave)
        self.chave = chave
        self.etapas = etapas


def rolar(categoria, situacao, dados=None, clima_atual=None, combate_hoje=False, rng=None, _previa=False,
          np_campanha=None, tamanho_grupo="grupo"):
    """Rola um período de viagem nas tabelas da categoria (gênero).

    situacao: {"area", "periodo", "estacao", "terreno", "situacao"} com os ids das tabelas.
    dados: valores dos dados físicos, por etapa (chaves de DADOS); o que faltar é sorteado.
    clima_atual: nome do clima do período anterior. Sem ele, rola o clima do dia (d100);
        com ele, rola 1d6 e só troca o clima no 6.
    combate_hoje: já houve combate neste dia de viagem (regra de ritmo: no máximo 1 por dia).
    np_campanha: opcional (1–20); quando informado, filtra e escala encontros do Bestiário para a campanha.
    tamanho_grupo: "grupo" (3–5 PJs) ou "solo" (1–2 PJs).
    """
    t = tabelas(categoria)
    np_campanha = _normalizar_np_campanha(np_campanha)
    tamanho_grupo = _normalizar_tamanho_grupo(tamanho_grupo)
    rng = rng or random.Random()
    dados = dados or {}
    area = _por_id(t["areas"], situacao.get("area"), "Área")
    periodo = _por_id(t["periodos"], situacao.get("periodo"), "Período")
    estacao = situacao.get("estacao")
    if estacao not in t["estacoes"]:
        raise ValueError(f"Estação desconhecida: {estacao!r}.")
    terreno = _por_id(t["terrenos"], situacao.get("terreno"), "Terreno")["id"]
    grupo = _por_id(t["situacoes"], situacao.get("situacao"), "Situação do grupo")
    etapas = []

    def dado(chave):
        nome, faces = DADOS[chave]
        valor = dados.get(chave)
        if valor in (None, ""):
            if _previa:
                raise _FaltaDado(chave, etapas)
            return rng.randint(1, faces), False
        try:
            valor = int(valor)
        except (TypeError, ValueError):
            raise ValueError(f"{nome}: o d{faces} precisa ser um número.") from None
        if not 1 <= valor <= faces:
            raise ValueError(f"{nome}: o d{faces} vai de 1 a {faces} (veio {valor}).")
        return valor, True

    def etapa(chave, valor, informado, resultado, detalhe):
        nome, faces = DADOS[chave]
        etapas.append({"id": chave, "etapa": nome, "dado": f"d{faces}", "valor": valor, "informado": informado,
                       "resultado": resultado, "detalhe": detalhe})

    # 1. Clima: d100 no começo do dia; nos outros períodos, 1d6 e só muda no 6.
    climas = t["climas"]
    pesos_clima = [c["pesos"][estacao] for c in climas]
    clima = next((c for c in climas if c["nome"] == clima_atual), None)
    if clima is not None:
        valor, informado = dado("mudanca_clima")
        muda = valor == 6
        etapa("mudanca_clima", valor, informado, "Muda" if muda else f"Continua: {clima['nome']}",
              "No 6 o clima muda e rola de novo no d100.")
        if muda:
            clima = None
    if clima is None:
        valor, informado = dado("clima")
        clima = _escolher(climas, pesos_clima, valor)
        prep = t.get("preposicao_estacao", "no")
        etapa("clima", valor, informado, clima["nome"],
              f'{_faixa(climas, pesos_clima, clima)} {prep} {estacao.lower()}. {clima["viagem"]}')

    # 2. Acontece algo?
    valor, informado = dado("evento")
    mods = periodo["mod_evento"] + grupo["mod_evento"] + clima["mod_evento"]
    total = valor + mods
    acontece = total >= area["limiar"]
    partes = [f'{periodo["id"].lower()} {_sinal(periodo["mod_evento"])}']
    if grupo["mod_evento"]:
        partes.append(f'{grupo["id"].lower()} {_sinal(grupo["mod_evento"])}')
    if clima["mod_evento"]:
        partes.append(f'{clima["nome"].lower()} {_sinal(clima["mod_evento"])}')
    etapa("evento", valor, informado, "Sim, algo acontece" if acontece else "Nada acontece",
          f'{valor} {_sinal(mods)} ({", ".join(partes)}) = {total}; precisa de {area["limiar"]}+ na área {area["id"]}.')

    resultado = {"clima": {"nome": clima["nome"], "viagem": clima["viagem"], "regra": clima["regra"]},
                 "acontece": acontece, "tipo": None, "evento": None, "criatura": None, "intensidade": None,
                 "combate": False, "avisos": []}

    if acontece:
        # 3. Tipo de evento: d100 + mods, limitado a 1–100.
        valor, informado = dado("tipo")
        mods = periodo["mod_tipo"] + clima["mod_tipo"]
        ajustado = max(1, min(100, valor + mods))
        pesos_tipo = [x["pesos"][area["id"]] for x in t["tipos"]]
        tipo = _escolher(t["tipos"], pesos_tipo, ajustado)
        conta = f'{valor} {_sinal(mods)} = {ajustado}; ' if mods else ""
        etapa("tipo", valor, informado, tipo["nome"],
              f'{conta}{_faixa(t["tipos"], pesos_tipo, tipo)} na área {area["id"]}.')
        resultado["tipo"] = tipo["nome"]

        # 4. Qual evento: d6 dentro do tipo.
        valor, informado = dado("qual")
        evento = t["eventos"][tipo["nome"]][valor - 1]
        etapa("qual", valor, informado, evento["nome"], evento["descricao"])
        resultado["evento"] = evento

        # 5. Criatura: quando np_campanha está ativo e o gênero tem bestiário compatível, puxa direto do Bestiário;
        # senão usa a tabela estática do gênero.
        if tipo["categoria"]:
            valor, informado = dado("criatura")
            dinamico = (
                _candidatas_do_bestiario(t, categoria, tipo["categoria"], area["id"], terreno,
                                         np_campanha, tamanho_grupo, e_pista=(tipo["nome"] == PISTA))
                if np_campanha is not None else None
            )
            if dinamico is not None:
                candidatas, pesos = dinamico
                fonte_txt = "do Bestiário para NP " + str(np_campanha)
            else:
                candidatas = [c for c in t["criaturas"] if c["categoria"] == tipo["categoria"]]
                pesos = [peso_da_criatura(t, c, area["id"], periodo["id"], terreno) for c in candidatas]
                fonte_txt = f"na categoria {tipo['categoria']} nesta situação"
            criatura = _escolher(candidatas, pesos, valor)
            if np_campanha is not None and "np_sugerido" not in criatura:
                criatura = {**criatura, "np_sugerido": max(1, np_campanha - (1 if tamanho_grupo == "solo" else 0))}
            chance = round(100 * pesos[candidatas.index(criatura)] / sum(pesos))
            np_rotulo = criatura.get("np_sugerido") or criatura["np"]
            etapa("criatura", valor, informado, criatura["nome"],
                  f'NP {np_rotulo} · {criatura["grupo"]} · {chance}% de chance {fonte_txt}.')
            resultado["criatura"] = criatura

            # 6. Intensidade: d6 + mod. da área (só quando a criatura aparece).
            if tipo["nome"] != PISTA:
                valor, informado = dado("intensidade")
                total = max(1, min(len(t["intensidade"]), valor + area["mod_intensidade"]))
                intensidade = t["intensidade"][total - 1]
                etapa("intensidade", valor, informado, intensidade["nome"],
                      f'{valor} {_sinal(area["mod_intensidade"])} (área {area["id"]}) = {total}. {intensidade["descricao"]}')
                resultado["intensidade"] = intensidade
                resultado["combate"] = total >= INTENSIDADE_DE_COMBATE
                if resultado["combate"] and combate_hoje:
                    resultado["avisos"].append("Já houve um combate hoje. Pela regra de ritmo, troque este por pressão, "
                                               "perseguição ou um sinal da criatura.")

    resultado["etapas"] = etapas
    resultado["narrar"] = _para_narrar(resultado, t.get("rotulos"))
    return resultado


def _juntar(nomes):
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " nem " + nomes[-1]


def previa(categoria, situacao, dados=None, clima_atual=None, np_campanha=None, tamanho_grupo="grupo"):
    """Até onde os dados digitados levam, sem sortear nada: as etapas já resolvidas, o próximo dado a rolar
    e os dados que não vão ser necessários (ex.: deu "nada acontece", então tipo, evento e criatura sobram)."""
    t = tabelas(categoria)
    tem_clima = any(c["nome"] == clima_atual for c in t["climas"])
    try:
        r = rolar(categoria, situacao, dados, clima_atual, _previa=True,
                  np_campanha=np_campanha, tamanho_grupo=tamanho_grupo)
        etapas, proxima = r["etapas"], None
    except _FaltaDado as falta:
        r, etapas, proxima = None, falta.etapas, falta.chave
    usadas = [e["id"] for e in etapas]
    # Ordem em que os dados podem aparecer: com clima do dia já rolado, o d6 de mudança vem antes do d100.
    fluxo = (["mudanca_clima", "clima"] if tem_clima else ["clima"]) + [k for k in DADOS if "clima" not in k]
    possiveis = fluxo[fluxo.index(proxima):] if proxima else []
    # Com o tipo já resolvido dá para saber, antes do d6 do evento, se haverá criatura e intensidade.
    tipo = next((e["resultado"] for e in etapas if e["id"] == "tipo"), None)
    motivo = None
    if tipo and not _por_id(t["tipos"], tipo, "Tipo", chave="nome")["categoria"]:
        motivo = f"{tipo} não envolve criatura"
        possiveis = [k for k in possiveis if k not in ("criatura", "intensidade")]
    elif tipo == PISTA:
        motivo = "É uma pista e a criatura não aparece agora"
        possiveis = [k for k in possiveis if k != "intensidade"]
    dispensadas = [k for k in fluxo if k not in usadas and k not in possiveis]
    if not tem_clima:
        dispensadas.insert(0, "mudanca_clima")  # no primeiro período do dia o clima sai direto no d100

    sobram = _juntar([DADOS[k][0] for k in dispensadas if k not in ("clima", "mudanca_clima")] or [""])
    if proxima:
        nome, faces = DADOS[proxima]
        mensagem = f"Próximo dado: {nome} (d{faces})."
        if motivo:
            mensagem += f" {motivo}: não precisa rolar {sobram}."
    elif not r["acontece"]:
        mensagem = f"Nada acontece. Não precisa rolar {sobram}: é só clicar em Rolar período."
    elif motivo:
        mensagem = f"{motivo}. Não precisa rolar {sobram}: é só clicar em Rolar período."
    else:
        mensagem = "Todos os dados necessários foram informados: é só clicar em Rolar período."
    return {"etapas": etapas, "proxima": proxima, "dispensadas": dispensadas, "mensagem": mensagem}


def _para_narrar(r, rotulos=None):
    rotulos = {**ROTULOS_PADRAO, **(rotulos or {})}
    clima = r["clima"]
    linhas = [{"rotulo": rotulos["clima"], "texto": f'{clima["nome"]}: {clima["viagem"]}', "regra": clima["regra"]}]
    evento = r["evento"]
    if evento is None:
        linhas.append({"rotulo": "Cena", "texto": "Nada relevante neste período. Descreva a paisagem e o clima e avance a viagem."})
        return linhas
    linhas += [
        {"rotulo": "Cena", "texto": f'{evento["nome"]}: {evento["descricao"]}'},
        {"rotulo": "Opções do jogador", "texto": evento["opcoes"]},
        {"rotulo": "Nota do mestre", "texto": evento["reviravolta"]},
    ]
    criatura = r["criatura"]
    if criatura:
        prefixo = "Quem deixou o sinal: " if r["tipo"] == PISTA else ""
        linha_criatura = {
            "rotulo": rotulos["criatura"],
            "texto": f'{prefixo}{criatura["nome"]}. {criatura["nota"]}',
            "ficha": criatura["ficha_base"],
            "bestiario_id": criatura["bestiario_id"],
        }
        if criatura.get("np_sugerido"):
            linha_criatura["np_sugerido"] = criatura["np_sugerido"]
        if criatura.get("resumo_ficha"):
            linha_criatura["resumo_ficha"] = criatura["resumo_ficha"]
        linhas.append(linha_criatura)
    if r["tipo"] == PISTA and criatura:
        linhas.append({"rotulo": "Intensidade", "texto": "É só uma pista: a criatura não aparece agora. "
                                                          "Se o grupo seguir o rastro, role a intensidade."})
    elif r["intensidade"]:
        linhas.append({"rotulo": "Intensidade", "texto": f'{r["intensidade"]["nome"]}. {r["intensidade"]["solo"]}'})
    return linhas
