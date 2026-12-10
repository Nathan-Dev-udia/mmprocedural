"""Fichas geradas (NPC ou jogador): textos de exibição e downloads em PDF, DOCX e .zip.

A ficha vem da página no corpo do pedido; validação, referência e companheiros são recalculados aqui.
"""

import io
import zipfile

from flask import Blueprint, current_app, request, send_file

from core import formatter, referencia, validator
from core.export import docx_export, pdf_export, referencia_pdf
from core.geracao import companheiros, generator
from core.geracao.player.formas import MAX_FORMAS

from core.web import MIME_DOCX, MIME_PDF, MIME_ZIP, dados, nome_de_arquivo

bp = Blueprint("fichas", __name__)

# Entre o texto da ficha e a referência do personagem, no TXT.
SEPARADOR_DA_REFERENCIA = "\n\n" + "=" * 60 + "\n\n"
MAX_COMPANHEIROS = 4
TIPOS_DE_COMPANHEIRO = {"parceiro": "parceiro", "poder": "invocado"}


def preparar(npc):
    """Acrescenta os textos de exibição a um NPC gerado."""
    npc["exibicao"] = formatter.exibicao(npc)
    npc["texto"] = formatter.texto(npc)
    ref = montar_referencia(npc)
    npc["referencia_texto"] = referencia.texto(ref) if ref else ""
    npc["companheiro_texto"] = "\n\n".join(companheiros.texto(bloco, posse) for bloco, posse in companheiros_do_npc(npc))
    for forma in formas_do_npc(npc):
        preparar(forma)
    return npc


def formas_do_npc(npc):
    """As fichas das formas alternativas (o Portador do Omnitrix), sem passar do teto: a ficha vem da página."""
    formas = npc.get("formas")
    return [f for f in formas[:MAX_FORMAS] if isinstance(f, dict) and not f.get("formas")] \
        if isinstance(formas, list) else []


def relatorio(npc):
    """Recalcula a validação no servidor: não confia nos números vindos da página."""
    DADOS = dados(npc.get("genero"))
    try:
        return validator.validar(npc["ficha"], int(npc["np_pretendido"]), DADOS["equipamentos"],
                                 npc.get("regras_validacao"))
    except (KeyError, TypeError, ValueError) as erro:
        raise generator.GeneratorError(f"Ficha incompleta ou inválida para exportar: {erro}.")


def montar_referencia(npc, rel=None):
    """O que cada vantagem, poder e item da ficha faz (página extra do PDF, do DOCX e do TXT)."""
    try:
        return referencia.montar(npc, dados(npc.get("genero")), rel)
    except (KeyError, TypeError, ValueError):
        current_app.logger.exception("Falha ao montar a referência da ficha.")
        return None


def _tipo_do_companheiro(origem):
    """'comprado' (passo Companheiro, kit ou Escolher), 'parceiro' (vantagem) ou 'invocado' (poder de Invocar)."""
    return TIPOS_DE_COMPANHEIRO.get(origem, "comprado")   # a ficha vem da página: não deixa um pedido inventar dezenas de páginas


def companheiros_do_npc(npc):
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
            catalogo = dados(npc.get("genero"))["equipamentos"]
            animal = companheiros.carregar(str(escolhido["id"]))
            barda = companheiros.barda_do_equipamento((npc.get("ficha") or {}).get("equipamento", []), catalogo, animal)
            bloco = {**companheiros.bloco(animal, None if chave[1] == "invocado" else barda, chave[1]), "tipo": chave[1]}
            saida.append((bloco, str(escolhido.get("posse") or "")[:60]))
        except (KeyError, TypeError):
            current_app.logger.exception("Falha ao montar a ficha do companheiro.")
    return saida


def _pdf_do_npc(npc):
    DADOS = dados(npc.get("genero"))
    if DADOS["ficha_pdf"] is None:
        raise generator.GeneratorError("O modelo de ficha em PDF não foi encontrado na pasta data/.")
    rel = relatorio(npc)
    return pdf_export.gerar_pdf(DADOS["ficha_pdf"], npc, rel, DADOS["genero"]["nome"],
                                referencia=montar_referencia(npc, rel))


def _pdf_do_companheiro(npc, bloco, posse):
    """O PDF à parte com a ficha do animal (uma página), para o jogador entregar ao mestre ou imprimir."""
    return referencia_pdf.gerar_pagina_do_companheiro(bloco, posse, dono=npc.get("nome", ""),
                                                      jogador=npc.get("jogador", ""))


def _docx_dos_npcs(npcs):
    """Uma ficha por NPC; as formas alternativas de um personagem vêm logo depois dele."""
    npcs = [f for npc in npcs for f in [npc] + formas_do_npc(npc)]
    com_relatorio = [(npc, relatorio(npc)) for npc in npcs]
    return docx_export.gerar_docx([(npc, rel, montar_referencia(npc, rel), companheiros_do_npc(npc))
                                   for npc, rel in com_relatorio])


def _texto_completo(npc):
    """O texto da ficha seguido da referência (o TXT baixado)."""
    extras = [e for e in (npc.get("companheiro_texto"), npc.get("referencia_texto")) if e]
    texto = npc.get("texto", "") + "".join(SEPARADOR_DA_REFERENCIA + extra for extra in extras)
    return texto + "".join(SEPARADOR_DA_REFERENCIA + _texto_completo(f) for f in formas_do_npc(npc))


def _npc_do_pedido():
    npc = (request.get_json(silent=True) or {}).get("npc")
    if not npc:
        raise generator.GeneratorError("Nenhuma ficha enviada.")
    return npc


def _nome_do_pdf_do_companheiro(npc, bloco, base=None):
    """'annie_gage_cavalo' (comprado), 'annie_gage_cavalo_parceiro' ou 'osric_lobo_invocado'."""
    base = base or nome_de_arquivo(npc.get("nome", "npc"))
    tipo = bloco.get("tipo", "comprado")
    return f"{base}_{nome_de_arquivo(bloco['nome'])}" + ("" if tipo == "comprado" else f"_{tipo}")


@bp.post("/api/ficha.pdf")
def baixar_pdf():
    npc = _npc_do_pedido()
    return send_file(io.BytesIO(_pdf_do_npc(npc)), mimetype=MIME_PDF, as_attachment=True,
                     download_name=f"{nome_de_arquivo(npc.get('nome', 'npc'))}.pdf")


@bp.post("/api/ficha.docx")
def baixar_docx():
    npc = _npc_do_pedido()
    return send_file(io.BytesIO(_docx_dos_npcs([npc])), mimetype=MIME_DOCX, as_attachment=True,
                     download_name=f"{nome_de_arquivo(npc.get('nome', 'npc'))}.docx")


@bp.post("/api/companheiro.pdf")
def baixar_pdf_do_companheiro():
    """PDF à parte com a ficha de um animal do personagem; o id escolhe qual (sem id, o primeiro).

    "tipo" ("comprado", "parceiro" ou "invocado") separa dois bichos iguais (o cavalo do kit e o leal)."""
    corpo = request.get_json(silent=True) or {}
    npc = _npc_do_pedido()
    escolhidos = companheiros_do_npc(npc)
    pedido = str(corpo.get("id") or "")
    tipo = str(corpo.get("tipo") or ("parceiro" if corpo.get("parceiro") else "comprado"))
    achado = next(((b, p) for b, p in escolhidos if not pedido or (b["id"] == pedido and b["tipo"] == tipo)), None)
    if achado is None:
        raise generator.GeneratorError("Este personagem não tem esse companheiro.")
    bloco, posse = achado
    nome = _nome_do_pdf_do_companheiro(npc, bloco)
    return send_file(io.BytesIO(_pdf_do_companheiro(npc, bloco, posse)), mimetype=MIME_PDF,
                     as_attachment=True, download_name=f"{nome}.pdf")


@bp.post("/api/fichas.zip")
def baixar_zip():
    """Todas as fichas do grupo: PDF e DOCX de cada NPC, um DOCX com todos e um TXT com todos."""
    npcs = (request.get_json(silent=True) or {}).get("npcs") or []
    if not npcs:
        raise generator.GeneratorError("Nenhuma ficha enviada.")
    pacote = io.BytesIO()
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as arquivo_zip:
        nomes_usados = set()
        for npc in npcs:
            nome = nome_de_arquivo(npc.get("nome", "npc"))
            while nome in nomes_usados:
                nome += "_2"
            nomes_usados.add(nome)
            arquivo_zip.writestr(f"docx/{nome}.docx", _docx_dos_npcs([npc]))
            if dados(npc.get("genero"))["ficha_pdf"]:
                arquivo_zip.writestr(f"pdf/{nome}.pdf", _pdf_do_npc(npc))
            for bloco, posse in companheiros_do_npc(npc):
                arquivo_zip.writestr(f"pdf/{_nome_do_pdf_do_companheiro(npc, bloco, nome)}.pdf",
                                     _pdf_do_companheiro(npc, bloco, posse))
        arquivo_zip.writestr("todas_as_fichas.docx", _docx_dos_npcs(npcs))
        separador = "\n\n" + "-" * 60 + "\n\n"
        arquivo_zip.writestr("todas_as_fichas.txt", separador.join(_texto_completo(npc) for npc in npcs))
    pacote.seek(0)
    return send_file(pacote, mimetype=MIME_ZIP, as_attachment=True, download_name="fichas_npcs.zip")
