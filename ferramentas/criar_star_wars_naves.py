"""Gera dados/generos/star_wars/naves.json: as naves e veículos do Star Wars Edição Saga convertidos para fichas de
veículo do M&M 3e, mais as regras de combate de naves.

Uso: python ferramentas/criar_star_wars_naves.py

Fontes:
- dados/generos/star_wars/fonte/saga/veiculos.json (Saga, cap. 10: 18 veículos e naves, extraídos sem conversão);
- livro básico de M&M 3e, cap. 4 (perícia Veículos) e cap. 7 (Veículos: características, custos e exemplos);
- Manual dos Mecanismos Lite (pp. 138–141, Veículos): regras oficiais de combate, Teste de Controle, Manobra
  Evasiva, dano, perseguição, Veículos Capangas e Durável; conserto improvisado e críticos 1d20 ficam opcionais.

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
    "_fonte": ("M&M 3ª edição: Livro Básico (caps. 4 e 7) e Manual dos Mecanismos Lite (pp. 138–141, Veículos). "
               "Conserto improvisado e críticos por sistema (1d20) são opcionais."),
    "pilotagem": ("O piloto gasta uma ação de movimento por rodada para controlar a nave com Veículos (operação de "
                  "rotina não exige teste; sem ninguém pilotando, a nave pede Teste de Controle). Os ataques usam "
                  "Combate à Distância: Armas de Nave. A Defesa da nave já inclui o modificador de tamanho."),
    "testes_de_manobra": {
        "texto": ("Operação de rotina não exige teste. Em manobra arriscada, role Veículos contra a CD; falhar pede "
                  "um Teste de Controle."),
        "cds": [{"manobra": "Fácil (curva aberta em baixa velocidade)", "cd": 5},
                {"manobra": "Média (desviar de obstáculo, ré brusca)", "cd": 10},
                {"manobra": "Difícil (curva fechada)", "cd": 15},
                {"manobra": "Desafiadora (derrapagem, looping, parafuso)", "cd": 20},
                {"manobra": "Formidável (manobras em alta velocidade / obstáculos)", "cd": 25}],
    },
    "controle": ("Veículos CD 15 (+5 por teste extra na mesma rodada; –5 em espaço aberto, +5 em campo de asteroides "
                 "ou terreno acidentado). Em falha, a nave colide (Dano = Velocidade mais alta, +1 nave vs nave, +1 "
                 "por categoria de tamanho menor, +2 com 2 graus de falha, +5 com 3+; ocupantes fazem Esquiva CD 10 "
                 "+ Dano para metade) ou perde propulsão no espaço aberto até reiniciar com Veículos na mesma CD."),
    "manobras": [
        {"nome": "Manobra Evasiva (Teste Defensivo)", "texto": ("Ação padrão: o piloto substitui a Defesa da nave "
                                                               "naquela rodada pelo resultado de Veículos + o "
                                                               "modificador de tamanho da nave.")},
        {"nome": "Manobras de combate", "texto": ("Valem Ataque Acurado, Ataque Imprudente, Ataque Defensivo, Ataque "
                                                  "Poderoso, Fintar (usando Veículos no lugar de Enganação) e "
                                                  "Encontrão (colisão).")},
        {"nome": "Perseguição e Aumentar a Aposta", "texto": ("Desafio de 3 graus de sucesso antes de 3 falhas "
                                                              "(Veículos, Furtividade ou Enganação); +2 com 2 "
                                                              "graduações de Velocidade acima do rival, +5 com 3+. "
                                                              "O piloto pode Aumentar a Aposta subindo a CD da rodada "
                                                              "(ex.: mergulhar em asteroides) para forçar erro do "
                                                              "perseguidor.")},
        {"nome": "Veículos Capangas e Durável", "texto": ("Caças inimigos em massa (ex.: esquadrões TIE) podem ser "
                                                          "tratados como Capangas (caem na 1ª falha de Resistência). "
                                                          "A nave dos heróis (ex.: YT-1300) pode usar o modificador "
                                                          "Durável (sofre dano como personagem: cambaleando –1 "
                                                          "Velocidade, para de funcionar Incapacitada e só explode se "
                                                          "ficar Moribunda).")},
    ],
    "dano": [
        {"condicao": "Penalidade de –1", "texto": ("Cumulativa nos testes de Resistência da nave (o Mestre pode "
                                                   "trocar por –1 em testes do veículo ou desligar 1 sistema).")},
        {"condicao": "Atordoada", "texto": ("A nave perde os controles, cai 1 graduação de Velocidade por rodada até "
                                            "parar e só consegue curvas de 45°.")},
        {"condicao": "Incapacitada (destruída)", "texto": ("A nave é destruída (ou para de funcionar e só explode em "
                                                          "Moribunda, se for Durável).")},
    ],
    "criticos": {
        "texto": ("[Opcional] No M&M 3e, um crítico dá +5 no Dano; se quiser dano localizado no lugar do bônus, role "
                  "1d20 na tabela abaixo. Tiro mirado numa parte: Defesa da nave +5 (+10 na cabine)."),
        "tabela": [
            {"resultado": "1–3", "parte": "Motores", "efeito": "–4 nos testes de Veículos até o conserto."},
            {"resultado": "4–6", "parte": "Armas", "efeito": "Uma arma (escolha aleatória) para de funcionar."},
            {"resultado": "7–10", "parte": "Casco", "efeito": "Nave atordoada por uma rodada, depois –1 em Resistência."},
            {"resultado": "11–12", "parte": "Sensores", "efeito": "–4 em Percepção e Tecnologia com os sensores."},
            {"resultado": "13–15", "parte": "Sistema (o Mestre escolhe)", "efeito": "Escudos, hiperpropulsor ou "
                                                                                     "suporte de vida desligam."},
            {"resultado": "16–18", "parte": "Sistema (o atacante escolhe)", "efeito": "Como acima, à escolha de quem "
                                                                                      "acertou."},
            {"resultado": "19–20", "parte": "Cabine", "efeito": "O piloto sofre a mesma condição de dano que a nave."},
        ],
    },
    "conserto": ("Tecnologia com ferramentas e hangar (sem ferramentas: –5). Dano menor (penalidades de –1): CD 15, "
                 "1 hora. Atordoada: CD 25, 1 dia. Incapacitada: destruída (precisa reconstruir). [Opcional] Reparo de "
                 "emergência em combate: ação completa, Tecnologia CD 15 + penalidades de dano; o conserto é "
                 "temporário e as penalidades voltam no fim da cena."),
    "escudos": ("Os escudos são Proteção Sustentada: o piloto ou um tripulante pode redirecionar energia (ação de "
                "movimento) e um ataque de íon ou um crítico em Sistema pode desligá-los."),
    "escala": ("Armas pessoais quase nunca ferem uma nave de verdade: a Resistência alta já cuida disso. Naves capitais "
               "(Incrível) usam a regra de escala de nave capital descrita na própria ficha."),
    "hiperespaco": ("Saltar para o hiperespaço pede um curso: Tecnologia ou Especialidade: Astronavegação CD 15 com o "
                    "computador de navegação ou um dróide astromecânico (CD 25 sem; CD 30 em rota desconhecida; +10 em "
                    "salto de emergência; +5 sem HoloNet). Em falha, um 2º teste igual evita o erro; falhando de novo, "
                    "a nave sofre 1 penalidade de dano (+1 a cada 2 graus extras) e chega no dobro do tempo (ou sai num "
                    "ponto aleatório se ficar Atordoada). Os tempos entre regiões estão na tabela de Hiperespaço "
                    "(aba Viagem)."),
}


# ---------------------------------------------------------------- Hiperespaço e astronavegação

HORAS_POR_DISTANCIA = {0: 6, 1: 12, 2: 24, 3: 48, 4: 72, 5: 96}
FATOR_DE_ROTA = {"hipervia": 0.5, "comum": 1.0, "secundaria": 2.0}
CLASSES_HIPERPROPULSOR = [0.5, 1, 2, 3, 4]
TRECHOS_HIPERESPACO = [
    (0, "Mesmo setor / sistemas vizinhos", "Coruscant → Corellia, Tatooine → Geonosis"),
    (1, "1 região (anel vizinho)", "Naboo → Tatooine, Tatooine → Nar Shaddaa"),
    (2, "2 regiões", "Coruscant → Denon, Denon → Naboo"),
    (3, "3 regiões", "Kessel → Denon, Corellia → Naboo"),
    (4, "4 regiões", "Commenor → Tatooine, Coruscant → Naboo"),
    (5, "5 regiões (travessia da galáxia)", "Coruscant → Tatooine, Kuat → Nar Shaddaa"),
]


def formatar_tempo_hiperespaco(horas):
    """Formata horas/dias em português: horas abaixo de 24 h; dias com meia-unidade a partir de 24 h."""
    if horas < 24:
        valor = round(horas, 1)
        if valor == int(valor):
            return f"{int(valor)} h"
        return f"{valor:g}".replace(".", ",") + " h"
    dias = round((horas / 24) * 2) / 2
    texto_dias = f"{dias:g}".replace(".", ",")
    return f"{texto_dias} dia" + ("s" if dias >= 2 else "")


def tempo_hiperespaco(distancia_aneis, classe=1.0, rota="comum"):
    """Tempo de viagem no hiperespaço (formatado) pela distância em anéis, classe do hiperpropulsor e rota."""
    base = HORAS_POR_DISTANCIA[distancia_aneis]
    horas = base * float(classe) * FATOR_DE_ROTA[rota]
    return formatar_tempo_hiperespaco(horas)


def _tabela_hiperespaco():
    linhas = []
    for dist, trecho, exemplos in TRECHOS_HIPERESPACO:
        por_classe = {str(c): tempo_hiperespaco(dist, c) for c in CLASSES_HIPERPROPULSOR}
        linhas.append({
            "distancia": dist,
            "trecho": trecho,
            "exemplos": exemplos,
            "base_horas": HORAS_POR_DISTANCIA[dist],
            "por_classe": por_classe,
        })
    return linhas


HIPERESPACO = {
    "_fonte": "[Casa] tempos entre regiões da galáxia (anéis de comercio.json) e astronavegação do Star Wars Edição Saga (p. 237, Tabela 13-1)",
    "classes": CLASSES_HIPERPROPULSOR,
    "tempos": _tabela_hiperespaco(),
    "rotas": [
        {"id": "hipervia", "nome": "Hipervia principal", "fator": 0.5,
         "texto": "Metade do tempo (÷ 2): grandes rotas mapeadas (Perlemiana, Espinha Corelliana, Rota Hydiana)."},
        {"id": "comum", "nome": "Rota comercial comum", "fator": 1.0,
         "texto": "Tempo normal da tabela (×1)."},
        {"id": "secundaria", "nome": "Rota secundária / desvio / Espaço Selvagem", "fator": 2.0,
         "texto": "Dobro do tempo (×2) e +5 na CD de astronavegação; usada para evitar bloqueios ou áreas sem mapa."},
        {"id": "apoio", "nome": "Hiperpropulsor de apoio", "fator": None,
         "texto": "Multiplica normalmente o tempo base ×1 pela classe do apoio (ex.: ×8 ou ×12)."},
    ],
    "astronavegacao": {
        "pericia": "Tecnologia ou Especialidade: Astronavegação",
        "cds": [
            {"situacao": "Rota conhecida (com computador de navegação ou dróide astromecânico)",
             "cd": "CD 15", "observacao": "1 minuto de cálculo com dados atuais (≤ 1 dia)."},
            {"situacao": "Sem computador de navegação nem dróide astromecânico",
             "cd": "+10 na CD", "observacao": "CD 25 em rota conhecida; exige cálculo manual."},
            {"situacao": "Sem acesso à HoloNet (dados desatualizados)",
             "cd": "+5 na CD", "observacao": "Ignorado se um astromecânico ou outra nave fornecer os dados."},
            {"situacao": "Rota desconhecida / Espaço Selvagem",
             "cd": "CD 30", "observacao": "1 hora de cálculo antes do teste."},
            {"situacao": "Salto de emergência (1 rodada / ação completa)",
             "cd": "+10 na CD", "observacao": "Traçar e saltar sob fogo sem esperar 1 minuto."},
        ],
        "falha": ("Em caso de falha, faça um 2º teste (mesma CD): com sucesso, o erro é detectado antes do salto e o "
                  "curso precisa ser recalculado. Falhando de novo, ocorre erro de salto: a nave sofre 1 penalidade de "
                  "dano (–1 em Resistência, +1 penalidade extra a cada 2 graus de falha) e chega no dobro do tempo; se "
                  "ficar Atordoada, sai do hiperespaço num ponto aleatório entre a origem e o destino."),
    },
}


def main():
    naves = [nave(x) for x in SAGA["veiculos"]]
    (PASTA / "naves.json").write_text(json.dumps({"_fonte": CASA, "regras": REGRAS, "hiperespaco": HIPERESPACO,
                                                  "naves": naves},
                                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for n in naves:
        armas = "; ".join(a["texto"] for a in n["armas"]) or "sem armas"
        print(f"{n['nome'][:38]:38} {n['tamanho']:10} Vel {n['velocidade']} Def {n['defesa']:3} "
              f"Res {n['resistencia']:2} ({n['escudos']} esc) custo {n['custo']:3} | {armas}")


if __name__ == "__main__":
    main()
