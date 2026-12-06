"""Gera as 18 criaturas novas do Bestiário de Fantasia para cobrir as lacunas dos eventos de viagem
(Feras, NP 1–4, Humanoides, Monstruosidades clássicas, Fogo-Fátuo e Monte Cambaleante).

Uso: python ferramentas/criar_fantasia_bestiario_viagem.py
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from nucleo import bestiario, rules  # noqa: E402

PASTA = RAIZ / "dados" / "bestiario" / "fantasia"
VANTAGENS_VALIDAS = {
    v["nome"] for v in json.loads((RAIZ / "dados" / "comum" / "vantagens.json").read_text(encoding="utf-8"))["vantagens"]
}


def ficha(For, Vig, Agi, Des, Lut, Int, Pro, Pre, Esq, Apa, Fort, Res, Von,
          pericias, vantagens, poderes, ataques, equipamento=None):
    return {
        "habilidades": {"For": For, "Vig": Vig, "Agi": Agi, "Des": Des, "Lut": Lut, "Int": Int, "Pro": Pro, "Pre": Pre},
        "defesas": {"Esquiva": Esq, "Aparar": Apa, "Fortitude": Fort, "Resistencia": Res, "Vontade": Von},
        "pericias": pericias,
        "vantagens": vantagens,
        "poderes": poderes,
        "ataques": ataques,
        "equipamento": equipamento or [],
    }


def pod(nome, construcao):
    return {"nome": nome, "construcao": construcao}


def atk(nome, bonus, dano, critico=20, descricao=""):
    d = {"nome": nome, "bonus": bonus, "dano": dano, "critico": critico}
    if descricao:
        d["descricao"] = descricao
    return d


CRIATURAS = [
    # ---------------------------------------------------------------- Feras (7 novas)
    ("feras/rato_gigante", {
        "nome": "Rato Gigante",
        "familia": "Rato Gigante",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Roedor",
        "papel": "Lacaio / Emboscador",
        "tamanho": "Pequeno",
        "nivel_poder": 2,
        "ambientes": ["Ruínas", "Pântanos", "Estradas", "Florestas", "Esgotos"],
        "descricao": "Roedor do tamanho de um cão de caça, magro, nervoso e sempre faminto. Ataca em bandos entre entulhos, porões e pântanos.",
        "tatica": "Cerca alvos isolados ou caídos em número superior e foge se perder metade do bando.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 338, adaptado para M&M 3e",
        "ficha": ficha(
            For=-1, Vig=1, Agi=2, Des=0, Lut=2, Int=-4, Pro=1, Pre=-3,
            Esq=3, Apa=3, Fort=3, Res=1, Von=1,
            pericias={"Furtividade": 4, "Percepção": 3, "Atletismo": 2},
            vantagens=["Trabalho em Equipe", "Iniciativa Aprimorada"],
            poderes=[
                pod("Porte Pequeno", "Encolhimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Sentidos de Roedor", "Sentidos 3 (Visão no Escuro 2, Faro Aguçado)."),
                pod("Mordida Doentia", "Aflição 2 (Resistido por Fortitude; Prejudicado, Desabilitado, Incapacitado; Progressivo em horas)."),
            ],
            ataques=[atk("Mordida", 2, 2, descricao="Pode transmitir febre (Fortitude CD 12)")],
        ),
    }),
    ("feras/javali", {
        "nome": "Javali",
        "familia": "Javali",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Suíno",
        "papel": "Bruto / Lacaio",
        "tamanho": "Médio",
        "nivel_poder": 2,
        "ambientes": ["Florestas", "Estradas", "Colinas"],
        "descricao": "Fera atarracada de presas curvas e temperamento explosivo. Investe contra qualquer um que entre em seu território ou ameace a vara.",
        "tatica": "Faz investida direta na primeira rodada para derrubar com as presas e não recua enquanto estiver ferido.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 327, adaptado para M&M 3e",
        "ficha": ficha(
            For=2, Vig=2, Agi=0, Des=0, Lut=2, Int=-4, Pro=0, Pre=-2,
            Esq=1, Apa=2, Fort=3, Res=2, Von=1,
            pericias={"Atletismo": 3, "Percepção": 2},
            vantagens=["Duro de Matar", "Ataque Poderoso"],
            poderes=[
                pod("Couro Grosso", "Resistência natural já incluída em Vigor."),
                pod("Fúria da Carga", "Velocidade 1; +1 de Dano quando faz Encontrão em linha reta (máximo do NP)."),
            ],
            ataques=[atk("Presas", 2, 2, descricao="Em carga, Dano +1 se usar Ataque Poderoso")],
        ),
    }),
    ("feras/serpente_venenosa", {
        "nome": "Serpente Venenosa Gigante",
        "familia": "Serpente",
        "variante": "Venenosa Gigante",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Réptil",
        "papel": "Emboscador",
        "tamanho": "Médio",
        "nivel_poder": 3,
        "ambientes": ["Pântanos", "Florestas", "Ruínas", "Desertos"],
        "descricao": "Víbora longa e silenciosa que se camufla entre raízes, juncos e pedras quentes antes de dar o bote letal.",
        "tatica": "Espera camuflada até o alvo passar a 3 m, morde para injetar veneno e desliza de volta para a cobertura.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 341, adaptado para M&M 3e",
        "ficha": ficha(
            For=0, Vig=2, Agi=4, Des=0, Lut=3, Int=-4, Pro=2, Pre=-3,
            Esq=4, Apa=4, Fort=3, Res=2, Von=2,
            pericias={"Furtividade": 6, "Percepção": 4, "Atletismo": 4},
            vantagens=["Iniciativa Aprimorada", "Ação em Movimento"],
            poderes=[
                pod("Sentido Térmico", "Sentidos 2 (Visão Infravermelha, Olfato Aguçado)."),
                pod("Peçonha Paralítica", "Aflição 3 (Resistido por Fortitude; Tonto, Atordoado, Incapacitado; Ligado à Mordida)."),
            ],
            ataques=[atk("Mordida Peçonhenta", 3, 2, descricao="Aflição 3 de veneno (Fortitude CD 13)")],
        ),
    }),
    ("feras/aranha_gigante", {
        "nome": "Aranha Gigante",
        "familia": "Aranha",
        "variante": "Gigante",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Aracnídeo",
        "papel": "Emboscador",
        "tamanho": "Grande",
        "nivel_poder": 3,
        "ambientes": ["Florestas", "Ruínas", "Cavernas", "Masmorras"],
        "descricao": "Aracnídeo predador do tamanho de um cavalo, com teias espessas entre copas de árvores e salões abandonados.",
        "tatica": "Imobiliza um alvo à distância com teia e desce pelo teto para morder quem ficou preso.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 319, adaptado para M&M 3e",
        "ficha": ficha(
            For=2, Vig=2, Agi=3, Des=2, Lut=3, Int=-4, Pro=2, Pre=-3,
            Esq=3, Apa=3, Fort=4, Res=3, Von=2,
            pericias={"Furtividade": 6, "Percepção": 4, "Atletismo": 4},
            vantagens=["Iniciativa Aprimorada"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Patas Aderentes", "Movimento 1 (Escalar Paredes 1)."),
                pod("Visão no Escuro", "Sentidos 4 (Visão no Escuro 3, Sentido de Vibração em teia)."),
                pod("Teia Pegajosa", "Aflição 3 à Distância (Esquiva ou Força CD 13; Impedido, Imobilizado; Extra: Alcance à Distância)."),
                pod("Veneno das Quelíceras", "Aflição 3 (Fortitude CD 13; Tonto, Exausto, Incapacitado; Ligado à Mordida)."),
            ],
            ataques=[
                atk("Mordida Venenosa", 3, 3, descricao="Veneno (Fortitude CD 13)"),
                atk("Jato de Teia", 3, 3, descricao="Prende o alvo à distância (Aflição 3)"),
            ],
        ),
    }),
    ("feras/pantera", {
        "nome": "Pantera",
        "familia": "Pantera",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Felino",
        "papel": "Predador / Emboscador",
        "tamanho": "Médio",
        "nivel_poder": 4,
        "ambientes": ["Florestas", "Montanhas", "Colinas", "Selvas"],
        "descricao": "Grande felino negro de músculos elásticos e passo silencioso que caça de cima de galhos e escarpas.",
        "tatica": "Salta da cobertura sobre o alvo mais afastado, derrubando-o antes de rasgar com as garras.",
        "fonte": "Guia do Mestre de Jogo, p. 227 (Leão), adaptado para M&M 3e",
        "ficha": ficha(
            For=3, Vig=3, Agi=5, Des=1, Lut=4, Int=-4, Pro=3, Pre=-1,
            Esq=5, Apa=5, Fort=5, Res=3, Von=3,
            pericias={"Furtividade": 6, "Percepção": 5, "Acrobacia": 4, "Atletismo": 4},
            vantagens=["Ação em Movimento", "Derrubar Aprimorado", "Iniciativa Aprimorada"],
            poderes=[
                pod("Passada Felina", "Velocidade 2; Salto 1."),
                pod("Sentidos Felinos", "Sentidos 3 (Visão na Penumbra, Olfato Aguçado, Rastrear)."),
            ],
            ataques=[atk("Mordida e Garras", 4, 4, descricao="Pode derrubar após o bote (Derrubar Aprimorado)")],
        ),
    }),
    ("feras/crocodilo", {
        "nome": "Crocodilo",
        "familia": "Crocodilo",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Réptil",
        "papel": "Predador / Bruto",
        "tamanho": "Grande",
        "nivel_poder": 4,
        "ambientes": ["Pântanos", "Rios", "Lagos"],
        "descricao": "Réptil blindado de mandíbula esmagadora que espreita quase submerso nas águas turvas de brejos e vaus.",
        "tatica": "Agarra quem se aproxima da margem e arrasta para o fundo da água para afogar a presa.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 322, adaptado para M&M 3e",
        "ficha": ficha(
            For=4, Vig=4, Agi=1, Des=0, Lut=4, Int=-4, Pro=1, Pre=-2,
            Esq=2, Apa=3, Fort=5, Res=5, Von=3,
            pericias={"Furtividade": 6, "Atletismo": 4, "Percepção": 3},
            vantagens=["Agarrar Aprimorado", "Ataque Poderoso"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Couro Escamoso", "Proteção 1."),
                pod("Anfíbio de Brejo", "Natação 2; prende a respiração por até 15 minutos."),
            ],
            ataques=[atk("Mandíbula", 4, 4, descricao="Agarra a presa ao acertar (Agarrar Aprimorado)")],
        ),
    }),
    ("feras/aguia_gigante", {
        "nome": "Águia Gigante",
        "familia": "Águia",
        "variante": "Gigante",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Ave",
        "papel": "Predador / Aéreo",
        "tamanho": "Grande",
        "nivel_poder": 4,
        "ambientes": ["Montanhas", "Penhascos", "Estradas", "Colinas"],
        "descricao": "Ave de rapina nobre e inteligente do tamanho de um cavalo, capaz de compreender línguas antigas e carregar um cavaleiro.",
        "tatica": "Mergulha dos picos com o sol às costas, ataca com as garras e sobe fora do alcance corpo a corpo.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 318, adaptado para M&M 3e",
        "ficha": ficha(
            For=3, Vig=3, Agi=4, Des=1, Lut=4, Int=-1, Pro=3, Pre=0,
            Esq=5, Apa=4, Fort=4, Res=3, Von=4,
            pericias={"Percepção": 7, "Acrobacia": 4, "Atletismo": 2},
            vantagens=["Ação em Movimento", "Agarrar Aprimorado"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Asas Majestosas", "Voo 4 (Asas)."),
                pod("Olhos de Rapina", "Sentidos 2 (Visão Estendida 2)."),
            ],
            ataques=[atk("Garras e Bico", 4, 4, descricao="Pode agarrar presas Médias em voo")],
        ),
    }),

    # ---------------------------------------------------------------- Humanoides (5 novas)
    ("humanoides/kobold", {
        "nome": "Kobold",
        "familia": "Kobold",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Humanoide",
        "subtipo": "Reptiliano",
        "papel": "Lacaio / Emboscador",
        "tamanho": "Pequeno",
        "nivel_poder": 1,
        "ambientes": ["Montanhas", "Ruínas", "Cavernas", "Estradas", "Masmorras"],
        "descricao": "Pequeno humanoide dracônico covarde sozinho, mas mortal em bandos que preparam armadilhas, fundas e túneis estreitos.",
        "tatica": "Dispara de cobertura ou de buracos no teto, cerca alvos caídos com aliados e foge se o líder cair.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 201, adaptado para M&M 3e",
        "ficha": ficha(
            For=-1, Vig=0, Agi=2, Des=2, Lut=1, Int=-1, Pro=0, Pre=-1,
            Esq=1, Apa=1, Fort=1, Res=1, Von=1,
            pericias={"Furtividade": 4, "Percepção": 2, "Tecnologia": 2},
            vantagens=["Trabalho em Equipe", "Ataque à Distância"],
            poderes=[
                pod("Porte Pequeno", "Encolhimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Visão no Escuro", "Sentidos 3 (Visão no Escuro 3; sensível à luz solar direta: –1 em Percepção)."),
            ],
            ataques=[
                atk("Adaga", 1, 1),
                atk("Funda", 1, 1, descricao="Ataque à distância"),
            ],
            equipamento=["Adaga", "Funda", "Armadilha improvisada"],
        ),
    }),
    ("humanoides/orc_batedor", {
        "nome": "Orc Batedor",
        "familia": "Orc",
        "variante": "Batedor",
        "padrao": False,
        "tipo": "Humanoide",
        "subtipo": "Orc",
        "papel": "Emboscador / Soldado",
        "tamanho": "Médio",
        "nivel_poder": 3,
        "ambientes": ["Florestas", "Estradas", "Montanhas", "Colinas"],
        "descricao": "Rastreador feroz que corre à frente do bando de guerra para vigiar estradas, marcar caravanas e emboscar viajantes.",
        "tatica": "Dispara azagaias da mata antes de fechar distância com o machado e avisar o bando com o berrante.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 246, adaptado para M&M 3e",
        "ficha": ficha(
            For=3, Vig=3, Agi=2, Des=2, Lut=3, Int=-1, Pro=1, Pre=0,
            Esq=3, Apa=3, Fort=4, Res=3, Von=2,
            pericias={"Furtividade": 4, "Percepção": 4, "Atletismo": 3, "Intimidação": 3},
            vantagens=["Iniciativa Aprimorada", "Rastrear", "Ação em Movimento"],
            poderes=[
                pod("Visão no Escuro", "Sentidos 3 (Visão no Escuro 3)."),
                pod("Ímpeto Agressivo", "Velocidade 1 ao avançar em direção a um inimigo visível."),
            ],
            ataques=[
                atk("Machadinha", 3, 3),
                atk("Azagaia", 3, 3, descricao="Arremesso curto/médio"),
            ],
            equipamento=["Couro batido", "Machadinha", "3× Azagaia", "Berrante de osso"],
        ),
    }),
    ("humanoides/orc_guerreiro", {
        "nome": "Orc Guerreiro",
        "familia": "Orc",
        "variante": "Guerreiro",
        "padrao": True,
        "tipo": "Humanoide",
        "subtipo": "Orc",
        "papel": "Bruto / Soldado",
        "tamanho": "Médio",
        "nivel_poder": 4,
        "ambientes": ["Montanhas", "Estradas", "Florestas", "Ruínas", "Acampamentos"],
        "descricao": "Invasor musculoso de presas salientes que vive para o saque e respeita apenas a força bruta no campo de batalha.",
        "tatica": "Avança gritando contra a linha de frente usando Ataque Poderoso com o machado grande.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 246, adaptado para M&M 3e",
        "ficha": ficha(
            For=4, Vig=4, Agi=1, Des=1, Lut=4, Int=-1, Pro=0, Pre=0,
            Esq=3, Apa=4, Fort=5, Res=4, Von=3,
            pericias={"Intimidação": 5, "Atletismo": 4, "Percepção": 2},
            vantagens=["Ataque Poderoso", "Duro de Matar"],
            poderes=[
                pod("Visão no Escuro", "Sentidos 3 (Visão no Escuro 3)."),
                pod("Ímpeto Agressivo", "Velocidade 1 ao avançar em direção a um inimigo visível."),
            ],
            ataques=[
                atk("Machado Grande", 4, 4, critico=20, descricao="Pesado, duas mãos"),
                atk("Azagaia", 3, 4, descricao="Arremesso antes da carga"),
            ],
            equipamento=["Gibão de peles", "Machado grande", "2× Azagaia"],
        ),
    }),
    ("humanoides/gnoll", {
        "nome": "Gnoll",
        "familia": "Gnoll",
        "variante": "Saqueador",
        "padrao": True,
        "tipo": "Humanoide",
        "subtipo": "Gnoll",
        "papel": "Predador / Soldado",
        "tamanho": "Médio",
        "nivel_poder": 3,
        "ambientes": ["Estradas", "Colinas", "Florestas", "Desertos"],
        "descricao": "Hiena humanoide alta e ossuda movida por fome insaciável e riso macabro, sempre em alcateias errantes.",
        "tatica": "Atira flechas enquanto cerca o alvo e entra em frenesi para finalizar o primeiro combatente que cair.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 166, adaptado para M&M 3e",
        "ficha": ficha(
            For=2, Vig=2, Agi=2, Des=2, Lut=3, Int=-2, Pro=1, Pre=-1,
            Esq=3, Apa=3, Fort=3, Res=3, Von=2,
            pericias={"Percepção": 3, "Atletismo": 3, "Intimidação": 4},
            vantagens=["Ataque Dominó", "Iniciativa Aprimorada"],
            poderes=[
                pod("Visão no Escuro", "Sentidos 3 (Visão no Escuro 3)."),
                pod("Frenesi da Alcateia", "Ao derrubar um alvo, pode fazer uma ação de movimento e morder (Ataque Dominó)."),
            ],
            ataques=[
                atk("Lança e Mordida", 3, 3),
                atk("Arco Longo", 3, 3, descricao="Ataque à distância"),
            ],
            equipamento=["Gibão de peles", "Lança", "Arco longo"],
        ),
    }),
    ("humanoides/povo_lagarto", {
        "nome": "Guerreiro Povo-Lagarto",
        "familia": "Povo-Lagarto",
        "variante": "Guerreiro",
        "padrao": True,
        "tipo": "Humanoide",
        "subtipo": "Reptiliano",
        "papel": "Soldado / Emboscador",
        "tamanho": "Médio",
        "nivel_poder": 3,
        "ambientes": ["Pântanos", "Rios", "Lagos"],
        "descricao": "Guardião tribal escamoso de pântanos e alagadiços, territorial e frio diante de invasores de sangue quente.",
        "tatica": "Emboscada partindo de água rasa com dardos, fechando com clava e escudo de ossos.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 263, adaptado para M&M 3e",
        "ficha": ficha(
            For=2, Vig=2, Agi=2, Des=1, Lut=3, Int=-1, Pro=2, Pre=-1,
            Esq=3, Apa=3, Fort=3, Res=3, Von=3,
            pericias={"Furtividade": 5, "Percepção": 4, "Atletismo": 4},
            vantagens=["Trabalho em Equipe", "Ataque Defensivo"],
            poderes=[
                pod("Escamas e Escudo", "Proteção 1."),
                pod("Anfíbio do Brejo", "Natação 2; prende a respiração por até 15 minutos."),
            ],
            ataques=[
                atk("Clava Pesada e Mordida", 3, 3),
                atk("Dardo de Osso", 3, 2, descricao="Arremesso"),
            ],
            equipamento=["Clava pesada", "Escudo de escamas", "4× Dardo"],
        ),
    }),

    # ---------------------------------------------------------------- Monstruosidades (4 novas)
    ("monstruosidades/cocatriz", {
        "nome": "Cocatriz",
        "familia": "Cocatriz",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Monstruosidade",
        "subtipo": "Cocatriz",
        "papel": "Emboscador",
        "tamanho": "Pequeno",
        "nivel_poder": 3,
        "ambientes": ["Estradas", "Colinas", "Ruínas", "Florestas"],
        "descricao": "Criatura grotesca com corpo de galo raivoso, asas de morcego e cauda de lagarto cujo bico petrifica carne viva.",
        "tatica": "Bica furiosamente qualquer intruso perto do ninho e voa em círculos curtos quando acuada.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 43, adaptado para M&M 3e",
        "ficha": ficha(
            For=-1, Vig=1, Agi=3, Des=0, Lut=3, Int=-4, Pro=1, Pre=-2,
            Esq=4, Apa=4, Fort=3, Res=2, Von=2,
            pericias={"Percepção": 3, "Furtividade": 4},
            vantagens=["Iniciativa Aprimorada", "Ação em Movimento"],
            poderes=[
                pod("Porte Pequeno", "Encolhimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Voo Curto", "Voo 2 (Asas)."),
                pod("Bicada Petrificante", "Aflição 3 (Resistido por Fortitude; Impedido, Imobilizado, Transformado em pedra; Ligado à Bicada)."),
                pod("Visão no Escuro", "Sentidos 3 (Visão no Escuro 3)."),
            ],
            ataques=[atk("Bicada Petrificante", 4, 2, descricao="Aflição 3 petrificante (Fortitude CD 13)")],
        ),
    }),
    ("monstruosidades/harpia", {
        "nome": "Harpia",
        "familia": "Harpia",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Monstruosidade",
        "subtipo": "Harpia",
        "papel": "Aéreo / Controlador",
        "tamanho": "Médio",
        "nivel_poder": 4,
        "ambientes": ["Montanhas", "Penhascos", "Ruínas", "Costas"],
        "descricao": "Predadora alada com torso humano e asas e garras de abutre. Seu canto hipnótico atrai viajantes para despenhadeiros.",
        "tatica": "Canta do alto das rochas para atrair parte do grupo até um precipício e mergulha nos retardatários.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 187, adaptado para M&M 3e",
        "ficha": ficha(
            For=1, Vig=2, Agi=3, Des=1, Lut=3, Int=-1, Pro=1, Pre=2,
            Esq=4, Apa=4, Fort=3, Res=3, Von=4,
            pericias={"Atuação": 6, "Percepção": 4, "Acrobacia": 4},
            vantagens=["Ação em Movimento", "Fascinar"],
            poderes=[
                pod("Asas de Rapina", "Voo 3 (Asas)."),
                pod("Canção Sedutora", "Aflição 4 em Área Auditiva (Resistido por Vontade; Tonto, Transe, Compelido a caminhar até a harpia)."),
            ],
            ataques=[
                atk("Garras e Clava", 4, 3),
                atk("Canção Sedutora", 0, 4, descricao="Área Auditiva (Vontade CD 14)"),
            ],
        ),
    }),
    ("monstruosidades/urso_coruja", {
        "nome": "Urso-Coruja",
        "familia": "Urso-Coruja",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Monstruosidade",
        "subtipo": "Urso-Coruja",
        "papel": "Bruto / Predador",
        "tamanho": "Grande",
        "nivel_poder": 5,
        "ambientes": ["Florestas", "Colinas", "Estradas", "Cavernas"],
        "descricao": "Fera colossal coberta de pelo espesso e penas, com cabeça de coruja, bico adunco e fúria territorial implacável.",
        "tatica": "Ruge na mata fechada, avança sem medo contra qualquer presa e agarra com as duas patas.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 306, adaptado para M&M 3e",
        "ficha": ficha(
            For=6, Vig=5, Agi=1, Des=0, Lut=5, Int=-4, Pro=2, Pre=-1,
            Esq=4, Apa=4, Fort=6, Res=6, Von=4,
            pericias={"Percepção": 6, "Intimidação": 5, "Atletismo": 4},
            vantagens=["Ataque Poderoso", "Agarrar Aprimorado", "Duro de Matar"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Visão e Olfato", "Sentidos 4 (Visão no Escuro 3, Olfato Aguçado)."),
                pod("Couro e Penugem", "Proteção 1."),
            ],
            ataques=[atk("Garras e Bico", 5, 5, critico=20, descricao="Pode agarrar após acertar")],
        ),
    }),
    ("monstruosidades/besta_deslocadora", {
        "nome": "Besta Deslocadora",
        "familia": "Besta Deslocadora",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Monstruosidade",
        "subtipo": "Pantera Planar",
        "papel": "Predador / Emboscador",
        "tamanho": "Grande",
        "nivel_poder": 6,
        "ambientes": ["Florestas", "Ruínas", "Subterrâneo"],
        "descricao": "Pantera sombria de seis patas com dois tentáculos farpados nos ombros e ilusão constante que projeta seu corpo fora do lugar real.",
        "tatica": "Mantém o deslocamento ativo para dificultar flechas e magias, golpeando com os dois tentáculos a 3 m.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 25, adaptado para M&M 3e",
        "ficha": ficha(
            For=4, Vig=4, Agi=4, Des=1, Lut=6, Int=-2, Pro=3, Pre=-1,
            Esq=7, Apa=7, Fort=6, Res=5, Von=5,
            pericias={"Furtividade": 8, "Percepção": 6, "Acrobacia": 4},
            vantagens=["Ação em Movimento", "Esquiva Fabulosa", "Iniciativa Aprimorada"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Deslocamento Ilusório", "Camuflagem 2 (Visão; Parcial — ataques sofrem –2 até acertarem a criatura no turno)."),
                pod("Tentáculos Alongados", "Alcance 1 (3 m nos tentáculos)."),
                pod("Visão no Escuro", "Sentidos 3 (Visão no Escuro 3)."),
            ],
            ataques=[atk("Tentáculos Farpados", 6, 5, descricao="Alcance 3 m")],
        ),
    }),

    # ---------------------------------------------------------------- Mortos-Vivos e Plantas (2 novas)
    ("mortos_vivos/fogo_fatuo", {
        "nome": "Fogo-Fátuo",
        "familia": "Fogo-Fátuo",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Morto-Vivo",
        "subtipo": "Incorpóreo",
        "papel": "Emboscador / Controlador",
        "tamanho": "Pequeno",
        "nivel_poder": 4,
        "ambientes": ["Pântanos", "Ruínas", "Criptas", "Florestas"],
        "descricao": "Esfera de luz pálida flutuante nascida do desespero de viajantes perdidos; imita lanternas para atrair vítimas para atoleiros.",
        "tatica": "Fica invisível até levar alguém para o atoleiro ou armadilha, aplica choque elétrico e apaga-se de novo.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 142, adaptado para M&M 3e",
        "ficha": ficha(
            For=-4, Vig=-5, Agi=5, Des=2, Lut=3, Int=1, Pro=2, Pre=0,
            Esq=7, Apa=7, Fort=0, Res=1, Von=6,
            pericias={"Furtividade": 8, "Enganação": 6, "Percepção": 5},
            vantagens=["Esconder-se à Plena Vista", "Evasão"],
            poderes=[
                pod("Esfera Etérea", "Insubstancial 4 (Incorpóreo, Afeta Corpóreo); Voo 3."),
                pod("Fisiologia de Morto-Vivo", "Imunidade 30 (efeitos de Fortitude)."),
                pod("Luz Ilusória e Invisibilidade", "Camuflagem 4 (Visão; Limitado quando apaga a luz); Ambiente 1 (Luz)."),
                pod("Visão no Escuro", "Sentidos 4 (Visão no Escuro 4)."),
            ],
            ataques=[atk("Choque Espectral", 5, 3, descricao="Dano elétrico incorpóreo")],
        ),
    }),
    ("sobrenatural/monte_cambaleante", {
        "nome": "Monte Cambaleante",
        "familia": "Monte Cambaleante",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Planta",
        "subtipo": "Carnívora",
        "papel": "Bruto / Emboscador",
        "tamanho": "Grande",
        "nivel_poder": 6,
        "ambientes": ["Pântanos", "Florestas", "Selvas"],
        "descricao": "Massa ambulante de cipós podres, musgo e raízes retorcidas que se disfarça de monte de folhagem até engolir a presa.",
        "tatica": "Fica imóvel até cercar o alvo com cipós, agarra e absorve raios elétricos para regenerar.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 233, adaptado para M&M 3e",
        "ficha": ficha(
            For=6, Vig=6, Agi=-1, Des=-1, Lut=5, Int=-3, Pro=1, Pre=-2,
            Esq=3, Apa=4, Fort=7, Res=8, Von=4,
            pericias={"Furtividade": 6, "Atletismo": 4, "Percepção": 3},
            vantagens=["Agarrar Aprimorado", "Ataque Poderoso", "Imobilizar Aprimorado"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Massa Vegetal", "Proteção 2; Imunidade 5 (Veneno, Sono, Paralisia, Eletricidade); Regeneração 1 (com eletricidade)."),
                pod("Sentido às Cegas", "Sentidos 4 (Sentido às Cegas 18 m, Visão no Escuro 3)."),
            ],
            ataques=[atk("Esmagamento de Cipós", 5, 6, descricao="Agarra e imobiliza (Agarrar Aprimorado)")],
        ),
    }),
]


def _excesso(dados):
    numero = lambda v: v if isinstance(v, int) else 0
    f, np = dados["ficha"], dados["nivel_poder"]
    d = f["defesas"]
    res = numero(d.get("Resistencia", d.get("Resistência")))
    somas = [numero(d["Esquiva"]) + res, numero(d["Aparar"]) + res, numero(d["Fortitude"]) + numero(d["Vontade"])]
    somas += [a["bonus"] + a["dano"] for a in f["ataques"] if a["bonus"]]
    return max([s - 2 * np for s in somas] + [a["dano"] - np for a in f["ataques"] if not a["bonus"]])


def main():
    for rel, dados in CRIATURAS:
        cid = f"fantasia/{rel}"
        dados = {"id": cid, "genero": "fantasia", **dados}
        assert _excesso(dados) <= 0, (cid, _excesso(dados))
        for v in dados["ficha"]["vantagens"]:
            assert rules.nome_base(v) in VANTAGENS_VALIDAS, (cid, v)
        destino = PASTA / f"{rel}.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    bestiario.limpar_cache()
    for rel, _ in CRIATURAS:
        cid = f"fantasia/{rel}"
        carregado, _ = bestiario.carregar(cid)
        ausentes = {h for h, v in carregado["ficha"]["habilidades"].items() if v is None or v == -5}
        for np in range(bestiario.NP_MINIMO, bestiario.NP_MAXIMO + 1):
            esc = bestiario.no_np(carregado, np)
            assert _excesso(esc) <= 0, (cid, np)
            assert {h for h, v in esc["ficha"]["habilidades"].items() if v is None or v == -5} == ausentes, (cid, np)
    print(f"Criadas e validadas {len(CRIATURAS)} criaturas em {PASTA.relative_to(RAIZ)}.")


if __name__ == "__main__":
    main()
