"""Gera dados/generos/star_wars/comercio.json: comércio mercantil e contrabando de carga entre as regiões da galáxia.

Uso: python ferramentas/criar_star_wars_comercio.py
Rode antes de criar_star_wars_escudo.py, que lê o comercio.json para a aba "Comércio e contrabando".

O Saga não tem regra de comércio entre sistemas; quase tudo aqui é [Casa]. O que vem do Saga:
- as categorias de restrição (Licenciada, Restrita, Militar, Ilegal), a taxa da licença, o multiplicador do mercado
  negro e a CD para achar um vendedor (Tabela 8-2, lida de fonte/saga/equipamento.json);
- a capacidade de carga das naves (naves.json, convertido do cap. 10).

Os testes usam as perícias do M&M 3e: Persuasão (negociar, subornar), Enganação (manifesto falso), Intuição e
Percepção (o fiscal), Investigação (achar mercado e receptador), Tecnologia (montar esconderijo, despejar a carga) e
Veículos (fugir da patrulha). O fiscal é um NPC com um bônus fixo por região (a Fiscalização), como um capanga.
"""

import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "dados" / "generos" / "star_wars"
SAGA = json.loads((PASTA / "fonte" / "saga" / "equipamento.json").read_text(encoding="utf-8"))
NAVES = json.loads((PASTA / "naves.json").read_text(encoding="utf-8"))
DESTINO = PASTA / "comercio.json"
CASA = "[Casa] regra de comércio do projeto; restrições e mercado negro do Star Wars Edição Saga (Tabela 8-2)"

# Fatores do mercado sobre o preço base, por tonelada.
FATOR_PRODUZ = 0.7
FATOR_COMUM = 1.0
FATOR_PROCURA = 1.5

# Regiões em anéis, do Núcleo para fora. A distância entre duas regiões é a diferença de anel (mínimo 1).
# Fiscalização: bônus do fiscal em Percepção e Intuição (e dos sensores da patrulha).
REGIOES = [
    {"id": "nucleo", "nome": "Mundos do Núcleo", "anel": 0, "mundos": "Coruscant, Corellia, Alderaan, Kuat",
     "tarifa": 20, "fiscalizacao": 12, "atracacao": 100,
     "perfil": "Capital imperial e estaleiros. Rica, vigiada e faminta de matéria-prima."},
    {"id": "colonias", "nome": "Colônias", "anel": 1, "mundos": "Commenor, Abregado-rae",
     "tarifa": 15, "fiscalizacao": 10, "atracacao": 75,
     "perfil": "Indústria antiga e leal ao Império. Fábricas de armas e de peças."},
    {"id": "orla_interior", "nome": "Orla Interior", "anel": 2, "mundos": "Onderon, Denon, Thyferra",
     "tarifa": 10, "fiscalizacao": 8, "atracacao": 50,
     "perfil": "Mundos agrícolas e o bacta de Thyferra. Guarnições em cada porto."},
    {"id": "expansao", "nome": "Região de Expansão", "anel": 3, "mundos": "mundos de mineração e indústria pesada",
     "tarifa": 10, "fiscalizacao": 6, "atracacao": 40,
     "perfil": "Minas e fundições exploradas até o fim pelas corporações."},
    {"id": "orla_media", "nome": "Orla Média", "anel": 4, "mundos": "Naboo, Kashyyyk, Ord Mantell",
     "tarifa": 5, "fiscalizacao": 4, "atracacao": 25,
     "perfil": "Fazendas, florestas e entrepostos de comerciantes livres."},
    {"id": "orla_exterior", "nome": "Orla Exterior", "anel": 5, "mundos": "Tatooine, Kessel, Bespin, Ryloth",
     "tarifa": 5, "fiscalizacao": 2, "atracacao": 10,
     "perfil": "Fronteira sem lei: minas de especiaria, gás tibanna e muita falta de tudo."},
    {"id": "espaco_hutt", "nome": "Espaço Hutt", "anel": 5, "mundos": "Nal Hutta, Nar Shaddaa",
     "tarifa": 10, "fiscalizacao": 0, "atracacao": 20,
     "perfil": "O Império não entra. A tarifa é o pedágio do clã Hutt; o mercado negro é o mercado.",
     "sem_mercado_negro": True},
]

# Preço base em créditos por tonelada. restricao: None ou uma categoria da Tabela 8-2 do Saga.
MERCADORIAS = [
    {"id": "graos", "nome": "Grãos e rações", "preco": 200, "restricao": None,
     "produz": ["orla_interior", "orla_media"], "procura": ["nucleo", "colonias", "orla_exterior"]},
    {"id": "minerio", "nome": "Minério bruto", "preco": 300, "restricao": None,
     "produz": ["expansao", "orla_exterior"], "procura": ["nucleo", "colonias"]},
    {"id": "metais", "nome": "Metais refinados e duraço", "preco": 1000, "restricao": None,
     "produz": ["colonias", "expansao"], "procura": ["orla_media", "orla_exterior", "espaco_hutt"]},
    {"id": "tibanna", "nome": "Gás tibanna", "preco": 1500, "restricao": "Licenciada",
     "produz": ["orla_exterior"], "procura": ["nucleo", "colonias"]},
    {"id": "pecas", "nome": "Peças de nave e maquinário", "preco": 2500, "restricao": None,
     "produz": ["nucleo", "colonias"], "procura": ["orla_media", "orla_exterior", "espaco_hutt"]},
    {"id": "eletronicos", "nome": "Eletrônicos e dróides", "preco": 3000, "restricao": None,
     "produz": ["nucleo"], "procura": ["orla_interior", "orla_exterior", "espaco_hutt"]},
    {"id": "luxo", "nome": "Bens de luxo (vinhos, sedas, arte)", "preco": 4000, "restricao": None,
     "produz": ["nucleo", "orla_media"], "procura": ["colonias", "espaco_hutt"]},
    {"id": "bacta", "nome": "Medicamentos e bacta", "preco": 5000, "restricao": "Licenciada",
     "produz": ["orla_interior"], "procura": ["orla_media", "orla_exterior", "espaco_hutt"]},
    {"id": "armas", "nome": "Armas e munição", "preco": 6000, "restricao": "Militar",
     "produz": ["nucleo", "colonias"], "procura": ["orla_exterior", "espaco_hutt"]},
    {"id": "especiaria", "nome": "Especiaria (glitterstim)", "preco": 1000, "restricao": "Ilegal",
     "produz": ["orla_exterior"], "procura": ["nucleo", "colonias", "orla_interior"]},
]

HUMOR_DO_MERCADO = [
    {"d20": "1–2", "estado": "Saturado", "fator": 0.5, "texto": "Três cargueiros chegaram antes de você."},
    {"d20": "3–6", "estado": "Fraco", "fator": 0.8, "texto": "Pouca procura nesta semana."},
    {"d20": "7–14", "estado": "Normal", "fator": 1.0, "texto": "O preço da tabela."},
    {"d20": "15–18", "estado": "Aquecido", "fator": 1.2, "texto": "Uma frota ou uma festa de um nobre na cidade."},
    {"d20": "19–20", "estado": "Escassez", "fator": 1.5, "texto": "Bloqueio imperial, praga ou guerra no setor."},
]

# Esconderijos na nave. capacidade: fração da carga da nave. instalar: teste de Tecnologia e tempo.
ESCONDERIJOS = [
    {"nome": "Carga solta no porão", "cd": 0, "capacidade": 1.0, "preco": 0, "instalar": "—",
     "texto": "Achada assim que o fiscal olha."},
    {"nome": "Caixotes com etiqueta falsa", "cd": 15, "capacidade": 1.0, "preco": 100, "instalar": "Enganação CD 10",
     "texto": "Passa numa olhada; não passa se o fiscal abrir um caixote."},
    {"nome": "Fundo falso improvisado", "cd": 20, "capacidade": 0.02, "preco": 500,
     "instalar": "Tecnologia CD 15, 1 dia", "texto": "Painel solto atrás de uma antepara."},
    {"nome": "Compartimento profissional", "cd": 25, "capacidade": 0.05, "preco": 5000,
     "instalar": "Tecnologia CD 20, 3 dias", "texto": "Como os do Millennium Falcon."},
    {"nome": "Compartimento blindado contra sensores", "cd": 30, "capacidade": 0.05, "preco": 20000,
     "instalar": "Tecnologia CD 25, 7 dias", "texto": "Também esconde a carga de varreduras de sensor."},
]

# O que acontece quando o fiscal acha a carga, por categoria de restrição.
CONSEQUENCIAS = [
    {"restricao": "Livre (fugindo da tarifa)", "efeito": "Paga a tarifa em dobro. A carga fica retida até pagar."},
    {"restricao": "Licenciada", "efeito": "Multa de 2× a taxa da licença e a licença em si. Carga retida até pagar."},
    {"restricao": "Restrita", "efeito": "Carga confiscada e multa igual ao valor dela. O capitão é fichado."},
    {"restricao": "Militar", "efeito": "Carga confiscada, multa de 2× o valor e nave apreendida até o julgamento. "
                                       "Ganha a complicação Procurado pelo Império se fugir."},
    {"restricao": "Ilegal", "efeito": "Carga confiscada, nave apreendida, capitão e tripulação presos. "
                                      "Fugir rende Procurado pelo Império e, se a carga era de um Hutt, Dívida."},
]


def preco_de_mercado(mercadoria, regiao_id, humor=1.0):
    """Preço por tonelada da mercadoria na região (sem negociação, tarifa ou mercado negro)."""
    if regiao_id in mercadoria["produz"]:
        fator = FATOR_PRODUZ
    elif regiao_id in mercadoria["procura"]:
        fator = FATOR_PROCURA
    else:
        fator = FATOR_COMUM
    return round(mercadoria["preco"] * fator * humor)


def distancia(origem, destino):
    anel = {r["id"]: r["anel"] for r in REGIOES}
    return max(1, abs(anel[origem] - anel[destino]))


def saltos(origem, destino, hipervia=False):
    """Número de saltos no hiperespaço entre duas regiões (1 em hipervia principal; 1 a cada 2 regiões fora dela)."""
    return 1 if hipervia else math.ceil(distancia(origem, destino) / 2)


def tempo_hiperespaco(origem, destino, classe=2):
    """Tempo de viagem da tabela de naves.json para a classe informada (ex.: ×2 do YT-1300)."""
    d = distancia(origem, destino)
    linha = next(t for t in NAVES["hiperespaco"]["tempos"] if t["distancia"] == d)
    return linha["por_classe"][str(classe)]


def _restricoes_do_saga():
    linhas = SAGA["itens_restritos"]["tabela_8_2_objetos_restritos"]["linhas"]
    return {l["categoria_da_restricao"]: {"licenca": l["taxa_da_licenca_percentual_do_custo_base"],
                                          "mercado_negro": l["custo_no_mercado_negro_multiplicador"],
                                          "cd": l["cd_da_pericia"]} for l in linhas}


RESTRICOES = _restricoes_do_saga()


def venda_no_mercado_negro(mercadoria, regiao_id, humor=1.0):
    """O receptador paga metade do preço do mercado negro (ele revende pelo multiplicador cheio)."""
    multiplicador = RESTRICOES[mercadoria["restricao"]]["mercado_negro"]
    return round(preco_de_mercado(mercadoria, regiao_id, humor) * multiplicador / 2)


def _cr(valor):
    return f"{valor:,.0f} cr".replace(",", ".")


def _exemplo():
    """Uma corrida do YT-1300 (×2) da Orla Média para a Orla Exterior, com grãos no porão e especiaria escondida."""
    regioes = {r["id"]: r for r in REGIOES}
    mercadorias = {m["id"]: m for m in MERCADORIAS}
    graos, especiaria = mercadorias["graos"], mercadorias["especiaria"]
    toneladas, escondidas = 50, 5  # 5 t = 5% das 100 t do YT-1300, num compartimento profissional
    compra_graos = preco_de_mercado(graos, "orla_media") * toneladas
    venda_graos = preco_de_mercado(graos, "orla_exterior") * toneladas
    tarifa = round(venda_graos * regioes["orla_exterior"]["tarifa"] / 100)
    compra_especiaria = preco_de_mercado(especiaria, "orla_exterior") * escondidas
    venda_especiaria = venda_no_mercado_negro(especiaria, "orla_interior") * escondidas
    ida_tempo = tempo_hiperespaco("orla_media", "orla_exterior", classe=2)
    volta_tempo = tempo_hiperespaco("orla_exterior", "orla_interior", classe=2)
    volta_saltos = saltos("orla_exterior", "orla_interior")
    return [
        f"**Ida, legal:** {toneladas} t de grãos em Naboo (Orla Média, produz: {_cr(compra_graos)}), vendidas em "
        f"Tatooine (Orla Exterior, procura: {_cr(venda_graos)} — {ida_tempo}, {saltos('orla_media', 'orla_exterior')} "
        f"salto). Tarifa de {regioes['orla_exterior']['tarifa']}%: {_cr(tarifa)}. Lucro de "
        f"{_cr(venda_graos - compra_graos - tarifa)}, menos atracação e combustível.",
        f"**Volta, por baixo dos panos:** {escondidas} t de especiaria em Kessel ({_cr(compra_especiaria)}) no "
        "compartimento profissional (CD 25), vendidas a um receptador em Denon (Orla Interior, procura, mercado "
        f"negro ×{RESTRICOES['Ilegal']['mercado_negro']} ÷ 2: {_cr(venda_especiaria)} — {volta_tempo}, "
        f"{volta_saltos} saltos; ou metade do tempo por hipervia principal). Achar o receptador: "
        f"Investigação CD {RESTRICOES['Ilegal']['cd']}.",
        f"**O risco:** na Orla Interior o fiscal tem +{regioes['orla_interior']['fiscalizacao']}. Se a nave for "
        "abordada e ele vencer a CD 25 do compartimento, é carga Ilegal: nave apreendida e tripulação presa.",
    ]


COMERCIO = {
    "_fonte": CASA,
    "fatores": {"produz": FATOR_PRODUZ, "comum": FATOR_COMUM, "procura": FATOR_PROCURA},
    "regioes": REGIOES,
    "mercadorias": MERCADORIAS,
    "humor_do_mercado": HUMOR_DO_MERCADO,
    "restricoes": RESTRICOES,
    "negociacao": [
        "**Achar o mercado:** Investigação CD 15 no porto (1 hora) revela o que a região produz, procura e o humor do "
        "mercado. Com Especialidade: Submundo, a mesma CD também acha um contato do mercado negro.",
        "**Negociar:** Persuasão contra Intuição do comerciante (+4 comum, +8 experiente, +12 Hutt). Cada grau de "
        "sucesso melhora o preço em 10% a seu favor (máximo 30%); cada grau de falha piora em 10%. Um teste por "
        "carga.",
        "**Tarifa:** paga no destino sobre o valor de venda da carga declarada. Carga escondida não paga tarifa "
        "(é por isso que até grão vira contrabando).",
        "**Atracação e viagem:** a atracação é a taxa diária da região, por nave. **Combustível:** 1% do preço da nave "
        "por salto (1 salto em hipervia principal; fora dela, 1 salto a cada 2 regiões de distância). O tempo de "
        "viagem segue a tabela de Hiperespaço (aba Viagem) pela diferença de anéis; para cada dia no espaço, role "
        "eventos na aba Viagem (Star Wars).",
        "**Mercado negro:** mercadoria restrita sem licença só é vendida a um receptador, achado com Investigação "
        "contra a CD do Saga. Ele paga o preço de mercado × o multiplicador do Saga ÷ 2. No Espaço Hutt não precisa "
        "de receptador: vende-se pelo preço de mercado, sem licença.",
        "**Licença:** quem quer vender restrita às claras paga a taxa do Saga sobre o valor (Especialidade: Política "
        "contra a CD do Saga) e vende pelo preço de mercado, com tarifa.",
    ],
    "frete": [
        "**Frete legal:** 20 cr por tonelada por região de distância (mínimo 1), pagos na entrega. Sem risco, sem "
        "lucro de revenda.",
        "**Corrida por encomenda:** o patrão (um Hutt, um sindicato, a Aliança) entrega a carga e paga 20% do valor "
        "de venda dela na chegada. Perder a carga vira dívida pelo valor de venda inteiro.",
        "**Passageiros:** cobram como a passagem da tabela de serviços (aba Galáxia e créditos). Passageiro que foge "
        "do Império conta como carga Militar se for achado.",
    ],
    "esconderijos": ESCONDERIJOS,
    "inspecao": [
        "**1. Patrulha:** na chegada a um porto, o Mestre rola d20 + Fiscalização; com 20 ou mais, a nave é chamada "
        "para inspeção. Fugir: Veículos contra Percepção dos sensores (d20 + Fiscalização); se falhar, perseguição "
        "pelas regras de combate de naves (aba Naves) até saltar para o hiperespaço.",
        "**2. Papelada:** um manifesto em ordem e boa conversa poupam a busca: Enganação contra Intuição do fiscal "
        "(d20 + Fiscalização). Manifesto falsificado: +2 (Tecnologia CD 15 para fazer). Com sucesso, só olham os "
        "papéis e a carga solta.",
        "**3. Busca:** Percepção do fiscal (d20 + Fiscalização) contra a CD do esconderijo. Cada esconderijo é "
        "testado à parte.",
        "**4. Suborno:** antes ou depois da busca, Persuasão contra Intuição do fiscal. Custa 10% do valor da carga "
        "escondida (Licenciada e Restrita) ou 25% (Militar e Ilegal). Falhar por 2 ou mais graus é crime: a "
        "consequência sobe uma linha.",
        "**Despejar a carga:** antes da abordagem, ação de movimento e Tecnologia CD 10. A carga se perde no espaço; "
        "se era de um patrão, a dívida fica.",
    ],
    "consequencias": CONSEQUENCIAS,
    "exemplo": _exemplo(),
}


if __name__ == "__main__":
    DESTINO.write_text(json.dumps(COMERCIO, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Comércio gravado em", DESTINO)
