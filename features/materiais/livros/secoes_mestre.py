"""Seções do Livro do Mestre e Bestiário (NPCs, bestiário, naves, comércio e regras)."""

import json

from core import formatter
from core import rules
from core.caminhos import RAIZ
from features.materiais.livros.secoes_base import NOMES_DAS_HABILIDADES, _tabela_md

PASTA_REGRAS = RAIZ / "dados" / "comum" / "regras"


def _ficha_da_faixa(dados, faixa):
    """A ficha-base de um arquétipo, sem módulos e no NP da faixa, no formato dos blocos do gerador."""
    from core import validator
    from core.geracao.generator import aplicar_modulos

    ficha = aplicar_modulos(faixa["ficha"], [])
    relatorio = validator.validar(ficha, faixa["np"], dados["equipamentos"])
    e = formatter.exibicao({"validacao": relatorio, "ficha": ficha,
                            "rotulo_poderes": dados["configuracoes"].get("rotulo_poderes", "Poderes")})
    rotulo_poderes = dados["configuracoes"].get("rotulo_poderes", "Poderes")
    linhas = [f"**Habilidades:** {e['habilidades']}.",
              "**Perícias:** " + (", ".join(e["pericias"]) or "nenhuma") + ".",
              "**Vantagens:** " + (", ".join(e["vantagens"]) or "nenhuma") + "."]
    if e["poderes"]:
        linhas.append(f"**{rotulo_poderes}:** " + ", ".join(e["poderes"]) + ".")
    if e["equipamento"]:
        linhas.append("**Equipamento:** " + ", ".join(e["equipamento"]) + ".")
    linhas += [f"**Ataque:** Inic {e['iniciativa']}, " + (", ".join(e["ataques"]) or "nenhum") + ".",
               f"**Defesa:** {e['defesas']}.",
               f"**Totais:** {e['totais']}."]
    if faixa.get("observacao"):
        linhas.append(f"*Conversão: {faixa['observacao']}*")
    return f"#### NP {faixa['np']} · {faixa['nome']}\n\n" + "\n\n".join(linhas) + "\n"


def _secao_npcs(dados):
    from core.geracao.generator import nps_disponiveis, tipos_do_arquetipo

    md = ["## NPCs e criaturas\n",
          "Cada arquétipo de NPC tem fichas-base (faixas) e tipos (módulos principais) que o campo Tipo da tela "
          "deixa escolher. O gerador sobe a ficha até 70–100% dos limites do NP pedido. Abaixo de cada arquétipo "
          "vêm as fichas-base completas, como estão nos dados (sem tipo e sem a escalada), prontas para a mesa.\n"]
    for arq in dados["arquetipos"].values():
        nps = nps_disponiveis(dados, arq)
        md.append(f"### {arq['nome']}\n")
        md.append(f"*{arq['descricao']}*" + (" Capanga." if arq.get("capanga") else "") + f" NPs: {nps[0]}–{nps[-1]}.\n")
        md.append(_tabela_md(["NP", "Ficha-base", "Fonte", "Dados"],
                             [[f["np"], f["nome"], f["fonte"], f["status_dados"]] for f in arq["faixas"]]))
        md += [_ficha_da_faixa(dados, faixa) for faixa in arq["faixas"]]
        tipos = {}
        for np in nps:
            for mod in tipos_do_arquetipo(dados, arq["id"], np):
                tipos.setdefault(mod["id"], [mod, []])[1].append(np)
        if tipos:
            md.append(f"#### Tipos de {arq['nome']}\n")
            md.append(_tabela_md(["Tipo", "Descrição", "NPs", "Dados"],
                                 [[m["nome"], m["descricao"], f"{min(n)}–{max(n)}", m["status_dados"]]
                                  for m, n in tipos.values()]))
    return "\n".join(md)


def _ficha_do_bestiario(criatura_id):
    """Bloco de uma criatura do bestiário (dados/bestiario), como está no arquivo, no NP padrão dela."""
    from core import bestiario

    dados, resumo = bestiario.carregar(criatura_id)
    f = dados.get("ficha", {})
    hab = f.get("habilidades", {})
    d = f.get("defesas", {})

    def valor(v):
        return "—" if v is None else v

    tipo = dados.get("tipo", "") + (f" ({dados['subtipo']})" if dados.get("subtipo") else "")
    cabecalho = f"*{tipo} · {dados.get('papel', '')} · Porte {dados.get('tamanho', 'Médio')}"
    cabecalho += " · possível chefe*" if resumo["chefe"] else "*"
    linhas = [cabecalho]
    if dados.get("descricao"):
        linhas.append(dados["descricao"])
    linhas.append("**Habilidades:** " + ", ".join(f"{NOMES_DAS_HABILIDADES[h]} {valor(hab.get(h))}"
                                                  for h in rules.HABILIDADES) + ".")
    resistencia = d.get("Resistencia", d.get("Resistência"))
    linhas.append(f"**Defesas:** Esquiva {valor(d.get('Esquiva'))}, Aparar {valor(d.get('Aparar'))}, Fortitude "
                  f"{valor(d.get('Fortitude'))}, Resistência {valor(resistencia)}, Vontade {valor(d.get('Vontade'))}.")
    ataques = []
    for a in f.get("ataques", []):
        bonus = a.get("bonus")
        texto = f"{a.get('nome', 'Ataque')} {bonus:+d}" if isinstance(bonus, int) else a.get("nome", "Ataque")
        texto += f" (Dano {a.get('dano', '—')}"
        if a.get("critico") and a["critico"] < 20:
            texto += f", crítico {a['critico']}–20"
        texto += f"; {a['descricao']})" if a.get("descricao") else ")"
        ataques.append(texto)
    linhas.append("**Ataques:** " + ("; ".join(ataques) or "nenhum") + ".")
    for p in f.get("poderes", []):
        construcao = p.get("construcao", p.get("efeito", ""))
        linhas.append(f"- **{p.get('nome', '')}:** {construcao}" if p.get("nome") else f"- {construcao}")
    pericias = bestiario.texto_das_pericias(f)
    linhas.append("**Perícias:** " + (", ".join(pericias) or "nenhuma") + ".")
    linhas.append("**Vantagens:** " + (", ".join(f.get("vantagens", [])) or "nenhuma") + ".")
    if f.get("equipamento"):
        linhas.append("**Equipamento:** " + ", ".join(f["equipamento"]) + ".")
    if dados.get("sanidade"):
        linhas.append(f"**Sanidade:** {bestiario.texto_da_sanidade(dados['sanidade'])}.")
    if dados.get("complicacoes"):
        linhas.append("**Complicações:** " + "; ".join(c.rstrip(".") for c in dados["complicacoes"]) + ".")
    if "Lacaio" in resumo["papeis"]:
        linhas.append("**Capanga:** não faz críticos contra quem não é capanga; qualquer falha num salvamento "
                      "aplica o pior resultado.")
    if dados.get("tatica"):
        linhas.append(f"**Tática:** {dados['tatica']}")
    if dados.get("ambientes"):
        linhas.append("**Ambientes:** " + ", ".join(dados["ambientes"]) + ".")
    if dados.get("fonte"):
        linhas.append(f"*Fonte: {dados['fonte'].rstrip('.')}.*")
    return f"### {dados.get('nome', resumo['nome'])} · NP {dados.get('nivel_poder', resumo['np'])}\n\n" + \
        "\n\n".join(linhas) + "\n"


def _secao_bestiario_indice(genero_id):
    from core import bestiario

    criaturas = bestiario.lista(genero_id)
    if not criaturas:
        return ""
    linhas = []
    for resumo in criaturas:
        dados, _ = bestiario.carregar(resumo["id"])
        ambs = ", ".join(dados.get("ambientes", [])) or "—"
        linhas.append([resumo["nome"], resumo["tipo"], str(resumo["np"]), resumo.get("papel") or "—", ambs])
    return ("## Índice do Bestiário\n\n"
            f"Resumo das {len(criaturas)} criaturas do gênero. As fichas completas (com habilidades, poderes, ataques "
            "e táticas) estão no **Livro do Bestiário** e na aba Bestiário do site.\n\n"
            + _tabela_md(["Criatura", "Tipo", "NP", "Papel", "Ambientes"], linhas))


def _secao_bestiario(genero_id):
    from core import bestiario

    criaturas = bestiario.lista(genero_id)
    if not criaturas:
        return ""
    md = ["## Bestiário\n",
          f"As {len(criaturas)} criaturas da aba Bestiário do site, como estão nos arquivos (no NP de cada ficha). "
          "Na tela e nos downloads de uma criatura, o seletor de NP sobe ou desce a ficha: as habilidades físicas, "
          "as defesas, os bônus de ataque e as graduações de efeito acompanham o NP; Intelecto, Presença e as "
          "perícias ficam. Agrupadas por tipo e família.\n"]
    tipo_atual = None
    for resumo in criaturas:
        if resumo["tipo"] != tipo_atual:
            tipo_atual = resumo["tipo"]
            md.append(f"## Bestiário: {tipo_atual}\n")
        md.append(_ficha_do_bestiario(resumo["id"]))
    return "\n".join(md)


def _creditos(valor):
    return "—" if valor is None else f"{valor:,.0f} cr".replace(",", ".")


def _secao_naves(genero_id):
    caminho = RAIZ / "dados" / "generos" / genero_id / "naves.json"
    if not caminho.is_file():
        return ""
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    naves = dados.get("naves", [])
    hiper = dados.get("hiperespaco", {})

    def vel(n):
        v = n.get("velocidade", {})
        return ", ".join(f"{rot} {v[ch]}" for ch, rot in (("chao", "chão"), ("atmosfera", "ar"), ("espaco", "espaço"))
                         if ch in v)

    def arma(a):
        extras = [m for m in a.get("modificadores", []) if m != "À Distância"] + (["íon"] if a.get("ion") else [])
        return f"{a['nome']}: Dano {a['dano']}" + (f", {', '.join(extras)}" if extras else "")

    def linhas(filtro):
        out = []
        for n in naves:
            if not filtro(n):
                continue
            res = str(n["resistencia"]) + (f" ({n['escudos']} de escudos)" if n.get("escudos") else "") \
                + (", Impenetrável" if n.get("impenetravel") else "")
            armas = "; ".join(arma(a) for a in n.get("armas", [])) or "—"
            out.append([n["nome"], n["tamanho"], vel(n), str(n["defesa"]), res, armas, _creditos(n.get("preco"))])
        return out

    col = ["Nave", "Tamanho", "Velocidade", "Defesa", "Resistência", "Armas", "Preço"]
    md = ["## Naves, veículos e hiperespaço\n",
          f"*{dados.get('_fonte', '')}.*\n",
          "### Catálogo de naves e veículos\n",
          "#### Caças e transportes\n",
          _tabela_md(col, linhas(lambda n: "espaco" in n.get("velocidade", {}) and n["tamanho"] != "Incrível")),
          "\n#### Naves capitais\n",
          _tabela_md(col, linhas(lambda n: n["tamanho"] == "Incrível")),
          "\n#### Veículos terrestres e speeders\n",
          _tabela_md(col, linhas(lambda n: "espaco" not in n.get("velocidade", {})))]

    if hiper:
        md += ["\n### Tempos de viagem no hiperespaço [Casa]\n",
               _tabela_md(["Distância", "Exemplos", "×0,5", "×1", "×2", "×3", "×4"],
                          [[t["trecho"], t["exemplos"], t["por_classe"]["0.5"], t["por_classe"]["1"],
                            t["por_classe"]["2"], t["por_classe"]["3"], t["por_classe"]["4"]]
                           for t in hiper.get("tempos", [])])]
        md += ["\n" + f"- **{r['nome']}:** {r['texto']}" for r in hiper.get("rotas", [])]
        astro = hiper.get("astronavegacao", {})
        if astro:
            md += ["\n### Astronavegação (Saga, Tabela 13-1)\n",
                   f"*Perícia: {astro.get('pericia', '')}.*\n",
                   _tabela_md(["Situação", "CD / Mod.", "Observação"],
                              [[c["situacao"], c["cd"], c["observacao"]] for c in astro.get("cds", [])]),
                   f"\n**Erro de salto:** {astro.get('falha', '')}\n"]
    return "\n".join(md)


def _secao_comercio(genero_id):
    caminho = RAIZ / "dados" / "generos" / genero_id / "comercio.json"
    if not caminho.is_file():
        return ""
    c = json.loads(caminho.read_text(encoding="utf-8"))
    nomes_reg = {r["id"]: r["nome"] for r in c.get("regioes", [])}
    md = ["## Comércio galáctico e contrabando\n",
          f"*{c.get('_fonte', '')}.*\n",
          "### Regiões da galáxia\n",
          _tabela_md(["Região", "Mundos", "Tarifa", "Fiscalização", "Atracação"],
                     [[r["nome"], r["mundos"], f"{r['tarifa']}%", f"+{r['fiscalizacao']}",
                       f"{_creditos(r['atracacao'])}/dia"] for r in c.get("regioes", [])]),
          "\n### Mercadorias\n",
          _tabela_md(["Mercadoria", "Preço base (t)", "Restrição", "Barata em", "Procurada em"],
                     [[m["nome"], _creditos(m["preco"]), m["restricao"] or "—",
                       ", ".join(nomes_reg[i] for i in m["produz"]),
                       ", ".join(nomes_reg[i] for i in m["procura"])] for m in c.get("mercadorias", [])]),
          "\n### Humor do mercado (d20)\n",
          _tabela_md(["d20", "Estado", "Fator", "Por quê"],
                     [[h["d20"], h["estado"], f"×{h['fator']:g}".replace(".", ","), h["texto"]]
                      for h in c.get("humor_do_mercado", [])]),
          "\n### Esconderijos na nave\n",
          _tabela_md(["Esconderijo", "CD da busca", "Guarda", "Preço", "Instalar"],
                     [[e["nome"], str(e["cd"]),
                       "toda a carga" if e["capacidade"] >= 1 else f"{e['capacidade'] * 100:g}% da carga",
                       _creditos(e["preco"]), e["instalar"]] for e in c.get("esconderijos", [])]),
          "\n### Pego com a carga\n",
          _tabela_md(["Carga", "Consequência"],
                     [[x["restricao"], x["efeito"]] for x in c.get("consequencias", [])])]
    return "\n".join(md)


def _regras(nome):
    caminho = PASTA_REGRAS / f"{nome}.json"
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.is_file() else None


def _paragrafos(textos):
    return "\n\n".join(textos if isinstance(textos, list) else [textos])


def _modificadores_md(titulo, itens):
    if not itens:
        return ""
    md = [f"**{titulo}:**\n"]
    for m in itens:
        texto = " ".join(m["descricao"]) if isinstance(m["descricao"], list) else m["descricao"]
        md.append(f"- **{m['nome']}** ({m['custo']}): {texto}")
    return "\n".join(md) + "\n"


def _secao_vantagens(dados):
    vantagens = dados.get("vantagens_detalhes", [])
    if not vantagens:
        return ""
    md = ["## Vantagens\n",
          "Todas as vantagens do livro básico. Cada vantagem, ou cada graduação de uma vantagem graduada, custa "
          "1 PP. A seção 16 do texto diz quais combinam com o gênero.\n"]
    for v in vantagens:
        graduada = v.get("graduada")
        etiqueta = v.get("tipo", "")
        if graduada:
            etiqueta += f" · graduada ({graduada})" if isinstance(graduada, str) and graduada != "Sim" else " · graduada"
        md.append(f"### {v['nome']}\n\n*{etiqueta}.* {v['efeito']}\n")
        if v.get("descricao"):
            md.append(_paragrafos(v["descricao"]) + "\n")
    return "\n".join(md)


def _secao_efeitos():
    regras = _regras("efeitos")
    if not regras:
        return ""
    md = ["## Regras de poder: efeitos\n",
          f"*{regras.get('_fonte', '')}.* As magias, dons e traços do gerador são construídos com estes efeitos. "
          "Leia primeiro os parâmetros: eles valem para todos.\n",
          "### Parâmetros dos efeitos\n"]
    for p in regras.get("parametros", []):
        md.append(f"**{p['nome']}.** " + _paragrafos(p["descricao"]) + "\n")
    for e in regras["efeitos"]:
        md.append(f"### {e['nome']}\n")
        ficha = [("Tipo", e.get("tipo")), ("Ação", e.get("acao")), ("Alcance", e.get("alcance")),
                 ("Duração", e.get("duracao")), ("Resistência", e.get("resistencia")), ("Custo", e.get("custo"))]
        md.append(" · ".join(f"**{rotulo}:** {valor}" for rotulo, valor in ficha if valor) + "\n")
        md.append(_paragrafos(e.get("descricao", [])) + "\n")
        md.append(_modificadores_md("Extras", e.get("extras")))
        md.append(_modificadores_md("Falhas", e.get("falhas")))
    exemplos = regras.get("poderes_exemplo", [])
    if exemplos:
        md.append("### Poderes prontos do livro básico\n\nMontagens que o livro mostra com os efeitos acima: "
                  "servem de modelo para magias e dons novos.\n")
        md += [f"- **{p['nome']}** ({p['efeito']}; {p['custo']}): {p['descricao']}" for p in exemplos]
    return "\n".join(m for m in md if m)


def _secao_modificadores():
    regras = _regras("modificadores")
    if not regras:
        return ""
    md = ["## Regras de poder: modificadores\n", f"*{regras.get('_fonte', '')}.*\n",
          _paragrafos(regras.get("aplicando", [])) + "\n"]
    for titulo, chave in (("Extras", "extras"), ("Falhas", "falhas")):
        md.append(f"### {titulo}\n")
        for m in regras.get(chave, []):
            md.append(f"#### {m['nome']} ({m['custo']})\n\n" + _paragrafos(m["descricao"]) + "\n")
    return "\n".join(md)
