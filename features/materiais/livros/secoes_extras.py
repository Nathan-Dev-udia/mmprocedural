"""Marcadores dinâmicos ({{classe}}, {{subclasse}}, {{poder}}, {{alquimia}}) e montagem de apêndices."""

import json
import re

from core import formatter
from core import medidas
from core.caminhos import RAIZ
from core.geracao import player
from features.materiais.livros.secoes_base import (
    NOMES_DAS_HABILIDADES,
    ROTULOS_DO_QUE_TROCA,
    _habilidades,
    _nomes,
    _peso_e_velocidade,
    _preco_fantasia,
    _resumo_do_item,
    _secao_arquetipos,
    _secao_arquetipos_resumo,
    _secao_complicacoes,
    _secao_dinheiro,
    _secao_equipamento,
    _secao_medidas,
    _secao_poderes,
    _secao_racas,
    _tabela_md,
)
from features.materiais.livros.secoes_mestre import (
    _secao_bestiario,
    _secao_bestiario_indice,
    _secao_comercio,
    _secao_efeitos,
    _secao_modificadores,
    _secao_naves,
    _secao_npcs,
    _secao_vantagens,
)

_MARCADOR = re.compile(r"^\{\{(classe|subclasse|escola|poder|alquimia):([^}]+)\}\}$", re.M)


def _passo_legivel(texto):
    """'pericia:Atletismo' -> 'Atletismo'; 'habilidade:For' -> 'Força'; 'defesa:Vontade' -> 'Vontade'."""
    tipo, _, nome = texto.partition(":")
    return NOMES_DAS_HABILIDADES.get(nome, nome) if tipo == "habilidade" else nome


def _magias_com_estatistica(dados, ids):
    poderes = dados["poderes_do_genero"]
    return "; ".join(f"{poderes[i]['nome']} ({poderes[i]['estatistica']})" if poderes[i].get("estatistica")
                     else poderes[i]["nome"] for i in ids if i in poderes)


def _np_minimo(dados, arq, foco):
    """O NP mínimo da subclasse (player.np_minimo), ou None quando ela vale desde o menor NP do gênero."""
    minimo = player.np_minimo(dados, arq, foco)
    return minimo if minimo > dados["configuracoes"]["nps_jogador"][0] else None


def _bloco_da_classe(dados, arq):
    """Resumo da classe, montado dos dados (o que o gerador usa)."""
    magias = arq.get("implantes", {})
    linhas = [f"- **Habilidades:** {_habilidades(arq)}.",
              "- **Perícias:** " + (", ".join(_passo_legivel(p) for p in arq["prioridades"]
                                             if p.startswith("pericia:")) or "—") + ".",
              f"- **Vantagens essenciais:** {', '.join(arq['vantagens_essenciais']) or '—'}; "
              f"opcionais: {', '.join(arq['vantagens_opcionais']) or '—'}."]
    if magias.get("essenciais") or magias.get("opcionais"):
        linhas.append(f"- **Magias e dons essenciais:** {_magias_com_estatistica(dados, magias.get('essenciais', [])) or '—'}.")
        if magias.get("opcionais"):
            linhas.append(f"- **Magias e dons opcionais:** {_nomes(dados, magias['opcionais'], 'poderes_do_genero')}.")
    linhas.append(f"- **Armas:** {_nomes(dados, arq['armas'].get('principais', []))}; "
                  f"secundárias: {_nomes(dados, arq['armas'].get('secundarias', []))}.")
    linhas.append(f"- **Itens:** {_nomes(dados, arq['itens'].get('essenciais', []))}.")
    return "**Na ficha:**\n\n" + "\n".join(linhas) + "\n"


def _bloco_da_subclasse(dados, arq, foco, minimo=None):
    """O que a subclasse (ou a escola de uma subclasse) acrescenta ou troca, montado dos dados.

    minimo: o NP mínimo a mostrar (None: a subclasse vale desde o menor NP do gênero, ou a escola pede o mesmo
    que a subclasse, que já disse).
    """
    linhas = []
    if minimo:
        rotulo_poderes = dados["configuracoes"].get("rotulo_poderes", "Poderes").lower()
        linhas.append(f"- **NP mínimo:** {minimo} (abaixo disso, {rotulo_poderes} essenciais não cabem nos pontos).")
    if foco.get("vantagens"):
        linhas.append(f"- **Vantagens:** {', '.join(foco['vantagens'])}.")
    if foco.get("implantes"):
        linhas.append(f"- **Magias e dons:** {_magias_com_estatistica(dados, foco['implantes'])}.")
    itens = foco.get("armas", []) + foco.get("itens", []) + foco.get("substitui", {}).get("armas", {}).get("principais", [])
    if itens:
        linhas.append(f"- **Itens:** {_nomes(dados, list(dict.fromkeys(itens)))}.")
    if foco.get("prioridades"):
        linhas.append("- **Prioriza:** " + ", ".join(_passo_legivel(p) for p in foco["prioridades"]) + ".")
    substitui = foco.get("substitui", {})
    habilidades = _habilidades(player.arquetipo_com_foco(arq, foco), foco)
    if habilidades != _habilidades(arq):
        linhas.append(f"- **Habilidades:** {habilidades}.")
    trocados = [ROTULOS_DO_QUE_TROCA[c] for c in sorted(substitui) if c in ROTULOS_DO_QUE_TROCA and c != "prioridades"]
    if trocados:
        linhas.append(f"- **Troca da classe:** {', '.join(trocados)}.")
    if substitui.get("implantes", {}).get("essenciais"):
        linhas.append(f"- **Magias e dons no lugar dos da classe:** "
                      f"{_magias_com_estatistica(dados, substitui['implantes']['essenciais'])}.")
    for falha in foco.get("falhas", []):
        linhas.append(f"- **Falha:** {falha['nome']} ({falha['custo']} PP no arranjo {falha['arranjo']}).")
    return "**Na ficha:**\n\n" + "\n".join(linhas or ["- Usa a classe como ela é."]) + "\n"


def _quem_usa_poder(dados, pid):
    """Classes, subclasses, escolas e raças que usam o poder no gerador."""
    usos = []
    for arq in dados["jogador"]["arquetipos"].values():
        imp = arq.get("implantes", {})
        if pid in imp.get("essenciais", []):
            usos.append(f"{arq['nome']} (essencial)")
        elif pid in imp.get("opcionais", []):
            usos.append(f"{arq['nome']} (opcional)")
        for foco in arq.get("focos", []):
            foco_pids = foco.get("implantes", []) + foco.get("substitui", {}).get("implantes", {}).get("essenciais", [])
            if pid in foco_pids:
                usos.append(f"{arq['nome']}: {foco['nome']}")
            for var in foco.get("variantes", []):
                if pid in var.get("implantes", []):
                    usos.append(f"{arq['nome']}: {var['nome']}")
    for raca in dados["jogador"].get("racas", {}).values():
        if pid in raca.get("poderes", []):
            usos.append(f"Raça {raca['nome']}")
    return usos


def _alcance_e_area(item, poder):
    """Resume alcance, distância em metros no NP e área do efeito, a partir da estatística e graduação."""
    est = item.get("estatistica", "")
    grad = poder.get("graduacao") or 1
    curto, medio, longo = grad * 7.5, grad * 15, grad * 30
    faixa = f"{curto:g} m (curto) · {medio:g} m (médio, –2) · {longo:g} m (longo, –5)"
    partes = []
    if "à Percepção" in est or "Distância de Percepção" in est:
        partes.append("À Percepção (qualquer alvo visível)")
    elif "à Distância" in est:
        partes.append(f"À Distância — {faixa}")
    elif "Teleporte" in est:
        partes.append(f"Teleporte — até {medidas.distancia(grad)}")
    elif "corpo a corpo" in est:
        partes.append("Corpo a corpo (toque)")
    elif "Cura" in est:
        partes.append("Toque (ou pessoal)")
    else:
        partes.append("Pessoal")

    if "Área Explosão" in est:
        partes.append("Área Explosão (raio de 9 m)")
    elif "Área Nuvem" in est:
        partes.append("Área Nuvem (raio de 4,5 m)")
    elif "Área Cone" in est:
        partes.append("Área Cone (18 m de comprimento)")
    return "; ".join(partes)


def _testes_do_poder(item, poder):
    """Resume teste de ataque e CD de resistência no NP padrão."""
    ataque = poder.get("ataque")
    if not ataque:
        return None
    efeito = ataque["efeito"]
    cd_base = 15 if ataque["efeito_nome"] == "Dano" else 10
    cd = cd_base + efeito
    resist = ataque["resistido_por"]
    est = item.get("estatistica", "")
    if ataque["tipo"] == "area":
        return (f"Sem teste de ataque; alvos na área fazem Esquiva CD {10 + efeito} para metade e resistem "
                f"com {resist} CD {cd} (CD {cd_base + efeito // 2} se passarem na Esquiva)")
    if "à Percepção" in est or "Distância de Percepção" in est:
        return f"Sem teste de ataque (basta ver o alvo); alvo resiste com {resist} CD {cd}"
    pericia = ataque.get("pericia") or item.get("pericia")
    if pericia:
        return f"Ataque com {pericia}; alvo resiste com {resist} CD {cd}"
    return f"Alvo resiste com {resist} CD {cd}"


def _bloco_do_poder(dados, pid):
    """Resumo do poder/magia, montado dos dados (o que o gerador usa)."""
    item = dados["poderes_do_genero"][pid]
    np = dados["configuracoes"].get("np_padrao_jogador", 6)
    poder = player.poder_do_genero(dados, pid, np)
    grad = "acompanha o NP" if "graduacao_np" in item else "graduação fixa"
    arranjo = item.get("arranjo")
    custo_arranjo = " (ou 1 PP como poder alternativo no arranjo)" if arranjo else ""
    linhas = [
        f"- **Efeito:** {poder['nome']}.",
        f"- **Custo (NP {np}):** {poder['custo_informado']} PP ({grad}){custo_arranjo}.",
        f"- **Alcance e área (NP {np}):** {_alcance_e_area(item, poder)}.",
    ]
    testes = _testes_do_poder(item, poder)
    if testes:
        linhas.append(f"- **Testes e CD (NP {np}):** {testes}.")
    linhas.append(f"- **Arranjo:** {arranjo or 'Nenhum (fica de fora do arranjo)'}.")
    usos = _quem_usa_poder(dados, pid)
    linhas.append(f"- **Quem usa no gerador:** {', '.join(usos) if usos else 'Escolha manual'}.")
    return "**Na ficha:**\n\n" + "\n".join(linhas) + "\n"


def _dados_alquimia(genero_id):
    caminho = RAIZ / "dados" / "generos" / genero_id / "alquimia.json"
    if not caminho.is_file():
        return {}
    return json.loads(caminho.read_text(encoding="utf-8"))


def _secao_alquimia(genero_id, secao):
    """Monta seções do Guia de Poções e Alquimia direto de alquimia.json."""
    alq = _dados_alquimia(genero_id)
    if not alq:
        return ""
    if secao == "regras":
        blocos = []
        for regra in alq.get("regras", []):
            blocos.append(f"### {regra['titulo']}\n")
            for linha in regra["descricao"].splitlines():
                linha = linha.strip()
                if not linha:
                    continue
                if linha.startswith("•"):
                    blocos.append("- " + linha[1:].strip())
                else:
                    blocos.append(linha)
            blocos.append("")
        return "\n".join(blocos)

    if secao == "pocoes":
        linhas = [[
            p["nome"], p["tipo"], f"CD {p['cd']}", p["tempo"], p["duracao"],
            p["preco"], formatter.peso(p["peso"]),
        ] for p in alq.get("pocoes", [])]
        md = [_tabela_md(["Poção / Elixir", "Tipo", "Preparo", "Tempo", "Duração", "Preço", "Peso"], linhas)]
        for p in alq.get("pocoes", []):
            md.append(f"### {p['nome']}\n")
            md.append(f"- **Tipo:** {p['tipo']} · **Preparo:** CD {p['cd']} ({p['tempo']}) · "
                      f"**Duração:** {p['duracao']} · **Preço:** {p['preco']} · **Peso:** {formatter.peso(p['peso'])}.")
            md.append(f"- **Receita:** {p['ingrediente']} + {p['base_ervas']}.")
            md.append(f"- **Efeito:** {p['efeito']}")
            md.append(f"- **Toxicidade:** {p['toxicidade']}\n")
        return "\n".join(md)

    if secao == "oleos":
        linhas = [[
            o["nome"], o["alvo"], f"CD {o['cd']}", o["duracao"], o["preco"], formatter.peso(o["peso"]),
        ] for o in alq.get("oleos", [])]
        md = [_tabela_md(["Óleo", "Alvo", "Preparo", "Duração", "Preço", "Peso"], linhas)]
        for o in alq.get("oleos", []):
            md.append(f"### {o['nome']}\n")
            md.append(f"- **Alvo:** {o['alvo']} (ex.: {o['exemplos']}).")
            md.append(f"- **Preparo:** CD {o['cd']} ({o['tempo']}) · **Duração:** {o['duracao']} · "
                      f"**Preço:** {o['preco']} · **Peso:** {formatter.peso(o['peso'])}.")
            md.append(f"- **Receita:** {o['ingrediente']} + {o['base']}.")
            md.append(f"- **Efeito:** {o['efeito']}\n")
        return "\n".join(md)

    if secao == "bombas":
        linhas = [[
            b["nome"], b["area"], f"CD {b['cd']}", b["tempo"], b["preco"], formatter.peso(b["peso"]),
        ] for b in alq.get("bombas", [])]
        md = [_tabela_md(["Bomba", "Área", "Preparo", "Tempo", "Preço", "Peso"], linhas)]
        for b in alq.get("bombas", []):
            md.append(f"### {b['nome']}\n")
            md.append(f"- **Área:** {b['area']} · **Preparo:** CD {b['cd']} ({b['tempo']}) · "
                      f"**Preço:** {b['preco']} · **Peso:** {formatter.peso(b['peso'])}.")
            md.append(f"- **Receita:** {b['ingrediente']} + {b['base']}.")
            md.append(f"- **Efeito:** {b['efeito']}\n")
        return "\n".join(md)

    if secao == "ingredientes":
        linhas = [[
            i["criatura"], i["reagente"], i["usos"], i["preco"], formatter.peso(i["peso"]),
        ] for i in alq.get("ingredientes", [])]
        return _tabela_md(["Criatura", "Reagente", "Receitas em que entra", "Preço", "Peso"], linhas)

    if secao == "taverna":
        linhas = [[
            t["categoria"], t["item"], t["preco"], t["estilo"], t["detalhes"],
        ] for t in alq.get("taverna", [])]
        return _tabela_md(["Categoria", "Item", "Preço", "Estilo", "Detalhes"], linhas)

    if secao == "servicos":
        linhas = [[
            s["categoria"], s["servico"], s["preco_base"], s["unidade"], s["regras"],
        ] for s in alq.get("servicos_contratos", [])]
        return _tabela_md(["Categoria", "Serviço / Contrato", "Preço", "Unidade", "Regras"], linhas)

    return ""


def _secao_alquimista_catalogo(dados):
    """Itens de comércio Alquimista, ferramentas de alquimia e kits de bruxo no catálogo."""
    catalogo = player.catalogo_do_jogador(dados)
    itens = [
        item for item in catalogo
        if item.get("comercio") == "Alquimista"
        or item["id"] in ("suprimentos_alquimista", "kit_herbalismo", "kit_envenenador",
                          "kit_bruxo", "kit_bruxo_vibora", "kit_bruxo_urso")
    ]
    linhas = [[
        item["nome"],
        item.get("categoria", "—"),
        _preco_fantasia(item.get("preco")),
        _peso_e_velocidade(dados, item),
        _resumo_do_item(dados, item),
    ] for item in itens]
    return ("## Itens do Alquimista e Kits no Catálogo\n\n"
            + _tabela_md(["Item", "Categoria", "Preço", "Peso", "Resumo no gerador"], linhas))


def marcadores_esperados(dados):
    """Todos os marcadores que o Livro das Classes precisa ter: um por classe, subclasse e escola."""
    esperados = []
    for arq in dados["jogador"]["arquetipos"].values():
        esperados.append(f"classe:{arq['id']}")
        for foco in arq["focos"]:
            esperados.append(f"subclasse:{arq['id']}:{foco['id']}")
            esperados += [f"escola:{arq['id']}:{foco['id']}:{v['id']}" for v in foco.get("variantes", [])]
    return esperados


def marcadores_de_poderes(dados):
    """Todos os marcadores de poderes que o Livro das Magias precisa ter."""
    return [f"poder:{pid}" for pid in dados.get("poderes_do_genero", {})]


def expandir_marcadores(texto, dados):
    """Troca {{classe:barbaro}}, {{subclasse:barbaro:totemico}}, {{escola:...}} e {{poder:bola_de_fogo}} pelo
    resumo montado dos dados, para o texto escrito à mão nunca desatualizar em relação ao gerador."""
    arquetipos = dados["jogador"]["arquetipos"]

    def trocar(m):
        tipo, ids = m.group(1), m.group(2).split(":")
        if tipo == "alquimia":
            return _secao_alquimia(dados["genero"]["id"], ids[0])
        if tipo == "poder":
            return _bloco_do_poder(dados, ids[0])
        arq = arquetipos[ids[0]]
        if tipo == "classe":
            return _bloco_da_classe(dados, arq)
        foco = next(f for f in arq["focos"] if f["id"] == ids[1])
        minimo_da_subclasse = _np_minimo(dados, arq, foco)
        if tipo == "subclasse":
            return _bloco_da_subclasse(dados, arq, foco, minimo_da_subclasse)
        variante = next(v for v in foco["variantes"] if v["id"] == ids[2])
        minimo = _np_minimo(dados, arq, player.foco_com_variante(arq, foco, variante))
        return _bloco_da_subclasse(dados, arq, variante, minimo if minimo != minimo_da_subclasse else None)

    return _MARCADOR.sub(trocar, texto)


def apendice(dados, tipo):
    """Markdown do apêndice gerado dos dados do gênero."""
    from features.materiais.livros.gerador import caminho_do_texto

    genero_id = dados["genero"]["id"]
    if tipo == "alquimia":
        abertura = ("# Apêndice: catálogo do gênero\n\n*Montado automaticamente a partir dos dados do gerador, no "
                    "momento do download: preços e pesos são os mesmos que o site usa.*\n")
        return abertura + _secao_alquimista_catalogo(dados) + "\n" + _secao_medidas()
    if tipo == "bestiario":
        abertura = ("# Apêndice: catálogo do gênero\n\n*Fichas completas do Bestiário montadas automaticamente a "
                    "partir dos arquivos de dados/bestiario/ no momento do download.*\n")
        return abertura + _secao_bestiario(genero_id)
    if tipo in ("classes", "magias"):
        abertura = ("# Apêndice: catálogo do gênero\n\n*Montado automaticamente a partir dos dados do gerador, no "
                    "momento do download: os custos são os mesmos que o site usa.*\n")
        return abertura + _secao_poderes(dados)
    if tipo == "mestre":
        secoes = [
            _secao_naves(genero_id),
            _secao_comercio(genero_id),
            _secao_npcs(dados),
            _secao_bestiario_indice(genero_id),
            _secao_vantagens(dados),
            _secao_efeitos(),
            _secao_modificadores(),
        ]
    else:
        arquetipos = (_secao_arquetipos_resumo(dados)
                      if caminho_do_texto(genero_id, "classes").is_file()
                      else _secao_arquetipos(dados))
        secoes = [arquetipos, _secao_racas(dados), _secao_poderes(dados), _secao_equipamento(dados),
                  _secao_dinheiro(dados), _secao_complicacoes(dados)]
    abertura = ("# Apêndice: catálogo do gênero\n\n*Montado automaticamente a partir dos dados do gerador, no momento "
                "do download: os números são os mesmos que o site usa.*\n")
    return abertura + "\n".join(s for s in secoes if s)
