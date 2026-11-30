"""Gera dados/generos/star_wars/naves.json: as naves e veículos do Star Wars Edição Saga convertidos para fichas de
veículo do M&M 3e, mais as regras de combate de naves.

Uso: python ferramentas/criar_star_wars_naves.py

Fontes:
- dados/generos/star_wars/fonte/saga/veiculos.json (Saga, cap. 10: 18 veículos e naves, extraídos sem conversão);
- livro básico de M&M 3e, cap. 7, Veículos: características (Tamanho, Força, Velocidade, Defesa, Resistência),
  custos e a tabela de exemplos (o caça espacial tem Velocidade 14, Resistência 11 e canhões de Dano 10);
- Mecha & Mangá (2ª edição), cap. 3, Combate de Mecha: testes de manobra, alta velocidade, Manobra Superior,
  espaço, críticos por local, dano e conserto. Os nomes de 2e viram os da 3e (Pilotar → Veículos, Notar → Percepção,
  Computadores e Ofício → Tecnologia, feito → vantagem), como no conversor de 2e para 3e.

Toda a conversão é [Casa]:
- Tamanho: Grande e Enorme iguais; Imenso → Descomunal; Colossal igual; Colossal (fragata) e (cruzador) → Incrível,
  com a regra de escala de nave capital.
- Força e Defesa saem do tamanho (tabela do livro básico). A Defesa recompra +1 por 2 pontos de Reflexo do Saga
  acima de 14 (naves ágeis, como o X-wing e os interceptadores).
- Resistência = a do tamanho + (redução de dano – 10) / 5 + escudos. Os escudos viram Proteção Sustentada:
  log2(valor de escudo / 7,5), arredondado (15 → 1, 25 → 2, 100 e 150 → 4). Redução de dano 20 dá Impenetrável.
- Velocidade na atmosfera ou no chão: a graduação cuja distância em uma hora mais se aproxima da velocidade máxima do
  Saga (nucleo.medidas.km_por_hora). No espaço: 10 + o deslocamento em escala de nave interestelar do Saga.
- Hiperpropulsor: Movimento 2 (Viagem Espacial 2), com a classe do Saga anotada.
- Armas: Dano = 6 + 2 × log2(média / 16,5), arredondado, sobre a média dos dados vezes o multiplicador do Saga
  (3d10 → 6, como o rifle pesado; 6d10×2 → 10, como o caça espacial do livro básico). Modo automático → Multiataque;
  dispersão → Área (Explosão). Íon só afeta máquinas.
- Custo em pontos de equipamento: livro básico (1 por categoria de tamanho acima de Médio, o efeito de movimento mais
  caro, 1 por Defesa recomprada, 1 por Resistência acima da do tamanho, o custo das armas e 1 por característica).
"""

import json
import math
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from nucleo import medidas  # noqa: E402

PASTA = RAIZ / "dados" / "generos" / "star_wars"
SAGA = json.loads((PASTA / "fonte" / "saga" / "veiculos.json").read_text(encoding="utf-8"))
CASA = "[Casa] conversão do Star Wars Edição Saga (cap. 10) com as regras de veículo do livro básico (cap. 7)"
PERICIA_DAS_ARMAS = "Combate à Distância: Armas de Nave"

# Livro básico, Categorias de Tamanho dos Veículos.
TAMANHOS = {
    "Médio": {"ordem": 0, "forca": 0, "resistencia": 5, "defesa": 0},
    "Grande": {"ordem": 1, "forca": 4, "resistencia": 7, "defesa": -2},
    "Enorme": {"ordem": 2, "forca": 8, "resistencia": 9, "defesa": -4},
    "Descomunal": {"ordem": 3, "forca": 12, "resistencia": 11, "defesa": -6},
    "Colossal": {"ordem": 4, "forca": 16, "resistencia": 13, "defesa": -8},
    "Incrível": {"ordem": 5, "forca": 20, "resistencia": 15, "defesa": -10},
}
DO_SAGA = {"Grande": "Grande", "Enorme": "Enorme", "Imenso": "Descomunal", "Colossal": "Colossal",
           "Colossal (fragata)": "Incrível", "Colossal (cruzador)": "Incrível"}
CAPITAIS = {"Colossal (fragata)", "Colossal (cruzador)"}

# O Saga diz que o TIE não tem escudos, mas a ficha traz valor de escudo 25 (veja as dúvidas do veiculos.json).
SEM_ESCUDOS = {"tie"}


def velocidade_por_kmh(kmh):
    """A graduação cuja distância em uma hora fica mais perto (em escala logarítmica) da velocidade máxima."""
    return min(range(1, 20), key=lambda g: abs(math.log2(medidas.km_por_hora(g) / kmh)))


def escudos(valor):
    return 0 if not valor else max(1, round(math.log2(valor / 7.5)))


def media_dos_dados(texto):
    """'6d10×2' → 66; '3d10' → 16,5; None se não for dano em dados."""
    achado = re.match(r"\s*(\d+)d(\d+)(?:\s*[×x]\s*(\d+))?", texto or "")
    if not achado:
        return None
    quantos, faces, vezes = int(achado.group(1)), int(achado.group(2)), int(achado.group(3) or 1)
    return quantos * (faces + 1) / 2 * vezes


def dano_da_arma(media):
    return round(6 + 2 * math.log2(media / 16.5))


def arma(original):
    media = media_dos_dados(original.get("dano"))
    if media is None:
        return None
    dano = dano_da_arma(media)
    ion = "íon" in (original.get("dano") or "") or "íon" in original["nome"].lower()
    multi = bool(original.get("modificador_modo_automatico"))
    area = bool(original.get("area"))
    por_graduacao = 2 + (1 if multi else 0) + (1 if area else 0)
    modificadores = ["À Distância"] + (["Multiataque"] if multi else []) + (["Área (Explosão)"] if area else [])
    texto = f"Dano {dano}, " + ", ".join(modificadores)
    if ion:
        texto += " (íon: só afeta máquinas, dróides e eletrônicos)"
    return {"nome": original["nome"], "dano": dano, "modificadores": modificadores, "ion": ion,
            "operador": original.get("operador"), "texto": texto, "custo": dano * por_graduacao,
            "saga": original.get("dano")}


def custo_das_armas(armas):
    """As armas de um mesmo operador não disparam juntas: formam um arranjo (a mais cara paga cheio, cada outra
    custa 1, como o Equipamento Alternativo do livro básico). Operadores diferentes pagam cada um o seu."""
    por_operador = {}
    for a in armas:
        por_operador.setdefault(a.get("operador") or "piloto", []).append(a["custo"])
    return sum(max(custos) + len(custos) - 1 for custos in por_operador.values())


def nave(original):
    tamanho_saga = original["tamanho"]
    tamanho = DO_SAGA[tamanho_saga]
    base = TAMANHOS[tamanho]
    deslocamento = original.get("deslocamento") or ""
    voa = "vôo" in deslocamento or "voo" in deslocamento
    espacial = "escala de nave interestelar" in deslocamento
    escala = re.search(r"(\d+)\s*quadrados?\s*\(escala de nave interestelar\)", deslocamento)

    velocidades = {}
    if original.get("velocidade_maxima_kmh"):
        velocidades["atmosfera" if voa else "chao"] = velocidade_por_kmh(original["velocidade_maxima_kmh"])
    if escala:
        velocidades["espaco"] = 10 + int(escala.group(1))
    efeito_de_movimento = "Voo" if voa or espacial else "Velocidade"
    maior = max(velocidades.values())
    custo_movimento = maior * (2 if efeito_de_movimento == "Voo" else 1)

    reducao = original.get("reducao_de_dano") or 0
    graduacoes_de_escudo = 0 if original["id"] in SEM_ESCUDOS else escudos(original.get("valor_de_escudo"))
    resistencia = base["resistencia"] + (reducao - 10) // 5 + graduacoes_de_escudo
    impenetravel = reducao >= 20
    recompra = max(0, ((original.get("defesa_reflexo") or 14) - 14) // 2)
    defesa = 10 + base["defesa"] + recompra

    armas = [a for a in (arma(x) for x in original.get("armas") or []) if a]
    caracteristicas = []
    hiper = original.get("hiperpropulsor")
    if hiper:
        caracteristicas.append({"nome": "Hiperpropulsor", "texto": f"Movimento 2 (Viagem Espacial 2). {hiper}.",
                                "custo": 4})
    if espacial:
        caracteristicas.append({"nome": "Sensores e comunicador", "texto": "Sentidos 2 (detecção à distância) e "
                                "comunicação com outras naves.", "custo": 2})

    custo = (base["ordem"] + custo_movimento + recompra + max(0, resistencia - base["resistencia"])
             + (resistencia if impenetravel else 0) + custo_das_armas(armas)
             + sum(c["custo"] for c in caracteristicas))
    notas = []
    if tamanho_saga in CAPITAIS:
        notas.append("Escala de nave capital: armas de caças e de personagens não a ferem, a não ser num ponto fraco "
                     "(o Mestre decide), e as armas dela não conseguem mirar caças com precisão (–5 no ataque).")
    if original["id"] in SEM_ESCUDOS:
        notas.append("Sem escudos: o Saga diz que o TIE não tem escudos, apesar do valor de escudo impresso.")

    return {
        "id": original["id"], "nome": original["nome"], "tipo": original.get("tipo"),
        "tamanho": tamanho, "tamanho_saga": tamanho_saga, "forca": base["forca"],
        "velocidade": velocidades, "movimento": efeito_de_movimento, "defesa": defesa,
        "resistencia": resistencia, "escudos": graduacoes_de_escudo, "impenetravel": impenetravel,
        "armas": armas, "caracteristicas": caracteristicas,
        "tripulacao": original.get("tripulacao"), "passageiros": original.get("passageiros"),
        "carga": original.get("carga"), "preco": original.get("custo"), "preco_usado": original.get("custo_usado"),
        "custo": custo, "disponibilidade": original.get("disponibilidade"),
        "descricao": original.get("descricao"), "notas": notas,
        "fonte": f"{CASA}; Saga p. {original.get('pagina')} do PDF",
        "saga": {"reflexo": original.get("defesa_reflexo"), "pontos_de_vida": original.get("pontos_de_vida"),
                 "reducao_de_dano": reducao, "valor_de_escudo": original.get("valor_de_escudo"),
                 "deslocamento": deslocamento},
    }


REGRAS = {
    "_fonte": ("Mecha & Mangá (2ª edição), cap. 3, Combate de Mecha, adaptado ao M&M 3e e a naves [Casa]. "
               "Pilotar vira Veículos; Notar vira Percepção; Computadores e Ofício viram Tecnologia; feito vira vantagem."),
    "pilotagem": ("O piloto usa a perícia Veículos para manobrar e Combate à Distância: Armas de Nave para atirar com "
                  "as armas da nave. A Defesa da nave substitui a Esquiva do piloto contra ataques à nave."),
    "testes_de_manobra": {
        "texto": ("O piloto só faz teste de Veículos quando tenta algo arriscado. Falhar por menos de 5 perde a ação; "
                  "falhar por 5 ou mais deixa a nave descontrolada."),
        "cds": [{"manobra": "Trivial", "cd": 5}, {"manobra": "Fácil", "cd": 10}, {"manobra": "Moderada", "cd": 15},
                {"manobra": "Difícil", "cd": 20}, {"manobra": "Desafiadora", "cd": 25}, {"manobra": "Extrema", "cd": 30}],
        "alta_velocidade": ("Em velocidade máxima, some à CD a graduação de Velocidade usada (+2 em ritmo acelerado, "
                            "+3 em ritmo total). O piloto pode voar mais devagar para pagar menos."),
    },
    "manobras": [
        {"nome": "Manobra Superior", "texto": ("Ação de movimento: teste de Veículos resistido pelo do piloto inimigo. "
                                               "Quem vence escolhe +2 no próximo ataque, +1 no Dano do próximo ataque "
                                               "ou +2 na Defesa até o seu próximo turno, só contra aquele inimigo.")},
        {"nome": "Evitar colisão", "texto": ("Reação: teste de Veículos resistido por quem tenta abalroar; contra um "
                                             "obstáculo, CD 5 (menor que a nave) a 20 (duas categorias maior), mais o "
                                             "modificador de alta velocidade.")},
        {"nome": "Escapar da mira", "texto": ("Ação livre: teste de Veículos resistido pela Percepção ou Tecnologia de "
                                              "quem travou a mira na nave.")},
        {"nome": "Espaço", "texto": ("No espaço não há em cima nem embaixo. Com teste de Veículos CD 15 a nave ganha a "
                                     "vantagem Ação em Movimento naquele turno (sem teste, se o piloto já a tem).")},
        {"nome": "Esforço extra da nave", "texto": ("Teste de Veículos CD 15 para usar esforço extra numa arma ou sistema. "
                                                    "Depois disso a nave fica fatigada (superaquecida).")},
    ],
    "descontrolada": ("A nave segue na mesma direção, na metade da velocidade, fica vulnerável e não evita colisões. O "
                      "piloto recupera o controle com uma reação: Veículos CD 15."),
    "dano": [
        {"condicao": "Ferida", "texto": "Arranhões e amassados; –1 em testes de Resistência como num personagem."},
        {"condicao": "Desabilitada", "texto": ("A nave desliga os sistemas. Ações simples pedem Veículos CD 10; "
                                               "ações de esforço, CD 20. Falhar deixa a nave fatigada ou exausta.")},
        {"condicao": "Destruída (moribunda)", "texto": ("A nave quebra e não funciona até ser consertada. Se sofrer "
                                                         "qualquer dano nessa condição, é destruída de vez.")},
    ],
    "criticos": {
        "texto": ("Num acerto crítico contra uma nave, o atacante escolhe +5 no Dano ou dano normal e desabilitar uma "
                  "parte (role 1d20). Tiro mirado numa parte: Defesa da nave +5 (+10 na cabine)."),
        "tabela": [
            {"resultado": "1–3", "parte": "Motores", "efeito": "–4 nos testes de Veículos até o conserto."},
            {"resultado": "4–6", "parte": "Armas", "efeito": "Uma arma (escolha aleatória) para de funcionar."},
            {"resultado": "7–10", "parte": "Casco", "efeito": "Nave atordoada por uma rodada, depois tonta."},
            {"resultado": "11–12", "parte": "Sensores", "efeito": "–4 em Percepção e Tecnologia com os sensores."},
            {"resultado": "13–15", "parte": "Sistema (o Mestre escolhe)", "efeito": "Escudos, hiperpropulsor ou "
                                                                                     "suporte de vida desligam."},
            {"resultado": "16–18", "parte": "Sistema (o atacante escolhe)", "efeito": "Como acima, à escolha de quem "
                                                                                      "acertou."},
            {"resultado": "19–20", "parte": "Cabine", "efeito": "O piloto sofre a mesma condição de dano que a nave."},
        ],
    },
    "conserto": ("Tecnologia CD 20. Ferida: 1 hora por condição; desabilitada: 1 dia; destruída: 1 semana. Conserto "
                 "improvisado durante o combate: ação completa, Tecnologia CD 10 + condições de ferida, e as condições "
                 "voltam no fim do encontro."),
    "escudos": ("Os escudos são Proteção Sustentada: o piloto ou um tripulante pode redirecionar energia (ação de "
                "movimento) e um ataque de íon ou um crítico em Sistema pode desligá-los."),
    "escala": ("Armas pessoais quase nunca ferem uma nave de verdade: a Resistência alta já cuida disso. Naves capitais "
               "(Incrível) usam a regra de escala de nave capital descrita na própria ficha."),
    "hiperespaco": ("Saltar para o hiperespaço pede um curso: Tecnologia ou Especialidade: Astronavegação CD 15 com o "
                    "computador de navegação ou um dróide astromecânico (CD 25 sem). O tempo de viagem depende da classe "
                    "do hiperpropulsor (×1 é o dobro da velocidade de ×2) e fica a critério do Mestre."),
}


def main():
    naves = [nave(x) for x in SAGA["veiculos"]]
    (PASTA / "naves.json").write_text(json.dumps({"_fonte": CASA, "regras": REGRAS, "naves": naves},
                                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for n in naves:
        armas = "; ".join(a["texto"] for a in n["armas"]) or "sem armas"
        print(f"{n['nome'][:38]:38} {n['tamanho']:10} Vel {n['velocidade']} Def {n['defesa']:3} "
              f"Res {n['resistencia']:2} ({n['escudos']} esc) custo {n['custo']:3} | {armas}")


if __name__ == "__main__":
    main()
