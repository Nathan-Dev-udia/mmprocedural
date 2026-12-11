"""Gera os arquivos básicos do gênero ben10: gênero, equipamento, aptidões evolutivas, espécies, arquétipos,
ameaças (NPCs), módulos, nomes e complicações.

Uso: python ferramentas/criar_ben10_base.py

Fonte: *Ben 10 Beyond RPG — Quickstart* (playtest gratuito, Entropy System), em referencias/b10/ (fora do git).
Não existe livro de M&M para Ben 10, então toda conversão é [Casa]. As decisões estão em
dados/generos/ben10/PREPARACAO_GENERO.md; o resumo:

- Tiers viram NP: D (Novato) 6, C (Local) 8, B (Veterano) 10, A (Elite) 12, S (Cósmico) 14.
- Atributos: Força → Força, Agilidade → Agilidade, Resistência → Vigor, Precisão → Destreza, Mente → Intelecto e
  Prontidão, Espírito → Presença (e Vontade).
- Espécie = raça. Os Usos Criativos (grau 0) viram poderes raciais baratos e sempre ligados; as habilidades de
  grau 1+ das Aptidões Evolutivas viram poderes compráveis da espécie ("implantes" da raça: o gerador os soma aos
  da classe). O Caminho Evolutivo (escolha um) fica entre as aptidões opcionais. A Complicação da espécie (que dá
  Ponto Heroico no livro) entra na ficha como complicação do M&M, que faz o mesmo.
- Arquétipos: os cinco do livro. O Bônus vira vantagem; a Falha/Código vira complicação fixa; as quatro
  Habilidades de Arquétipo viram os estilos (focos). Mais o Portador do Omnitrix [Casa], que não existe no
  playtest: um arranjo de formas alienígenas.
- Pontos Heroicos já existem no M&M; o bônus do Prodígio (+1 Ponto Heroico por episódio) vira Sorte.
- Equipamento: o livro paga com PAX, como o M&M paga com a vantagem Equipamento (5 pontos por graduação).
- Espécies além das sete do playtest (Petrosapiano, Lepidopterrano, Metanosiano, Arburiano, Anodita, Osmosiano,
  Appoplexiano) são [Casa], montadas com as Aptidões que o próprio playtest já descreve.

ATENÇÃO: este script recria os JSONs de dados/generos/ben10/ do zero. Não edite os JSON à mão.
"""

import json
import math
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "dados" / "generos" / "ben10"
PASTA.mkdir(parents=True, exist_ok=True)
LIVRO = "Ben 10 Beyond RPG — Quickstart (playtest)"
CASA = f"[Casa] conversão do {LIVRO}"
EXTRA = "[Casa] espécie da série, fora do playtest, montada com as Aptidões do playtest"


def gravar(nome, conteudo):
    (PASTA / nome).write_text(json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- perícias do gênero (livro → M&M)

CD_BLASTER = "Combate à Distância: Blasters"
CD_RAJADA = "Combate à Distância: Rajadas alienígenas"
CC_DESARMADO = "Combate Corpo-a-Corpo: Desarmado"
CC_NATURAIS = "Combate Corpo-a-Corpo: Armas naturais"
CC_ENERGIA = "Combate Corpo-a-Corpo: Lâminas de energia"
ESP_TEC_ALIEN = "Especialidade: Tecnologia Alienígena"      # Alien Tech
ESP_ASTRO = "Especialidade: Astronavegação"                  # Astro-Navigation
ESP_HISTORIA = "Especialidade: História Galáctica"           # Galactic History
ESP_XENOBIO = "Especialidade: Xenobiologia"                  # Xenobiology
ESP_SOBREVIVENCIA = "Especialidade: Sobrevivência"           # Survival
ESP_SUBMUNDO = "Especialidade: Submundo"                     # Undertown
ESP_TATICAS = "Especialidade: Táticas"
# Acrobatics → Acrobacia; Emergency First Aid → Tratamento; Investigation → Investigação; Piloting → Veículos;
# Subterfuge → Furtividade e Prestidigitação; Tech → Tecnologia; Xeno-Diplomacy → Persuasão.


# ---------------------------------------------------------------- equipment.json (pago com a vantagem Equipamento)

def _custo_da_arma(tipo, efeito, critico, multi):
    por_graduacao = {"corpo": 1, "area": 3}.get(tipo, 2) + (1 if multi else 0)
    return efeito * por_graduacao + (1 if critico < 20 else 0)


def arma(id_, nome, cat, tipo, efeito, pericia=None, critico=20, multi=False, efeito_nome=None, resistido=None,
         forca=False, notas="", livro="", extra_pontos=0):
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
    return {"id": id_, "nome": nome, "categoria": cat, "custo": _custo_da_arma(tipo, efeito, critico, multi) + extra_pontos,
            "preco": None, "notas": notas, "ataque": ataque,
            "fonte": f"{CASA}: {livro}" if livro else CASA}


def item(id_, nome, cat, custo, descricao, livro="", **extra):
    dados = {"id": id_, "nome": nome, "categoria": cat, "custo": custo, "preco": None, "descricao": descricao,
             "fonte": f"{CASA}: {livro}" if livro else CASA}
    dados.update(extra)
    return dados


EQUIPAMENTOS = [
    # ---- armas
    arma("blaster", "Blaster dos Encanadores", "Arma de energia", "distancia", 3, CD_BLASTER,
         notas="Troca entre plasma letal e atordoar (Aflição 3, Fortitude) com ação livre. Arma alternativa: +1 ponto.",
         livro="Blaster (1 PAX, 1d6 de Energia, +1 no ataque)", extra_pontos=1),
    arma("carabina_de_plasma", "Carabina de plasma", "Arma de energia", "distancia", 4, CD_BLASTER, multi=True,
         notas="A arma da infantaria Incurseana e dos mercenários.", livro="Plasma Carbine (Proto-Tool e inimigos)"),
    arma("lamina_de_energia", "Lâmina de energia", "Arma de energia", "corpo", 3, CC_ENERGIA, critico=19,
         forca=True, notas="Lâmina de luz sólida que sai de um cabo.", livro="Energy Blade (Proto-Tool)"),
    arma("protoferramenta", "Protoferramenta dos Encanadores", "Arma de energia", "distancia", 3, CD_BLASTER,
         extra_pontos=3,
         notas=("Arma modular: troca de modo com ação livre entre carabina de plasma, lâmina de energia (Dano 3 + "
                "Força), rede de energia (Aflição 3 à distância: impedido, imobilizado) e cabo de arpéu (Movimento "
                "1: balançar-se). Os modos alternativos custam +1 ponto cada."),
         livro="Proto-Tool Modular Configuration (Omni-Tech Arsenal)"),
    arma("soqueiras_tetramand", "Soqueiras de impacto Tetramand", "Arma corpo a corpo", "corpo", 2, CC_DESARMADO,
         forca=True, notas="Pistões hidráulicos que chiam a cada passo (–2 em Furtividade).",
         livro="Tetramand Impact Knuckles (+1 de dano desarmado; onda de choque)"),
    arma("sinalizador_uv", "Sinalizador solar UV", "Granada", "area", 4, efeito_nome="Aflição",
         resistido="Fortitude", notas="Cegueira (visão prejudicada, desabilitada, cego). Revela criaturas "
                                      "intangíveis ou invisíveis. 3 cargas por episódio.",
         livro="UV Sun-Burst Flare (1 PAX)"),
    # ---- proteção
    item("traje_encanador", "Traje de campo dos Encanadores", "Armadura", 4,
         "Proteção 2 e Imunidade 2 (vácuo e ar rarefeito, por algumas horas com o capacete selado).",
         "Armor / Protective Suit (ficha do herói)", protecao=2),
    item("armadura_de_combate", "Armadura de combate alienígena", "Armadura", 3,
         "Proteção 3. Placas de liga Incurseana ou Tetramand.", "armaduras das Ameaças", protecao=3),
    # ---- equipamento geral (Característica 1 a 5)
    item("distintivo", "Distintivo dos Encanadores", "Equipamento padrão", 7,
         "Tradutor universal (Compreender 2: idiomas), comunicador criptografado do esquadrão, localizador e "
         "projetor de mapa holográfico do local; dispara um sinalizador de emergência dos Encanadores.",
         "Plumber Badge (de graça para os Encanadores)"),
    item("algemas_de_energia", "Algemas de luz sólida", "Contenção", 2,
         "Prendem o alvo já imobilizado, atordoado ou derrotado (Resistência 12). Quem forçar ou arrombar leva "
         "um choque (Dano 3 elétrico).", "Energy Cuffs (1 PAX, 3 cargas)"),
    item("holovisor", "Holovisor Galvan", "Infiltração", 4,
         "Projeta um holograma perfeito como distração (Ilusão visual 2) e dá +2 para invadir fechaduras "
         "eletrônicas. 3 cargas por episódio.", "Holo-Viewer (1 PAX)"),
    item("mascara_id", "Máscara de identidade", "Infiltração", 5,
         "Coleira de camuflagem de luz sólida: muda aparência, pele e voz (Morfar 1, disfarce). Quem toca sente a "
         "forma verdadeira. 3 cargas por episódio.", "ID Mask (1 PAX)"),
    item("botas_magneticas", "Botas de tração magnética", "Equipamento tático", 4,
         "Movimento 2: anda em paredes de metal e não se desorienta sem gravidade; não é empurrado pelo vento.",
         "Magno-Traction Boots (2 PAX)"),
    item("relogio_cronossalto", "Relógio Cronossalto", "Equipamento tático", 4,
         "+2 de Iniciativa; uma vez por cena, volta 2 segundos para refazer um teste de Agilidade ou Destreza "
         "(Sorte limitada). Item sci-fi exótico (em mesas rígidas de M&M, use como Dispositivo Removível). Tica alto ao contrário.",
         "Chrono-Skipper Watch (arsenal de Undertown)"),
    item("carretel_de_arpeu", "Carretel de arpéu Galvânico", "Equipamento tático", 2,
         "Movimento 1 (balançar-se) e +2 em Acrobacia e Atletismo para escalar.",
         "Galvanic Grapple-Spool (arsenal de Undertown)"),
    item("macarico_planchakule", "Maçarico \"conserta-tudo\" Planchakûle", "Ferramentas", 2,
         "+2 em Tecnologia para consertar veículos e passar por trancas mecânicas; solda portas.",
         "Planchakûle \"Fix-It\" Torch (arsenal de Undertown)"),
    item("kit_ferramentas", "Kit de ferramentas alienígenas", "Ferramentas", 1,
         "Usa Tecnologia sem a penalidade de –5 por falta de ferramentas.", "Tech e Alien Tech"),
    item("kit_primeiros_socorros", "Kit médico de campo", "Ferramentas", 1,
         "Usa Tratamento sem a penalidade de –5, inclusive em outras espécies.", "Emergency First Aid"),
    item("bolsa_de_utilidades", "Bolsa de utilidades alienígenas", "Ferramentas", 3,
         "3 cargas por episódio: dispositivo PEM, bomba de gel adesivo, sequenciador criptográfico ou isca "
         "holográfica (cada uma é um efeito de 1 uso combinado com o mestre).", "Alien Utility Bag (traço, 4 PAX)"),
    item("visor_scanner", "Visor-scanner", "Eletrônicos", 2,
         "Sentidos 2: infravisão e análise de assinaturas de energia.", "equipamento da casa"),
]

gravar("equipment.json", EQUIPAMENTOS)


# ---------------------------------------------------------------- powers.json (Aptidões Evolutivas)

def poder(id_, nome, categoria, catalogo, descricao, estatistica, graduacao=None, graduacao_np=None,
          pericia=None, arranjo=None, so_npc=False, so_racial=False, tags=(), livro="", **extras):
    dados = {"id": id_, "nome": nome, "categoria": categoria, "catalogo": catalogo, "descricao": descricao,
             "estatistica": estatistica, "tags": list(tags)}
    for chave, valor in (("graduacao", graduacao), ("graduacao_np", graduacao_np), ("pericia", pericia),
                         ("arranjo", arranjo)):
        if valor is not None:
            dados[chave] = valor
    if so_npc:
        dados["so_npc"] = True
    if so_racial:
        dados["so_racial"] = True
    dados["fonte"] = f"{CASA}: {livro}" if livro else CASA
    dados.update(extras)
    return dados


def racial(id_, nome, catalogo, descricao, estatistica, livro="", **extras):
    """Uso Criativo (grau 0): biologia sempre ligada, paga no custo da espécie."""
    return poder(id_, nome, "racial", catalogo, descricao, estatistica, so_racial=True,
                 livro=f"Usos Criativos de {livro}" if livro else "", **extras)


PODERES = [
    # ======== Usos Criativos (raciais)
    racial("r_visao_termica", "Visão térmica", "congelantes__visao_termal",
           "Vê rastros de calor de criaturas e máquinas, até no escuro total.", "Sentidos 1 (infravisão)",
           livro="Thermal Sight / Heat Vision (Percepção Única)"),
    racial("r_microvisao", "Microdiagnóstico", "de_tamanho_massa__microvisao",
           "Olhos de lente composta: enxerga resíduos químicos e rachaduras microscópicas.",
           "Sentidos 2 (visão microscópica)", graduacao=2, livro="Micro-Diagnostic (Percepção Única dos Galvan)"),
    racial("r_mapa_sonoro", "Mapa sonoro", "sonicos__analise_sonora",
           "Ouve os ecos: sabe se uma estrutura aguenta e percebe o coração acelerar de quem mente.",
           "Sentidos 1 (audição analítica)", livro="Songtide Mapping (Percepção Única dos Auguravianos)"),
    racial("r_criatura_espacial", "Corpo de vácuo", "cosmicos__criatura_espacial",
           "Sobrevive ao frio extremo, ao vácuo e à radiação do espaço.",
           "Imunidade 5 (frio, sufocamento, radiação, vácuo)", livro="Necrofriggian (sobrevive ao vácuo)"),
    racial("r_imune_fogo", "Corpo de magma", "eletricos__imunidade_eletrica",
           "Feito de fogo vivo: chamas e calor extremo não o machucam.", "Imunidade 10 (fogo e calor)",
           livro="Pyrokinesis (\"tomar Pirocinese torna você imune a fogo\")"),
    racial("r_correr_paredes", "Corrida nas paredes", "velozes__correr_subindo_paredes",
           "Sobe paredes e janelas correndo, como parte do movimento.",
           "Movimento 1 (escalar paredes), só enquanto se move", livro="Surface Wall-Runner"),
    racial("r_correr_agua", "Corrida sobre a água", "velozes__correr_sobre_a_agua",
           "Corre por cima da água e de superfícies lisas sem perder o equilíbrio.",
           "Movimento 1 (andar na água), só enquanto se move", livro="Frictionless Acceleration"),
    racial("r_asas", "Asas", "animais__asas",
           "Asas que o levantam do chão enquanto tiver fôlego.", "Voo 3 (asas)", graduacao=3, livro="Flight"),
    racial("r_quatro_bracos", "Quatro braços", "de_transformacao__pseudopode",
           "Dois pares de braços: segura, escala e trabalha com as quatro mãos.",
           "Membros Extras 2 (quatro braços, permanente)",
           graduacao=2, livro="Poly-Limb Musculature"),
    racial("r_salto", "Pernas de mola", "fortes__super_salto",
           "Pula por cima de cercas, carros e becos.", "Salto 2", graduacao=2, livro="Hyper Leaping"),
    racial("r_fotossintese", "Fotossíntese", "vegetais__fotossintese",
           "Se alimenta de luz e de solo fértil.", "Imunidade 1 (fome)", livro="Phytokinesis"),
    racial("r_sentir_tremor", "Sentido sísmico", "terrestres__sentido_de_tremor",
           "Sente pelos pés as vibrações do chão.", "Sentidos 1 (tato à distância, pelo chão)", livro="Geokinesis"),
    racial("r_carapaca", "Carapaça", "animais__pele_protetora",
           "Placas duras nas costas e nos ombros.", "Proteção 2", graduacao=2, livro="Sphere Form"),
    racial("r_sentir_vida", "Sentir a mana", "vitais__sentir_a_vida",
           "Percebe a energia vital (a mana) de tudo o que vive ao redor.",
           "Sentidos 3 (detectar vida, à distância, aguçado)", livro="[Casa] Anodita"),

    # ======== Aptidões de combate (graduação acompanha o NP)
    poder("jato_de_plasma", "Jato de plasma", "ofensivo", "flamejantes__explosao_de_fogo",
          "Um jato concentrado de fogo; terreno inflamável pega fogo.", "Dano à Distância (fogo)",
          graduacao_np=-1, pericia=CD_RAJADA, tags=["combate", "fogo"], livro="Pyrokinesis: Plasma Stream"),
    poder("sopro_congelante", "Sopro congelante", "ofensivo", "congelantes__rajada_de_gelo",
          "Um raio de frio que congela o alvo.", "Dano à Distância (frio)", graduacao_np=-1, pericia=CD_RAJADA,
          arranjo="Fisiologia Necrofriggiana", tags=["combate", "gelo"], livro="Cryokinesis: Frost Stream"),
    poder("prisao_de_gelo", "Prisão de gelo", "controle", "congelantes__esquife_de_gelo",
          "Envolve o alvo num bloco de gelo.",
          "Aflição Cumulativa à Distância (gelo; Esquiva, superada por Dano; impedido e vulnerável, indefeso e "
          "imobilizado)", graduacao_np=-2, pericia=CD_RAJADA, arranjo="Fisiologia Necrofriggiana",
          tags=["combate", "controle", "gelo"], livro="Cryokinesis (Congelado) e Frost Stream crítico (Lento)"),
    poder("raio_de_energia", "Raio de energia", "ofensivo", "eletricos__raio",
          "Um feixe de energia pura disparado das mãos, dos olhos ou de outra parte do corpo.",
          "Dano à Distância (energia)", graduacao_np=-1, pericia=CD_RAJADA, tags=["combate"],
          livro="Energy Blast: Focused Blast"),
    poder("estilhacos", "Estilhaços de cristal", "ofensivo", "terrestres__rajada_terrestre",
          "Dispara lascas de cristal ou pedra das palmas.", "Dano à Distância (cristal ou pedra)",
          graduacao_np=-1, pericia=CD_RAJADA, tags=["combate"], livro="Geokinesis: Shard Projectile"),
    poder("pulso_acustico", "Pulso acústico", "ofensivo", "sonicos__rajada_sonica",
          "Uma onda de vibração que pode empurrar o alvo para trás.", "Dano à Distância (sônico)",
          graduacao_np=-1, pericia=CD_RAJADA, tags=["combate"], livro="Vocal Resonators: Acoustic Pulse"),
    poder("cuspe_caustico", "Cuspe cáustico", "ofensivo", "eletricos__raio",
          "Cospe ácido que corrói armaduras.", "Dano à Distância (ácido)", graduacao_np=-1, pericia=CD_RAJADA,
          tags=["combate"], livro="Toxicity: Caustic Spit"),
    poder("explosao_de_mana", "Explosão de mana", "ofensivo", "eletricos__raio",
          "Disparos de energia rosada, pura mana.", "Dano à Distância (mana)", graduacao_np=-1, pericia=CD_RAJADA,
          tags=["combate"], livro="[Casa] Energy Blast dos Anoditas"),
    poder("chama_de_metano", "Chama de metano", "ofensivo", "flamejantes__explosao_de_fogo",
          "Solta gás metano e o acende com um estalo.", "Dano à Distância (fogo de metano)", graduacao_np=-1,
          pericia=CD_RAJADA, tags=["combate", "fogo"], livro="[Casa] Metanosianos (Phytokinesis)"),
    poder("garras", "Garras e esporões", "ofensivo", "de_transformacao__armas_naturais",
          "Garras, esporões, presas ou lâminas do próprio corpo.", "Dano Baseado em Força (cortante)",
          graduacao=2, pericia=CC_NATURAIS, tags=["combate"], livro="Natural Weapons: Biological Lethality"),
    poder("golpe_brutal", "Golpe brutal", "ofensivo", "talentos_poderosos__forca_impressionante",
          "Músculos sobre-humanos: cada soco amassa aço.", "Dano Baseado em Força (contuso)", graduacao=2,
          pericia=CC_DESARMADO, tags=["combate", "forca"], livro="Hyper-Musculature: Brute Force"),
    poder("rajada_de_golpes", "Rajada de golpes", "ofensivo", "fortes__armas_de_mao",
          "Vários golpes de uma vez: com quatro braços ou rápido demais para ver.",
          "Multiataque na Força (até a graduação)", graduacao_np=-2, tags=["combate"],
          livro="Poly-Limb: Synchronized Flurry; Kineceleran Speed-Beast Striker"),
    poder("onda_de_choque", "Onda de choque", "ofensivo", "fortes__onda_de_choque",
          "Esmurra o chão e derruba todo mundo por perto.",
          "Aflição Área Explosão (Esquiva, superada por Fortitude; tonto e vulnerável, atordoado e caído), Limitado ao solo",
          graduacao_np=-3, custo_fixo=0, tags=["combate", "area"], livro="Tetramand Shockwave Champion",
          _custo="1 PP/grad; o '+1 ponto' do livro é só para aumentar a área."),
    poder("arremesso", "Arremesso brutal", "ofensivo", "fortes__recuo_massivo",
          "O golpe joga o alvo longe e o derruba.", "Mover Objetos, só para arremessar o alvo, ligado ao dano",
          graduacao=4, tags=["combate"], livro="Hyper-Musculature: Heavy Push"),
    poder("vinhas", "Vinhas enredantes", "controle", "vegetais__armadilha_de_seiva",
          "Raízes e cipós agarram o alvo.",
          "Aflição Cumulativa à Distância (Esquiva, superada por Dano; impedido e vulnerável, indefeso e "
          "imobilizado)", graduacao_np=-2, pericia=CD_RAJADA, tags=["combate", "controle"],
          livro="Phytokinesis: Entangling Roots"),
    poder("gosma_adesiva", "Gosma adesiva", "controle", "vegetais__armadilha_de_seiva",
          "Cospe gosma grudenta que prende o alvo no lugar.",
          "Aflição Cumulativa à Distância (gosma; Esquiva, superada por Dano; impedido e vulnerável, indefeso e "
          "imobilizado)", graduacao_np=-2, pericia=CD_RAJADA, tags=["combate", "controle"],
          livro="Toxicity: Adhesive Slime Puddle"),
    poder("nuvem_de_polen", "Nuvem de pólen", "controle", "vegetais__nuvem_de_polen",
          "Uma nuvem de esporos irritantes.",
          "Aflição Área Nuvem (Fortitude; fatigado, exausto, incapacitado)", graduacao_np=-3,
          tags=["combate", "area", "controle"], livro="Phytokinesis: Irritant Puff"),
    poder("couraca_flamejante", "Couraça flamejante", "defensivo", "flamejantes__aura_da_fogo",
          "Quem o golpeia de perto se queima.", "Dano 2 (fogo), Reação (quando tocado)", graduacao=2,
          tags=["combate", "defesa"], livro="Pyronite Molten Armor; Pyrokinesis: Thermal Retaliation"),
    poder("respingo_venenoso", "Respingo venenoso", "defensivo", "flamejantes__aura_da_fogo",
          "Fluidos ácidos espirram em quem o acerta de perto.", "Dano 2 (ácido), Reação (quando tocado)",
          graduacao=2, tags=["combate", "defesa"], livro="Toxicity: Venomous Reaction"),
    poder("investida_esferica", "Investida de bola de canhão", "ofensivo", "velozes__super_soco_sonico",
          "Enrola-se numa esfera blindada e atropela o alvo.", "Dano Baseado em Força (impacto rolando)",
          graduacao=3, pericia=CC_DESARMADO, tags=["combate"], livro="Sphere Form"),
    poder("golpe_demolidor", "Golpe demolidor", "ofensivo", "fortes__armas_de_mao",
          "\"É hora de socar!\": o golpe atravessa barreiras, blindagem de veículos e estruturas.",
          "Penetrante na Força", graduacao_np=-2, tags=["combate"],
          livro="Brawler: \"It's Punching Time!\""),

    # ======== Aptidões defensivas
    poder("reflexos_felinos", "Reflexos felinos", "defensivo", "velozes__defesa_rapida",
          "Reage a uma ameaça num piscar de olhos.", "Esquiva Aumentada 2, Aparar Aumentado 2", graduacao=2,
          custo_por_graduacao=2, tags=["defesa"], livro="Enhanced Agility: Cat-Like Reflexes",
          _custo="Defesa Rápida: 2 PP por graduação quando aumenta Esquiva e Aparar juntas (Perfis de Poder)."),
    poder("corpo_resistente", "Corpo resistente", "defensivo", "fortes__super_resistencia",
          "Músculos densos e ossos reforçados: aguenta pancadas que derrubariam um caminhão.", "Proteção",
          graduacao_np=-3, tags=["defesa"], livro="Enhanced Durability: Dense Physiology / Brace for Impact"),
    poder("placas_de_quitina", "Placas de quitina", "defensivo", "blindados__armadura",
          "Placas duras de exoesqueleto cobrem o corpo.", "Proteção (exoesqueleto)", graduacao_np=-3,
          tags=["defesa"], livro="Exoskeletal Dermis: Dense Chitin Plating"),
    poder("armadura_cristalina", "Armadura cristalina", "defensivo", "terrestres__armadura_rochosa",
          "Corpo de cristal vivo, duro como diamante.", "Proteção Impenetrável (cristal)", graduacao_np=-4,
          tags=["defesa"], livro="[Casa] Petrosapiano (Exoskeletal Dermis)"),
    poder("refletir_energia", "Refletir energia", "defensivo", "velozes__rebater",
          "Angula o corpo cristalino e devolve raios de energia.", "Deflexão, Redirecionar, limitado a projéteis",
          graduacao_np=-2, tags=["defesa"], livro="[Casa] Petrosapiano; Exoskeletal Dermis: Deflective Shell"),
    poder("escudo_defletor", "Malha defletora", "defensivo", "blindados__campo_de_forca",
          "Um escudo pessoal de energia que acende diante do golpe.", "Proteção, Sustentado (campo de força)",
          graduacao_np=-4, tags=["defesa", "tecnologia"], livro="Omni-Tech Arsenal: Deflector Micro-Mesh"),
    poder("escudo_de_mana", "Escudo de mana", "defensivo", "blindados__campo_de_forca",
          "Bolhas e paredes de mana sólida.", "Proteção, Sustentado (mana)", graduacao_np=-4, tags=["defesa"],
          livro="[Casa] Anodita"),
    poder("regeneracao", "Regeneração celular", "defensivo", "velozes__cura_acelerada",
          "Fecha feridas e regenera membros.", "Regeneração", graduacao_np=-2, tags=["defesa"],
          livro="Cellular Regeneration: Basic Regeneration"),
    poder("fase_molecular", "Fase molecular", "defensivo", "elementais__fase_molecular",
          "Fica intangível e atravessa paredes.", "Intangibilidade 4 (incorpóreo)",
          arranjo="Fisiologia Necrofriggiana", tags=["defesa", "movimento"],
          livro="Molecular Phasing: Phasing"),
    poder("ancorado", "Corpo denso", "defensivo", "terrestres__imovel_2",
          "Fica pesado e não sai do lugar quando tentam arrastá-lo.",
          "Imunidade 10 (ser movido), só tocando o chão", tags=["defesa"],
          livro="Density Manipulation: Dense Footing"),
    poder("autossustento", "Autossustento", "defensivo", "blindados__sistema_de_suporte_vital",
          "Não precisa comer, respirar nem dormir; aguenta o vácuo.", "Imunidade 10 (Suporte Vital)",
          tags=["defesa"], livro="Self-Sustenance: Sealed Respiration"),
    poder("absorver_materia", "Absorver matéria", "defensivo", "blindados__armadura",
          "Toca metal, pedra ou madeira e cobre o corpo com a matéria absorvida.",
          "Proteção (cobertura da matéria absorvida)", graduacao_np=-2, tags=["defesa"],
          livro="[Casa] Osmosiano"),

    # ======== Movimento
    poder("supervelocidade", "Supervelocidade", "movimento", "velozes__corrida_veloz",
          "Acelera sem atrito com as esferas dos pés.", "Velocidade", graduacao_np=0, tags=["movimento"],
          livro="Frictionless Acceleration: Sprint Acceleration"),
    poder("rapidez", "Rapidez", "movimento", "velozes__acao_rapida",
          "Faz tarefas comuns num instante: arruma um quarto, revista todas as gavetas.", "Rapidez",
          graduacao_np=-2, tags=["movimento", "utilidade"], livro="Frictionless Acceleration (Usos Criativos)"),
    poder("voo_de_chamas", "Voo de chamas", "movimento", "flamejantes__missil",
          "Jatos de fogo o levam pelo céu.", "Voo 4 (jatos de fogo)", graduacao=4, tags=["movimento"],
          livro="Flight (Pyronite) / Flare Aviator"),
    poder("voo_de_energia", "Voo de energia", "movimento", "luminosos__voo_luminoso",
          "Flutua e voa numa aura de energia.", "Voo 4", graduacao=4, tags=["movimento"], livro="[Casa] Anodita"),
    poder("rolar_em_esfera", "Rolar em esfera", "movimento", "velozes__corrida_veloz",
          "Enrolado em bola, desce escadas e ladeiras numa velocidade absurda.", "Velocidade 4 (rolando)",
          graduacao=4, tags=["movimento"], livro="Sphere Form: Tuck & Roll"),
    poder("grande_salto", "Grande salto", "movimento", "fortes__super_salto",
          "Salta prédios de uma vez.", "Salto 5", graduacao=5, tags=["movimento"], livro="Hyper Leaping: Mighty Spring"),
    poder("alongamento", "Membros elásticos", "movimento", "blindados__extensor_de_membros",
          "Estica braços, língua, cipós ou gosma para alcançar longe.", "Alongamento", graduacao_np=-2,
          tags=["movimento", "utilidade"], livro="Extensible Organics: Elongated Grasp"),

    # ======== Utilidade e tecnologia (Omni-Tech Arsenal, Hyper-Cognition, Enhanced Senses)
    poder("interface_alienigena", "Mente de máquina", "utilitario", "tecnologicos__interface",
          "Entende qualquer máquina de primeira: lê esquemas, códigos e mapas estelares num relance.",
          "Compreender Máquinas 2", tags=["tecnologia"], livro="Hyper-Cognition / Omni-Tech Arsenal (Usos Criativos)"),
    poder("invasao_de_sistemas", "Invasão de sistemas", "utilitario", "tecnologicos__manipular_tecnologia",
          "Manda um sinal que abre portas blindadas, desliga câmeras e controla torretas.",
          "Mover Objeto à Percepção 1, Preciso, só máquinas ligadas",
          tags=["tecnologia"], livro="Omni-Tech: System Infiltration; Techno-Brain: Override; Quick Code Hack"),
    poder("drone_batedor", "Drone batedor", "utilitario", "tecnologicos__rede_de_sensores",
          "Um drone que entra pelos dutos, rastreia calor e movimento e projeta iscas holográficas.",
          "Sentido Remoto 3 (visual e auditivo, pelo drone)", graduacao=3, tags=["tecnologia", "percepcao"],
          livro="Omni-Tech Arsenal: Scout Drone"),
    poder("sentidos_agucados", "Sentidos aguçados", "utilitario", "sonicos__audicao_melhorada",
          "Ouve um coração através de uma porta de aço e lê placas a quilômetros.",
          "Sentidos 3 (audição e visão estendidas, olfato aguçado)", graduacao=3, tags=["percepcao"],
          livro="Enhanced Senses: Sensory Radar"),
    poder("falar_com_plantas", "Falar com plantas", "utilitario", "vegetais__falar_com_plantas",
          "Pergunta às plantas quem passou por ali.", "Compreender 2 (plantas)", tags=["percepcao"],
          livro="Phytokinesis: Plant Whispers"),
    poder("mimetismo_vocal", "Mimetismo vocal", "utilitario", "sonicos__projecao_sonica",
          "Imita perfeitamente qualquer voz ou som e cria ruídos falsos para despistar.",
          "Ilusão 4 (auditiva)", graduacao=4, tags=["social", "furtividade"],
          livro="Cantavian Harmonic Mimic (Caminho Evolutivo)"),
    poder("voo_silencioso", "Penas silenciosas", "utilitario", "sonicos__mascara_sonica",
          "Penas especiais tornam seus movimentos completamente silenciosos.", "Camuflagem 2 (audição)",
          tags=["furtividade"], livro="Minimus Night-Raptor (Caminho Evolutivo)"),
    poder("escapista", "Escapista", "utilitario", "talentos_poderosos__mestre_na_arte_da_fuga",
          "Sai de algemas, agarrões e teias como quem tira o casaco.",
          "Intangibilidade 1, só para escapar", tags=["furtividade"], livro="Outlaw: Slip the Plumber Cuffs"),

    # ======== Omnitrix [Casa]: um Dispositivo (falha Removível) com Morfar 2 e o extra Metamorfo (livro básico,
    # efeito Morfar). O poder é do relógio, não do portador. Cada graduação do extra é uma forma alienígena com
    # ficha fixa da espécie, de NP fixo (FORMAS_DO_OMNITRIX, abaixo; as fichas saem de
    # core/geracao/player/formas.py). Graduação = metade do NP (3 formas no NP 6, 7 no NP 14). O custo daqui
    # (10 + 1 por forma) é refeito pelo gerador: 10 + o modelo do relógio + metade do NP de cada alien.
    poder("omnitrix", "Omnitrix", "omnitrix", "animais__forma_animal",
          "Relógio alienígena que reescreve o DNA de quem o usa: o poder é do aparelho, não do portador. Cada "
          "forma é um alienígena de ficha e NP fixos. A transformação dura 10 rodadas em combate (uma cena fora "
          "dele); depois o relógio apaga e recarrega por 10 rodadas. Trocar de alien é uma ação livre, uma vez por "
          "rodada, e não zera a contagem.",
          "Morfar 2 (formas alienígenas do relógio), Metamorfo: uma ficha fixa por graduação; Removível",
          graduacao_np=0, divisor_np=2, removivel=1, tags=["omnitrix"], livro="[Casa] Omnitrix"),

    # ======== Só para as Ameaças
    poder("propulsores", "Propulsores de ombro", "movimento", "blindados__propulsores",
          "Jatos nas costas ou nos ombros para voos curtos.", "Voo 3", graduacao=3, so_npc=True,
          tags=["movimento"], livro="Sotoraggian Mercenary: Shoulder Thrusters"),
]

gravar("powers.json", PODERES)

CATALOGO = json.loads((PASTA.parent.parent / "comum" / "poderes" / "perfis_de_poder.json").read_text(encoding="utf-8"))
PERFIL_DO_ID = {p["id"]: p["perfil"] for p in CATALOGO["poderes"]}
PERFIS = sorted({PERFIL_DO_ID[p["catalogo"]] for p in PODERES})


# ---------------------------------------------------------------- genero.json

TIERS = [
    {"tier": "D", "nome": "Novato", "np": 6, "pax": 30},
    {"tier": "C", "nome": "Local", "np": 8, "pax": 50},
    {"tier": "B", "nome": "Veterano", "np": 10, "pax": 100},
    {"tier": "A", "nome": "Elite", "np": 12, "pax": 150},
    {"tier": "S", "nome": "Cósmico", "np": 14, "pax": 250},
]

gravar("genero.json", {
    "id": "ben10",
    "nome": "Ben 10: Encanadores",
    "descricao": ("A nova geração dos Encanadores: recrutas alienígenas (e alguns humanos) que patrulham a galáxia "
                  "contra invasões, contrabandistas e tecnologia perigosa. Espécies, arquétipos e Aptidões "
                  "Evolutivas do playtest do Ben 10 Beyond RPG. Tier D = NP 6, C = 8, B = 10, A = 12, S = 14."),
    "perfis_de_poder": PERFIS,
    "configuracoes": {
        "rotulo_poderes": "Aptidões evolutivas",
        "rotulo_arquetipo": "Arquétipo",
        "rotulo_foco": "Estilo",
        "rotulo_raca": "Espécie",
        "equipamento": "pontos",
        "np_padrao_jogador": 6,
        "nps_jogador": [t["np"] for t in TIERS],
        "nps_disponiveis": [4, 6, 8, 10, 12, 14],
        "itens_basicos": ["distintivo"],
        "prioridades_gerais": [
            "defesa:Esquiva", "defesa:Aparar", "defesa:Fortitude", "defesa:Vontade",
            "pericia:Percepção", "pericia:Atletismo", "pericia:Intuição", "pericia:Persuasão",
            "vantagem:Rolamento Defensivo", "habilidade:Vig",
        ],
        "pericias_de_reserva": [
            "Percepção", "Atletismo", "Intuição", "Acrobacia", "Persuasão", "Investigação", "Tecnologia",
            "Veículos", "Tratamento", "Furtividade", ESP_TEC_ALIEN, ESP_XENOBIO, ESP_ASTRO,
        ],
    },
    "tiers": TIERS,
    "letalidade": {
        "padrao": "heroica",
        "ataques_letais": ("Quase nada é letal: os Encanadores derrotam, prendem e levam para a Zona Nula. Blasters "
                           "têm modo atordoar; só armas de vilões e desastres (implosões, núcleos de energia) "
                           "podem matar."),
        "cura_mortal": "Kits médicos de campo (Tratamento CD 15) estabilizam; a base dos Encanadores cura o resto.",
    },
})


# ---------------------------------------------------------------- player.json: espécies

def especie(id_, nome, descricao, nomes, habilidades=None, vantagens=None, pericias=None, poderes=None,
            essenciais=(), opcionais=(), complicacao=None, tamanho=None, caminhos="", livro="", extra=False):
    dados = {"id": id_, "nome": nome, "descricao": descricao + (f" Caminhos evolutivos: {caminhos}." if caminhos else ""),
             "nomes": nomes, "habilidades": habilidades or {}, "vantagens": vantagens or {},
             "pericias": pericias or {}, "poderes": poderes or [],
             "implantes": {"essenciais": list(essenciais), "opcionais": list(opcionais)},
             "fonte": EXTRA if extra else f"{CASA}: {livro}"}
    if complicacao:
        dados["complicacao"] = {"nome": complicacao[0], "detalhe": complicacao[1]}
    if tamanho:
        dados["tamanho"] = tamanho
    return dados


ESPECIES = [
    especie("humano", "Humano", "Gente comum da Terra, sem biologia especial: tudo vem do treino e da coragem. "
            "Versatilidade: os pontos que outras espécies gastam na biologia ficam livres para perícias e "
            "vantagens.", "humano", opcionais=["escudo_defletor", "invasao_de_sistemas", "drone_batedor"],
            complicacao=("Fraqueza", "Sem aprimoramentos: sem armadura natural nem resistência a energia, sofre em "
                                     "ambientes cósmicos e elementais sem o equipamento certo."),
            caminhos="Líder Tático, Adaptador Universal ou Vontade Inabalável (como vantagens: Liderança, Faz "
                     "Tudo, Destemido)",
            livro="Human (Omni-Tech Arsenal, Versatility, Unenhanced Vulnerability)"),
    especie("auguraviano", "Auguraviano", "Aves pensantes das florestas gigantes de Solumbra, afinadas com os "
            "ritmos do planeta: esporões que chutam como canhões, ouvidos que mapeiam prédios pelo eco e vozes "
            "que imitam qualquer som.", "auguraviano", habilidades={"Agi": 1}, pericias={"Acrobacia": 2},
            poderes=["r_salto", "r_mapa_sonoro"], essenciais=["garras"],
            opcionais=["pulso_acustico", "reflexos_felinos", "mimetismo_vocal", "voo_silencioso", "grande_salto"],
            complicacao=("Peculiaridade", "Fixação de cadência: uma finta errática ou um ruído irregular quebra seu "
                                          "ritmo, e ele hesita ou exagera."),
            caminhos="Golpeador de Esporão (garras), Raptor Noturno (penas silenciosas) ou Mímico Harmônico "
                     "(mimetismo vocal)",
            livro="Auguravian (Enhanced Agility, Hyper Leaping, Natural Weapons, Vocal Resonators)"),
    especie("galvan", "Galvan", "Pequeninos de Galvan Prime, os maiores gênios da galáxia. Cabem num bolso e "
            "entendem qualquer máquina.", "galvan", habilidades={"Int": 3, "Vig": -1}, vantagens={"Inventor": 1},
            pericias={"Tecnologia": 2, ESP_TEC_ALIEN: 2}, poderes=["r_microvisao"], tamanho="pequeno",
            essenciais=["interface_alienigena"], opcionais=["invasao_de_sistemas", "sentidos_agucados", "drone_batedor"],
            complicacao=("Fraqueza", "Fragilidade física: minúsculo, sofre mais com golpes contundentes e explosões."),
            caminhos="Ciberinfiltrador (invasão de sistemas), Arquiteto Mestre (Inventor) ou Microacrobata "
                     "(tamanho pequeno)",
            livro="Galvan (Enhanced Senses, Hyper-Cognition: Bigger Brain +3 Mente)"),
    especie("kineceleran", "Kineceleran", "Répteis azuis de Kinet com rodas naturais nos pés: entre os seres "
            "mais rápidos do universo, e o cérebro acompanha a velocidade.", "kineceleran",
            habilidades={"Agi": 2}, poderes=["r_correr_paredes", "r_correr_agua"], essenciais=["supervelocidade"],
            opcionais=["rapidez", "reflexos_felinos", "rajada_de_golpes", "corpo_resistente"],
            complicacao=("Fraqueza", "Sensibilidade ao frio: frio extremo ou adesivos travam as esferas dos pés, e "
                                     "ele fica lento e sem velocidade por um tempo."),
            caminhos="Acelerador Sônico, Golpeador Velocista (rajada de golpes) ou Deslizador de Superfície",
            livro="Kineceleran (Enhanced Agility, Enhanced Durability, Frictionless Acceleration)"),
    especie("necrofriggiano", "Necrofriggiano", "Fantasmas alados do planeta gelado Kylmyys: voam, atravessam "
            "paredes, sobrevivem no vácuo e congelam o que tocam. Parecem frios, mas vivem em comunidade.",
            "necrofriggiano", poderes=["r_asas", "r_criatura_espacial", "r_visao_termica"],
            essenciais=["sopro_congelante"], opcionais=["fase_molecular", "prisao_de_gelo", "ancorado"],
            complicacao=("Fraqueza", "Vulnerável a calor e luz solar: fogo e calor extremo causam o dobro do efeito."),
            caminhos="Mais Frio que o Frio, Fantasma Gelado ou Fantasma de Gelo",
            livro="Necrofriggian (Cryokinesis, Density Manipulation, Flight, Molecular Phasing)"),
    especie("pyronite", "Pyronite", "Seres de magma do planeta-estrela Pyros: o calor é sua vida e sua "
            "filosofia. Para eles, temperatura ambiente é um vazio frio e hostil.", "pyronite",
            poderes=["r_imune_fogo", "r_visao_termica"], essenciais=["jato_de_plasma"],
            opcionais=["voo_de_chamas", "couraca_flamejante", "autossustento"],
            complicacao=("Fraqueza", "Submersão apaga a chama: água ou espuma anti-incêndio o ferem e cortam os "
                                     "poderes de fogo por um tempo."),
            caminhos="Aviador Flamejante (voo de chamas), Armadura Derretida (couraça flamejante) ou Blaster Supernova",
            livro="Pyronite (Energy Blast, Flight, Pyrokinesis, Self-Sustenance)"),
    especie("tetramand", "Tetramand", "Guerreiros de quatro braços de Khoros, onde força é tudo. Socam quatro "
            "vezes antes de perguntar.", "tetramand", habilidades={"For": 2, "Vig": 1},
            poderes=["r_quatro_bracos", "r_salto"], essenciais=["golpe_brutal"],
            opcionais=["rajada_de_golpes", "onda_de_choque", "corpo_resistente", "arremesso"],
            complicacao=("Honra", "Orgulho de guerreiro: não recusa um desafio físico nem foge de uma briga."),
            caminhos="Gladiador de Quatro Braços (rajada de golpes), Campeão da Onda de Choque ou Lutador Titã",
            livro="Tetramand (Enhanced Durability, Hyper Leaping, Hyper-Musculature, Poly-Limb Musculature)"),
    # ---- espécies da série, fora do playtest [Casa]
    especie("petrosapiano", "Petrosapiano", "Gigantes de cristal vivo de Petropia: duros como diamante, "
            "disparam estilhaços e refletem raios de energia.", "alienigena", habilidades={"Vig": 1},
            poderes=["r_sentir_tremor"], essenciais=["estilhacos"],
            opcionais=["armadura_cristalina", "refletir_energia", "ancorado"],
            complicacao=("Fraqueza", "Ressonância: vibrações sônicas na frequência certa racham o corpo cristalino."),
            extra=True),
    especie("lepidopterrano", "Lepidopterrano", "Insetos alados de olhos em talos, de Lepidopterra: voam rápido "
            "e cospem gosma grudenta.", "alienigena", habilidades={"Agi": 1}, poderes=["r_asas"],
            essenciais=["gosma_adesiva"], opcionais=["cuspe_caustico", "sentidos_agucados", "respingo_venenoso"],
            complicacao=("Fraqueza", "Asas frágeis: asas molhadas ou grudadas o derrubam do céu."), extra=True),
    especie("metanosiano", "Metanosiano", "Plantas vivas de Methanos que soltam metano inflamável e controlam "
            "raízes e cipós.", "alienigena", poderes=["r_fotossintese"], essenciais=["vinhas"],
            opcionais=["chama_de_metano", "regeneracao", "nuvem_de_polen", "falar_com_plantas"],
            complicacao=("Fraqueza", "Herbicidas e frio intenso murcham o corpo vegetal."), extra=True),
    especie("arburiano", "Arburiano Pelarota", "Grandalhões de casca dura que se enrolam numa bola blindada e "
            "rolam como balas de canhão.", "alienigena", habilidades={"Vig": 2}, poderes=["r_carapaca"],
            essenciais=["investida_esferica"], opcionais=["rolar_em_esfera", "corpo_resistente", "ancorado"],
            complicacao=("Peculiaridade", "Desajeitado fora da esfera: rolando, para mal; a pé, é lento e tropeça."),
            extra=True),
    especie("anodita", "Anodita", "Seres de pura energia de Anodyne que manipulam a mana. Vivendo entre outras "
            "espécies, costumam usar uma forma de carne e osso.", "alienigena", habilidades={"Pre": 1, "Pro": 1},
            poderes=["r_sentir_vida"], essenciais=["explosao_de_mana"],
            opcionais=["voo_de_energia", "escudo_de_mana", "vinhas"],
            complicacao=("Segredo", "Forma de energia instável: emoções fortes rasgam o disfarce de carne e osso."),
            extra=True),
    especie("osmosiano", "Osmosiano", "Parecem humanos, mas absorvem a matéria que tocam e cobrem o corpo com ela.",
            "humano", habilidades={"For": 1}, essenciais=["absorver_materia"],
            opcionais=["golpe_brutal", "corpo_resistente"],
            complicacao=("Vício", "Fome de energia: absorver energia demais vicia e muda o comportamento."), extra=True),
    especie("appoplexiano", "Appoplexiano", "Felinos listrados de Appoplexia, lutadores de garras no pulso e "
            "pavio curtíssimo.", "alienigena", habilidades={"For": 2, "Lut": 1}, vantagens={"Ataque Imprudente": 1},
            essenciais=["garras"], opcionais=["golpe_brutal", "corpo_resistente", "grande_salto"],
            complicacao=("Irritação", "Fúria constante: grita, ameaça e ataca quem o contraria."), extra=True),
]


# ---------------------------------------------------------------- player.json: arquétipos

def foco(id_, nome, descricao, vantagens=(), prioridades=(), armas=(), itens=(), implantes=(), opcionais=(),
         falhas=(), livro="", formas_preferidas=()):
    dados = {"id": id_, "nome": nome, "descricao": descricao, "vantagens": list(vantagens),
             "prioridades": list(prioridades), "armas": list(armas), "itens": list(itens)}
    if implantes:
        dados["implantes"] = list(implantes)
    if opcionais:
        dados["implantes_opcionais"] = list(opcionais)
    if falhas:
        dados["falhas"] = list(falhas)
    if formas_preferidas:
        dados["formas_preferidas"] = list(formas_preferidas)
    if livro:
        dados["fonte"] = f"{LIVRO}: {livro}"
    return dados


def arquetipo(id_, nome, conceito, vant_ess, vant_opc, prioridades, armas, itens, motivacoes, complicacoes, focos,
              reserva, implantes=None, livro=""):
    return {"id": id_, "nome": nome, "conceito": conceito, "vantagens_essenciais": vant_ess,
            "vantagens_opcionais": vant_opc, "prioridades": prioridades, "armas": armas, "itens": itens,
            "implantes": implantes or {"essenciais": [], "opcionais": []},
            "sugestoes": {"motivacoes": motivacoes, "complicacoes": complicacoes}, "focos": focos,
            "habilidades_de_reserva": reserva, "fonte": f"{LIVRO}, Hero Archetypes: {livro}" if livro else CASA}


def fixa(nome, detalhe):
    return {"nome": nome, "detalhe": detalhe, "fixa": True}


ARQUETIPOS = [
    arquetipo(
        "brigao", "Brigão",
        "Resolve de perto, com os punhos. Não precisa ser o maior da sala, só o mais disposto a dar o primeiro soco.",
        ["Ataque Poderoso"],
        ["Agarrar Aprimorado", "Duro de Matar", "Destemido", "Quebrar Aprimorado", "Ataque Imprudente",
         "Imobilizar Aprimorado"],
        ["habilidade:For", "habilidade:Lut", f"pericia:{CC_DESARMADO}", "habilidade:Vig", "defesa:Aparar",
         "defesa:Fortitude", "pericia:Intimidação", "pericia:Atletismo", "defesa:Esquiva"],
        {"principais": ["soqueiras_tetramand"], "secundarias": ["blaster"]},
        {"essenciais": ["traje_encanador"], "opcionais": ["algemas_de_energia", "kit_primeiros_socorros"]},
        ["Adrenalina", "Reconhecimento", "Fazer o Bem", "Honra"],
        [fixa("Pavio curto", "Gosta de uma briga um pouco demais: quando erra um golpe num lugar frágil ou cheio, "
                             "o cenário paga o preço."),
         {"nome": "Rivalidade", "detalhe": "Um campeão de arena quer a revanche."},
         {"nome": "Reputação", "detalhe": "Conhecido pela conta de reparos que deixa em cada missão."}],
        [
            foco("agarrador", "Agarrador", "Prende o oponente num aperto esmagador (Clustered Clasp).",
                 ["Agarrar Aprimorado", "Agarrar Rápido"], ["pericia:Atletismo", "habilidade:For"],
                 livro="Clustered Clasp"),
            foco("demolidor", "Demolidor", "\"É hora de socar!\": atravessa barreiras, blindagem e paredes.",
                 ["Quebrar Aprimorado"], ["habilidade:For"], implantes=["golpe_demolidor"],
                 livro="\"It's Punching Time!\""),
            foco("imparavel", "Imparável", "A dor só faz bater mais forte; quando fica com raiva, nada o segura.",
                 ["Duro de Matar", "De Pé"], ["defesa:Fortitude", "defesa:Vontade"],
                 livro="Humungousaur Logic e \"I'm So Angry Right Now!\""),
        ],
        ["For", "Lut", "Vig", "Agi", "Des", "Pro"], livro="The Brawler",
    ),
    arquetipo(
        "fora_da_lei", "Fora da Lei",
        "Conhece mercados negros, contrabandistas, tecnologia ilegal e muita gente que não se apresenta aos pais.",
        ["Contatos"],
        ["Esconder-se à Plena Vista", "Finta Ágil", "Saque Rápido", "Tontear", "Evasão", "Bem Informado"],
        ["pericia:Enganação", "habilidade:Agi", "pericia:Furtividade", "pericia:Prestidigitação",
         f"pericia:{CD_BLASTER}", "habilidade:Des", "defesa:Esquiva", "pericia:Intuição", f"pericia:{ESP_SUBMUNDO}"],
        {"principais": ["blaster"], "secundarias": ["lamina_de_energia"]},
        {"essenciais": ["mascara_id"], "opcionais": ["holovisor", "kit_ferramentas", "relogio_cronossalto"]},
        ["Cobiça", "Adrenalina", "Redenção", "Responsabilidade"],
        [fixa("Má reputação", "O passado sombrio o segue: autoridades e magistrados dos Encanadores desconfiam dele."),
         {"nome": "Inimigo", "detalhe": "Um antigo sócio quer cobrar uma dívida."},
         {"nome": "Segredo", "detalhe": "Ainda tem mandados de prisão em aberto em outros setores."}],
        [
            foco("cacador_de_recompensas", "Caçador de recompensas",
                 "Pega quem tenta fugir e não perdoa um alvo caído (Bounty Hunter Reflex, Cheap Shot).",
                 ["Mira Aprimorada", "Rastrear"], [f"pericia:{CD_BLASTER}", "pericia:Investigação"],
                 armas=["carabina_de_plasma"], livro="Bounty Hunter Reflex e Cheap Shot"),
            foco("escapista", "Escapista", "Sai de algemas, agarrões e armadilhas (Slip the Plumber Cuffs).",
                 ["Evasão"], ["pericia:Prestidigitação", "pericia:Acrobacia"], implantes=["escapista"],
                 livro="Slip the Plumber Cuffs"),
            foco("contrabandista", "Contrabandista de Undertown",
                 "Acha armas, peças contrabandeadas e médicos clandestinos em qualquer porto (Undertown Connections).",
                 ["Bem Relacionado"], ["pericia:Persuasão", f"pericia:{ESP_SUBMUNDO}", "pericia:Veículos"],
                 itens=["holovisor"], livro="Undertown Connections"),
        ],
        ["Agi", "Des", "Pre", "Pro", "Int", "Lut"], livro="The Outlaw",
    ),
    arquetipo(
        "prodigio", "Prodígio",
        "Talento natural, inspiração súbita e aqueles momentos impossíveis em que alguém precisa virar herói.",
        ["Sorte"],
        ["Sorte de Principiante", "Esforço Supremo", "Tomar a Iniciativa", "Faz Tudo", "Inspirar",
         "Trabalho em Equipe"],
        ["habilidade:Agi", "habilidade:Pre", "pericia:Acrobacia", "defesa:Esquiva", "habilidade:Des",
         f"pericia:{CD_BLASTER}", "pericia:Atletismo", "defesa:Vontade", "pericia:Intuição"],
        {"principais": ["blaster"], "secundarias": ["lamina_de_energia"]},
        {"essenciais": [], "opcionais": ["relogio_cronossalto", "carretel_de_arpeu", "botas_magneticas"]},
        ["Adrenalina", "Reconhecimento", "Fazer o Bem", "Aceitação"],
        [fixa("Excesso de confiança", "Talentoso e cabeça-dura: tenta o impossível sem esperar ajuda nem plano."),
         {"nome": "Relacionamento", "detalhe": "A família ainda acha que ele está num acampamento de ciências."},
         {"nome": "Rivalidade", "detalhe": "Outro recruta prodígio quer provar que é melhor."}],
        [
            foco("heroi_nato", "Herói nato", "Quando falha, o instinto assume e o poder passa do limite "
                 "(Going Hero!, Accidental Masterpiece).", ["Sorte de Principiante"], ["habilidade:Pre"],
                 livro="Going Hero! e Accidental Masterpiece"),
            foco("incansavel", "Incansável", "Um gole de vitamina e está de pé de novo (Smoothie-Fueled Adrenaline).",
                 ["Duro de Matar", "De Pé"], ["defesa:Fortitude", "habilidade:Vig"],
                 livro="Smoothie-Fueled Adrenaline"),
            foco("experimentador", "Experimentador", "\"O que esse botão faz?!\": o experimento maluco abre uma "
                 "chance para um colega.", ["Trabalho em Equipe", "Faz Tudo"], ["pericia:Tecnologia"],
                 livro="What Does This Button Do?!"),
        ],
        ["Agi", "Pre", "Des", "Lut", "Pro", "Vig"], livro="The Prodigy",
    ),
    arquetipo(
        "protetor", "Protetor",
        "O primeiro instinto é se pôr entre o perigo e quem não aguenta. Um Galvan minúsculo pode ser um ótimo Protetor.",
        ["Interpor-se"],
        ["Rolamento Defensivo", "Destemido", "Inspirar", "Liderança", "Duro de Matar", "Defesa Aprimorada"],
        ["defesa:Aparar", "defesa:Esquiva", "habilidade:Vig", "defesa:Fortitude", "defesa:Vontade",
         "habilidade:Lut", "pericia:Tratamento", "pericia:Atletismo", "pericia:Persuasão"],
        {"principais": ["blaster"], "secundarias": ["protoferramenta"]},
        {"essenciais": ["traje_encanador", "kit_primeiros_socorros"], "opcionais": ["algemas_de_energia"]},
        ["Fazer o Bem", "Responsabilidade", "Justiça", "Proteger os Inocentes"],
        [fixa("Código de proteção", "Civis primeiro, depois os colegas em perigo, e só então o vilão."),
         {"nome": "Relacionamento", "detalhe": "Um irmão mais novo que vive se metendo em encrenca."},
         {"nome": "Responsabilidade", "detalhe": "Treina os cadetes da base nas horas vagas."}],
        [
            foco("guarda_costas", "Guarda-costas", "\"Vai ter que passar por mim!\": pula na frente do golpe.",
                 ["Rolamento Defensivo", "Defesa Aprimorada"], ["defesa:Aparar", "habilidade:Vig"],
                 livro="\"You'll Have to Get Through Me!\""),
            foco("baluarte", "Baluarte", "A postura firme acalma o esquadrão e levanta quem caiu "
                 "(Inspiring Bastion, I Got Your Back!).", ["Inspirar", "Liderança"], ["habilidade:Pre"],
                 livro="Inspiring Bastion e I Got Your Back!"),
            foco("socorrista", "Socorrista", "Brilha quando há vidas em jogo (Civilians First).",
                 ["Esforço Extraordinário"], ["pericia:Tratamento", "pericia:Atletismo", f"pericia:{ESP_XENOBIO}"],
                 itens=["kit_primeiros_socorros"], livro="Civilians First"),
        ],
        ["Vig", "Lut", "Agi", "Pre", "Pro", "For"], implantes={"essenciais": [], "opcionais": ["escudo_defletor"]},
        livro="The Protector",
    ),
    arquetipo(
        "tecnocerebro", "Tecnocérebro",
        "Uns derrubam portas; você descobre como abri-las, reprogramá-las ou transformá-las numa torre de laser.",
        ["Inventor"],
        ["Bem Informado", "Memória Eidética", "Ferramentas Aprimoradas", "Maestria em Perícia", "Avaliação",
         "Faz Tudo"],
        ["habilidade:Int", "pericia:Tecnologia", f"pericia:{ESP_TEC_ALIEN}", "pericia:Investigação",
         "habilidade:Des", f"pericia:{CD_BLASTER}", "pericia:Percepção", "defesa:Vontade", "defesa:Esquiva"],
        {"principais": ["blaster"], "secundarias": ["carabina_de_plasma"]},
        {"essenciais": ["kit_ferramentas"], "opcionais": ["holovisor", "bolsa_de_utilidades", "macarico_planchakule",
                                                           "visor_scanner"]},
        ["Conhecimento", "Reconhecimento", "Fazer o Bem", "Curiosidade"],
        [fixa("Pensa demais", "Calcula dezessete jeitos de tudo dar errado enquanto os outros já estão correndo "
                              "(Iniciativa ruim)."),
         {"nome": "Rivalidade", "detalhe": "Um ex-professor da Academia Galvânica que nunca o levou a sério."},
         {"nome": "Obsessão", "detalhe": "Não resiste a desmontar tecnologia alienígena desconhecida."}],
        [
            foco("inventor", "Inventor", "Transforma sucata numa engenhoca de uma carga (Jury-Rigged Invention).",
                 ["Ferramentas Aprimoradas"], ["pericia:Tecnologia"], itens=["bolsa_de_utilidades"],
                 livro="Jury-Rigged Invention e Have You Tried Turning It Off and On Again?"),
            foco("hacker", "Hacker", "Assume o controle de drones e torretas (Override).", [],
                 ["pericia:Tecnologia", "pericia:Furtividade"], implantes=["invasao_de_sistemas"], livro="Override"),
            foco("artilheiro", "Artilheiro Galvânico", "Usa a matemática para mirar armas pesadas "
                 "(Galvan Science, Bro!).", ["Ataque Acurado", "Mira Aprimorada"], [f"pericia:{CD_BLASTER}"],
                 armas=["carabina_de_plasma"], livro="Galvan Science, Bro!"),
        ],
        ["Int", "Des", "Pro", "Agi", "Pre", "Vig"],
        implantes={"essenciais": [], "opcionais": ["drone_batedor", "invasao_de_sistemas", "escudo_defletor"]},
        livro="The Techno-Brain",
    ),
    arquetipo(
        "portador_do_omnitrix", "Portador do Omnitrix",
        "[Casa] Achou (ou recebeu) um relógio alienígena que transforma o DNA: vira um alienígena diferente para "
        "cada problema, mas só um de cada vez e por pouco tempo.",
        ["Sorte"],
        ["Sorte de Principiante", "Destemido", "Tomar a Iniciativa", "Esforço Supremo", "Faz Tudo"],
        ["habilidade:Agi", "habilidade:Lut", f"pericia:{CD_RAJADA}", f"pericia:{CC_DESARMADO}", "defesa:Esquiva",
         "defesa:Aparar", "defesa:Vontade", "pericia:Acrobacia", "pericia:Intuição"],
        {"principais": ["blaster"], "secundarias": []},
        {"essenciais": [], "opcionais": ["kit_primeiros_socorros", "relogio_cronossalto"]},
        ["Fazer o Bem", "Adrenalina", "Reconhecimento", "Responsabilidade"],
        [fixa("Relógio cobiçado", "Metade dos vilões da galáxia quer o Omnitrix, e não liga para o braço que o usa."),
         fixa("Recarga do Omnitrix", "Perda de poder: a forma dura 10 rodadas e o relógio recarrega por outras 10. "
                                     "O mestre pode ativar a complicação para apagar o relógio antes (ou sair o alien "
                                     "errado), e o jogador ganha o ponto heroico."),
         {"nome": "Relacionamento", "detalhe": "Um primo ou uma prima que vive dizendo o que ele faz de errado."},
         {"nome": "Excesso de confiança", "detalhe": "Aperta o relógio antes de pensar, e às vezes sai a forma errada."}],
        [
            foco("heroi_impulsivo", "Herói impulsivo", "Prefere as formas de briga: fogo, quatro braços e velocidade.",
                 [], ["habilidade:Lut", "habilidade:For"], formas_preferidas=["pyronite", "tetramand", "kineceleran"]),
            foco("estrategista", "Estrategista", "Escolhe a forma certa para o problema: gênio, cristal ou fantasma.",
                 ["Bem Informado"], ["habilidade:Int", "pericia:Investigação"],
                 formas_preferidas=["galvan", "petrosapiano", "necrofriggiano"]),
        ],
        ["Agi", "Lut", "Pre", "Des", "Vig", "Pro"],
        implantes={"essenciais": ["omnitrix"], "opcionais": []},
    ),
]

# [Casa] As formas do Omnitrix: cada espécie tem uma ficha fixa, com NP, arquétipo e estilo fixos. Quatro Braços
# é sempre o mesmo Tetramand, seja quem for o portador. Quem limita o NP do alien é o modelo do relógio, não o
# NP do portador: um humano comum de NP 6 pode virar um Tetramand de NP 6 ou um Kineceleran de NP 8. Isso passa
# da regra do Metamorfo (a forma não teria mais PP que o personagem), e por isso cada alien custa metade do NP
# dele em PP, e não 1 PP. Nada é herdado do portador: nem a mente, nem o temperamento.
FORMAS_DO_OMNITRIX = {
    #  espécie          arquétipo        estilo                    NP
    "pyronite":       ("prodigio",     "heroi_nato",              6),
    "tetramand":      ("brigao",       "demolidor",               6),
    "galvan":         ("tecnocerebro", "inventor",                6),
    "kineceleran":    ("prodigio",     "incansavel",              8),
    "petrosapiano":   ("protetor",     "baluarte",                8),
    "lepidopterrano": ("fora_da_lei",  "cacador_de_recompensas",  8),
    "necrofriggiano": ("fora_da_lei",  "escapista",               10),
    "metanosiano":    ("prodigio",     "incansavel",              10),
    "auguraviano":    ("protetor",     "socorrista",              10),
    "arburiano":      ("brigao",       "imparavel",               12),
    "osmosiano":      ("brigao",       "agarrador",               12),
    "anodita":        ("prodigio",     "experimentador",          12),
    "appoplexiano":   ("brigao",       "imparavel",               14),
}
# Os modelos do relógio (a variante dos estilos do portador): até que NP de alien cada um aguenta e quanto o
# upgrade custa em PP, somado ao Omnitrix. Um modelo ganho na história (Azmuth trouxe um novo) pode vir de graça,
# a critério do mestre.
MODELOS_DO_OMNITRIX = [
    ("prototipo", "Protótipo", 8, 0, "Primeira versão: aguenta aliens até NP 8."),
    ("omnitrix", "Omnitrix", 10, 2, "O relógio completo: aguenta aliens até NP 10 (+2 PP)."),
    ("evoluido", "Omnitrix evoluído", 12, 4, "Recalibrado por um Galvan: aguenta aliens até NP 12 (+4 PP)."),
    ("supremo", "Modelo supremo", 14, 6, "A versão mais avançada: aguenta aliens até NP 14 (+6 PP)."),
]
ARQUETIPOS[-1]["formas"] = {
    "poder": "omnitrix",
    "custo_base": 10,                                       # Morfar 2
    "modelos": {id_: {"nome": nome, "np_maximo": np_max, "custo": custo}
                for id_, nome, np_max, custo, _ in MODELOS_DO_OMNITRIX},
    "por_raca": {raca: {"arquetipo": arq, "foco": foco_id, "np": np}
                 for raca, (arq, foco_id, np) in FORMAS_DO_OMNITRIX.items()},
}
for _foco in ARQUETIPOS[-1]["focos"]:
    _foco["rotulo_variante"] = "Modelo do relógio"
    _foco["variantes"] = [{"id": id_, "nome": nome, "descricao": descricao}
                          for id_, nome, _, _, descricao in MODELOS_DO_OMNITRIX]

gravar("player.json", {
    "_fonte": (f"Arquétipos, espécies, Aptidões Evolutivas, perícias, traços e equipamento do {LIVRO}, convertidos "
               "para M&M 3e [Casa]. Equipamento pago com a vantagem Equipamento (o livro paga com PAX)."),
    "riqueza": [
        {"id": "encanador", "nome": "Recruta dos Encanadores", "riqueza": 0, "dinheiro": 0, "beneficio": 0,
         "ajuste_de_pontos": 0,
         "descricao": "O equipamento vem do arsenal dos Encanadores, pago com a vantagem Equipamento."},
    ],
    "racas": ESPECIES,
    "arquetipos": ARQUETIPOS,
})


# ---------------------------------------------------------------- archetypes.json (Ameaças) e modules.json

CUSTO_DO_ITEM = {i["id"]: i["custo"] for i in EQUIPAMENTOS}


def faixa(np, nome, observacao, habilidades, defesas, pericias, vantagens, equipamento, poderes=None, livro=""):
    pontos = sum(CUSTO_DO_ITEM[i] for i in equipamento)
    vantagens = {**vantagens, "Equipamento": math.ceil(pontos / 5)} if pontos else dict(vantagens)
    ficha = {"habilidades": habilidades, "defesas_compradas": defesas, "pericias": pericias, "vantagens": vantagens,
             "equipamento": equipamento, "ataque_desarmado": True}
    if poderes:
        ficha["poderes"] = {p: {"do_genero": p} for p in poderes}
    return {"np": np, "nome": nome, "fonte": f"{CASA}: {livro}" if livro else CASA, "status_dados": "ilustrativo",
            "observacao": observacao, "ficha": ficha}


def H(For, Vig, Agi, Des, Lut, Int, Pro, Pre):
    return {"For": For, "Vig": Vig, "Agi": Agi, "Des": Des, "Lut": Lut, "Int": Int, "Pro": Pro, "Pre": Pre}


AMEACAS = [
    {
        "id": "capanga", "nome": "Capanga alienígena (Minion)", "nomes": "designacao", "capanga": True,
        "np_maximo": 10,
        "descricao": "Bucha de canhão que ataca em ondas e cai com um golpe: soldados Incurseanos, biodróides, "
                     "escudeiros de cavaleiros fanáticos.",
        "prioridades": [f"pericia:{CD_BLASTER}", "defesa:Esquiva", "habilidade:Des", "defesa:Fortitude",
                        "pericia:Percepção", "pericia:Intimidação", "defesa:Aparar", "habilidade:Vig"],
        "faixas": [
            faixa(4, "Soldado de infantaria", "Blaster e armadura; ataca em grupo.", H(2, 2, 1, 2, 2, 0, 1, 0),
                  {"Esquiva": 2, "Fortitude": 1, "Vontade": 1}, {CD_BLASTER: 2, "Percepção": 2, "Intimidação": 2},
                  {"Trabalho em Equipe": 1}, ["blaster", "armadura_de_combate"], livro="Threat Archetype: Minion"),
            faixa(6, "Biodróide de assalto", "Dróide de combate com carabina de plasma.", H(4, 4, 1, 3, 3, 0, 1, 0),
                  {"Esquiva": 2, "Fortitude": 2, "Vontade": 4}, {CD_BLASTER: 4, "Percepção": 2},
                  {"Trabalho em Equipe": 1}, ["carabina_de_plasma", "armadura_de_combate"],
                  livro="Threat Archetype: Minion"),
        ],
    },
    {
        "id": "brutamontes", "nome": "Brutamontes (Brute)", "nomes": "alienigena", "capanga": False, "np_maximo": 14,
        "descricao": "Força física pura: resolve tudo batendo muito forte. Mercenários de quatro braços, mechas "
                     "selvagens, lutadores de arena.",
        "prioridades": [f"pericia:{CC_DESARMADO}", "habilidade:For", "defesa:Fortitude", "habilidade:Lut",
                        "defesa:Aparar", "pericia:Intimidação", "habilidade:Vig", "pericia:Atletismo"],
        "faixas": [
            faixa(6, "Mercenário brutamontes", "O primeiro golpe corpo a corpo do turno vem com tudo (Pancada certeira + Ataque Poderoso).",
                  H(5, 5, 0, 1, 4, 0, 1, 1), {"Esquiva": 2, "Aparar": 1, "Fortitude": 2, "Vontade": 2},
                  {CC_DESARMADO: 1, "Intimidação": 6, "Atletismo": 4}, {"Ataque Poderoso": 1, "Duro de Matar": 1},
                  ["soqueiras_tetramand"], livro="Threat Archetype: Brute (Relentless Force)"),
            faixa(10, "Brutamontes de elite", "Campeão de arena com armadura e soqueiras de impacto.",
                  H(9, 8, 1, 1, 5, 0, 2, 1), {"Esquiva": 3, "Aparar": 2, "Fortitude": 2, "Vontade": 4},
                  {CC_DESARMADO: 4, "Intimidação": 8, "Atletismo": 6},
                  {"Ataque Poderoso": 1, "Duro de Matar": 1, "Imobilizar Aprimorado": 1},
                  ["soqueiras_tetramand", "armadura_de_combate"], livro="Threat Archetype: Brute"),
        ],
    },
    {
        "id": "general", "nome": "General (comandante)", "nomes": "alienigena", "capanga": False, "np_maximo": 14,
        "descricao": "Comanda a batalha e reergue os aliados: imperadores sapos, comandantes de frota, "
                     "mercenários de elite.",
        "prioridades": [f"pericia:{CD_BLASTER}", f"pericia:{ESP_TATICAS}", "pericia:Intimidação", "defesa:Vontade",
                        "habilidade:Des", "defesa:Esquiva", "pericia:Percepção", "habilidade:Pre"],
        "faixas": [
            faixa(6, "Mercenário de elite", "O Mercenário Sotoraggiano do playtest: carabina, propulsores e "
                  "sinalizador UV. Move um aliado por turno (Liderança).",
                  H(2, 2, 2, 3, 2, 1, 1, 1), {"Esquiva": 3, "Aparar": 2, "Fortitude": 2, "Vontade": 3},
                  {CD_BLASTER: 4, "Intimidação": 4, "Percepção": 4, ESP_TATICAS: 4},
                  {"Liderança": 1, "Trabalho em Equipe": 1},
                  ["carabina_de_plasma", "armadura_de_combate", "sinalizador_uv"], poderes=["propulsores"],
                  livro="Sotoraggian Mercenary (Tier D Threat, General)"),
            faixa(10, "Comandante de frota", "Dá ordens do alto e levanta os aliados caídos uma vez por episódio.",
                  H(2, 4, 2, 4, 4, 3, 3, 4), {"Esquiva": 5, "Aparar": 3, "Fortitude": 4, "Vontade": 5},
                  {CD_BLASTER: 6, "Intimidação": 8, "Persuasão": 6, "Percepção": 6, ESP_TATICAS: 8},
                  {"Liderança": 1, "Inspirar": 1, "Trabalho em Equipe": 1},
                  ["carabina_de_plasma", "armadura_de_combate"], poderes=["propulsores"],
                  livro="Threat Archetype: General"),
        ],
    },
    {
        "id": "cacador", "nome": "Caçador de recompensas", "nomes": "alienigena", "capanga": False, "np_maximo": 14,
        "descricao": "Profissional frio, com propulsores, algemas e um contrato com o seu nome.",
        "prioridades": [f"pericia:{CD_BLASTER}", "defesa:Esquiva", "pericia:Investigação", "pericia:Percepção",
                        "defesa:Fortitude", "habilidade:Des", "pericia:Furtividade", "habilidade:Agi"],
        "faixas": [
            faixa(8, "Caçador de recompensas", "Rastreia o alvo, prende com algemas de luz sólida e some.",
                  H(3, 4, 3, 4, 4, 2, 3, 1), {"Esquiva": 4, "Aparar": 2, "Fortitude": 2, "Vontade": 3},
                  {CD_BLASTER: 6, "Investigação": 6, "Percepção": 6, "Furtividade": 4, "Intimidação": 4},
                  {"Rastrear": 1, "Mira Aprimorada": 1},
                  ["carabina_de_plasma", "armadura_de_combate", "algemas_de_energia"], poderes=["propulsores"]),
        ],
    },
]

gravar("archetypes.json", AMEACAS)

TODAS = [a["id"] for a in AMEACAS]


def modulo(id_, nome, epiteto, descricao, tatica, tags, estilos, arquetipos, adiciona, papel="ambos"):
    return {"id": id_, "nome": nome, "epiteto": epiteto, "descricao": descricao, "tatica": tatica, "tags": tags,
            "estilos": estilos, "arquetipos": arquetipos, "papel": papel, "status_dados": "ilustrativo",
            "fonte": CASA, "adiciona": adiciona}


gravar("modules.json", [
    modulo("atirador", "Atirador", "o Atirador", "Mira com calma e não erra.",
           "Fica atrás de cobertura e escolhe o alvo mais perigoso.", ["combate"], ["combate", "tematico"],
           ["capanga", "general", "cacador"], {"vantagens": {"Ataque Acurado": 1, "Mira Aprimorada": 1}}),
    modulo("brigador", "Brigador", "o Brigador", "Grande, forte e teimoso.", "Avança direto e agarra quem estiver perto.",
           ["combate"], ["combate", "tematico"], ["brutamontes", "cacador"],
           {"vantagens": {"Agarrar Aprimorado": 1, "Duro de Matar": 1}}),
    modulo("tecnico", "Técnico", "o Técnico", "Conserta, sabota e invade sistemas.",
           "Desliga as portas e as câmeras antes do tiroteio.", ["tecnologia"], ["utilidade", "tematico"], TODAS,
           {"pericias": {"Tecnologia": 4, ESP_TEC_ALIEN: 2}}),
    modulo("lider_nato", "Líder nato", "o Comandante", "Os outros o seguem.", "Dá ordens e mantém o grupo junto.",
           ["social"], ["utilidade", "tematico"], ["general", "cacador", "brutamontes"],
           {"vantagens": {"Liderança": 1, "Inspirar": 1}}, papel="principal"),
    modulo("couracado", "Couraçado", "o Couraçado", "Pele grossa, placas ou um corpo denso demais.",
           "Aguenta os primeiros golpes sem recuar.", ["defesa"], ["combate", "tematico"], TODAS,
           {"poderes": {"corpo_resistente": {"do_genero": "corpo_resistente"}}}),
    modulo("piroquinetico", "Piroquinético", "o Incandescente", "Um alienígena de fogo vivo.",
           "Incendeia a cobertura dos heróis e ataca de longe.", ["combate", "fogo"], ["combate", "tematico"],
           ["brutamontes", "general", "cacador"], {"poderes": {"jato_de_plasma": {"do_genero": "jato_de_plasma"}}}),
])


# ---------------------------------------------------------------- names.json

gravar("names.json", {
    "humano": {
        "nomes": ["Jax", "Mara", "Dev", "Lucy", "Theo", "Nina", "Rafa", "Kai", "Bia", "Owen", "Zoe", "Leo", "Iris",
                  "Caio", "Hana", "Max", "Tess", "Duda", "Sam", "Ravi"],
        "sobrenomes": ["Mercer", "Oliveira", "Park", "Nakamura", "Reyes", "Costa", "Walsh", "Okafor", "Brandt",
                       "Moreau", "Silva", "Kowalski", "Haddad", "Lima"],
        "apelidos": ["Remendo", "Faísca", "Tampinha", "Radar", "Bússola", "Turbo"]},
    "auguraviano": {"nomes": ["Kirrah", "Tavo", "Sunn", "Ekkar", "Lyrae", "Prask", "Oriel", "Fenn", "Caw-Dahl", "Merro"],
                    "sobrenomes": ["do Galho Alto", "da Canção de Rael", "da Sombra de Dohm", "de Umbryss"]},
    "galvan": {"nomes": ["Tikk", "Azzo", "Prim", "Veck", "Ollo", "Quib", "Zinn", "Mebb", "Kirro", "Plix"],
               "sobrenomes": ["Voll", "Azmet", "Quorr", "Tinnet", "Pelk", "Zibbo"]},
    "kineceleran": {"nomes": ["Zyp", "Vrrk", "Tazz", "Kix", "Zoom-Ta", "Rhee", "Vex", "Skee"],
                    "sobrenomes": ["Fexx", "Rasko", "Vroo", "Tikka", "Zell"]},
    "necrofriggiano": {"nomes": ["Vesphr", "Ylkka", "Saarn", "Hrimo", "Talvi", "Kuura", "Routa"],
                       "sobrenomes": ["Rymgraev", "Halla", "Jäätyn", "Pakkan"]},
    "pyronite": {"nomes": ["Ignar", "Sola", "Kael", "Embra", "Pyrr", "Calda", "Fuma", "Tisk"],
                 "sobrenomes": ["de Pyros", "do Núcleo", "da Chama Funda", "da Coroa Solar"]},
    "tetramand": {"nomes": ["Braxxa", "Korrg", "Thraa", "Moxxa", "Garrak", "Ulla", "Drenn", "Sarra"],
                  "sobrenomes": ["Korr", "Vakk", "Thol", "Grenn", "Mazz"]},
    "alienigena": {"nomes": ["Zorbak", "Quella", "Ixx", "Brennus", "Ulthar", "Sesh", "Volka", "Krett", "Mirr",
                             "Thal", "Orrin", "Pask", "Yvva", "Drogg", "Nebb"],
                   "sobrenomes": ["de Petropia", "de Methanos", "de Lepidopterra", "de Arburia", "de Appoplexia",
                                  "de Anodyne", "de Undertown"]},
    "designacao": {"nomes": ["Unidade", "Soldado", "Escudeiro", "Recruta", "Drone", "Sentinela"],
                   "sobrenomes": ["KX-7", "Delta-3", "B-12", "Sigma-9", "Rho-4", "Z-21"]},
})


# ---------------------------------------------------------------- complications.json

gravar("complications.json", {
    "_fonte": "Livro básico, cap. 2 (complicações), com exemplos do Ben 10 e as Falhas/Códigos dos arquétipos do playtest",
    "motivacoes": [
        {"nome": "Fazer o Bem", "exemplo": "Ajudar quem precisa, em qualquer planeta."},
        {"nome": "Responsabilidade", "exemplo": "Com grandes poderes... você sabe o resto."},
        {"nome": "Adrenalina", "exemplo": "Nada se compara a uma perseguição em hipervelocidade."},
        {"nome": "Reconhecimento", "exemplo": "Quer ser um herói tão famoso quanto Ben Tennyson."},
        {"nome": "Justiça", "exemplo": "Levar os criminosos da galáxia para a Zona Nula."},
        {"nome": "Cobiça", "exemplo": "A recompensa dos Encanadores paga bem, e o mercado negro paga melhor."},
        {"nome": "Conhecimento", "exemplo": "O universo é o maior laboratório que existe."},
        {"nome": "Curiosidade", "exemplo": "Cada planeta novo esconde um mistério."},
        {"nome": "Honra", "exemplo": "Provar o valor do seu clã ou da sua casa guerreira."},
        {"nome": "Redenção", "exemplo": "Pagar pelos erros do passado com serviço comunitário... galáctico."},
        {"nome": "Aceitação", "exemplo": "Mostrar que a sua espécie não é o que dizem dela."},
        {"nome": "Proteger os Inocentes", "exemplo": "Ninguém fica para trás."},
    ],
    "complicacoes": [
        # Falhas e Códigos dos arquétipos do playtest
        {"nome": "Pavio curto", "exemplo": "Ama uma briga um pouco demais; o cenário paga a conta (Brawler: Short Fuse)."},
        {"nome": "Má reputação", "exemplo": "Autoridades e magistrados desconfiam do seu passado (Outlaw: Bad Reputation)."},
        {"nome": "Excesso de confiança", "exemplo": "Tenta o impossível sem plano (Prodigy: Overconfident Risk-Taker)."},
        {"nome": "Código de proteção", "exemplo": "Civis primeiro, sempre (Protector: Code of Protection)."},
        {"nome": "Pensa demais", "exemplo": "Ainda está calculando quando todo mundo já correu (Techno-Brain: Overthinking)."},
        {"nome": "Relógio cobiçado", "exemplo": "Todo vilão quer o Omnitrix."},
        {"nome": "Recarga do Omnitrix", "exemplo": "O relógio apaga antes das 10 rodadas, no pior momento, e o herói volta à forma humana."},
        # Gerais do livro básico
        {"nome": "Fraqueza", "exemplo": "A biologia da espécie tem um ponto fraco (a Complicação da espécie no playtest)."},
        {"nome": "Peculiaridade", "exemplo": "Um hábito ou instinto da espécie que atrapalha na hora errada."},
        {"nome": "Inimigo", "exemplo": "Um senhor da guerra alienígena jurou vingança."},
        {"nome": "Rivalidade", "exemplo": "Outro recruta quer ser o melhor do esquadrão."},
        {"nome": "Relacionamento", "exemplo": "A família na Terra não sabe o que você faz."},
        {"nome": "Responsabilidade", "exemplo": "Cuida de um cadete, de um bichinho alienígena ou da base."},
        {"nome": "Segredo", "exemplo": "Esconde a verdadeira espécie atrás de uma máscara de identidade."},
        {"nome": "Reputação", "exemplo": "Ficou famoso pelo pouso \"quase bem-sucedido\"."},
        {"nome": "Honra", "exemplo": "Nunca recusa um desafio nem ataca um oponente caído."},
        {"nome": "Obsessão", "exemplo": "Desmontar toda tecnologia alienígena que encontra."},
        {"nome": "Irritação", "exemplo": "Perde a cabeça quando o chamam de \"bichinho\"."},
        {"nome": "Vício", "exemplo": "Vitaminas de smoothie, energia, videogame."},
        {"nome": "Fobia", "exemplo": "Pavor da Zona Nula."},
        {"nome": "Preconceito", "exemplo": "Desconfiam da sua espécie por causa de um conquistador famoso."},
        {"nome": "Fama", "exemplo": "Seus vídeos de resgates viralizaram na Extranet."},
    ],
})

print("Arquivos do gênero ben10 gravados em", PASTA)
