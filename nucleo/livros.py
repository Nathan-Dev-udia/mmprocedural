"""Livros do Jogador e do Mestre de cada gênero, em .docx.

O texto vem de dados/livros/<gênero>_<tipo>.md (Markdown). No fim, o programa acrescenta um apêndice montado
a partir dos JSON do gênero (classes, raças, poderes, equipamento, dinheiro, complicações e, no livro do mestre,
as regras de vantagens, efeitos e modificadores de dados/comum, as fichas-base dos NPCs e o bestiário), para os
catálogos nunca ficarem desatualizados em relação ao gerador.
"""

import io
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from . import formatter
from . import medidas
from . import player
from . import rules

PASTA_LIVROS = Path(__file__).parent.parent / "dados" / "livros"
TIPOS = {
    "jogador": "Livro do Jogador",
    "mestre": "Livro do Mestre",
    "classes": "Livro das Classes e Subclasses",
    "magias": "Livro das Magias e Dons",
    "alquimia": "Guia de Poções e Alquimia",
    "bestiario": "Livro do Bestiário",
}

AZUL = RGBColor(0x00, 0x6F, 0xAE)
AZUL_ESCURO = RGBColor(0x1F, 0x4E, 0x78)
AZUL_MEDIO = RGBColor(0x2E, 0x75, 0xB6)
CINZA_TEXTO = RGBColor(0x22, 0x22, 0x22)
CINZA_MUTED = RGBColor(0x7F, 0x8C, 0x8D)


def caminho_do_texto(genero_id, tipo):
    return PASTA_LIVROS / f"{genero_id}_{tipo}.md"


def livros_disponiveis(genero_id):
    """Tipos de livro ("jogador", "mestre") que têm texto para o gênero."""
    return [tipo for tipo in TIPOS if caminho_do_texto(genero_id, tipo).is_file()]


# ---------------------------------------------------------------- Markdown -> docx

_INLINE = re.compile(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|`[^`]+`)")


def _texto_limpo(texto):
    return re.sub(r"\\([$*_|#`\\-])", r"\1", texto)


def _texto_sem_markdown(texto):
    limpo = re.sub(r"\*\*(.+?)\*\*", r"\1", texto)
    limpo = re.sub(r"\*([^*\s][^*]*?)\*", r"\1", limpo)
    limpo = re.sub(r"`([^`]+)`", r"\1", limpo)
    return _texto_limpo(limpo).strip()


def _envolver_com_bookmark(paragrafo, bm_id, bm_name):
    bm_start = OxmlElement("w:bookmarkStart")
    bm_start.set(qn("w:id"), str(bm_id))
    bm_start.set(qn("w:name"), bm_name)
    bm_end = OxmlElement("w:bookmarkEnd")
    bm_end.set(qn("w:id"), str(bm_id))
    p = paragrafo._p
    if p.pPr is not None:
        p.pPr.addnext(bm_start)
    else:
        p.insert(0, bm_start)
    p.append(bm_end)


def _inline(paragrafo, texto, negrito=False, cor=None):
    """Acrescenta texto com **negrito**, *itálico* e `código` ao parágrafo."""
    for pedaco in _INLINE.split(texto):
        if not pedaco:
            continue
        if pedaco.startswith("**") and pedaco.endswith("**") and len(pedaco) > 4:
            run = paragrafo.add_run(_texto_limpo(pedaco[2:-2]))
            run.bold = True
            if cor:
                run.font.color.rgb = cor
        elif pedaco.startswith("`") and pedaco.endswith("`"):
            run = paragrafo.add_run(pedaco[1:-1])
            run.font.name = "Consolas"
            run.bold = negrito
            if cor:
                run.font.color.rgb = cor
        elif pedaco.startswith("*") and pedaco.endswith("*") and len(pedaco) > 2:
            run = paragrafo.add_run(_texto_limpo(pedaco[1:-1]))
            run.italic = True
            run.bold = negrito
            if cor:
                run.font.color.rgb = cor
        else:
            run = paragrafo.add_run(_texto_limpo(pedaco))
            run.bold = negrito
            if cor:
                run.font.color.rgb = cor


def _celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def _tabela(doc, linhas):
    cabecalho = _celulas(linhas[0])
    corpo = [_celulas(l) for l in linhas[1:] if not re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", l.strip())]
    colunas = len(cabecalho)
    tabela = doc.add_table(rows=1 + len(corpo), cols=colunas)
    tabela.style = "Table Grid"

    # Margens internas das células (padding) para diagramação limpa
    tblPr = tabela._tbl.tblPr
    tblCellMar = OxmlElement("w:tblCellMar")
    for lado, valor in [("top", "100"), ("bottom", "100"), ("left", "140"), ("right", "140")]:
        m = OxmlElement(f"w:{lado}")
        m.set(qn("w:w"), valor)
        m.set(qn("w:type"), "dxa")
        tblCellMar.append(m)
    tblPr.append(tblCellMar)

    # Configuração das linhas: repetir cabeçalho nas quebras de página e não quebrar linha no meio
    for idx_linha, row in enumerate(tabela.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if idx_linha == 0:
            trPr.append(OxmlElement("w:tblHeader"))

    celulas = tabela._cells
    for i, linha in enumerate([cabecalho] + corpo):
        eh_cabecalho = (i == 0)
        eh_par = (i % 2 == 0)
        for j in range(colunas):
            celula = celulas[i * colunas + j]
            celula.text = ""
            tcPr = celula._tc.get_or_add_tcPr()
            if eh_cabecalho:
                fundo = OxmlElement("w:shd")
                fundo.set(qn("w:val"), "clear")
                fundo.set(qn("w:fill"), "1F4E78")  # Azul escuro clássico de M&M
                tcPr.append(fundo)
            elif eh_par:
                fundo = OxmlElement("w:shd")
                fundo.set(qn("w:val"), "clear")
                fundo.set(qn("w:fill"), "F4F7FA")  # Zebra striping suave para leitura
                tcPr.append(fundo)

            paragrafo = celula.paragraphs[0]
            paragrafo.paragraph_format.space_before = Pt(2)
            paragrafo.paragraph_format.space_after = Pt(2)
            cor_texto = RGBColor(0xFF, 0xFF, 0xFF) if eh_cabecalho else None
            _inline(paragrafo, linha[j] if j < len(linha) else "", negrito=eh_cabecalho, cor=cor_texto)
            for run in paragrafo.runs:
                run.font.size = Pt(8.5 if colunas >= 4 else 9)
                if eh_cabecalho:
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    doc.add_paragraph()


def markdown_para_docx(texto, doc, bookmarks_por_linha=None):
    """Converte o Markdown dos livros (títulos, listas, tabelas, citações, ênfase) para o documento."""
    linhas = texto.splitlines()
    i = 0
    while i < len(linhas):
        linha = linhas[i].rstrip()
        if not linha.strip():
            i += 1
            continue
        if linha.lstrip().startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].lstrip().startswith("|"):
                bloco.append(linhas[i])
                i += 1
            _tabela(doc, bloco)
            continue
        titulo = re.match(r"^(#{1,6})\s+(.*)$", linha)
        if titulo:
            nivel = min(len(titulo.group(1)), 4)
            paragrafo = doc.add_heading(level=0 if nivel == 1 else nivel - 1)
            paragrafo.paragraph_format.keep_with_next = True
            _inline(paragrafo, titulo.group(2))
            if bookmarks_por_linha and i in bookmarks_por_linha:
                bm_id, bm_name = bookmarks_por_linha[i]
                _envolver_com_bookmark(paragrafo, bm_id, bm_name)
        elif re.fullmatch(r"-{3,}|\*{3,}", linha.strip()):
            pass   # separadores: os títulos já dividem as seções
        elif linha.startswith(">"):
            paragrafo = doc.add_paragraph(style="Quote")
            pPr = paragrafo._p.get_or_add_pPr()
            pBdr = OxmlElement("w:pBdr")
            left = OxmlElement("w:left")
            left.set(qn("w:val"), "single")
            left.set(qn("w:sz"), "24")  # 3pt
            left.set(qn("w:space"), "10")
            left.set(qn("w:color"), "1F4E78")
            pBdr.append(left)
            pPr.append(pBdr)

            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:fill"), "F0F4F8")  # Fundo sutil azulado
            pPr.append(shd)

            paragrafo.paragraph_format.left_indent = Pt(12)
            paragrafo.paragraph_format.right_indent = Pt(12)
            paragrafo.paragraph_format.space_before = Pt(4)
            paragrafo.paragraph_format.space_after = Pt(4)
            _inline(paragrafo, linha.lstrip("> ").strip())
        elif re.match(r"^\s*[-*]\s+", linha):
            recuo = len(linha) - len(linha.lstrip())
            paragrafo = doc.add_paragraph(style="List Bullet 2" if recuo >= 2 else "List Bullet")
            paragrafo.paragraph_format.space_before = Pt(0)
            paragrafo.paragraph_format.space_after = Pt(2)
            _inline(paragrafo, re.sub(r"^\s*[-*]\s+", "", linha))
        elif re.match(r"^\s*\d+\.\s+", linha):
            paragrafo = doc.add_paragraph(style="List Number")
            paragrafo.paragraph_format.space_before = Pt(0)
            paragrafo.paragraph_format.space_after = Pt(2)
            _inline(paragrafo, re.sub(r"^\s*\d+\.\s+", "", linha))
        else:
            paragrafo = doc.add_paragraph()
            paragrafo.paragraph_format.space_after = Pt(4)
            _inline(paragrafo, linha.strip())
        i += 1


# ---------------------------------------------------------------- apêndice gerado dos dados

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


def _ficha_da_faixa(dados, faixa):
    """A ficha-base de um arquétipo, sem módulos e no NP da faixa, no formato dos blocos do gerador."""
    from .generator import aplicar_modulos
    from . import validator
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
    from .generator import nps_disponiveis, tipos_do_arquetipo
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
    from . import bestiario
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
    from . import bestiario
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
    from . import bestiario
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
    caminho = Path(__file__).parent.parent / "dados" / "generos" / genero_id / "naves.json"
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
    caminho = Path(__file__).parent.parent / "dados" / "generos" / genero_id / "comercio.json"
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


PASTA_REGRAS = Path(__file__).parent.parent / "dados" / "comum" / "regras"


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


_MARCADOR = re.compile(r"^\{\{(classe|subclasse|escola|poder|alquimia):([^}]+)\}\}$", re.M)


def _dados_alquimia(genero_id):
    caminho = Path(__file__).parent.parent / "dados" / "generos" / genero_id / "alquimia.json"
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


# ---------------------------------------------------------------- documento

def _coletar_entradas_sumario(corpo_md, apendice_md):
    """Coleta títulos de capítulos/seções para o Sumário e mapeia índices de linha para bookmarks."""
    entradas = []
    bm_corpo = {}
    bm_apendice = {}
    bm_id = 0

    for i, linha in enumerate(corpo_md.splitlines()):
        m = re.match(r"^(#{1,6})\s+(.*)$", linha.rstrip())
        if not m:
            continue
        nivel_md = len(m.group(1))
        if nivel_md in (2, 3):
            bm_id += 1
            bm_name = f"_toc_{bm_id}"
            entradas.append((1 if nivel_md == 2 else 2, _texto_sem_markdown(m.group(2)), bm_id, bm_name))
            bm_corpo[i] = (bm_id, bm_name)

    for i, linha in enumerate(apendice_md.splitlines()):
        m = re.match(r"^(#{1,6})\s+(.*)$", linha.rstrip())
        if not m:
            continue
        nivel_md = len(m.group(1))
        if nivel_md in (1, 2):
            bm_id += 1
            bm_name = f"_toc_{bm_id}"
            entradas.append((1 if nivel_md == 1 else 2, _texto_sem_markdown(m.group(2)), bm_id, bm_name))
            bm_apendice[i] = (bm_id, bm_name)

    return entradas, bm_corpo, bm_apendice


def _habilitar_atualizacao_campos(doc):
    """Marca updateFields=true para Word/LibreOffice atualizarem os números de página do sumário ao abrir."""
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)


def _run_xml(texto="", negrito=False, tamanho_pt=9, cor_hex="222222"):
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    rPr.append(rFonts)
    if negrito:
        rPr.append(OxmlElement("w:b"))
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(tamanho_pt * 2)))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(tamanho_pt * 2)))
    rPr.append(sz)
    rPr.append(szCs)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), cor_hex)
    rPr.append(color)
    r.append(rPr)
    if texto:
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = texto
        r.append(t)
    return r


def _adicionar_sumario(doc, entradas):
    """Insere Sumário clicável com tabulação pontilhada e campos PAGEREF."""
    if not entradas:
        return
    p_tit = doc.add_paragraph()
    p_tit.paragraph_format.space_before = Pt(6)
    p_tit.paragraph_format.space_after = Pt(2)
    p_tit.paragraph_format.keep_with_next = True
    r_tit = p_tit.add_run("Sumário")
    r_tit.font.name = "Calibri"
    r_tit.font.size = Pt(15)
    r_tit.bold = True
    r_tit.font.color.rgb = AZUL_ESCURO

    p_dica = doc.add_paragraph()
    p_dica.paragraph_format.space_after = Pt(8)
    r_dica = p_dica.add_run(
        "Clique em qualquer título para ir direto à seção. No Word ou LibreOffice, os números de página são "
        "atualizados automaticamente ao abrir (ou com botão direito → Atualizar campo)."
    )
    r_dica.font.name = "Calibri"
    r_dica.font.size = Pt(8.5)
    r_dica.italic = True
    r_dica.font.color.rgb = CINZA_MUTED

    secao = doc.sections[0]
    largura_util = secao.page_width - secao.left_margin - secao.right_margin

    for nivel, titulo, _, bm_name in entradas:
        p = doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(largura_util, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if nivel == 1:
            p.paragraph_format.left_indent = Pt(0)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(1)
            tam, neg, cor_hex = 9.5, True, "1F4E78"
        else:
            p.paragraph_format.left_indent = Pt(14)
            p.paragraph_format.space_before = Pt(0.5)
            p.paragraph_format.space_after = Pt(0.5)
            tam, neg, cor_hex = 9, False, "222222"

        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("w:anchor"), bm_name)
        hyperlink.set(qn("w:history"), "1")

        hyperlink.append(_run_xml(titulo, negrito=neg, tamanho_pt=tam, cor_hex=cor_hex))

        r_tab = _run_xml(negrito=neg, tamanho_pt=tam, cor_hex=cor_hex)
        r_tab.append(OxmlElement("w:tab"))
        hyperlink.append(r_tab)

        r_beg = OxmlElement("w:r")
        fc_beg = OxmlElement("w:fldChar")
        fc_beg.set(qn("w:fldCharType"), "begin")
        r_beg.append(fc_beg)
        hyperlink.append(r_beg)

        r_ins = OxmlElement("w:r")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = f" PAGEREF {bm_name} \\h "
        r_ins.append(instr)
        hyperlink.append(r_ins)

        r_sep = OxmlElement("w:r")
        fc_sep = OxmlElement("w:fldChar")
        fc_sep.set(qn("w:fldCharType"), "separate")
        r_sep.append(fc_sep)
        hyperlink.append(r_sep)

        hyperlink.append(_run_xml("·", negrito=False, tamanho_pt=9, cor_hex="7F8C8D"))

        r_end = OxmlElement("w:r")
        fc_end = OxmlElement("w:fldChar")
        fc_end.set(qn("w:fldCharType"), "end")
        r_end.append(fc_end)
        hyperlink.append(r_end)

        p._p.append(hyperlink)

    doc.add_page_break()


def gerar_livro(dados, tipo, versao=""):
    """.docx do livro com diagramação e estilos profissionais de livro de RPG."""
    genero_id = dados["genero"]["id"]
    caminho = caminho_do_texto(genero_id, tipo)
    if tipo not in TIPOS or not caminho.is_file():
        raise FileNotFoundError(f"Não há {TIPOS.get(tipo, tipo)} para o gênero {dados['genero']['nome']}.")
    doc = Document()

    # 1. Margens de 2 cm (~56 pt) e cabeçalhos/rodapés
    secao = doc.sections[0]
    secao.top_margin = Pt(56)
    secao.bottom_margin = Pt(56)
    secao.left_margin = Pt(56)
    secao.right_margin = Pt(56)
    secao.different_first_page_header_footer = True

    # Cabeçalho nas páginas seguintes
    cabecalho = secao.header
    p_cab = cabecalho.paragraphs[0]
    p_cab.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_cab = p_cab.add_run(f"{TIPOS[tipo]} — {dados['genero']['nome']} | Mutantes & Malfeitores 3ª Ed.")
    run_cab.font.name = "Calibri"
    run_cab.font.size = Pt(8.5)
    run_cab.font.color.rgb = CINZA_MUTED

    # Rodapé nas páginas seguintes com numeração dinâmica de página
    rodape_sec = secao.footer
    p_rod = rodape_sec.paragraphs[0]
    p_rod.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_rod = p_rod.add_run(f"{TIPOS[tipo]} · Página ")
    run_rod.font.name = "Calibri"
    run_rod.font.size = Pt(8.5)
    run_rod.font.color.rgb = CINZA_MUTED
    run_pag = p_rod.add_run()
    run_pag.font.name = "Calibri"
    run_pag.font.size = Pt(8.5)
    run_pag.font.color.rgb = CINZA_MUTED
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run_pag._r.append(fld)

    # 2. Tipografia e hierarquia de estilos
    estilo_normal = doc.styles["Normal"]
    estilo_normal.font.name = "Calibri"
    estilo_normal.font.size = Pt(10)
    estilo_normal.font.color.rgb = CINZA_TEXTO
    estilo_normal.paragraph_format.line_spacing = 1.15
    estilo_normal.paragraph_format.space_after = Pt(4)

    hierarquia_titulos = {
        "Title": (Pt(20), AZUL_ESCURO, Pt(14), Pt(6)),
        "Heading 1": (Pt(15), AZUL_ESCURO, Pt(12), Pt(4)),
        "Heading 2": (Pt(12.5), AZUL_MEDIO, Pt(9), Pt(3)),
        "Heading 3": (Pt(11), AZUL_ESCURO, Pt(6), Pt(2)),
    }
    for nome_h, (tam, cor, antes, depois) in hierarquia_titulos.items():
        if nome_h in doc.styles:
            h = doc.styles[nome_h]
            h.font.name = "Calibri"
            h.font.size = tam
            h.font.bold = True
            h.font.color.rgb = cor
            h.paragraph_format.space_before = antes
            h.paragraph_format.space_after = depois
            h.paragraph_format.keep_with_next = True

    for nome_lista in ["List Bullet", "List Bullet 2", "List Number"]:
        if nome_lista in doc.styles:
            l_style = doc.styles[nome_lista]
            l_style.paragraph_format.space_before = Pt(0)
            l_style.paragraph_format.space_after = Pt(2)
            l_style.paragraph_format.line_spacing = 1.1

    # 3. Cabeçalho de capa do livro
    capa = doc.add_paragraph()
    capa.alignment = WD_ALIGN_PARAGRAPH.CENTER
    capa.paragraph_format.space_before = Pt(12)
    capa.paragraph_format.space_after = Pt(2)

    run_pre = capa.add_run("MUTANTES & MALFEITORES 3ª EDIÇÃO\n")
    run_pre.font.size = Pt(9.5)
    run_pre.bold = True
    run_pre.font.color.rgb = AZUL_MEDIO

    run = capa.add_run(f"{TIPOS[tipo]} · {dados['genero']['nome']}")
    run.bold = True
    run.font.size = Pt(20)
    run.font.color.rgb = AZUL_ESCURO

    rodape = doc.add_paragraph()
    rodape.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rodape.paragraph_format.space_after = Pt(16)
    r_rod = rodape.add_run(f"Mutantes & Malfeitores 3ª edição · Gerador de fichas{f' versão {versao}' if versao else ''} · Consulta Rápida")
    r_rod.italic = True
    r_rod.font.size = Pt(9)
    r_rod.font.color.rgb = CINZA_MUTED

    # 4. Sumário, Conteúdo do livro e Apêndice
    corpo_md = expandir_marcadores(caminho.read_text(encoding="utf-8"), dados)
    apendice_md = apendice(dados, tipo)
    entradas_sumario, bm_corpo, bm_apendice = _coletar_entradas_sumario(corpo_md, apendice_md)
    _habilitar_atualizacao_campos(doc)
    _adicionar_sumario(doc, entradas_sumario)

    markdown_para_docx(corpo_md, doc, bm_corpo)
    doc.add_page_break()
    markdown_para_docx(apendice_md, doc, bm_apendice)

    saida = io.BytesIO()
    doc.save(saida)
    return saida.getvalue()
