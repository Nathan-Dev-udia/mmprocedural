"""Gera os arquivos básicos do gênero star_wars: gênero, equipamento, poderes da Força, espécies, classes,
NPCs, módulos, nomes e complicações.

Uso: python ferramentas/criar_star_wars_base.py

Fonte: *Star Wars Roleplaying Game: Edição Saga* (d20), extraído sem conversão em
dados/generos/star_wars/fonte/saga/. Não há livro de M&M para Star Wars, então toda conversão é [Casa]:

- Era padrão: a Rebelião (trilogia clássica). As outras eras do Saga ficam nos livros.
- Espécies: os modificadores do Saga viram graduações de habilidade (+2 → +1, –2 → –1, +4 → +2), com Vigor
  (Strength) → Força, Destreza → Agilidade, Constituição → Vigor, Sabedoria → Prontidão e Carisma → Presença.
  Rolagens repetidas ("pode re-rolar Percepção") viram +2 graduações na perícia. O Wookiee é Grande (o Saga o
  chama de Médio com +4 de Força e Constituição, que é o que o tamanho Grande dá no M&M).
- Dróide jogável: o gerador ainda não faz ficha de jogador sem Vigor, então o dróide jogável mantém o Vigor
  (o chassi) e paga Imunidade 10 (Suporte Vital). Dróides de NPC no bestiário seguem a regra de Construto do livro
  básico (Vigor ausente e Imunidade a efeitos de Fortitude).
- Armas: o Dano do M&M segue a média dos dados do Saga (3d6 → Dano 4, 3d8 → 5, 3d10 → 6, 3d12 → 7); o custo em
  pontos de equipamento é o do livro básico (Dano à distância 2 por graduação, corpo a corpo 1, área 3,
  Multiataque +1 por graduação, Crítico Aprimorado +1). Preços em créditos são os do Saga.
- Armaduras: Proteção = metade do bônus de armadura em Reflexo do Saga, arredondado para cima.
- A Força: um arranjo ("A Força") com os poderes do Saga; o mais caro paga cheio e cada outro custa 1 PP.
  O teto de 35% do orçamento para poderes vale para todos os gêneros (player.PERCENTUAL_DOS_PODERES).
  Os poderes do Lado Sombrio ficam só para NPCs.

ATENÇÃO: este script recria os JSONs de dados/generos/star_wars/ do zero (a pasta fonte/ não é tocada).
"""

import json
import math
from pathlib import Path

import criar_star_wars_naves

PASTA = Path(__file__).resolve().parent.parent / "dados" / "generos" / "star_wars"
PASTA.mkdir(parents=True, exist_ok=True)
SAGA = "Star Wars Edição Saga"
CASA = "[Casa] conversão do " + SAGA


def gravar(nome, conteudo):
    (PASTA / nome).write_text(json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- perícias usadas no gênero

CD_BLASTER = "Combate à Distância: Blasters"
CD_PESADAS = "Combate à Distância: Armas Pesadas"
CD_PROJETEIS = "Combate à Distância: Armas de Projéteis"
CD_ARCOS = "Combate à Distância: Arcos"
CD_FORCA = "Combate à Distância: A Força"
CD_BERRO = "Combate à Distância: Berro"
CC_SABRE = "Combate Corpo-a-Corpo: Sabres de Luz"
CC_VIBRO = "Combate Corpo-a-Corpo: Vibroarmas"
CC_SIMPLES = "Combate Corpo-a-Corpo: Armas Simples"
CC_DESARMADO = "Combate Corpo-a-Corpo: Desarmado"
ESP_FORCA = "Especialidade: A Força"
ESP_SOBREVIVENCIA = "Especialidade: Sobrevivência"
ESP_POLITICA = "Especialidade: Política"
ESP_TATICAS = "Especialidade: Táticas"
ESP_SUBMUNDO = "Especialidade: Submundo"
ESP_ASTRONAVEGACAO = "Especialidade: Astronavegação"


# ---------------------------------------------------------------- equipment.json

def _custo_da_arma(tipo, efeito, critico, multi, efeito_nome):
    if tipo == "corpo":
        por_graduacao = 1
    elif tipo == "area":
        por_graduacao = 3
    else:
        por_graduacao = 2
    if multi:
        por_graduacao += 1
    return efeito * por_graduacao + (1 if critico < 20 else 0)


def arma(id_, nome, cat, preco, tipo, efeito, pericia=None, critico=20, multi=False, efeito_nome=None,
         resistido=None, forca=False, notas="", restricao=None, peso=None, comercio="Loja de armas",
         saga="", **extra):
    ataque = {"tipo": tipo, "efeito": efeito, "critico": critico}
    if pericia:
        ataque["pericia"] = pericia
    if multi:
        ataque["multiataque"] = True
    if efeito_nome:
        ataque["efeito_nome"] = efeito_nome
    if resistido:
        ataque["resistido_por"] = resistido
    if forca:
        ataque["soma_forca"] = True
    dados = {"id": id_, "nome": nome, "categoria": cat, "comercio": comercio,
             "custo": _custo_da_arma(tipo, efeito, critico, multi, efeito_nome), "preco": preco, "notas": notas,
             "ataque": ataque, "peso": peso, "restricao": restricao,
             "fonte": f"{CASA}: {saga}" if saga else CASA}
    dados.update(extra)
    return dados


def item(id_, nome, cat, preco, descricao="", custo=1, peso=None, restricao=None, comercio="Mercado",
         fonte=None, **extra):
    dados = {"id": id_, "nome": nome, "categoria": cat, "comercio": comercio, "custo": custo, "preco": preco,
             "descricao": descricao, "peso": peso, "restricao": restricao,
             "fonte": fonte or f"{SAGA}, cap. 8 (preço); M&M: equipamento geral é Característica 1 (1 ponto)"}
    dados.update(extra)
    return dados


def armadura(id_, nome, preco, bonus_reflexo, peso, tipo, descricao, restricao=None):
    protecao = math.ceil(bonus_reflexo / 2)
    return item(id_, nome, "Armadura", preco, f"Proteção {protecao}. {descricao}", custo=protecao, peso=peso,
                restricao=restricao, comercio="Mercado negro" if restricao and "Militar" in restricao else "Loja de armas",
                fonte=f"{CASA}: armadura {tipo}, +{bonus_reflexo} em Reflexo no Saga → Proteção {protecao}",
                protecao=protecao)


def veiculo(id_, nome):
    """Speeder pessoal: a ficha vem da mesma conversão da tabela de naves (criar_star_wars_naves.py)."""
    original = next(v for v in criar_star_wars_naves.SAGA["veiculos"] if v["id"] == id_)
    ficha = criar_star_wars_naves.nave(original)
    armas = "; ".join(a["texto"] for a in ficha["armas"])
    descricao = (f"Tamanho {ficha['tamanho']}, Força {ficha['forca']}, Velocidade {ficha['velocidade']['chao']} "
                 f"(máximo de {original['velocidade_maxima_kmh']} km/h no Saga), Defesa {ficha['defesa']}, "
                 f"Resistência {ficha['resistencia']}" + (f"; {armas}" if armas else "") + ". [Casa]")
    return item(id_, nome, "Veículo", original["custo"], descricao, custo=ficha["custo"], comercio="Concessionária",
                fonte=ficha["fonte"], velocidade=ficha["velocidade"]["chao"])


ION = "Íon: só causa dano a dróides, veículos e eletrônicos; contra seres vivos não tem efeito."
ATORDOAR = "Tem modo atordoar (Aflição {g}, resistida por Fortitude: tonto, atordoado, incapacitado), com alcance curto."
MERCADO_NEGRO = "Mercado negro"

EQUIPAMENTOS = [
    # ---- Armas de ataque físico
    arma("faca", "Faca", "Arma branca", 25, "corpo", 1, CC_SIMPLES, critico=19, forca=True, peso=1, saga="1d4"),
    arma("clava_bastao", "Clava ou bastão", "Arma branca", 15, "corpo", 2, CC_SIMPLES, forca=True, peso=0.5,
         saga="1d6"),
    arma("bastao_de_atordoamento", "Bastão de atordoamento", "Arma branca", 15, "corpo", 4, CC_SIMPLES,
         efeito_nome="Aflição", resistido="Fortitude", peso=0.5, saga="2d6 de atordoamento",
         notas="Tonto, atordoado, incapacitado."),
    arma("lanca", "Lança", "Arma branca", 60, "corpo", 3, CC_SIMPLES, forca=True, peso=1.5, saga="1d8"),
    arma("bordao", "Bordão", "Arma branca", 65, "corpo", 2, CC_SIMPLES, forca=True, peso=1.8, saga="1d6/1d6",
         notas="Arma dupla."),
    arma("luvas_de_combate", "Luvas de combate", "Arma branca", 250, "corpo", 1, CC_DESARMADO, forca=True,
         peso=0.5, saga="+1 no dano desarmado"),
    arma("vibroadaga", "Vibroadaga", "Vibroarma", 200, "corpo", 2, CC_VIBRO, critico=19, forca=True, peso=1,
         saga="2d4"),
    arma("vibrolamina", "Vibrolâmina", "Vibroarma", 250, "corpo", 3, CC_VIBRO, critico=19, forca=True, peso=1.8,
         restricao=["Licenciada"], saga="2d6"),
    arma("vibrobaioneta", "Vibrobaioneta", "Vibroarma", 350, "corpo", 3, CC_VIBRO, forca=True, peso=1,
         restricao=["Licenciada"], saga="2d6"),
    arma("vibromachado", "Vibromachado", "Vibroarma", 500, "corpo", 4, CC_VIBRO, critico=19, forca=True, peso=6,
         restricao=["Restrita"], saga="2d10", notas="Duas mãos."),
    arma("haste_de_forca", "Haste de força", "Vibroarma", 500, "corpo", 3, CC_VIBRO, forca=True, peso=2,
         restricao=["Restrita"], saga="2d8, com modo atordoar", notas=ATORDOAR.format(g=3)),
    arma("eletrocajado", "Eletrocajado", "Vibroarma", 3000, "corpo", 3, CC_VIBRO, forca=True, peso=2,
         restricao=["Restrita"], comercio=MERCADO_NEGRO, saga="2d6/2d6, com modo atordoar",
         notas="Arma dupla; aguenta o golpe de um sabre de luz. " + ATORDOAR.format(g=3)),
    arma("sabre_de_luz", "Sabre de luz", "Sabre de luz", 3000, "corpo", 4, CC_SABRE, critico=19, forca=True,
         peso=1, restricao=["Rara"], comercio="Construído pelo próprio Jedi", de_origem=True, saga="2d8",
         notas="Lâmina de energia: corta portas, blindagem e quase qualquer objeto comum (o Mestre decide). "
               "O Jedi recebe o primeiro do seu Mestre (paga só parte do preço)."),
    arma("sabre_de_luz_curto", "Sabre de luz curto (shoto)", "Sabre de luz", 2500, "corpo", 3, CC_SABRE,
         critico=19, forca=True, peso=0.5, restricao=["Rara"], comercio="Construído pelo próprio Jedi", saga="2d6"),
    arma("sabre_de_luz_duplo", "Sabre de luz duplo", "Sabre de luz", 7000, "corpo", 4, CC_SABRE, critico=19,
         forca=True, peso=2, restricao=["Rara"], comercio="Construído pelo próprio Jedi", saga="2d8/2d8",
         notas="Arma dupla, de duas mãos."),

    # ---- Armas de ataque à distância
    arma("pistola_blaster_compacta", "Pistola blaster compacta", "Pistola blaster", 300, "distancia", 3, CD_BLASTER,
         peso=0.5, restricao=["Ilegal"], comercio=MERCADO_NEGRO, saga="3d4", notas="Fácil de esconder."),
    arma("pistola_blaster_esportiva", "Pistola blaster esportiva", "Pistola blaster", 300, "distancia", 3,
         CD_BLASTER, peso=1, restricao=["Licenciada"], saga="3d4", notas=ATORDOAR.format(g=3)),
    arma("pistola_blaster", "Pistola blaster", "Pistola blaster", 500, "distancia", 4, CD_BLASTER, peso=1,
         restricao=["Restrita"], saga="3d6", notas=ATORDOAR.format(g=4)),
    arma("pistola_blaster_pesada", "Pistola blaster pesada", "Pistola blaster", 750, "distancia", 5, CD_BLASTER,
         peso=1.3, restricao=["Militar"], comercio=MERCADO_NEGRO, saga="3d8", notas=ATORDOAR.format(g=5)),
    arma("pistola_de_ion", "Pistola de íon", "Pistola blaster", 250, "distancia", 4, CD_BLASTER, peso=1,
         restricao=["Licenciada"], saga="3d6 de íon", notas=ION),
    arma("pistola_lanca_lesma", "Pistola lança-lesma", "Arma de projéteis", 250, "distancia", 3, CD_PROJETEIS,
         peso=1.4, restricao=["Licenciada"], saga="2d6", notas="Dispara projéteis sólidos (não é energia)."),
    arma("carabina_blaster", "Carabina blaster", "Rifle blaster", 900, "distancia", 5, CD_BLASTER, multi=True,
         peso=2.2, restricao=["Restrita"], saga="3d8, tiro único ou automático", notas=ATORDOAR.format(g=5)),
    arma("rifle_blaster", "Rifle blaster", "Rifle blaster", 1000, "distancia", 5, CD_BLASTER, multi=True, peso=4.5,
         restricao=["Restrita"], saga="3d8, tiro único ou automático", notas=ATORDOAR.format(g=5)),
    arma("rifle_blaster_esportivo", "Rifle blaster esportivo", "Rifle blaster", 800, "distancia", 4, CD_BLASTER,
         peso=4, restricao=["Licenciada"], saga="3d6", notas=ATORDOAR.format(g=4)),
    arma("rifle_blaster_pesado", "Rifle blaster pesado", "Rifle blaster", 2000, "distancia", 6, CD_BLASTER,
         multi=True, peso=6, restricao=["Militar"], comercio=MERCADO_NEGRO, saga="3d10, tiro único ou automático",
         notas=ATORDOAR.format(g=6)),
    arma("rifle_de_ion", "Rifle de íon", "Rifle blaster", 800, "distancia", 5, CD_BLASTER, peso=3.1,
         restricao=["Restrita"], saga="3d8 de íon", notas=ION),
    arma("rifle_lanca_lesma", "Rifle lança-lesma", "Arma de projéteis", 300, "distancia", 4, CD_PROJETEIS,
         multi=True, peso=4, restricao=["Restrita"], saga="2d8, tiro único ou automático"),
    arma("bowcaster", "Bowcaster", "Rifle blaster", 1500, "distancia", 6, CD_BLASTER, peso=8,
         restricao=["Licenciada", "Rara"], saga="3d10", notas="Besta de energia dos Wookiees; pesada para outras espécies."),
    arma("blaster_repetidora_leve", "Blaster repetidora leve", "Arma pesada", 1200, "distancia", 5, CD_PESADAS,
         multi=True, peso=6, restricao=["Militar"], comercio=MERCADO_NEGRO, saga="3d8, automático"),
    arma("blaster_repetidora_pesada", "Blaster repetidora pesada", "Arma pesada", 4000, "distancia", 6, CD_PESADAS,
         multi=True, peso=12, restricao=["Militar"], comercio=MERCADO_NEGRO, saga="3d10, automático"),
    arma("blaster_repetidora_e_web", "Blaster repetidora E-Web", "Arma pesada", 8000, "distancia", 7, CD_PESADAS,
         multi=True, peso=38, restricao=["Militar"], comercio=MERCADO_NEGRO, saga="3d12, automático",
         notas="Precisa de tripé e gerador; montar leva uma rodada."),
    arma("canhao_blaster", "Canhão blaster", "Arma pesada", 3000, "distancia", 7, CD_PESADAS, peso=18,
         restricao=["Militar"], comercio=MERCADO_NEGRO, saga="3d12"),
    arma("lanca_chamas", "Lança-chamas", "Arma pesada", 1000, "area", 4, peso=7, restricao=["Militar"],
         comercio=MERCADO_NEGRO, saga="3d6 de fogo", notas="Área em cone."),
    arma("lanca_granadas", "Lança-granadas", "Arma pesada", 500, "area", 5, peso=5, restricao=["Militar"],
         comercio=MERCADO_NEGRO, saga="como a granada disparada"),
    arma("lanca_misseis", "Lança-mísseis", "Arma pesada", 1500, "area", 7, peso=10, restricao=["Militar"],
         comercio=MERCADO_NEGRO, saga="6d6"),
    arma("arco", "Arco", "Arma primitiva", 300, "distancia", 2, CD_ARCOS, peso=1.4, saga="1d6"),
    arma("funda", "Funda", "Arma primitiva", 35, "distancia", 1, CD_ARCOS, peso=0.3, saga="1d4"),

    # ---- Granadas e explosivos
    arma("granada_de_fragmento", "Granada de fragmento", "Granada", 200, "area", 5, peso=0.5,
         restricao=["Militar"], comercio=MERCADO_NEGRO, saga="4d6"),
    arma("granada_de_atordoamento", "Granada de atordoamento", "Granada", 250, "area", 5, efeito_nome="Aflição",
         resistido="Fortitude", peso=0.5, restricao=["Restrita"], saga="4d6 de atordoamento",
         notas="Tonto, atordoado, incapacitado."),
    arma("granada_de_ion", "Granada de íon", "Granada", 250, "area", 5, peso=0.5, restricao=["Restrita"],
         saga="4d6 de íon", notas=ION),
    arma("detonador_termal", "Detonador termal", "Granada", 2000, "area", 9, peso=1, restricao=["Ilegal"],
         comercio=MERCADO_NEGRO, saga="8d6"),
    arma("detonita", "Detonita (carga)", "Explosivo", 500, "area", 6, peso=0.1, restricao=["Restrita"],
         comercio=MERCADO_NEGRO, saga="5d6", notas="Precisa de detonador ou timer."),
    arma("carga_explosiva", "Carga explosiva", "Explosivo", 1500, "area", 10, peso=0.5, restricao=["Restrita"],
         comercio=MERCADO_NEGRO, saga="10d6", notas="Precisa de detonador ou timer."),

    # ---- Armaduras
    armadura("capacete_e_traje_blast", "Capacete e traje blast", 500, 2, 3, "leve",
             "Colete acolchoado e capacete simples."),
    armadura("macacao_de_combate", "Macacão de combate", 1500, 4, 8, "leve", "Roupa reforçada de mercenário.",
             ["Licenciada"]),
    armadura("traje_de_voo_acolchoado", "Traje de voo acolchoado", 2000, 3, 5, "leve",
             "Traje de piloto com capacete e suporte de vida por algumas horas."),
    armadura("traje_de_voo_blindado", "Traje de voo blindado", 4000, 5, 8, "leve",
             "Traje de piloto blindado, com suporte de vida.", ["Licenciada"]),
    armadura("armadura_de_stormtrooper", "Armadura de stormtrooper", 8000, 6, 12, "leve",
             "Placas brancas com capacete de visão, filtros e comunicador.", ["Militar", "Rara"]),
    armadura("armadura_cerimonial", "Armadura cerimonial", 5000, 7, 15, "média",
             "Armadura de guarda de honra.", ["Restrita"]),
    armadura("armadura_de_batalha", "Armadura de batalha", 7000, 8, 18, "média",
             "Armadura militar completa (como a dos mandalorianos).", ["Militar"]),
    armadura("traje_de_forca_corelliano", "Traje de força corelliano", 10000, 7, 15, "média",
             "Armadura motorizada de segurança corporativa.", ["Restrita"]),
    armadura("traje_espacial_encouracado", "Traje espacial encouraçado", 12000, 9, 25, "pesada",
             "Traje blindado para o vácuo.", ["Restrita"]),
    armadura("armadura_de_batalha_pesada", "Armadura de batalha pesada", 15000, 10, 30, "pesada",
             "Armadura de assalto da linha de frente.", ["Militar"]),

    # ---- Roupas [Casa]
    item("manto_jedi", "Vestes e manto de Jedi", "Roupas", 50,
         "Túnica, cinto de utilidades simples e manto com capuz.", peso=2, comercio="Mercado",
         fonte="[Casa] (o Saga não dá preço para roupas comuns)"),
    item("traje_formal", "Traje formal", "Roupas", 300, "Roupa de corte, de senado ou de gala.", peso=2,
         fonte="[Casa] (o Saga não dá preço para roupas comuns)"),
    item("roupas_de_viajante", "Roupas de viajante", "Roupas", 30, "Jaqueta, botas e calças resistentes.", peso=2,
         fonte="[Casa] (o Saga não dá preço para roupas comuns)"),

    # ---- Comunicação e computadores
    item("comlink_curto", "Comlink de curta distância", "Comunicação", 25,
         "Transmissor pessoal de voz, com alcance de cerca de 50 km.", peso=0.1),
    item("comlink_longo", "Comlink de longa distância", "Comunicação", 250,
         "Alcança a órbita do planeta.", peso=1),
    item("codificador_de_bolso", "Codificador de bolso", "Comunicação", 400,
         "Embaralha as transmissões de um comlink.", peso=0.5),
    item("vox_box", "Vox-box", "Comunicação", 200,
         "Traduz as falas de quem não consegue pronunciar Básico (como Wookiees).", peso=0.1),
    item("datapad_basico", "Datapad básico", "Computadores", 100, "Agenda, caderno e leitor de cartões.", peso=0.3),
    item("datapad", "Datapad", "Computadores", 1000,
         "Computador de mão; usa Tecnologia para acessar redes e bancos de dados.", peso=0.5),
    item("computador_portatil", "Computador portátil", "Computadores", 5000,
         "Computador potente que cabe numa mochila; +2 em Tecnologia para invadir sistemas.", peso=2),
    item("holoprojetor_pessoal", "Holoprojetor pessoal", "Computadores", 1000,
         "Grava e projeta mensagens em holograma.", peso=0.5),
    item("chip_de_creditos", "Chip de créditos", "Computadores", 100, "Cartão com o saldo em créditos do dono.",
         peso=0.1),
    item("cilindro_de_codigos", "Cilindro de códigos", "Computadores", 500,
         "Chave de acesso de militares e oficiais.", peso=0.1, restricao=["Restrita"]),

    # ---- Detecção e vigilância
    item("bastao_brilhante", "Bastão brilhante", "Detecção", 10, "Lanterna de mão.", peso=1),
    item("lanterna_de_fusao", "Lanterna de fusão", "Detecção", 25, "Ilumina e esquenta um acampamento.", peso=2),
    item("eletrobinoculos", "Eletrobinóculos", "Detecção", 1000,
         "+5 em Percepção visual à distância; mostra distância e visão noturna.", peso=1),
    item("mostrador_de_sensores", "Mostrador de sensores", "Detecção", 1500,
         "Rastreia formas de vida e emissões de energia por perto.", peso=9),
    item("hologravador", "Hologravador", "Detecção", 100, "Grava som e imagem em holograma.", peso=0.1),

    # ---- Suporte de vida
    item("mascara_respiratoria", "Máscara respiratória", "Suporte de vida", 200,
         "Filtra atmosferas tóxicas por uma hora.", peso=2),
    item("respirador_aquata", "Respirador aquata", "Suporte de vida", 350,
         "Até 2 horas de ar debaixo d'água.", peso=0.2),
    item("traje_de_voo", "Traje de voo", "Suporte de vida", 1000,
         "Traje de piloto com capacete e suporte de vida.", peso=3),
    item("traje_espacial", "Traje espacial", "Suporte de vida", 2000, "Suporte de vida no vácuo por 10 horas.",
         peso=15),

    # ---- Médico
    item("medpac", "Medpac", "Médico", 100,
         "Kit de uso único para primeiros socorros; Tratamento sem a penalidade de –5.", peso=1),
    item("kit_medico", "Kit médico", "Médico", 600, "Equipamento completo de médico de campo.", peso=20),
    item("kit_cirurgico", "Kit cirúrgico", "Médico", 1000, "Instrumentos para cirurgia.", peso=10),
    item("bacta_1_litro", "Bacta (1 litro)", "Médico", 100,
         "Agente curativo; um tanque de bacta recupera ferimentos graves em horas.", peso=2),

    # ---- Sobrevivência e ferramentas
    item("capa_de_todas_as_temperaturas", "Capa de todas as temperaturas", "Sobrevivência", 100,
         "Protege do frio e do calor extremos.", peso=1.5),
    item("corda_sintetica", "Corda sintética (45 m)", "Sobrevivência", 20, "Corda resistente.", peso=2.5),
    item("reservatorio_de_cabo_liquido", "Reservatório de cabo líquido (15 m)", "Sobrevivência", 10,
         "Dispara um cabo que endurece no ar.", peso=0.2),
    item("kit_de_campo", "Kit de campo", "Sobrevivência", 1000,
         "Barraca, rações, cantis, lanterna e ferramentas de acampamento.", peso=10),
    item("pacote_de_racoes", "Pacote de rações", "Sobrevivência", 5, "Comida compacta para um dia.", peso=0.1),
    item("propulsor_a_jato", "Propulsor a jato", "Sobrevivência", 300,
         "Mochila de voo de curta duração: Voo 2 por algumas rodadas.", peso=30, restricao=["Licenciada"],
         fonte=f"{SAGA}, cap. 8 (o preço saiu embaralhado na extração; confira no PDF)"),
    item("algemas", "Algemas", "Ferramentas", 50, "Algemas de duraço.", peso=0.5),
    item("cinto_de_utilidades", "Cinto de utilidades", "Ferramentas", 500,
         "Rações, medpac, bastão brilhante, comlink e ferramentas pequenas.", peso=4),
    item("kit_de_ferramentas", "Kit de ferramentas", "Ferramentas", 250,
         "Para consertar e reprogramar dróides e máquinas sem a penalidade de –5 em Tecnologia.", peso=1),
    item("kit_de_seguranca", "Kit de segurança", "Ferramentas", 750,
         "Ferramentas para abrir trancas eletrônicas sem a penalidade de –5.", peso=1),
    item("coldre_quadril", "Coldre de quadril", "Acessórios de armas", 25, "Para pistolas.", peso=0.5),
    item("coldre_escondido", "Coldre escondido", "Acessórios de armas", 50,
         "Esconde uma pistola pequena sob a roupa.", peso=0.2),
    item("mira_telescopica", "Mira telescópica", "Acessórios de armas", 100,
         "Reduz a penalidade de distância de um rifle.", peso=0.2),

    # ---- Veículos (só os pessoais; as naves ficam na tabela do escudo e do livro)
    veiculo("moto_speeder_74z", "Moto speeder 74-Z Aratech"),
    veiculo("landspeeder_x34", "Landspeeder X-34 SoroSuub"),
]

gravar("equipment.json", EQUIPAMENTOS)


# ---------------------------------------------------------------- powers.json (A Força + traços das espécies)

FORCA = "A Força"


def poder(id_, nome, categoria, catalogo, descricao, estatistica, arranjo=FORCA, graduacao=None,
          graduacao_np=None, pericia=None, so_npc=False, so_racial=False, tags=(), saga=None, **extras):
    dados = {"id": id_, "nome": nome, "categoria": categoria, "catalogo": catalogo, "descricao": descricao,
             "estatistica": estatistica, "tags": list(tags)}
    for chave, valor in (("arranjo", arranjo), ("graduacao", graduacao), ("graduacao_np", graduacao_np),
                         ("pericia", pericia)):
        if valor is not None:
            dados[chave] = valor
    if so_npc:
        dados["so_npc"] = True
    if so_racial:
        dados["so_racial"] = True
    dados["fonte"] = f"{CASA}: {saga}" if saga else CASA
    dados.update(extras)
    return dados


def racial(id_, nome, catalogo, descricao, estatistica, **extras):
    return poder(id_, nome, "racial", catalogo, descricao, estatistica, arranjo=None, so_racial=True, **extras)


PODERES = [
    # ---- Sentidos da Força (fora do arranjo: estão sempre ligados)
    poder("sentido_do_perigo", "Sentir o perigo", "sentidos", "sensoriais__sentido_de_perigo",
          "A Força avisa do perigo um instante antes: não é pego de surpresa com facilidade.",
          "Sentidos 1 (Sentido de Perigo)", arranjo=None, tags=["sentidos"],
          saga="Usar a Força: Buscar em seus Sentimentos"),
    poder("sentir_a_forca", "Sentir a Força", "sentidos", "mentais__percepcao_mental",
          "Percebe perturbações na Força e a presença de outros sensitivos por perto.",
          "Sentidos 1 (consciência da Força)", arranjo=None, tags=["sentidos"],
          saga="Usar a Força: Sentir a Força"),

    # ---- Arranjo A Força (do lado da luz ou neutros)
    poder("mover_objeto", "Mover Objeto", "alteracao", "cineticos__telecinesia",
          "Ergue e arremessa objetos e pessoas com a mente.", "Mover Objetos", graduacao_np=-1,
          tags=["utilidade", "telecinesia"], saga="Mover Objeto (cap. 6)"),
    poder("empurrao_da_forca", "Empurrão da Força", "alteracao", "cineticos__rajada_cinetica",
          "Uma onda invisível que arremessa o alvo para longe.", "Dano à Distância (cinético)", graduacao_np=-1,
          pericia=CD_FORCA, tags=["combate"], saga="Empurrão da Força (cap. 6)"),
    poder("pancada_da_forca", "Pancada da Força", "alteracao", "cineticos__explosao_cinetica",
          "Derruba todos à volta com um golpe da Força.", "Dano em Área Explosão (cinético)", graduacao_np=-3,
          tags=["combate", "area"], saga="Pancada da Força (cap. 6)"),
    poder("desarme_da_forca", "Desarme da Força", "alteracao", "cineticos__telecinesia",
          "Arranca a arma da mão do inimigo e a puxa para si.", "Mover Objetos (para desarmar)", graduacao_np=-2,
          tags=["combate"], saga="Desarme da Força (cap. 6)"),
    poder("atordoamento_da_forca", "Atordoamento da Força", "controle", "eletricos__teaser",
          "Sobrecarrega os sentidos do alvo até ele cair.",
          "Aflição à Distância (Fortitude; tonto, atordoado, incapacitado)", graduacao_np=-2, pericia=CD_FORCA,
          tags=["combate", "controle"], saga="Atordoamento da Força (cap. 6)"),
    poder("truque_mental", "Truque Mental", "controle", "mentais__controle_mental",
          "\"Estes não são os dróides que você procura.\" Planta uma ideia na mente de quem tem vontade fraca.",
          "Aflição à Percepção (Vontade; tonto, compelido, controlado)", graduacao_np=-3,
          tags=["controle", "mental", "social"], saga="Truque Mental (cap. 6)"),
    poder("negar_energia", "Negar Energia", "defesa", "cineticos__deflexao_cinetica",
          "Absorve com a mão um disparo de blaster ou o golpe de um sabre de luz.",
          "Deflexão, limitada a armas de energia", graduacao_np=-1, tags=["defesa"],
          saga="Negar Energia (cap. 6)"),
    poder("defletir_disparos", "Defletir disparos", "defesa", "velozes__rebater",
          "Apara os tiros de blaster com o sabre de luz e os devolve ao atirador.",
          "Deflexão, Redirecionar, limitada a disparos (exige o sabre de luz)", graduacao_np=0, tags=["defesa"],
          saga="Aptidões Bloquear, Defletir e Redirecionar Disparo (cap. 3)"),
    poder("repreender", "Repreender", "defesa", "meta_poderes__defesa_de_poder",
          "Absorve um poder da Força usado contra si, e pode devolvê-lo ao criador.",
          "Nulificar (Força), Amplo, Reação, limitado a si", graduacao_np=-3, tags=["defesa"],
          saga="Repreender (cap. 6)"),
    poder("romper_a_forca", "Romper a Força", "defesa", "meta_poderes__nulificacao_de_poder",
          "Bloqueia o acesso de outro usuário à Força.", "Nulificar (poderes da Força)", graduacao_np=-2,
          tags=["controle"], saga="Romper a Força [Lado Claro] (cap. 6)"),
    poder("transferencia_vital", "Transferência Vital", "cura", "marciais__balanco_de_chi",
          "Usa a própria energia vital para fechar os ferimentos de outro ser vivo.", "Cura",
          graduacao_np=-2, tags=["cura"], saga="Transferência Vital [Lado Claro] (cap. 6)"),
    poder("arremeter", "Arremeter", "movimento", "velozes__corrida_veloz",
          "A Força impulsiona saltos enormes e corridas rápidas.", "Velocidade 2", graduacao=2,
          tags=["movimento"], saga="Arremeter (cap. 6)"),
    poder("ver_a_distancia", "Ver à Distância", "sentidos", "mentais__clarividencia",
          "Uma visão vaga e momentânea do que acontece com alguém longe dali.", "Sentido Remoto (visual)",
          graduacao=3, tags=["sentidos"], saga="Ver à Distância (cap. 6)"),

    # ---- Lado Sombrio (só NPCs)
    poder("relampago_da_forca", "Relâmpago da Força", "lado_sombrio", "eletricos__raio",
          "Arcos de energia sombria saem das mãos e fritam o alvo.", "Dano à Distância (elétrico)",
          graduacao_np=0, pericia=CD_FORCA, so_npc=True, tags=["combate", "lado_sombrio"],
          saga="Relâmpago da Força [Lado Sombrio] (cap. 6)"),
    poder("aperto_da_forca", "Aperto da Força", "lado_sombrio", "cineticos__bolha_de_sufocamento",
          "Esmaga a garganta do alvo à distância.",
          "Aflição Progressiva à Distância (Fortitude; fatigado, exausto, incapacitado)", graduacao_np=-3,
          pericia=CD_FORCA, so_npc=True, tags=["combate", "controle", "lado_sombrio"],
          saga="Aperto da Força (cap. 6)"),
    poder("furia_sombria", "Fúria Sombria", "lado_sombrio", "vitais__controle_de_adrenalina",
          "O ódio corre pelas veias e dá força sobre-humana.", "Aumento de Força, Dissipação", graduacao=3,
          so_npc=True, tags=["combate", "lado_sombrio"], saga="Fúria Sombria [Lado Sombrio] (cap. 6)"),

    # ---- Traços das espécies
    racial("visao_na_penumbra", "Visão na penumbra", "luminosos__visao_melhorada",
           "Enxerga na penumbra como se fosse dia.", "Sentidos 1 (visão na penumbra)", graduacao=1,
           saga="Visão na Penumbra (cap. 2)"),
    racial("visao_no_escuro", "Visão no escuro", "sombrios__visao_no_escuro",
           "Enxerga no escuro total, sem cores.", "Sentidos 2 (visão no escuro)", saga="Visão no Escuro (cap. 2)"),
    racial("anfibio", "Anfíbio", "aquaticos__aquatico",
           "Respira debaixo d'água, nada com facilidade e enxerga no fundo do mar.",
           "Imunidade 3 (frio, afogamento, pressão), Movimento 1 (aquático), Sentidos 1 (visão na penumbra)",
           saga="Respiração Subaquática, Nadador Especialista e Visão na Penumbra (cap. 2)"),
    racial("nadador", "Nadador", "talentos_poderosos__velocidade_de_natacao",
           "Nada tão bem quanto anda e prende o fôlego por muito tempo.", "Natação 1",
           saga="Nadador Especialista e Segurar Fôlego (cap. 2)"),
    racial("faro", "Faro", "talentos_poderosos__olfato_sensivel_3",
           "Fareja presas e inimigos escondidos por perto.", "Sentidos 1 (olfato aguçado)", saga="Rastro (cap. 2)"),
    racial("vontade_de_ferro", "Vontade de ferro", "mentais__escudo_mental",
           "Mente difícil de enganar ou dobrar.", "Vontade Aumentada 2, limitada a efeitos mentais", graduacao=2,
           ajustes_limitados={"Vontade": "graduacao"}, saga="Vontade de Ferro (+2 em Vontade, cap. 2)"),
    racial("resistencia_a_toxinas", "Resistência a toxinas", "talentos_poderosos__imunidade_adquirida",
           "Saúde de ferro contra venenos e doenças.", "Imunidade 2 (doenças e venenos), limitada a meio efeito",
           saga="Grande Fortitude dos Twi'leks (cap. 2)"),
    racial("escamas", "Escamas grossas", "animais__pele_protetora",
           "Couro escamoso que amortece golpes.", "Proteção 1", graduacao=1, saga="Armadura Natural (cap. 2)"),
    racial("regeneracao_de_membros", "Regeneração de membros", "velozes__cura_acelerada",
           "Membros perdidos voltam a crescer em alguns dias.", "Regeneração 1", graduacao=1,
           saga="Regeneração de Membros (cap. 2)"),
    racial("recuperacao_extraordinaria", "Recuperação extraordinária", "velozes__cura_acelerada",
           "Recupera-se dos ferimentos com o dobro da velocidade.", "Regeneração 2", graduacao=2,
           saga="Recuperação Extraordinária dos Wookiees (cap. 2)"),
    racial("berro", "Berro", "sonicos__rajada_sonica",
           "Abre as quatro gargantas num berro subsônico terrível.", "Dano à Distância (sônico)", graduacao=3,
           pericia=CD_BERRO, saga="Berro dos Ithorianos (cap. 2)"),
    racial("nao_vivo", "Corpo de dróide", "blindados__sistema_de_suporte_vital",
           "Não respira, não come, não dorme e não pega doenças. É consertado com Tecnologia, não com Tratamento.",
           "Imunidade 10 (Suporte Vital)", saga="Traços dos dróides (cap. 11)"),
]

gravar("powers.json", PODERES)

# Perfis de poder que o gênero aceita: exatamente os do catálogo usados acima (o data_loader filtra por eles).
CATALOGO = json.loads((PASTA.parent.parent / "comum" / "poderes" / "perfis_de_poder.json").read_text(encoding="utf-8"))
PERFIL_DO_ID = {p["id"]: p["perfil"] for p in CATALOGO["poderes"]}
PERFIS = sorted({PERFIL_DO_ID[p["catalogo"]] for p in PODERES})


# ---------------------------------------------------------------- genero.json

gravar("genero.json", {
    "id": "star_wars",
    "nome": "Star Wars",
    "descricao": ("Há muito tempo, numa galáxia muito, muito distante: contrabandistas, rebeldes, caçadores de "
                  "recompensas, dróides e Jedi contra o Império. Espécies, classes e a Força do Star Wars Edição Saga."),
    "perfis_de_poder": PERFIS,
    "configuracoes": {
        "rotulo_poderes": "Poderes da Força",
        "rotulo_arquetipo": "Classe",
        "rotulo_foco": "Especialização",
        "rotulo_raca": "Espécie",
        "equipamento": "dinheiro",
        "moeda": "cr",
        "lado_sombrio": True,
        "np_padrao_jogador": 6,
        "nps_disponiveis": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "itens_basicos": ["comlink_curto"],
        "prioridades_gerais": [
            "defesa:Esquiva", "defesa:Aparar", "defesa:Fortitude", "defesa:Vontade",
            "pericia:Percepção", "pericia:Atletismo", "pericia:Intuição", "pericia:Veículos",
            "vantagem:Rolamento Defensivo", "habilidade:Vig",
        ],
        "pericias_de_reserva": [
            "Percepção", "Atletismo", "Intuição", "Furtividade", "Acrobacia", "Persuasão", "Enganação",
            "Intimidação", "Investigação", "Tecnologia", "Veículos", ESP_SOBREVIVENCIA,
        ],
    },
    "era": {
        "padrao": "rebeliao",
        "nome": "A Era da Rebelião",
        "outras": ["O Levantar do Império", "A Nova Ordem Jedi"],
        "fonte": f"{SAGA}, cap. 15 (Eras de Jogo)",
    },
    "letalidade": {
        "padrao": "equilibrada",
        "ataques_letais": ("Blasters, sabres de luz, vibroarmas, explosivos e armas de nave são letais. Blasters no "
                           "modo atordoar, bastões de atordoamento, socos e a maioria dos poderes da Força não são."),
        "cura_mortal": ("Medpacs (Tratamento CD 15) estabilizam; ferimentos graves pedem um kit médico ou um tanque "
                        "de bacta, que fecha em horas o que levaria semanas."),
    },
})


# ---------------------------------------------------------------- player.json: espécies

def especie(id_, nome, descricao, nomes, habilidades=None, vantagens=None, pericias=None, poderes=None,
            tamanho=None, saga=""):
    dados = {"id": id_, "nome": nome, "descricao": descricao, "nomes": nomes,
             "habilidades": habilidades or {}, "vantagens": vantagens or {}, "pericias": pericias or {},
             "poderes": poderes or [], "fonte": f"{CASA}, cap. 2: {saga}" if saga else CASA}
    if tamanho:
        dados["tamanho"] = tamanho
    return dados


ESPECIES = [
    especie("humano", "Humano", "Dominam os Mundos Centrais e estão em todo canto da galáxia. Sem traços: todos os "
            "pontos ficam livres para a classe.", "humano", saga="talento e perícia bônus, livres no M&M"),
    especie("bothan", "Bothan", "Baixos e peludos; espiões natos, medem riqueza em informação.", "bothan",
            habilidades={"Agi": 1, "Vig": -1}, pericias={"Investigação": 2}, poderes=["vontade_de_ferro"],
            saga="+2 Des, –2 Con; Vontade de Ferro; Foco em Reunir Informação"),
    especie("cereano", "Cereano", "Cabeça alongada com dois cérebros: brilhantes e intuitivos.", "alienigena",
            habilidades={"Int": 1, "Pro": 1, "Agi": -1}, vantagens={"Iniciativa Aprimorada": 1},
            saga="+2 Int, +2 Sab, –2 Des; Iniciativa Intuitiva"),
    especie("duros", "Duros", "Pele azul e olhos vermelhos; os maiores pilotos e navegadores da galáxia.",
            "alienigena", habilidades={"Agi": 1, "Int": 1, "Vig": -1}, pericias={"Veículos": 2},
            saga="+2 Des, +2 Int, –2 Con; Piloto Especialista"),
    especie("ewok", "Ewok", "Pequenos, peludos e espertos, das florestas de Endor.", "ewok",
            habilidades={"Agi": 1}, pericias={ESP_SOBREVIVENCIA: 2}, poderes=["faro"], tamanho="pequeno",
            saga="+2 Des, –2 Vigor (o tamanho Pequeno já dá Força –1); Rastro; Furtivo; primitivos"),
    especie("gamorreano", "Gamorreano", "Brutamontes de cara de porco, guardas de palácios do submundo.",
            "gamorreano", habilidades={"For": 1, "Agi": -1, "Int": -1}, vantagens={"Duro de Matar": 1},
            pericias={"Intimidação": 2}, saga="+2 Vigor, –2 Des, –2 Int; Grande Fortitude; Limiar de Dano Aprimorado"),
    especie("gungan", "Gungan", "Anfíbios desajeitados de Naboo, mais ágeis do que parecem.", "alienigena",
            habilidades={"Agi": 1, "Int": -1, "Pre": -1}, poderes=["nadador", "visao_na_penumbra"],
            saga="+2 Des, –2 Int, –2 Car; Nadador Especialista; Reflexo Relâmpago; Visão na Penumbra"),
    especie("ithoriano", "Ithoriano", "\"Cabeças-de-martelo\" pacíficos e sábios, ligados à natureza.",
            "alienigena", habilidades={"Pro": 1, "Agi": -1}, pericias={ESP_SOBREVIVENCIA: 2},
            poderes=["vontade_de_ferro", "berro"], saga="+2 Sab, –2 Des; Vontade de Ferro; Berro; Instinto de Sobrevivência"),
    especie("kel_dor", "Kel Dor", "Usam máscara e óculos fora de Dorin; percebem bem a Força.", "alienigena",
            habilidades={"Agi": 1, "Pro": 1, "Vig": -1}, pericias={ESP_FORCA: 2}, poderes=["visao_na_penumbra"],
            saga="+2 Des, +2 Sab, –2 Con; Percepção da Força Apurada; Visão na Penumbra; precisam de máscara"),
    especie("mon_calamari", "Mon Calamari", "Anfíbios de Mon Cala, engenheiros de naves e almirantes da Rebelião.",
            "alienigena", habilidades={"Int": 1, "Pro": 1, "Vig": -1}, poderes=["anfibio"],
            saga="+2 Int, +2 Sab, –2 Con; Respiração Subaquática; Nadador; Visão na Penumbra"),
    especie("quarren", "Quarren", "Anfíbios de rosto de lula, vizinhos e rivais dos Mon Calamari.", "alienigena",
            habilidades={"Vig": 1, "Pro": -1, "Pre": -1}, pericias={"Persuasão": 2}, poderes=["anfibio"],
            saga="+2 Con, –2 Sab, –2 Car; Respiração Subaquática; Nadador; Visão na Penumbra"),
    especie("rodiano", "Rodiano", "Caçadores de olhos grandes e focinho, famosos como caçadores de recompensas.",
            "rodiano", habilidades={"Agi": 1, "Pro": -1, "Pre": -1}, pericias={"Percepção": 2},
            poderes=["visao_na_penumbra"], saga="+2 Des, –2 Sab, –2 Car; Consciência Aumentada; Visão na Penumbra"),
    especie("sullustano", "Sullustano", "Pequenos de bochechas grandes, das cavernas de Sullust.", "alienigena",
            habilidades={"Agi": 1, "Vig": -1}, pericias={"Percepção": 2, "Atletismo": 2},
            poderes=["visao_no_escuro"], saga="+2 Des, –2 Con; Visão no Escuro; Escalador Especialista; Consciência Aumentada"),
    especie("trandoshano", "Trandoshano", "Répteis caçadores e mercenários, inimigos jurados dos Wookiees.",
            "trandoshano", habilidades={"For": 1, "Agi": -1},
            poderes=["visao_no_escuro", "escamas", "regeneracao_de_membros"],
            saga="+2 Vigor, –2 Des; Visão no Escuro; Armadura Natural; Regeneração de Membros"),
    especie("twilek", "Twi'lek", "Com dois lekku na cabeça; diplomatas, dançarinos e trapaceiros de Ryloth.",
            "twilek", habilidades={"Pre": 1, "Pro": -1}, pericias={"Enganação": 2},
            poderes=["resistencia_a_toxinas", "visao_na_penumbra"],
            saga="+2 Car, –2 Sab; Enganador; Grande Fortitude; Visão na Penumbra"),
    especie("wookiee", "Wookiee", "Gigantes peludos de Kashyyyk: fortes, leais e de pavio curto.", "wookiee",
            habilidades={"Agi": -1, "Pro": -1, "Pre": -1}, vantagens={"Ataque Poderoso": 1},
            pericias={"Atletismo": 2}, poderes=["recuperacao_extraordinaria"], tamanho="grande",
            saga="+4 Vigor e +4 Con (o tamanho Grande), –2 Des, –2 Sab, –2 Car; Fúria (Ataque Poderoso); "
                 "Recuperação Extraordinária; não falam Básico"),
    especie("zabrak", "Zabrak", "Chifres na cabeça e tatuagens; teimosos e difíceis de abater.", "alienigena",
            vantagens={"Destemido": 1}, pericias={"Percepção": 2},
            saga="Consciência Aumentada; Defesas Superiores (+1 em todas, viram Destemido)"),
    especie("droide", "Dróide", "Máquina consciente: protocolo, astromecânico ou de combate. Não respira, não come "
            "e é consertado, não curado.", "droide", vantagens={"Memória Eidética": 1},
            pericias={"Tecnologia": 2}, poderes=["nao_vivo"],
            saga="Criando um Herói Dróide (cap. 11); [Casa] mantém o Vigor como o chassi"),
]


# ---------------------------------------------------------------- player.json: classes

def foco(id_, nome, descricao, vantagens=(), prioridades=(), armas=(), itens=(), implantes=(), opcionais=(),
         saga=""):
    dados = {"id": id_, "nome": nome, "descricao": descricao, "vantagens": list(vantagens),
             "prioridades": list(prioridades), "armas": list(armas), "itens": list(itens)}
    if implantes:
        dados["implantes"] = list(implantes)
    if opcionais:
        dados["implantes_opcionais"] = list(opcionais)
    if saga:
        dados["fonte"] = f"{SAGA}: {saga}"
    return dados


def classe(id_, nome, conceito, vant_ess, vant_opc, prioridades, armas, itens, motivacoes, complicacoes, focos,
           reserva, implantes=None, saga=""):
    return {"id": id_, "nome": nome, "conceito": conceito, "vantagens_essenciais": vant_ess,
            "vantagens_opcionais": vant_opc, "prioridades": prioridades, "armas": armas, "itens": itens,
            "implantes": implantes or {"essenciais": [], "opcionais": []},
            "sugestoes": {"motivacoes": motivacoes, "complicacoes": complicacoes}, "focos": focos,
            "habilidades_de_reserva": reserva, "fonte": f"{SAGA}, cap. 3: {saga}"}


CLASSES = [
    classe(
        "jedi", "Jedi",
        "Guardião da paz treinado pela Ordem Jedi, guiado pela Força e armado com um sabre de luz.",
        ["Ataque Defensivo", "Iniciativa Aprimorada"],
        ["Esquiva Fabulosa", "Destemido", "Ataque Acurado", "Rolamento Defensivo", "Transe", "Trabalho em Equipe"],
        ["habilidade:Lut", f"pericia:{CC_SABRE}", "habilidade:Pro", f"pericia:{ESP_FORCA}", "defesa:Aparar",
         "defesa:Vontade", "habilidade:Agi", "pericia:Intuição", "pericia:Acrobacia", "pericia:Percepção"],
        {"principais": ["sabre_de_luz"], "secundarias": []},
        {"essenciais": ["manto_jedi"], "opcionais": ["medpac", "bastao_brilhante", "respirador_aquata", "datapad_basico"]},
        ["Fazer o Bem", "Justiça", "Responsabilidade", "Equilíbrio da Força"],
        [{"nome": "Código Jedi", "detalhe": "Não age por raiva, não mata quem se rende e serve à Ordem."},
         {"nome": "Tentação do Lado Sombrio", "detalhe": "O medo de perder alguém o aproxima da raiva."},
         {"nome": "Inimigo", "detalhe": "Um Inquisidor do Império caça os Jedi que sobreviveram."},
         {"nome": "Segredo", "detalhe": "Esconde que é um Jedi: o Império os quer mortos."}],
        [
            foco("consul", "Cônsul Jedi", "Negociador e embaixador: resolve com palavras e com a sabedoria da Força.",
                 ["Bem Relacionado"], ["pericia:Persuasão", "pericia:Intuição", "habilidade:Pre"],
                 implantes=["truque_mental"], opcionais=["transferencia_vital", "ver_a_distancia", "romper_a_forca"],
                 saga="Árvore de Aptidões do Cônsul Jedi"),
            foco("guardiao", "Guardião Jedi", "Combatente da Ordem: o sabre de luz na linha de frente.",
                 ["Ataque Poderoso"], [f"pericia:{CC_SABRE}", "defesa:Aparar", "habilidade:Lut"],
                 implantes=["defletir_disparos"], opcionais=["arremeter", "empurrao_da_forca", "pancada_da_forca"],
                 saga="Árvore de Aptidões do Guardião Jedi"),
            foco("sentinela", "Sentinela Jedi", "Caça o lado sombrio onde ele se esconde, com sutileza e investigação.",
                 [], ["pericia:Furtividade", "pericia:Investigação", "pericia:Tecnologia"],
                 implantes=["sentir_a_forca"], opcionais=["desarme_da_forca", "atordoamento_da_forca", "repreender"],
                 saga="Árvore de Aptidões do Sentinela Jedi"),
            foco("mestre_do_sabre", "Combate com sabre de luz", "Estuda as formas de combate com o sabre de luz.",
                 ["Ataque Acurado"], [f"pericia:{CC_SABRE}", "pericia:Acrobacia", "habilidade:Agi"],
                 implantes=["negar_energia"], opcionais=["defletir_disparos", "desarme_da_forca", "arremeter"],
                 saga="Árvore de Aptidões do Combate com Sabre de Luz"),
        ],
        ["Pro", "Lut", "Agi", "Vig", "Pre", "Des"],
        implantes={"essenciais": ["sentido_do_perigo", "mover_objeto"],
                   "opcionais": ["empurrao_da_forca", "negar_energia", "sentir_a_forca", "arremeter",
                                 "transferencia_vital", "truque_mental"]},
        saga="Jedi",
    ),
    classe(
        "nobre", "Nobre",
        "Diplomata, aristocrata, senador ou líder da Rebelião que vence com palavras, contatos e créditos.",
        ["Bem Relacionado", "Inspirar"],
        ["Liderança", "Contatos", "Atraente", "Bem Informado", "Idiomas", "Fascinar", "Trabalho em Equipe"],
        ["habilidade:Pre", "pericia:Persuasão", "pericia:Intuição", "habilidade:Int", "defesa:Vontade",
         "pericia:Enganação", f"pericia:{ESP_POLITICA}", "pericia:Investigação", "defesa:Esquiva",
         f"pericia:{CD_BLASTER}"],
        {"principais": ["pistola_blaster_esportiva", "pistola_blaster"], "secundarias": ["pistola_blaster_compacta"]},
        {"essenciais": ["traje_formal", "datapad"],
         "opcionais": ["holoprojetor_pessoal", "codificador_de_bolso", "chip_de_creditos", "cilindro_de_codigos"]},
        ["Liberdade", "Responsabilidade", "Justiça", "Reconhecimento"],
        [{"nome": "Responsabilidade", "detalhe": "Representa um planeta inteiro no Senado."},
         {"nome": "Procurado pelo Império", "detalhe": "Ajuda a Rebelião às escondidas e o Império desconfia."},
         {"nome": "Reputação", "detalhe": "A família é conhecida por ter servido ao Imperador."},
         {"nome": "Relacionamento", "detalhe": "Um parente é oficial do Império."}],
        [
            foco("influencia", "Influência", "Dobra a decisão dos outros com a palavra certa.",
                 ["Fascinar"], ["pericia:Persuasão", "pericia:Enganação"], saga="Árvore de Aptidões da Influência"),
            foco("inspiracao", "Inspiração", "Faz os aliados darem o melhor de si.",
                 ["Trabalho em Equipe"], ["habilidade:Pre", "pericia:Persuasão"],
                 saga="Árvore de Aptidões da Inspiração"),
            foco("lideranca", "Liderança", "Líder nato no campo de batalha.",
                 ["Liderança"], [f"pericia:{ESP_TATICAS}", "pericia:Intuição"], saga="Árvore de Aptidões da Liderança"),
            foco("linhagem", "Linhagem", "Berço de ouro: educação, contatos e dinheiro da família.",
                 ["Contatos"], [f"pericia:{ESP_POLITICA}", "habilidade:Int"], itens=["holoprojetor_pessoal"],
                 saga="Árvore de Aptidões da Linhagem"),
        ],
        ["Pre", "Int", "Pro", "Agi", "Des", "Vig"],
        saga="Nobre",
    ),
    classe(
        "vigarista", "Vigarista",
        "Contrabandista, ladrão, jogador ou invasor de sistemas: vive de sorte, lábia e um blaster no coldre.",
        ["Sorte", "Saque Rápido"],
        ["Esconder-se à Plena Vista", "Finta Ágil", "Tontear", "Zombar", "Contatos", "Esquiva Fabulosa",
         "Iniciativa Aprimorada"],
        ["habilidade:Agi", f"pericia:{CD_BLASTER}", "pericia:Enganação", "habilidade:Des", "defesa:Esquiva",
         "pericia:Prestidigitação", "pericia:Furtividade", "pericia:Veículos", "pericia:Percepção",
         "pericia:Tecnologia"],
        {"principais": ["pistola_blaster_pesada", "pistola_blaster"],
         "secundarias": ["vibroadaga", "pistola_blaster_compacta"]},
        {"essenciais": ["coldre_quadril", "roupas_de_viajante"],
         "opcionais": ["kit_de_seguranca", "datapad_basico", "codificador_de_bolso", "medpac", "kit_de_ferramentas"]},
        ["Cobiça", "Liberdade", "Adrenalina", "Lealdade"],
        [{"nome": "Dívida", "detalhe": "Deve uma fortuna a um Hutt, que já mandou cobradores."},
         {"nome": "Recompensa pela cabeça", "detalhe": "Caçadores de recompensas estão atrás dele."},
         {"nome": "Rivalidade", "detalhe": "Outro contrabandista quer roubar suas rotas e sua nave."},
         {"nome": "Vício", "detalhe": "Não resiste a uma mesa de sabacc."}],
        [
            foco("fortuna", "Fortuna", "Joga com a sorte e confia no destino.", ["Segunda Chance"],
                 ["pericia:Intuição", "pericia:Enganação"], saga="Árvore de Aptidões da Fortuna"),
            foco("azar", "Azar (golpes baixos)", "Problema para os inimigos: ataques traiçoeiros e confusão.",
                 ["Tontear"], ["pericia:Furtividade", "pericia:Enganação"], itens=["vibroadaga"],
                 saga="Árvore de Aptidões do Azar"),
            foco("invasor", "Invasor de sistemas", "Fatiador de computadores: abre portas e cofres pela rede.",
                 [], ["pericia:Tecnologia", "pericia:Investigação", "habilidade:Int"],
                 itens=["datapad", "kit_de_seguranca"], saga="Árvore de Aptidões do Invasor de Sistemas"),
            foco("viajante_espacial", "Viajante espacial", "Piloto e contrabandista das rotas do Anel Exterior.",
                 [], ["pericia:Veículos", f"pericia:{ESP_ASTRONAVEGACAO}", "pericia:Tecnologia"],
                 itens=["kit_de_ferramentas"], saga="Árvore de Aptidões do Viajante Espacial"),
        ],
        ["Agi", "Des", "Pre", "Int", "Pro", "Vig"],
        saga="Vigarista",
    ),
    classe(
        "batedor", "Batedor",
        "Explorador e rastreador dos mundos selvagens do Anel Exterior, acostumado a sobreviver sozinho.",
        ["Rastrear", "Iniciativa Aprimorada"],
        ["Ambiente Favorito", "Evasão", "Esquiva Fabulosa", "Empatia com Animais", "Mira Aprimorada", "Faz Tudo"],
        ["habilidade:Pro", "pericia:Percepção", f"pericia:{ESP_SOBREVIVENCIA}", "pericia:Furtividade",
         f"pericia:{CD_BLASTER}", "habilidade:Agi", "pericia:Atletismo", "defesa:Esquiva", "habilidade:Des",
         "pericia:Veículos"],
        {"principais": ["rifle_blaster_esportivo", "carabina_blaster", "pistola_blaster"],
         "secundarias": ["pistola_blaster", "vibroadaga", "faca"]},
        {"essenciais": ["roupas_de_viajante"],
         "opcionais": ["eletrobinoculos", "kit_de_campo", "corda_sintetica", "bastao_brilhante", "medpac",
                       "capa_de_todas_as_temperaturas", "respirador_aquata", "mascara_respiratoria"]},
        ["Liberdade", "Conhecimento", "Adrenalina", "Fazer o Bem"],
        [{"nome": "Obsessão", "detalhe": "Procura um planeta que só aparece em mapas antigos."},
         {"nome": "Inimigo", "detalhe": "Um caçador rival está sempre um passo atrás."},
         {"nome": "Preconceito", "detalhe": "Nos Mundos Centrais é tratado como caipira do Anel Exterior."},
         {"nome": "Responsabilidade", "detalhe": "Guia de uma colônia isolada que depende dele."}],
        [
            foco("consciencia", "Consciência", "Percebe tudo e raramente é pego de surpresa.",
                 ["Esquiva Fabulosa"], ["pericia:Percepção", "pericia:Intuição"], saga="Árvore de Aptidões da Consciência"),
            foco("camuflagem", "Camuflagem", "Some no ambiente.",
                 ["Esconder-se à Plena Vista"], ["pericia:Furtividade", "habilidade:Agi"],
                 saga="Árvore de Aptidões da Camuflagem"),
            foco("marginal", "Marginal", "Faz tudo funcionar nos mundos atrasados: conserta, improvisa, pilota.",
                 ["Faz Tudo"], ["pericia:Tecnologia", "pericia:Veículos"], itens=["kit_de_ferramentas"],
                 saga="Árvore de Aptidões do Marginal"),
            foco("sobrevivente", "Sobrevivente", "Atravessa terrenos mortais e aguenta o que vier.",
                 ["Ambiente Favorito", "Evasão"], [f"pericia:{ESP_SOBREVIVENCIA}", "defesa:Fortitude"],
                 itens=["kit_de_campo"], saga="Árvore de Aptidões do Sobrevivente"),
        ],
        ["Pro", "Agi", "Des", "Vig", "Int", "Lut"],
        saga="Batedor",
    ),
    classe(
        "soldado", "Soldado",
        "Combatente treinado: soldado rebelde, ex-soldado imperial, mercenário ou guarda-costas.",
        ["Ataque à Distância", "Rolamento Defensivo"],
        ["Ataque Poderoso", "Mira Aprimorada", "Saque Rápido", "Duro de Matar", "Interpor-se", "Tolerância Maior",
         "Trabalho em Equipe"],
        ["habilidade:Des", f"pericia:{CD_BLASTER}", "habilidade:Vig", "defesa:Fortitude", "defesa:Esquiva",
         "pericia:Atletismo", "pericia:Percepção", "defesa:Aparar", "habilidade:Lut", "pericia:Intimidação"],
        {"principais": ["rifle_blaster", "carabina_blaster"],
         "secundarias": ["pistola_blaster", "vibrobaioneta", "granada_de_fragmento"]},
        {"essenciais": [],
         "opcionais": ["capacete_e_traje_blast", "medpac", "pacote_de_racoes", "eletrobinoculos", "cinto_de_utilidades"]},
        ["Liberdade", "Lealdade", "Justiça", "Vingança"],
        [{"nome": "Inimigo", "detalhe": "Desertou do Império e seu antigo comandante quer vê-lo morto."},
         {"nome": "Responsabilidade", "detalhe": "Responde à cadeia de comando da Aliança Rebelde."},
         {"nome": "Ódio", "detalhe": "O Império destruiu seu planeta natal."},
         {"nome": "Honra", "detalhe": "Nunca abandona um companheiro de esquadrão."}],
        [
            foco("especialista_em_armadura", "Especialista em armadura", "Aguenta o fogo cruzado dentro da armadura.",
                 ["Tolerância Maior"], ["defesa:Fortitude", "habilidade:Vig"], itens=["macacao_de_combate"],
                 saga="Árvore de Aptidões do Especialista em Armadura"),
            foco("brigao", "Brigão", "Gosta de ficar cara a cara com o inimigo.",
                 ["Ataque Poderoso"], [f"pericia:{CC_VIBRO}", "habilidade:Lut", "habilidade:For"],
                 armas=["vibromachado"], saga="Árvore de Aptidões do Brigão"),
            foco("comando", "Comando", "Táticas avançadas para acabar rápido com o inimigo e proteger o esquadrão.",
                 ["Trabalho em Equipe"], [f"pericia:{ESP_TATICAS}", "pericia:Percepção"],
                 itens=["granada_de_fragmento"], saga="Árvore de Aptidões do Comando"),
            foco("especialista_em_arma", "Especialista em arma", "Domina uma arma pesada ou um rifle.",
                 ["Mira Aprimorada"], [f"pericia:{CD_PESADAS}", f"pericia:{CD_BLASTER}"],
                 itens=["blaster_repetidora_leve"], saga="Árvore de Aptidões do Especialista em Arma"),
        ],
        ["Des", "Vig", "Lut", "Agi", "For", "Pro"],
        saga="Soldado",
    ),
    classe(
        "cacador_de_recompensas", "Caçador de recompensas",
        "Rastreia e captura (ou elimina) quem tem a cabeça a prêmio, pelo preço certo.",
        ["Rastrear", "Mira Aprimorada"],
        ["Saque Rápido", "Contatos", "Iniciativa Aprimorada", "Agarrar Aprimorado", "Assustar", "Rolamento Defensivo"],
        [f"pericia:{CD_BLASTER}", "habilidade:Des", "pericia:Investigação", "pericia:Percepção", "pericia:Intimidação",
         "defesa:Esquiva", "defesa:Fortitude", "habilidade:Agi", "pericia:Furtividade", f"pericia:{ESP_SUBMUNDO}"],
        {"principais": ["rifle_blaster", "pistola_blaster_pesada"],
         "secundarias": ["vibrolamina", "granada_de_atordoamento"]},
        {"essenciais": ["algemas"],
         "opcionais": ["capacete_e_traje_blast", "eletrobinoculos", "mostrador_de_sensores", "propulsor_a_jato", "reservatorio_de_cabo_liquido"]},
        ["Cobiça", "Reconhecimento", "Adrenalina", "Vingança"],
        [{"nome": "Reputação", "detalhe": "Conhecido por nunca deixar um alvo vivo."},
         {"nome": "Honra", "detalhe": "Cumpre todo contrato que aceita, custe o que custar."},
         {"nome": "Rivalidade", "detalhe": "Outro caçador disputa as mesmas recompensas."},
         {"nome": "Dívida", "detalhe": "Trabalha para pagar a nave a um Hutt."}],
        [
            foco("rastreador", "Rastreador", "Encontra qualquer um, em qualquer buraco da galáxia.",
                 [], ["pericia:Investigação", f"pericia:{ESP_SOBREVIVENCIA}"], saga="Caçador de Recompensa (classe de prestígio)"),
            foco("mercenario_blindado", "Mercenário blindado", "Armadura, propulsor a jato e um arsenal no corpo.",
                 ["Rolamento Defensivo"], ["defesa:Fortitude", "habilidade:Vig"], itens=["propulsor_a_jato"],
                 saga="Caçador de Recompensa e Soldado de Elite (classes de prestígio)"),
            foco("captor", "Captor", "Traz o alvo vivo: atordoa, prende e entrega.",
                 ["Agarrar Aprimorado"], ["pericia:Atletismo", "habilidade:Lut"], itens=["granada_de_atordoamento"],
                 saga="Caçador de Recompensa (classe de prestígio)"),
            foco("atirador_de_elite", "Atirador de elite", "Acaba o trabalho de longe, com um tiro só.",
                 ["Ataque Acurado"], [f"pericia:{CD_BLASTER}", "pericia:Furtividade"], itens=["mira_telescopica"],
                 saga="Pistoleiro (classe de prestígio)"),
        ],
        ["Des", "Agi", "Pro", "Vig", "Int", "Lut"],
        saga="Caçador de Recompensa (cap. 12, classe de prestígio, usada aqui como classe)",
    ),
]

gravar("player.json", {
    "_fonte": (f"{SAGA}: espécies (cap. 2), as cinco classes heróicas e as árvores de aptidões como especializações "
               "(cap. 3) e o Caçador de Recompensa (cap. 12). Dinheiro inicial: a faixa padrão é a média dos "
               "3d4 × 250 créditos do Saga, arredondada; as outras seguem a escada de Riqueza/Benefício dos outros "
               "gêneros. Vantagens, prioridades e itens são do gerador [Casa]."),
    "riqueza": [
        {"id": "trabalhador", "nome": "Pé-rapado (Riqueza 4)", "riqueza": 4, "dinheiro": 1100, "beneficio": 0,
         "ajuste_de_pontos": 1,
         "descricao": "Só a arma da classe e pouco mais. Riqueza abaixo da média devolve 1 PP."},
        {"id": "classe_media", "nome": "Viajante (Riqueza 8)", "riqueza": 8, "dinheiro": 2000, "beneficio": 0,
         "ajuste_de_pontos": 0, "descricao": "Padrão: os cerca de 1.900 créditos iniciais de uma classe do Saga."},
        {"id": "em_ascensao", "nome": "Bem de vida (Benefício: Riqueza 1)", "riqueza": 12, "dinheiro": 6000,
         "beneficio": 1, "ajuste_de_pontos": 0, "descricao": "Custa 1 PP. O dinheiro inicial de um Nobre do Saga, folgado."},
        {"id": "prospero", "nome": "Próspero (Benefício: Riqueza 2)", "riqueza": 16, "dinheiro": 20000,
         "beneficio": 2, "ajuste_de_pontos": 0, "descricao": "Custa 2 PP. Dá para uma armadura de batalha ou um speeder."},
        {"id": "rico", "nome": "Rico (Benefício: Riqueza 4)", "riqueza": 24, "dinheiro": 100000, "beneficio": 4,
         "ajuste_de_pontos": 0, "descricao": "Custa 4 PP. O preço de um cargueiro YT-1300 usado."},
        {"id": "muito_rico", "nome": "Magnata (Benefício: Riqueza 6)", "riqueza": 32, "dinheiro": 500000,
         "beneficio": 6, "ajuste_de_pontos": 0, "descricao": "Custa 6 PP. Fortuna de senador ou de senhor do crime."},
    ],
    "racas": ESPECIES,
    "arquetipos": CLASSES,
})


# ---------------------------------------------------------------- archetypes.json (NPCs) e modules.json

CUSTO_DO_ITEM = {i["id"]: i["custo"] for i in EQUIPAMENTOS}


def faixa(np, nome, observacao, habilidades, defesas, pericias, vantagens, equipamento, poderes=None, saga=""):
    """Ficha-base de NPC. A vantagem Equipamento é calculada pelos itens (5 pontos por graduação)."""
    pontos = sum(CUSTO_DO_ITEM[i] for i in equipamento)
    vantagens = {**vantagens, "Equipamento": math.ceil(pontos / 5)} if pontos else dict(vantagens)
    ficha = {"habilidades": habilidades, "defesas_compradas": defesas, "pericias": pericias, "vantagens": vantagens,
             "equipamento": equipamento, "ataque_desarmado": True}
    if poderes:
        ficha["poderes"] = {p: {"do_genero": p} for p in poderes}
    return {"np": np, "nome": nome, "fonte": f"{CASA}, cap. 16: {saga}" if saga else CASA,
            "status_dados": "ilustrativo", "observacao": observacao, "ficha": ficha}


def H(For, Vig, Agi, Des, Lut, Int, Pro, Pre):
    return {"For": For, "Vig": Vig, "Agi": Agi, "Des": Des, "Lut": Lut, "Int": Int, "Pro": Pro, "Pre": Pre}


NPC_ARQUETIPOS = [
    {
        "id": "stormtrooper", "nome": "Soldado de assalto (stormtrooper)", "nomes": "designacao", "capanga": True,
        "np_maximo": 8,
        "descricao": "A infantaria do Império: armadura branca, rifle blaster e obediência cega.",
        "prioridades": [f"pericia:{CD_BLASTER}", "defesa:Esquiva", "habilidade:Des", "defesa:Fortitude",
                        "pericia:Percepção", "pericia:Intimidação", "defesa:Aparar", "habilidade:Vig"],
        "faixas": [
            faixa(4, "Soldado de assalto", "Rifle blaster e armadura de stormtrooper (Proteção 3).",
                  H(1, 2, 1, 2, 2, 0, 1, 0), {"Esquiva": 1, "Fortitude": 1, "Vontade": 1},
                  {CD_BLASTER: 1, "Percepção": 2, "Atletismo": 2, "Intimidação": 2},
                  {"Equipamento": 3, "Trabalho em Equipe": 1}, ["rifle_blaster", "armadura_de_stormtrooper"],
                  saga="Soldado de Assalto Imperial"),
            faixa(6, "Sargento de assalto", "Veterano da tropa, com rifle pesado e granadas.",
                  H(1, 3, 2, 3, 2, 1, 2, 1), {"Esquiva": 2, "Fortitude": 2, "Vontade": 2},
                  {CD_BLASTER: 3, "Percepção": 4, "Atletismo": 4, "Intimidação": 4, ESP_TATICAS: 2},
                  {"Equipamento": 6, "Trabalho em Equipe": 1, "Liderança": 1},
                  ["rifle_blaster_pesado", "armadura_de_stormtrooper", "granada_de_fragmento"],
                  saga="Soldado de Assalto Imperial (veterano)"),
        ],
    },
    {
        "id": "oficial_imperial", "nome": "Oficial imperial", "nomes": "humano", "capanga": False, "np_maximo": 8,
        "descricao": "Oficial de uniforme cinza: arrogante, ambicioso e cercado de soldados.",
        "prioridades": ["pericia:Intimidação", f"pericia:{ESP_TATICAS}", "pericia:Intuição", "defesa:Vontade",
                        f"pericia:{CD_BLASTER}", "habilidade:Pre", "defesa:Esquiva", "pericia:Persuasão"],
        "faixas": [
            faixa(5, "Oficial imperial", "Comanda um pelotão; foge quando o combate aperta.",
                  H(0, 1, 1, 2, 1, 2, 2, 2), {"Esquiva": 2, "Fortitude": 1, "Vontade": 3},
                  {CD_BLASTER: 2, "Intimidação": 6, "Intuição": 4, "Persuasão": 4, ESP_TATICAS: 6, "Percepção": 2},
                  {"Equipamento": 2, "Liderança": 1, "Inspirar": 1},
                  ["pistola_blaster", "cilindro_de_codigos"], saga="Oficial Imperial"),
        ],
    },
    {
        "id": "soldado_rebelde", "nome": "Soldado rebelde", "nomes": "humano", "capanga": True, "np_maximo": 8,
        "descricao": "Soldado da Aliança Rebelde: mal equipado, bem treinado e disposto a tudo pela causa.",
        "prioridades": [f"pericia:{CD_BLASTER}", "defesa:Esquiva", "habilidade:Des", "defesa:Fortitude",
                        "pericia:Percepção", "pericia:Atletismo", "defesa:Vontade", "habilidade:Agi"],
        "faixas": [
            faixa(4, "Soldado rebelde", "Rifle blaster e colete simples.",
                  H(1, 2, 2, 2, 2, 0, 1, 0), {"Esquiva": 1, "Fortitude": 1, "Vontade": 1},
                  {CD_BLASTER: 1, "Percepção": 2, "Atletismo": 2, "Furtividade": 2},
                  {"Equipamento": 3, "Trabalho em Equipe": 1}, ["rifle_blaster", "capacete_e_traje_blast"],
                  saga="Soldado Rebelde"),
            faixa(6, "Comando rebelde", "Tropas de elite que se infiltram atrás das linhas inimigas.",
                  H(1, 3, 3, 3, 3, 1, 2, 0), {"Esquiva": 2, "Fortitude": 2, "Vontade": 2},
                  {CD_BLASTER: 3, "Percepção": 4, "Atletismo": 4, "Furtividade": 6, ESP_SOBREVIVENCIA: 4},
                  {"Equipamento": 4, "Trabalho em Equipe": 1, "Iniciativa Aprimorada": 1},
                  ["carabina_blaster", "capacete_e_traje_blast", "granada_de_fragmento"],
                  saga="Soldado Rebelde de Elite"),
        ],
    },
    {
        "id": "capanga_do_submundo", "nome": "Capanga do submundo", "nomes": "humano", "capanga": True,
        "np_maximo": 7,
        "descricao": "Brutamontes e pistoleiros a serviço de um senhor do crime Hutt.",
        "prioridades": [f"pericia:{CD_BLASTER}", "pericia:Intimidação", "defesa:Fortitude", "habilidade:For",
                        "defesa:Aparar", "habilidade:Lut", "pericia:Percepção", "defesa:Esquiva"],
        "faixas": [
            faixa(3, "Capanga", "Pistola blaster barata e pouca vontade de morrer pelo chefe.",
                  H(2, 2, 1, 1, 2, 0, 0, 0), {"Fortitude": 1},
                  {CD_BLASTER: 1, "Intimidação": 4, ESP_SUBMUNDO: 2},
                  {"Equipamento": 2}, ["pistola_blaster", "vibroadaga"], saga="Capanga"),
            faixa(5, "Pistoleiro do submundo", "Atira primeiro e pergunta depois.",
                  H(1, 2, 2, 3, 2, 0, 1, 1), {"Esquiva": 2, "Fortitude": 1, "Vontade": 1},
                  {CD_BLASTER: 2, "Intimidação": 4, ESP_SUBMUNDO: 4, "Percepção": 2, "Enganação": 2},
                  {"Equipamento": 2, "Saque Rápido": 1}, ["pistola_blaster_pesada"], saga="Pistoleiro"),
        ],
    },
    {
        "id": "cacador_npc", "nome": "Caçador de recompensas", "nomes": "humano", "capanga": False, "np_maximo": 10,
        "descricao": "Profissional frio e bem equipado, que trabalha para quem pagar mais.",
        "prioridades": [f"pericia:{CD_BLASTER}", "defesa:Esquiva", "pericia:Investigação", "pericia:Percepção",
                        "defesa:Fortitude", "habilidade:Des", "pericia:Intimidação", "habilidade:Agi"],
        "faixas": [
            faixa(7, "Caçador de recompensas", "Armadura de batalha, rifle e um plano para cada alvo.",
                  H(1, 3, 3, 4, 3, 1, 2, 1), {"Esquiva": 3, "Fortitude": 2, "Vontade": 3},
                  {CD_BLASTER: 4, "Investigação": 6, "Percepção": 6, "Intimidação": 6, ESP_SUBMUNDO: 4,
                   "Furtividade": 4},
                  {"Equipamento": 6, "Rastrear": 1, "Mira Aprimorada": 1},
                  ["rifle_blaster", "armadura_de_batalha", "granada_de_atordoamento", "propulsor_a_jato"],
                  saga="Caçador de Recompensas"),
        ],
    },
    {
        "id": "sith", "nome": "Agente do lado sombrio", "nomes": "humano", "capanga": False, "np_maximo": 10,
        "descricao": "Inquisidor ou aprendiz Sith: sabre de luz vermelho e o poder do lado sombrio.",
        "prioridades": [f"pericia:{CC_SABRE}", "habilidade:Lut", "defesa:Aparar", "pericia:Intimidação",
                        "defesa:Vontade", f"pericia:{CD_FORCA}", "habilidade:Pro", "defesa:Esquiva"],
        "faixas": [
            faixa(8, "Inquisidor", "Caçador de Jedi do Império, com sabre de luz e poderes do lado sombrio.",
                  H(2, 3, 3, 2, 5, 1, 3, 3), {"Esquiva": 3, "Aparar": 2, "Fortitude": 3, "Vontade": 4},
                  {CC_SABRE: 4, CD_FORCA: 6, "Intimidação": 8, ESP_FORCA: 6, "Acrobacia": 4, "Percepção": 4},
                  {"Equipamento": 1, "Ataque Defensivo": 1, "Iniciativa Aprimorada": 1},
                  ["sabre_de_luz"], poderes=["empurrao_da_forca", "aperto_da_forca", "defletir_disparos"],
                  saga="Aprendiz Sith"),
        ],
    },
]

gravar("archetypes.json", NPC_ARQUETIPOS)

TODOS = [a["id"] for a in NPC_ARQUETIPOS]
gravar("modules.json", [
    {"id": "atirador", "nome": "Atirador", "epiteto": "o Atirador", "descricao": "Mira com calma e não erra.",
     "tatica": "Fica atrás de cobertura e escolhe o alvo mais perigoso.", "tags": ["combate"],
     "estilos": ["combate", "tematico"], "arquetipos": [a for a in TODOS if a != "sith"], "papel": "ambos",
     "status_dados": "ilustrativo", "fonte": CASA,
     "adiciona": {"vantagens": {"Ataque Acurado": 1, "Mira Aprimorada": 1}}},
    {"id": "piloto", "nome": "Piloto", "epiteto": "o Piloto", "descricao": "Voa qualquer coisa com motor.",
     "tatica": "Chega e foge num speeder ou numa nave.", "tags": ["movimento"], "estilos": ["utilidade", "tematico"],
     "arquetipos": TODOS, "papel": "ambos", "status_dados": "ilustrativo", "fonte": CASA,
     "adiciona": {"pericias": {"Veículos": 4, ESP_ASTRONAVEGACAO: 2}}},
    {"id": "brutamontes", "nome": "Brutamontes", "epiteto": "o Brutamontes", "descricao": "Grande, forte e teimoso.",
     "tatica": "Avança direto e agarra quem estiver perto.", "tags": ["combate"], "estilos": ["combate", "tematico"],
     "arquetipos": ["capanga_do_submundo", "cacador_npc", "soldado_rebelde"], "papel": "ambos",
     "status_dados": "ilustrativo", "fonte": CASA,
     "adiciona": {"vantagens": {"Ataque Poderoso": 1, "Duro de Matar": 1}}},
    {"id": "tecnico", "nome": "Técnico", "epiteto": "o Técnico", "descricao": "Conserta, sabota e invade sistemas.",
     "tatica": "Desliga as portas e as câmeras antes do tiroteio.", "tags": ["tecnologia"],
     "estilos": ["utilidade", "tematico"], "arquetipos": TODOS, "papel": "ambos", "status_dados": "ilustrativo",
     "fonte": CASA, "adiciona": {"pericias": {"Tecnologia": 4}}},
    {"id": "lider_nato", "nome": "Líder nato", "epiteto": "o Comandante", "descricao": "Os outros o seguem.",
     "tatica": "Dá ordens e mantém o grupo junto.", "tags": ["social"], "estilos": ["utilidade", "tematico"],
     "arquetipos": ["oficial_imperial", "soldado_rebelde", "stormtrooper", "cacador_npc"], "papel": "principal",
     "status_dados": "ilustrativo", "fonte": CASA, "adiciona": {"vantagens": {"Liderança": 1, "Inspirar": 1}}},
    {"id": "furia_do_lado_sombrio", "nome": "Fúria do lado sombrio", "epiteto": "o Implacável",
     "descricao": "O ódio alimenta o poder.", "tatica": "Esmaga a garganta de quem resiste e fulmina o resto.",
     "tags": ["combate", "forca"], "estilos": ["combate", "tematico"], "arquetipos": ["sith"], "papel": "ambos",
     "status_dados": "ilustrativo", "fonte": CASA,
     "adiciona": {"poderes": {"relampago_da_forca": {"do_genero": "relampago_da_forca"},
                              "furia_sombria": {"do_genero": "furia_sombria"}}}},
])


# ---------------------------------------------------------------- names.json

def nomes_do_saga(especie_id):
    fonte = json.loads((PASTA / "fonte" / "saga" / "especies.json").read_text(encoding="utf-8"))
    return next(e["nomes_exemplo"] for e in fonte["especies"] if e["id"] == especie_id)


gravar("names.json", {
    "humano": {
        "nomes": ["Arani", "Bail", "Biggs", "Corran", "Dack", "Galak", "Garm", "Jodo", "Mara", "Rann", "Sia-Lan",
                  "Talon", "Wedge", "Winter", "Kyle", "Jaina", "Tycho", "Wes", "Hobbie", "Iella", "Mirax", "Kendal",
                  "Bria", "Dash", "Jan", "Crix", "Cassian", "Jyn", "Hera", "Ezra"],
        "sobrenomes": ["Antilles", "Darklighter", "Horn", "Celchu", "Janson", "Klivian", "Terrik", "Wessiri", "Rendar",
                       "Ozzel", "Piett", "Veers", "Madine", "Dodonna", "Rieekan", "Andor", "Erso", "Syndulla",
                       "Bridger", "Tharen", "Katarn", "Ors", "Kast", "Varth"],
        "apelidos": ["Ás", "Sorte", "Faísca", "Raposa", "Fantasma", "Lâmina", "Poeira", "Cometa"],
    },
    "bothan": {"nomes": nomes_do_saga("bothan")},
    "alienigena": {"nomes": (nomes_do_saga("cereano") + nomes_do_saga("duros") + nomes_do_saga("gungan")
                             + nomes_do_saga("ithoriano") + nomes_do_saga("kel_dor") + nomes_do_saga("mon_calamariano")
                             + nomes_do_saga("quarren") + nomes_do_saga("sullustano") + nomes_do_saga("zabrak"))},
    "ewok": {"nomes": nomes_do_saga("ewok")},
    "gamorreano": {"nomes": nomes_do_saga("gamorreano")},
    "rodiano": {"nomes": nomes_do_saga("rodiano")},
    "trandoshano": {"nomes": nomes_do_saga("trandoshano")},
    "twilek": {"nomes": nomes_do_saga("twilek")},
    "wookiee": {"nomes": nomes_do_saga("wookiee")},
    "droide": {"nomes": ["R2-K7", "R5-J2", "C-4PO", "K-3SO", "2-1B", "BB-9", "IG-12", "4-LOM", "R4-P17", "C1-10P",
                         "LE-B2D9", "HK-51", "WED-15", "M-3PO", "R7-A9", "AP-5"]},
    "designacao": {"nomes": ["TK-421", "TK-118", "TK-330", "TK-722", "TK-909", "TK-147", "TK-552", "TK-614",
                             "FN-312", "TK-260", "TK-883", "TK-075"]},
})


# ---------------------------------------------------------------- complications.json

gravar("complications.json", {
    "_fonte": "Livro básico de M&M, cap. 2 (complicações), com exemplos de Star Wars [Casa]",
    "motivacoes": [
        {"nome": "Fazer o Bem", "exemplo": "Proteger os fracos da tirania do Império."},
        {"nome": "Justiça", "exemplo": "Levar o Moff que destruiu sua cidade a julgamento."},
        {"nome": "Liberdade", "exemplo": "Ver a galáxia livre do Império (ou só não ter patrão)."},
        {"nome": "Responsabilidade", "exemplo": "A Ordem Jedi, o planeta natal ou o esquadrão dependem de você."},
        {"nome": "Cobiça", "exemplo": "Créditos, uma nave mais rápida, uma fortuna em especiarias."},
        {"nome": "Adrenalina", "exemplo": "Atravessar o campo de asteroides só para ver se dá."},
        {"nome": "Reconhecimento", "exemplo": "Ser o melhor piloto ou o caçador mais temido da galáxia."},
        {"nome": "Lealdade", "exemplo": "Uma dívida de vida com um amigo (como a de um Wookiee)."},
        {"nome": "Vingança", "exemplo": "O Império ou um caçador matou alguém que você amava."},
        {"nome": "Conhecimento", "exemplo": "Mapear as Regiões Desconhecidas ou desvendar os segredos da Força."},
        {"nome": "Equilíbrio da Força", "exemplo": "Restaurar os Jedi e trazer equilíbrio à Força."},
    ],
    "complicacoes": [
        {"nome": "Inimigo", "exemplo": "Um oficial imperial, um Inquisidor ou um caçador rival."},
        {"nome": "Dívida", "exemplo": "Deve créditos a um Hutt, que manda cobradores."},
        {"nome": "Recompensa pela cabeça", "exemplo": "Há um prêmio pela sua captura no submundo."},
        {"nome": "Procurado pelo Império", "exemplo": "Seu rosto está nos cartazes de procurado."},
        {"nome": "Código Jedi", "exemplo": "Não age por raiva, não mata quem se rende, obedece ao Conselho."},
        {"nome": "Tentação do Lado Sombrio", "exemplo": "Medo e raiva puxam para o caminho mais fácil."},
        {"nome": "Honra", "exemplo": "Cumpre a palavra dada, mesmo a um contrabandista."},
        {"nome": "Responsabilidade", "exemplo": "Uma colônia, uma família ou um esquadrão dependem de você."},
        {"nome": "Segredo", "exemplo": "Esconde que é sensível à Força, ou que já serviu ao Império."},
        {"nome": "Rivalidade", "exemplo": "Outro piloto, contrabandista ou caçador quer superá-lo."},
        {"nome": "Relacionamento", "exemplo": "Um irmão no Império, um amor na Rebelião."},
        {"nome": "Reputação", "exemplo": "Conhecido por trair parceiros, ou por despejar a carga na primeira patrulha."},
        {"nome": "Obsessão", "exemplo": "Encontrar um planeta perdido, um artefato Jedi ou o assassino do pai."},
        {"nome": "Vício", "exemplo": "Sabacc, especiarias ou corridas de pod."},
        {"nome": "Ódio", "exemplo": "Odeia o Império, os Sith, os Hutts ou os Trandoshanos."},
        {"nome": "Preconceito", "exemplo": "Alienígenas e dróides são maltratados nos Mundos Centrais do Império."},
        {"nome": "Fobia", "exemplo": "Pânico de voar, de lugares fechados ou do vácuo."},
        {"nome": "Peculiaridade", "exemplo": "Diz \"tenho um mau pressentimento sobre isso\" antes de cada missão."},
        {"nome": "Fraqueza", "exemplo": "Dróide: armas de íon e bloqueadores de restrição o desligam."},
    ],
})

print("Arquivos básicos de star_wars gravados em", PASTA, "| perfis de poder:", ", ".join(PERFIS))
