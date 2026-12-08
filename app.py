"""Servidor Flask do gerador de NPCs.

Rode com:  python app.py
A página abre sozinha no navegador.
"""

import io
import json
import os
import random
import re
import subprocess
import threading
import unicodedata
import webbrowser
import zipfile
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, request, send_file
from markupsafe import Markup, escape

from nucleo import (bestiario, bestiario_docx, bestiario_pdf, companheiros, data_loader, docx_export, escudo, escudo_pdf, escudo_xlsx, formatter, generator, herois,
                    herois_pdf, livros, medidas, pdf_export, planilhas, player, referencia, referencia_pdf, validator, viagem)

# Entre o texto da ficha e a referência do personagem, no TXT.
SEPARADOR_DA_REFERENCIA = "\n\n" + "=" * 60 + "\n\n"

app = Flask(__name__)
PASTA_LIVROS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "livros")
# Planilhas feitas à mão; as dos gêneros em planilhas.GERADAS saem dos dados na hora.
PASTA_REFERENCIAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "referencias")
PLANILHAS_POR_GENERO = {
    "fantasia": {
        "pocoes": os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "generos", "fantasia", "pocoes.xlsx"),
    },
    "escola_de_magia": {
        "pocoes": os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "generos", "escola_de_magia", "pocoes.xlsx"),
    },
}
NOMES_DAS_PLANILHAS = {"armas": "Armas", "itens": "Itens", "poderes": "Poderes", "pocoes": "Poções e Alquimia"}


def planilhas_disponiveis(genero_id):
    tipos = []
    if genero_id in planilhas.GERADAS:
        tipos.extend(planilhas.GERADAS[genero_id])
    if genero_id in PLANILHAS_POR_GENERO:
        tipos.extend([tipo for tipo, caminho in PLANILHAS_POR_GENERO[genero_id].items() if os.path.isfile(caminho)])
    return tipos

# Versão mostrada no rodapé. Suba a cada entrega: 1.0 original, 1.1 passo a passo, 1.2 quantidades, 1.3 fantasia,
# 1.4 distribuição dos pontos parecida com a dos arquétipos do livro, 1.5 subclasses e tipo de NPC, 1.6 goblinoides e caçador de monstros, 1.7 livros do faroeste e da fantasia,
# 1.8 planilhas de armas e itens, magias na ficha e livros montados mais rápido, 1.9 escolas do bruxo caçador de monstros,
# 1.10 catálogo da fantasia ampliado com peso, massa e Velocidade, planilhas de armas, itens e poderes geradas dos
# dados e Tabela de Medidas, 1.11 heróis conhecidos (fichas prontas da Marvel e da DC para buscar e consultar),
# 1.12 Escudo do Mestre da fantasia (página, impressão, PDF e planilha),
# 1.13 Gênero Escola de Magia completo (gerador, escudo, livros, quadribol e planilhas),
# 1.14 divindades da fantasia (panteões grego, nórdico, egípcio e maia),
# 1.15 19 subclasses do compêndio (guerreiro, bárbaro, monge e mago),
# 1.16 mais 26 subclasses do compêndio (clérigo, ladino, paladino, bruxo, patrulheiro, bardo, feiticeiro e druida),
# 1.17 classe Artífice (Alquimista, Armeiro, Artilheiro e Ferreiro de batalha),
# 1.18 referência do personagem no fim do PDF, do DOCX e do TXT,
# 1.19 NP mínimo por subclasse, nível da campanha e livros atualizados com os dois,
# 1.20 ataque de oportunidade, Recuar, flanco e tiro em corpo a corpo em todos os gêneros, e versão no canto do site,
# 1.21 escada da visão no escuro (graus 1 a 4), luz, quedas e saltos na fantasia,
# 1.22 toxicidade dos elixires na fantasia (livros, Escudo e planilha),
# 1.23 combate em massa, estilos de combate, desastres e encontros na fantasia; abas Batalha e Desastres no Escudo.
VERSAO = "1.23.0"


def _commit_atual():
    """Commit em execução: o Render informa em RENDER_GIT_COMMIT; rodando local, pergunta ao git."""
    commit = os.environ.get("RENDER_GIT_COMMIT", "")
    if not commit:
        try:
            commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=2,
                                    cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            commit = ""
    return commit[:7]


COMMIT = _commit_atual()


@app.context_processor
def versao_do_programa():
    # Livros (do Jogador e do Mestre) de cada gênero, para os botões de download e o rodapé.
    todos_os_livros = [{"genero": g, "nome": d["genero"]["nome"], "tipos": livros.livros_disponiveis(g)}
                       for g, d in DADOS_POR_GENERO.items()]
    todas_as_planilhas = [{"genero": g, "nome": d["genero"]["nome"], "tipos": planilhas_disponiveis(g)}
                          for g, d in DADOS_POR_GENERO.items()]
    return {"versao": VERSAO, "commit": COMMIT, "livros": [l for l in todos_os_livros if l["tipos"]],
            "nomes_dos_livros": livros.TIPOS, "planilhas": [p for p in todas_as_planilhas if p["tipos"]],
            "nomes_das_planilhas": NOMES_DAS_PLANILHAS}

MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

DADOS_POR_GENERO, ERROS_POR_GENERO = data_loader.carregar_todos()
GENERO_PADRAO = "faroeste" if "faroeste" in DADOS_POR_GENERO else next(iter(DADOS_POR_GENERO), None)
# Gêneros que são só catálogos de fichas prontas (os heróis conhecidos): aparecem na escolha de gênero, sem gerador.
CATALOGOS = {g: json.loads((Path(data_loader.PASTA_DADOS) / "generos" / g / "genero.json").read_text(encoding="utf-8"))
             for g in data_loader.catalogos_disponiveis()}


def _lista_de_generos():
    return ([{"id": g, "nome": d["genero"]["nome"], "descricao": d["genero"]["descricao"]}
             for g, d in DADOS_POR_GENERO.items()]
            + [{"id": g, "nome": c["nome"], "descricao": c["descricao"]} for g, c in CATALOGOS.items()])


def _dados(genero_id=None):
    """Dados do gênero pedido (ou do padrão)."""
    genero_id = genero_id or GENERO_PADRAO
    if genero_id not in DADOS_POR_GENERO:
        raise generator.GeneratorError(f"Gênero '{genero_id}' não existe ou tem erros nos dados.")
    return DADOS_POR_GENERO[genero_id]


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


def opcoes_da_interface(DADOS):
    """O que a página precisa para montar os campos do formulário de um gênero."""
    config = DADOS["configuracoes"]
    return {
        "genero": DADOS["genero"],
        "generos": _lista_de_generos(),
        "arquetipos": [{"id": a["id"], "nome": a["nome"], "descricao": a["descricao"],
                        "nps": generator.nps_disponiveis(DADOS, a), "tipos": _tipos_para_a_tela(DADOS, a)}
                       for a in DADOS["arquetipos"].values()],
        "estilos": [{"id": e["id"], "nome": e["nome"], "descricao": e["descricao"]}
                    for e in DADOS["estilos"].values()],
        "quantidade_padrao": config.get("quantidade_padrao", 4),
        "quantidade_maxima": config["quantidade_maxima"],
        "pdf_disponivel": DADOS["ficha_pdf"] is not None,
        "jogador": {
            "arquetipos": [{"id": a["id"], "nome": a["nome"], "conceito": a["conceito"],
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
                           for a in DADOS["jogador"]["arquetipos"].values()],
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
            "implantes": [{"id": i["id"], "nome": i["nome"], "descricao": i.get("descricao", ""),
                           "categoria": i.get("categoria", ""), "custo": i["poder"]["custo_informado"],
                           # Poderes que acompanham o NP mudam de graduação e de custo com ele.
                           "por_np": {np: _poder_no_np(DADOS, i["id"], np) for np in config["nps_jogador"]},
                           "arranjo": i.get("arranjo"),
                           "preco": i.get("preco"), "preco_estimado": bool(i.get("preco_estimado")),
                           "estatistica": i["poder"]["nome"]}
                          for i in player.implantes_do_jogador(DADOS)],
            "racas": [{"id": r["id"], "nome": r["nome"], "descricao": r["descricao"],
                       "tracos": player.tracos_da_raca(DADOS, r),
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
        },
        "bestiario": {
            "generos": bestiario.generos(),
            "tipos": bestiario.tipos(),
            "papeis": bestiario.papeis(),
            "faixas_np": bestiario.faixas_np(),
            "chefes": bestiario.chefes(),
        },
    }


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


def _item_para_a_tela(DADOS, item):
    """Resumo de um item do catálogo para a lista de compras da ficha de jogador."""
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
    return {"id": item["id"], "nome": item["nome"], "categoria": item["categoria"], "preco": item.get("preco"),
            "custo": item.get("custo"), "preco_estimado": bool(item.get("preco_estimado")),
            "categoria_de_preco": item.get("categoria_de_preco", ""),
            "resumo": resumo, "notas": item.get("notas", ""), "descricao": item.get("descricao", ""),
            "municao": item.get("municao"), "quantidade": player.tem_quantidade(item)}


def _preparar(npc):
    """Acrescenta os textos de exibição a um NPC gerado."""
    npc["exibicao"] = formatter.exibicao(npc)
    npc["texto"] = formatter.texto(npc)
    ref = _referencia(npc)
    npc["referencia_texto"] = referencia.texto(ref) if ref else ""
    npc["companheiro_texto"] = "\n\n".join(companheiros.texto(bloco, posse) for bloco, posse in _companheiros_do_npc(npc))
    return npc


def _parametros(corpo):
    try:
        return (str(corpo["arquetipo"]), int(corpo["np"]), str(corpo["estilo"]))
    except (KeyError, TypeError, ValueError):
        raise generator.GeneratorError("Informe arquétipo, NP e estilo válidos.")


def _tipo(corpo):
    """Tipo de NPC escolhido na tela (módulo principal); vazio = sortear."""
    return str(corpo.get("tipo") or "") or None


def _rng(corpo):
    semente = corpo.get("semente")
    return random.Random(semente) if semente not in (None, "") else random.Random()


@app.errorhandler(generator.GeneratorError)
def erro_de_geracao(erro):
    return jsonify({"erro": str(erro)}), 400


@app.get("/")
def pagina_inicial():
    genero_id = request.args.get("genero") or GENERO_PADRAO
    erros = [m for mensagens in ERROS_POR_GENERO.values() for m in mensagens]
    if genero_id in CATALOGOS and not erros:
        contagem = {e: sum(1 for h in herois.lista() if h["editora"] == e) for e in herois.EDITORAS}
        return render_template("herois.html", opcoes={"genero": CATALOGOS[genero_id], "generos": _lista_de_generos(),
                                                      "editoras": [{"id": e, "nome": n, "quantidade": contagem[e]}
                                                                   for e, n in herois.EDITORAS.items()]})
    if genero_id not in DADOS_POR_GENERO:
        return render_template("index.html", opcoes=None,
                               erros=erros or [f"Gênero '{genero_id}' não encontrado."]), 500
    return render_template("index.html", opcoes=opcoes_da_interface(DADOS_POR_GENERO[genero_id]), erros=erros,
                           escudo=escudo.montar(genero_id, DADOS_POR_GENERO[genero_id], letalidade="todas"))


@app.template_filter("negrito")
def _negrito(texto):
    """Texto do escudo com **negrito** em HTML (o resto escapado)."""
    return Markup("".join(f"<strong>{escape(t)}</strong>" if forte else str(escape(t))
                          for t, forte in escudo.partes_do_texto(str(texto))))


@app.get("/escudo/<genero_id>.<formato>")
def baixar_escudo(genero_id, formato):
    """Escudo do Mestre em PDF (A4 deitado) ou em planilha (uma folha por aba), na letalidade de ?letalidade=
    (heroica, equilibrada ou mortal; sem ela, a padrão do gênero)."""
    if genero_id not in DADOS_POR_GENERO or formato not in ("pdf", "xlsx"):
        return jsonify({"erro": "Escudo não encontrado."}), 404
    montado = escudo.montar(genero_id, DADOS_POR_GENERO[genero_id], letalidade=request.args.get("letalidade"))
    if montado is None:
        return jsonify({"erro": "Este gênero ainda não tem Escudo do Mestre."}), 404
    if formato == "pdf":
        conteudo, mime = escudo_pdf.gerar_pdf(montado, VERSAO), "application/pdf"
    else:
        conteudo, mime = escudo_xlsx.gerar_xlsx(montado), MIME_XLSX
    return send_file(io.BytesIO(conteudo), mimetype=mime, as_attachment=True,
                     download_name=f"escudo_do_mestre_{genero_id}_{montado['letalidade_atual']}.{formato}")


@app.post("/api/gerar")
def gerar():
    corpo = request.get_json(silent=True) or {}
    DADOS = _dados(corpo.get("genero"))
    arquetipo, np, estilo = _parametros(corpo)
    try:
        quantidade = int(corpo.get("quantidade", 1))
    except (TypeError, ValueError):
        raise generator.GeneratorError("A quantidade precisa ser um número.")
    resultado = generator.gerar_grupo(DADOS, arquetipo, np, estilo, quantidade, _rng(corpo), tipo=_tipo(corpo))
    resultado["npcs"] = [_preparar(npc) for npc in resultado["npcs"]]
    return jsonify(resultado)


@app.post("/api/regerar")
def regerar():
    """Troca um único NPC do grupo, evitando as combinações e nomes que já estão na tela."""
    corpo = request.get_json(silent=True) or {}
    DADOS = _dados(corpo.get("genero"))
    arquetipo, np, estilo = _parametros(corpo)
    usadas = {frozenset(c) for c in corpo.get("combinacoes", [])}
    nomes = set(corpo.get("nomes", []))
    npc, motivo = generator.gerar_npc(DADOS, arquetipo, np, estilo, _rng(corpo),
                                      combinacoes_usadas=usadas, nomes_usados=nomes, tipo=_tipo(corpo))
    if npc is None:
        return jsonify({"erro": motivo}), 422
    return jsonify({"npc": _preparar(npc)})


@app.post("/api/jogador/gerar")
def gerar_jogador():
    corpo = request.get_json(silent=True) or {}
    DADOS = _dados(corpo.get("genero"))
    try:
        np = int(corpo["np"])
        arquetipo, foco = str(corpo["arquetipo"]), str(corpo["foco"])
        riqueza = str(corpo.get("riqueza") or "")
    except (KeyError, TypeError, ValueError):
        raise generator.GeneratorError("Informe arquétipo, NP, foco e condição financeira.")
    personagem = player.gerar_personagem(
        DADOS, arquetipo, np, foco, riqueza, corpo.get("complicacoes", []),
        nome=str(corpo.get("nome", "")).strip() or None, jogador=str(corpo.get("jogador", "")).strip(),
        rng=_rng(corpo), equipamento=corpo.get("equipamento"), vantagens=corpo.get("vantagens"),
        implantes=corpo.get("implantes"), raca=str(corpo.get("raca") or "") or None,
        variante=str(corpo.get("variante") or "") or None,
        divindade=str(corpo.get("divindade") or "") or None, panteao=str(corpo.get("panteao") or "") or None,
        companheiro=str(corpo.get("companheiro") or "") or None, parceiro=str(corpo.get("parceiro") or "") or None,
        varinha=corpo.get("varinha"), quadribol=corpo.get("quadribol"))
    return jsonify({"personagem": _preparar(personagem)})


@app.post("/api/jogador/complicacoes")
def sortear_complicacoes():
    corpo = request.get_json(silent=True) or {}
    DADOS = _dados(corpo.get("genero"))
    return jsonify({"complicacoes": player.sortear_complicacoes(DADOS, str(corpo.get("arquetipo", "")), _rng(corpo),
                                                                foco_id=str(corpo.get("foco") or "") or None,
                                                                variante_id=str(corpo.get("variante") or "") or None)})


def _nome_de_arquivo(texto):
    """'Josiah "Corvo" Sutter, o Bruto' -> 'josiah_corvo_sutter_o_bruto'."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento.lower()).strip("_") or "npc"


def _relatorio(npc):
    """Recalcula a validação no servidor: não confia nos números vindos da página."""
    DADOS = _dados(npc.get("genero"))
    try:
        return validator.validar(npc["ficha"], int(npc["np_pretendido"]), DADOS["equipamentos"],
                                 npc.get("regras_validacao"))
    except (KeyError, TypeError, ValueError) as erro:
        raise generator.GeneratorError(f"Ficha incompleta ou inválida para exportar: {erro}.")


def _referencia(npc, relatorio=None):
    """O que cada vantagem, poder e item da ficha faz (página extra do PDF, do DOCX e do TXT)."""
    try:
        return referencia.montar(npc, _dados(npc.get("genero")), relatorio)
    except (KeyError, TypeError, ValueError):
        app.logger.exception("Falha ao montar a referência da ficha.")
        return None


MAX_COMPANHEIROS = 4
TIPOS_DE_COMPANHEIRO = {"parceiro": "parceiro", "poder": "invocado"}


def _tipo_do_companheiro(origem):
    """'comprado' (passo Companheiro, kit ou Escolher), 'parceiro' (vantagem) ou 'invocado' (poder de Invocar)."""
    return TIPOS_DE_COMPANHEIRO.get(origem, "comprado")   # a ficha vem da página: não deixa um pedido inventar dezenas de páginas


def _companheiros_do_npc(npc):
    """[(ficha do companheiro, posse), ...], recalculadas no servidor a partir do id (o nome da página não vale).

    Aceita também a ficha antiga, com um "companheiro" só."""
    escolhidos = npc.get("companheiros")
    if escolhidos is None:
        escolhidos = [npc["companheiro"]] if npc.get("companheiro") else []
    saida, vistos = [], set()
    for escolhido in escolhidos if isinstance(escolhidos, list) else []:
        try:
            chave = (str(escolhido["id"]), _tipo_do_companheiro(escolhido.get("origem")))
            if chave in vistos or len(vistos) >= MAX_COMPANHEIROS:
                continue
            vistos.add(chave)
            catalogo = _dados(npc.get("genero"))["equipamentos"]
            animal = companheiros.carregar(str(escolhido["id"]))
            barda = companheiros.barda_do_equipamento((npc.get("ficha") or {}).get("equipamento", []), catalogo, animal)
            bloco = {**companheiros.bloco(animal, None if chave[1] == "invocado" else barda, chave[1]), "tipo": chave[1]}
            saida.append((bloco, str(escolhido.get("posse") or "")[:60]))
        except (KeyError, TypeError):
            app.logger.exception("Falha ao montar a ficha do companheiro.")
    return saida


def _pdf_do_npc(npc):
    DADOS = _dados(npc.get("genero"))
    if DADOS["ficha_pdf"] is None:
        raise generator.GeneratorError("O modelo de ficha em PDF não foi encontrado na pasta data/.")
    relatorio = _relatorio(npc)
    return pdf_export.gerar_pdf(DADOS["ficha_pdf"], npc, relatorio, DADOS["genero"]["nome"],
                                referencia=_referencia(npc, relatorio))


def _pdf_do_companheiro(npc, bloco, posse):
    """O PDF à parte com a ficha do animal (uma página), para o jogador entregar ao mestre ou imprimir."""
    return referencia_pdf.gerar_pagina_do_companheiro(bloco, posse, dono=npc.get("nome", ""),
                                                      jogador=npc.get("jogador", ""))


def _docx_dos_npcs(npcs):
    com_relatorio = [(npc, _relatorio(npc)) for npc in npcs]
    return docx_export.gerar_docx([(npc, rel, _referencia(npc, rel), _companheiros_do_npc(npc))
                                   for npc, rel in com_relatorio])


def _texto_completo(npc):
    """O texto da ficha seguido da referência (o TXT baixado)."""
    extras = [e for e in (npc.get("companheiro_texto"), npc.get("referencia_texto")) if e]
    return npc.get("texto", "") + "".join(SEPARADOR_DA_REFERENCIA + extra for extra in extras)


def _npc_do_pedido():
    npc = (request.get_json(silent=True) or {}).get("npc")
    if not npc:
        raise generator.GeneratorError("Nenhuma ficha enviada.")
    return npc


# Livros já montados: {(gênero, tipo, data do texto): bytes}. Montar um livro leva alguns segundos.
_LIVROS_PRONTOS = {}


@app.get("/livros/<genero_id>/<tipo>.docx")
def baixar_livro(genero_id, tipo):
    DADOS = _dados(genero_id)
    caminho = livros.caminho_do_texto(genero_id, tipo)
    if tipo not in livros.TIPOS or not caminho.is_file():
        return jsonify({"erro": "Livro não encontrado."}), 404
    extra = ()
    if tipo == "alquimia":
        arq_alq = Path(__file__).parent / "dados" / "generos" / genero_id / "alquimia.json"
        if arq_alq.is_file():
            extra = (arq_alq.stat().st_mtime,)
    elif tipo == "bestiario":
        pasta_b = Path(__file__).parent / "dados" / "bestiario" / genero_id
        if pasta_b.is_dir():
            mtimes = [p.stat().st_mtime for p in pasta_b.rglob("*.json")]
            if mtimes:
                extra = (max(mtimes), len(mtimes))
    chave = (genero_id, tipo, caminho.stat().st_mtime) + extra
    if chave not in _LIVROS_PRONTOS:
        _LIVROS_PRONTOS[chave] = livros.gerar_livro(DADOS, tipo, VERSAO)
    return send_file(io.BytesIO(_LIVROS_PRONTOS[chave]), mimetype=MIME_DOCX, as_attachment=True,
                     download_name=f"{_nome_de_arquivo(livros.TIPOS[tipo])}_{genero_id}.docx")


# ---------------------------------------------------------------- heróis conhecidos (fichas prontas)

@app.get("/api/herois")
def lista_de_herois():
    return jsonify({"herois": herois.lista()})


@app.get("/api/herois/<path:ficha_id>")
def ficha_de_heroi(ficha_id):
    ficha = herois.ficha(ficha_id)
    if ficha is None:
        return jsonify({"erro": "Ficha não encontrada."}), 404
    return jsonify({"ficha": ficha})


@app.get("/herois/<path:ficha_id>.pdf")
def baixar_pdf_de_heroi(ficha_id):
    modelo = Path(__file__).parent / "dados" / "comum" / "ficha_editavel.pdf"
    conteudo = herois_pdf.gerar_pdf(modelo, ficha_id) if modelo.is_file() else None
    if conteudo is None:
        return jsonify({"erro": "Ficha não encontrada."}), 404
    return send_file(io.BytesIO(conteudo), mimetype="application/pdf", as_attachment=True,
                     download_name=f"{ficha_id.rsplit('/', 1)[-1]}.pdf")


@app.get("/bestiario")
def pagina_bestiario():
    return redirect("/?aba=bestiario")


@app.get("/api/bestiario")
def lista_de_criaturas():
    return jsonify({"criaturas": bestiario.lista()})


@app.get("/api/bestiario/<path:criatura_id>")
def ficha_de_criatura(criatura_id):
    ficha = bestiario.ficha(criatura_id, _np_pedido())
    if ficha is None:
        return jsonify({"erro": "Criatura não encontrada."}), 404
    return jsonify({"ficha": ficha})


def _np_pedido():
    """?np=12 -> 12 (de 1 a 20); sem ?np, ou inválido, a criatura fica no NP padrão dela."""
    try:
        return max(bestiario.NP_MINIMO, min(int(request.args["np"]), bestiario.NP_MAXIMO))
    except (KeyError, ValueError):
        return None


def _nome_do_download(criatura_id, np):
    """'carnical' no NP padrão; 'carnical_np12' em outro NP."""
    arquivo = criatura_id.rsplit("/", 1)[-1]
    return f"{arquivo}_np{np}" if np is not None else arquivo


def _quantidade_de_copias():
    """?quantidade=3 -> 3, limitado de 1 a bestiario_docx.COPIAS_MAXIMAS."""
    try:
        quantidade = int(request.args.get("quantidade", 1))
    except ValueError:
        quantidade = 1
    return max(1, min(quantidade, bestiario_docx.COPIAS_MAXIMAS))


@app.get("/bestiario/<path:criatura_id>.pdf")
def baixar_pdf_de_criatura(criatura_id):
    """Uma cópia: o PDF. Várias: um .zip com um PDF numerado por cópia (cada um com os seus campos)."""
    modelo = Path(__file__).parent / "dados" / "comum" / "ficha_editavel.pdf"
    entrada = bestiario._catalogo().get(criatura_id)
    if entrada is None or not modelo.is_file():
        return jsonify({"erro": "Criatura não encontrada."}), 404
    np = _np_pedido()
    arquivo = _nome_do_download(criatura_id, np)
    quantidade = _quantidade_de_copias()
    if quantidade == 1:
        return send_file(io.BytesIO(bestiario_pdf.gerar_pdf(modelo, criatura_id, np=np)), mimetype="application/pdf",
                         as_attachment=True, download_name=f"{arquivo}.pdf")
    pacote = io.BytesIO()
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as arquivo_zip:
        for n, nome in enumerate(bestiario_docx.nomes_das_copias(entrada[1]["nome"], quantidade), start=1):
            arquivo_zip.writestr(f"{arquivo}_{n}.pdf", bestiario_pdf.gerar_pdf(modelo, criatura_id, nome, np))
    pacote.seek(0)
    return send_file(pacote, mimetype="application/zip", as_attachment=True,
                     download_name=f"{arquivo}_x{quantidade}.zip")


@app.get("/bestiario/<path:criatura_id>.docx")
def baixar_docx_de_criatura(criatura_id):
    """Um .docx com uma ficha por página; com várias cópias, elas saem numeradas."""
    quantidade = _quantidade_de_copias()
    np = _np_pedido()
    conteudo = bestiario_docx.gerar_docx(criatura_id, quantidade, np)
    if conteudo is None:
        return jsonify({"erro": "Criatura não encontrada."}), 404
    sufixo = f"_x{quantidade}" if quantidade > 1 else ""
    return send_file(io.BytesIO(conteudo), mimetype=MIME_DOCX, as_attachment=True,
                     download_name=f"{_nome_do_download(criatura_id, np)}{sufixo}.docx")


# ---------------------------------------------------------------- rolagem de eventos de viagem

@app.get("/api/viagem")
def categorias_de_viagem():
    return jsonify({"categorias": viagem.categorias()})


@app.get("/api/viagem/<categoria>")
def opcoes_de_viagem(categoria):
    try:
        return jsonify(viagem.opcoes(categoria))
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 404


@app.post("/api/viagem/previa")
def previa_da_viagem():
    """Enquanto o mestre digita os dados físicos: o próximo dado a rolar e os que não serão necessários."""
    corpo = request.get_json(silent=True) or {}
    try:
        return jsonify(viagem.previa(corpo.get("categoria"), corpo.get("situacao") or {}, corpo.get("dados"),
                                     corpo.get("clima_atual"), np_campanha=corpo.get("np_campanha"),
                                     tamanho_grupo=corpo.get("tamanho_grupo") or "grupo"))
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400


@app.post("/api/viagem/rolar")
def rolar_viagem():
    corpo = request.get_json(silent=True) or {}
    try:
        resultado = viagem.rolar(corpo.get("categoria"), corpo.get("situacao") or {}, corpo.get("dados"),
                                 corpo.get("clima_atual"), bool(corpo.get("combate_hoje")),
                                 np_campanha=corpo.get("np_campanha"),
                                 tamanho_grupo=corpo.get("tamanho_grupo") or "grupo")
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400
    return jsonify(resultado)


@app.get("/planilhas/<genero_id>/<tipo>.xlsx")
def baixar_planilha(genero_id, tipo):
    if tipo not in NOMES_DAS_PLANILHAS or tipo not in planilhas_disponiveis(genero_id):
        return jsonify({"erro": "Planilha não encontrada."}), 404
    nome = f"{tipo}_{genero_id}.xlsx"
    if genero_id in planilhas.GERADAS and tipo in planilhas.GERADAS[genero_id]:
        conteudo = planilhas.gerar(_dados(genero_id), tipo)
        return send_file(io.BytesIO(conteudo), mimetype=MIME_XLSX, as_attachment=True, download_name=nome)
    return send_file(PLANILHAS_POR_GENERO[genero_id][tipo], mimetype=MIME_XLSX, as_attachment=True,
                     download_name=nome)


@app.post("/api/ficha.pdf")
def baixar_pdf():
    npc = _npc_do_pedido()
    return send_file(io.BytesIO(_pdf_do_npc(npc)), mimetype="application/pdf", as_attachment=True,
                     download_name=f"{_nome_de_arquivo(npc.get('nome', 'npc'))}.pdf")


@app.post("/api/ficha.docx")
def baixar_docx():
    npc = _npc_do_pedido()
    return send_file(io.BytesIO(_docx_dos_npcs([npc])), mimetype=MIME_DOCX, as_attachment=True,
                     download_name=f"{_nome_de_arquivo(npc.get('nome', 'npc'))}.docx")


def _nome_do_pdf_do_companheiro(npc, bloco, base=None):
    """'annie_gage_cavalo' (comprado), 'annie_gage_cavalo_parceiro' ou 'osric_lobo_invocado'."""
    base = base or _nome_de_arquivo(npc.get("nome", "npc"))
    tipo = bloco.get("tipo", "comprado")
    return f"{base}_{_nome_de_arquivo(bloco['nome'])}" + ("" if tipo == "comprado" else f"_{tipo}")


@app.post("/api/companheiro.pdf")
def baixar_pdf_do_companheiro():
    """PDF à parte com a ficha de um animal do personagem; o id escolhe qual (sem id, o primeiro).

    "tipo" ("comprado", "parceiro" ou "invocado") separa dois bichos iguais (o cavalo do kit e o leal)."""
    corpo = request.get_json(silent=True) or {}
    npc = _npc_do_pedido()
    escolhidos = _companheiros_do_npc(npc)
    pedido = str(corpo.get("id") or "")
    tipo = str(corpo.get("tipo") or ("parceiro" if corpo.get("parceiro") else "comprado"))
    achado = next(((b, p) for b, p in escolhidos if not pedido or (b["id"] == pedido and b["tipo"] == tipo)), None)
    if achado is None:
        raise generator.GeneratorError("Este personagem não tem esse companheiro.")
    bloco, posse = achado
    nome = _nome_do_pdf_do_companheiro(npc, bloco)
    return send_file(io.BytesIO(_pdf_do_companheiro(npc, bloco, posse)), mimetype="application/pdf",
                     as_attachment=True, download_name=f"{nome}.pdf")


@app.post("/api/fichas.zip")
def baixar_zip():
    """Todas as fichas do grupo: PDF e DOCX de cada NPC, um DOCX com todos e um TXT com todos."""
    npcs = (request.get_json(silent=True) or {}).get("npcs") or []
    if not npcs:
        raise generator.GeneratorError("Nenhuma ficha enviada.")
    pacote = io.BytesIO()
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as arquivo_zip:
        nomes_usados = set()
        for npc in npcs:
            nome = _nome_de_arquivo(npc.get("nome", "npc"))
            while nome in nomes_usados:
                nome += "_2"
            nomes_usados.add(nome)
            arquivo_zip.writestr(f"docx/{nome}.docx", _docx_dos_npcs([npc]))
            if _dados(npc.get("genero"))["ficha_pdf"]:
                arquivo_zip.writestr(f"pdf/{nome}.pdf", _pdf_do_npc(npc))
            for bloco, posse in _companheiros_do_npc(npc):
                arquivo_zip.writestr(f"pdf/{_nome_do_pdf_do_companheiro(npc, bloco, nome)}.pdf",
                                     _pdf_do_companheiro(npc, bloco, posse))
        arquivo_zip.writestr("todas_as_fichas.docx", _docx_dos_npcs(npcs))
        separador = "\n\n" + "-" * 60 + "\n\n"
        arquivo_zip.writestr("todas_as_fichas.txt", separador.join(_texto_completo(npc) for npc in npcs))
    pacote.seek(0)
    return send_file(pacote, mimetype="application/zip", as_attachment=True, download_name="fichas_npcs.zip")


if __name__ == "__main__":
    porta = _dados()["configuracoes"].get("porta", 5000) if DADOS_POR_GENERO else 5000
    endereco = f"http://127.0.0.1:{porta}/"
    # O recarregador do Flask roda o arquivo duas vezes; só abre o navegador na primeira.
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        threading.Timer(1.0, webbrowser.open, args=[endereco]).start()
    print(f"Gerador de NPCs rodando em {endereco} (Ctrl+C para parar)")
    app.run(host="127.0.0.1", port=porta, debug=False)
