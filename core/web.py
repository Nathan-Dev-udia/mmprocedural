"""O que todas as rotas de features/ usam: dados carregados dos gêneros, versão do programa e funções auxiliares.

Os dados são lidos uma vez, quando o servidor sobe.
"""

import json
import os
import random
import re
import subprocess
import unicodedata
from pathlib import Path

from core import data_loader
from core.caminhos import PASTA_DADOS, RAIZ
from core.geracao import generator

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

MIME_PDF = "application/pdf"
MIME_ZIP = "application/zip"
MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _commit_atual():
    """Commit em execução: o Render informa em RENDER_GIT_COMMIT; rodando local, pergunta ao git."""
    commit = os.environ.get("RENDER_GIT_COMMIT", "")
    if not commit:
        try:
            commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=2,
                                    cwd=RAIZ).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            commit = ""
    return commit[:7]


COMMIT = _commit_atual()

DADOS_POR_GENERO, ERROS_POR_GENERO = data_loader.carregar_todos()
GENERO_PADRAO = "faroeste" if "faroeste" in DADOS_POR_GENERO else next(iter(DADOS_POR_GENERO), None)
# Gêneros que são só catálogos de fichas prontas (os heróis conhecidos): aparecem na escolha de gênero, sem gerador.
CATALOGOS = {g: json.loads((Path(data_loader.PASTA_DADOS) / "generos" / g / "genero.json").read_text(encoding="utf-8"))
             for g in data_loader.catalogos_disponiveis()}


def dados(genero_id=None):
    """Dados do gênero pedido (ou do padrão)."""
    genero_id = genero_id or GENERO_PADRAO
    if genero_id not in DADOS_POR_GENERO:
        raise generator.GeneratorError(f"Gênero '{genero_id}' não existe ou tem erros nos dados.")
    return DADOS_POR_GENERO[genero_id]


def lista_de_generos():
    return ([{"id": g, "nome": d["genero"]["nome"], "descricao": d["genero"]["descricao"]}
             for g, d in DADOS_POR_GENERO.items()]
            + [{"id": g, "nome": c["nome"], "descricao": c["descricao"]} for g, c in CATALOGOS.items()])


def rng(corpo):
    """Sorteador com a semente do pedido (sem semente, aleatório)."""
    semente = corpo.get("semente")
    return random.Random(semente) if semente not in (None, "") else random.Random()


def nome_de_arquivo(texto):
    """'Josiah "Corvo" Sutter, o Bruto' -> 'josiah_corvo_sutter_o_bruto'."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento.lower()).strip("_") or "npc"
