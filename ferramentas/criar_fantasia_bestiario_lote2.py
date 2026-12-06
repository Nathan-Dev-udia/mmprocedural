"""Gera o segundo lote de 20 criaturas do Bestiário de Fantasia:
Elementais (4), Gigantes (3), Feras e Monstruosidades de estrada/pântano (6), Construtos, Monstruosidades e Mortos-Vivos (7).

Uso: python ferramentas/criar_fantasia_bestiario_lote2.py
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
    # ---------------------------------------------------------------- Elementais (4 novas)
    ("sobrenatural/elemental_ar", {
        "nome": "Elemental do Ar",
        "familia": "Elemental",
        "variante": "Ar",
        "padrao": False,
        "tipo": "Elemental",
        "subtipo": "Ar",
        "papel": "Aéreo / Controlador",
        "tamanho": "Grande",
        "nivel_poder": 6,
        "ambientes": ["Montanhas", "Penhascos", "Estradas", "Planos Elementais"],
        "descricao": "Redemoinho vivo de nuvens escuras e ventos cortantes que varre picos e desfiladeiros.",
        "tatica": "Sobrepõe o grupo pelo alto, levanta um tufão em área e derruba arqueiros e conjuradores.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 124, adaptado para M&M 3e",
        "ficha": ficha(
            For=2, Vig=3, Agi=6, Des=2, Lut=5, Int=-2, Pro=1, Pre=-2,
            Esq=7, Apa=7, Fort=5, Res=5, Von=4,
            pericias={"Acrobacia": 6, "Percepção": 4, "Furtividade": 4},
            vantagens=["Ação em Movimento", "Evasão", "Iniciativa Aprimorada"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Corpo de Vento", "Voo 6 (200 km/h); Insubstancial 2 (Gasoso); Imunidade 10 (Venenos, Doenças, Sufocamento, Sono)."),
                pod("Redemoinho", "Dano 6 em Área Explosão (Fortitude ou Esquiva CD 16; empurra e derruba quem falhar)."),
            ],
            ataques=[
                atk("Rajada Cortante", 6, 6),
                atk("Redemoinho", 0, 6, descricao="Área Explosão (Esquiva CD 16)"),
            ],
        ),
    }),
    ("sobrenatural/elemental_agua", {
        "nome": "Elemental da Água",
        "familia": "Elemental",
        "variante": "Água",
        "padrao": False,
        "tipo": "Elemental",
        "subtipo": "Água",
        "papel": "Bruto / Controlador",
        "tamanho": "Grande",
        "nivel_poder": 6,
        "ambientes": ["Pântanos", "Rios", "Costas", "Planos Elementais"],
        "descricao": "Onda gigante com braços de espuma e olhos turvos que surge de lagos, pântanos e correntezas.",
        "tatica": "Envolve dois combatentes em seu corpo líquido para sufocar e arrastar para o fundo.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 124, adaptado para M&M 3e",
        "ficha": ficha(
            For=5, Vig=5, Agi=2, Des=0, Lut=5, Int=-2, Pro=1, Pre=-1,
            Esq=4, Apa=5, Fort=7, Res=7, Von=4,
            pericias={"Atletismo": 5, "Percepção": 4},
            vantagens=["Agarrar Aprimorado", "Imobilizar Aprimorado"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Corpo Líquido", "Natação 5; Insubstancial 1 (Fluido); Imunidade 10 (Venenos, Doenças, Sufocamento, Sono)."),
                pod("Envolver e Afogar", "Aflição 6 (Resistido por Fortitude; Tonto, Atordoado, Incapacitado; Ligado a Agarrar)."),
            ],
            ataques=[atk("Pancada de Onda", 6, 6, descricao="Agarra e tenta envolver o alvo")],
        ),
    }),
    ("sobrenatural/elemental_fogo", {
        "nome": "Elemental do Fogo",
        "familia": "Elemental",
        "variante": "Fogo",
        "padrao": False,
        "tipo": "Elemental",
        "subtipo": "Fogo",
        "papel": "Predador / Artilharia",
        "tamanho": "Grande",
        "nivel_poder": 6,
        "ambientes": ["Montanhas", "Ruínas", "Desertos", "Planos Elementais"],
        "descricao": "Silhueta flamejante de brasas brancas que incendeia madeira, palha e armaduras ao simples toque.",
        "tatica": "Avança rapidamente incendiando múltiplos inimigos enquanto dispara jatos de fogo em quem foge.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 125, adaptado para M&M 3e",
        "ficha": ficha(
            For=2, Vig=3, Agi=5, Des=3, Lut=5, Int=-2, Pro=1, Pre=-1,
            Esq=7, Apa=6, Fort=5, Res=5, Von=4,
            pericias={"Acrobacia": 4, "Percepção": 4},
            vantagens=["Ação em Movimento", "Iniciativa Aprimorada"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Corpo Flamejante", "Velocidade 2; Insubstancial 3 (Energia/Fogo); Imunidade 15 (Fogo, Venenos, Doenças, Sufocamento)."),
                pod("Chamas Persistentes", "Dano 4 Secundário (Fogo; quem sofre dano continua queimando por uma rodada)."),
            ],
            ataques=[
                atk("Toque Incandescente", 6, 6, descricao="Dano de fogo"),
                atk("Lança de Fogo", 6, 6, descricao="Ataque à distância (Fogo)"),
            ],
        ),
    }),
    ("sobrenatural/elemental_terra", {
        "nome": "Elemental da Terra",
        "familia": "Elemental",
        "variante": "Terra",
        "padrao": True,
        "tipo": "Elemental",
        "subtipo": "Terra",
        "papel": "Bruto / Guardião",
        "tamanho": "Grande",
        "nivel_poder": 7,
        "ambientes": ["Montanhas", "Cavernas", "Ruínas", "Planos Elementais"],
        "descricao": "Colosso de rocha viva e minério bruto que atravessa pedra sólida como se fosse água calma.",
        "tatica": "Emerge do chão atrás dos combatentes de armadura e esmaga construções e escudos com punhos de granito.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 125, adaptado para M&M 3e",
        "ficha": ficha(
            For=7, Vig=7, Agi=-1, Des=-1, Lut=6, Int=-2, Pro=1, Pre=-2,
            Esq=3, Apa=4, Fort=8, Res=10, Von=5,
            pericias={"Atletismo": 4, "Intimidação": 6, "Percepção": 3},
            vantagens=["Ataque Poderoso", "Quebrar Aprimorado", "Duro de Matar"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Deslizar na Rocha", "Escavação 3 (apenas terra e pedra natural)."),
                pod("Corpo de Rocha", "Proteção 3 (Impenetrável 6); Imunidade 10 (Venenos, Doenças, Sufocamento, Sono)."),
                pod("Sentido Sísmico", "Sentidos 2 (Sentido Sísmico)."),
            ],
            ataques=[atk("Punho de Rocha", 6, 8, descricao="Dano dobrado contra pedra e estruturas")],
        ),
    }),

    # ---------------------------------------------------------------- Gigantes (3 novas)
    ("monstruosidades/gigante_colinas", {
        "nome": "Gigante das Colinas",
        "familia": "Gigante",
        "variante": "Das Colinas",
        "padrao": False,
        "tipo": "Monstruosidade",
        "subtipo": "Gigante",
        "papel": "Bruto / Chefe",
        "tamanho": "Enorme",
        "nivel_poder": 7,
        "ambientes": ["Colinas", "Estradas", "Montanhas"],
        "descricao": "Brutamontes corcunda de 5 metros movido por gula eterna, saqueando fazendas e comboios com troncos inteiros.",
        "tatica": "Arremessa pedregulhos de longe enquanto caminha até o grupo e varre com a clava gigante.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 158, adaptado para M&M 3e",
        "ficha": ficha(
            For=8, Vig=7, Agi=-1, Des=0, Lut=6, Int=-3, Pro=0, Pre=-2,
            Esq=4, Apa=5, Fort=8, Res=9, Von=4,
            pericias={"Atletismo": 4, "Intimidação": 6, "Percepção": 2},
            vantagens=["Ataque Poderoso", "Duro de Matar"],
            poderes=[
                pod("Porte Enorme", "Crescimento 6 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Pele Grossa", "Proteção 2."),
            ],
            ataques=[
                atk("Clava de Tronco", 6, 8),
                atk("Pedregulho", 6, 8, descricao="Arremesso à distância"),
            ],
        ),
    }),
    ("monstruosidades/gigante_pedra", {
        "nome": "Gigante de Pedra",
        "familia": "Gigante",
        "variante": "De Pedra",
        "padrao": False,
        "tipo": "Monstruosidade",
        "subtipo": "Gigante",
        "papel": "Bruto / Artilharia / Chefe",
        "tamanho": "Enorme",
        "nivel_poder": 9,
        "ambientes": ["Montanhas", "Cavernas", "Subterrâneo"],
        "descricao": "Escultor alto e esguio de pele cinza-granito que se camufla perfeitamente contra penhascos e arremessa rochas como catapulta.",
        "tatica": "Lança pedregulhos com precisão letal do alto de escarpas e agarra projéteis lançados contra si.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 160, adaptado para M&M 3e",
        "ficha": ficha(
            For=9, Vig=8, Agi=2, Des=3, Lut=8, Int=0, Pro=2, Pre=0,
            Esq=6, Apa=7, Fort=10, Res=11, Von=7,
            pericias={"Furtividade": 8, "Atletismo": 6, "Percepção": 6},
            vantagens=["Ataque Poderoso", "Defesa Aprimorada", "Desarmar Aprimorado"],
            poderes=[
                pod("Porte Enorme", "Crescimento 6 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Pele de Granito", "Proteção 3."),
                pod("Visão no Escuro", "Sentidos 3 (Visão no Escuro 3)."),
                pod("Aparar Pedregulhos", "Deflexão 8 (Limitada a projéteis pesados e rochas)."),
            ],
            ataques=[
                atk("Clava de Pedra", 8, 10),
                atk("Rocha Arremessada", 8, 10, descricao="À distância; pode derrubar o alvo"),
            ],
        ),
    }),
    ("monstruosidades/gigante_fogo", {
        "nome": "Gigante do Fogo",
        "familia": "Gigante",
        "variante": "Do Fogo",
        "padrao": False,
        "tipo": "Monstruosidade",
        "subtipo": "Gigante",
        "papel": "Bruto / Líder / Chefe",
        "tamanho": "Enorme",
        "nivel_poder": 10,
        "ambientes": ["Montanhas", "Ruínas", "Vulcões", "Masmorras"],
        "descricao": "Guerreiro-ferreiro disciplinado de barba em brasa, vestindo armadura completa de placas negras e empunhando montante gigante.",
        "tatica": "Lidera tropas com tática militar, protege a retaguarda com a armadura pesada e golpeia em arcos largos.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 159, adaptado para M&M 3e",
        "ficha": ficha(
            For=10, Vig=9, Agi=0, Des=2, Lut=9, Int=0, Pro=2, Pre=1,
            Esq=6, Apa=8, Fort=11, Res=12, Von=8,
            pericias={"Intimidação": 8, "Atletismo": 6, "Percepção": 5},
            vantagens=["Ataque Poderoso", "Crítico Aprimorado", "Liderança"],
            poderes=[
                pod("Porte Enorme", "Crescimento 6 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Armadura de Placas Vulcânicas", "Proteção 3 (Impenetrável 6)."),
                pod("Sangue de Brasa", "Imunidade 10 (Dano de Fogo)."),
            ],
            ataques=[
                atk("Montante Flamejante", 9, 11, critico=19),
                atk("Rocha Incandescente", 8, 10, descricao="À distância (Fogo)"),
            ],
            equipamento=["Placas completas gigantes", "Montante gigante"],
        ),
    }),

    # ---------------------------------------------------------------- Feras & Monstruosidades de Estrada/Pântano (6 novas)
    ("feras/sapo_gigante", {
        "nome": "Sapo Gigante",
        "familia": "Sapo Gigante",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Anfíbio",
        "papel": "Emboscador / Lacaio",
        "tamanho": "Médio",
        "nivel_poder": 2,
        "ambientes": ["Pântanos", "Rios", "Florestas"],
        "descricao": "Anfíbio pegajoso do tamanho de um pônei que salta de juncos para engolir halflings, cães e viajantes distraídos.",
        "tatica": "Salta na primeira rodada sobre quem estiver na beira da água e tenta agarrar com a boca larga.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 339, adaptado para M&M 3e",
        "ficha": ficha(
            For=2, Vig=2, Agi=2, Des=0, Lut=2, Int=-4, Pro=1, Pre=-3,
            Esq=2, Apa=2, Fort=3, Res=2, Von=1,
            pericias={"Furtividade": 4, "Atletismo": 4, "Percepção": 2},
            vantagens=["Agarrar Aprimorado"],
            poderes=[
                pod("Salto de Brejo", "Salto 2; Natação 2."),
                pod("Visão no Escuro", "Sentidos 2 (Visão no Escuro 2)."),
            ],
            ataques=[atk("Mordida Pegajosa", 2, 2, descricao="Agarra presas Pequenas ou Médias")],
        ),
    }),
    ("feras/enxame_ratos", {
        "nome": "Enxame de Ratos",
        "familia": "Rato Gigante",
        "variante": "Enxame",
        "padrao": False,
        "tipo": "Besta",
        "subtipo": "Enxame",
        "papel": "Lacaio / Emboscador",
        "tamanho": "Médio",
        "nivel_poder": 2,
        "ambientes": ["Ruínas", "Pântanos", "Estradas", "Esgotos"],
        "descricao": "Tapete vivo de dezenas de ratos famintos que avança sobre botas e capas mordendo tudo pelo caminho.",
        "tatica": "Cerca um alvo só ignorando armas perfurantes únicas; foge rápido diante de fogo ou área.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 324, adaptado para M&M 3e",
        "ficha": ficha(
            For=0, Vig=2, Agi=3, Des=0, Lut=2, Int=-4, Pro=1, Pre=-3,
            Esq=3, Apa=3, Fort=3, Res=1, Von=1,
            pericias={"Furtividade": 5, "Percepção": 3},
            vantagens=["Iniciativa Aprimorada"],
            poderes=[
                pod("Corpo de Enxame", "Metade do dano contra ataques de alvo único; sofre +2 de dano em Área."),
                pod("Faro de Enxame", "Sentidos 2 (Faro Aguçado, Visão no Escuro 1)."),
            ],
            ataques=[atk("Milhares de Mordidas", 2, 2, descricao="Atinge quem está no mesmo espaço")],
        ),
    }),
    ("feras/escorpiao_gigante", {
        "nome": "Escorpião Gigante",
        "familia": "Escorpião",
        "variante": "Gigante",
        "padrao": True,
        "tipo": "Besta",
        "subtipo": "Aracnídeo",
        "papel": "Predador / Bruto",
        "tamanho": "Grande",
        "nivel_poder": 4,
        "ambientes": ["Desertos", "Ruínas", "Cavernas", "Estradas"],
        "descricao": "Aracnídeo blindado com duas pinças serrilhadas e um ferrão curvo pingando veneno cáustico.",
        "tatica": "Prende um combatente em cada pinça e reserva o ferrão venenoso para quem tenta se soltar.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 326, adaptado para M&M 3e",
        "ficha": ficha(
            For=4, Vig=4, Agi=2, Des=0, Lut=4, Int=-4, Pro=1, Pre=-3,
            Esq=3, Apa=3, Fort=5, Res=5, Von=3,
            pericias={"Furtividade": 4, "Percepção": 3, "Atletismo": 3},
            vantagens=["Agarrar Aprimorado", "Ataque Poderoso"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Carapaça Quitina", "Proteção 1."),
                pod("Sentido às Cegas", "Sentidos 3 (Sentido às Cegas 18 m)."),
                pod("Peçonha do Ferrão", "Aflição 4 (Resistido por Fortitude; Tonto, Exausto, Incapacitado; Ligado ao Ferrão)."),
            ],
            ataques=[
                atk("Pinças Duplas", 4, 4, descricao="Agarra o alvo"),
                atk("Ferrão Venenoso", 4, 4, descricao="Aflição 4 de veneno (Fortitude CD 14)"),
            ],
        ),
    }),
    ("feras/tigre_dente_de_sabre", {
        "nome": "Tigre Dente-de-Sabre",
        "familia": "Pantera",
        "variante": "Dente-de-Sabre",
        "padrao": False,
        "tipo": "Besta",
        "subtipo": "Felino",
        "papel": "Predador",
        "tamanho": "Grande",
        "nivel_poder": 4,
        "ambientes": ["Montanhas", "Florestas", "Colinas", "Tundras"],
        "descricao": "Felino pré-histórico musculoso com presas curvas de trinta centímetros feitas para rasgar couro grosso.",
        "tatica": "Corre, derruba a presa com o peso do bote e crava os sabres no pescoço.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 342, adaptado para M&M 3e",
        "ficha": ficha(
            For=4, Vig=4, Agi=3, Des=0, Lut=4, Int=-4, Pro=2, Pre=-1,
            Esq=4, Apa=4, Fort=5, Res=4, Von=3,
            pericias={"Furtividade": 5, "Percepção": 5, "Atletismo": 4},
            vantagens=["Derrubar Aprimorado", "Crítico Aprimorado", "Iniciativa Aprimorada"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Corrida Felina", "Velocidade 2."),
                pod("Sentidos Felinos", "Sentidos 2 (Visão na Penumbra, Olfato Aguçado)."),
            ],
            ataques=[atk("Presas de Sabre", 4, 4, critico=19, descricao="Pode derrubar em seguida")],
        ),
    }),
    ("monstruosidades/hipogrifo", {
        "nome": "Hipogrifo",
        "familia": "Grifo",
        "variante": "Hipogrifo",
        "padrao": False,
        "tipo": "Monstruosidade",
        "subtipo": "Híbrido",
        "papel": "Predador / Aéreo / Montaria",
        "tamanho": "Grande",
        "nivel_poder": 3,
        "ambientes": ["Montanhas", "Colinas", "Estradas", "Planícies"],
        "descricao": "Fera alada mais dócil que o grifo, com quartos traseiros de cavalo e asas e dianteira de águia gigante.",
        "tatica": "Prefere fugir se ferida, a menos que proteja o ninho ou o cavaleiro; ataca em rasante.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 189, adaptado para M&M 3e",
        "ficha": ficha(
            For=3, Vig=3, Agi=3, Des=0, Lut=3, Int=-4, Pro=2, Pre=-1,
            Esq=3, Apa=3, Fort=4, Res=3, Von=2,
            pericias={"Percepção": 6, "Atletismo": 3},
            vantagens=["Ação em Movimento"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Asas Velozes", "Voo 4 (Asas)."),
            ],
            ataques=[atk("Bico e Cascos", 3, 3)],
        ),
    }),
    ("monstruosidades/lobo_invernal", {
        "nome": "Lobo Invernal",
        "familia": "Lobo",
        "variante": "Invernal",
        "padrao": False,
        "tipo": "Monstruosidade",
        "subtipo": "Canídeo Elemental",
        "papel": "Predador",
        "tamanho": "Grande",
        "nivel_poder": 4,
        "ambientes": ["Montanhas", "Florestas", "Tundras", "Geleiras"],
        "descricao": "Lobo branco gigantesco de inteligência astuta e hálito glacial, capaz de falar com gigantes e caçar em matilhas coordenadas.",
        "tatica": "Abre com o sopro congelante sobre o grupo junto e depois derruba o alvo mais lento.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 331, adaptado para M&M 3e",
        "ficha": ficha(
            For=4, Vig=4, Agi=2, Des=0, Lut=4, Int=-1, Pro=2, Pre=-1,
            Esq=4, Apa=4, Fort=5, Res=4, Von=3,
            pericias={"Furtividade": 5, "Percepção": 5, "Atletismo": 3},
            vantagens=["Derrubar Aprimorado", "Trabalho em Equipe"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Pelo Glacial", "Imunidade 5 (Frio)."),
                pod("Sopro Congelante", "Dano 4 em Área Cone (Frio; Esquiva CD 14 para metade)."),
                pod("Sentidos Caninos", "Sentidos 3 (Olfato Aguçado, Rastrear, Visão na Penumbra)."),
            ],
            ataques=[
                atk("Mordida Glacial", 4, 4, descricao="Dano de frio + derrubar"),
                atk("Sopro Congelante", 0, 4, descricao="Área Cone (Esquiva CD 14)"),
            ],
        ),
    }),

    # ---------------------------------------------------------------- Construtos, Monstruosidades e Mortos-Vivos (7 novas)
    ("construtos/armadura_animada", {
        "nome": "Armadura Animada",
        "familia": "Construto Guardião",
        "variante": "Armadura Animada",
        "padrao": True,
        "tipo": "Construto",
        "subtipo": "Animado",
        "papel": "Guardião / Soldado",
        "tamanho": "Médio",
        "nivel_poder": 3,
        "ambientes": ["Ruínas", "Masmorras", "Castelos"],
        "descricao": "Armadura de placas vazia animada por runas antigas que permanece imóvel como estátua até um intruso passar pela porta.",
        "tatica": "Avança em marcha implacável sem medo nem dor até derrubar invasores ou ser desfeita.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 23, adaptado para M&M 3e",
        "ficha": ficha(
            For=3, Vig=-5, Agi=0, Des=0, Lut=3, Int=-5, Pro=-2, Pre=-5,
            Esq=2, Apa=2, Fort=0, Res=4, Von=0,
            pericias={"Percepção": 2},
            vantagens=["Ataque Poderoso"],
            poderes=[
                pod("Corpo de Aço", "Proteção 4."),
                pod("Fisiologia de Construto", "Imunidade 30 (efeitos de Fortitude); Imunidade 10 (efeitos mentais)."),
                pod("Percepção às Cegas", "Sentidos 3 (Sentido às Cegas 18 m)."),
            ],
            ataques=[atk("Manopla de Aço", 3, 3)],
        ),
    }),
    ("monstruosidades/ankheg", {
        "nome": "Ankheg",
        "familia": "Ankheg",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Monstruosidade",
        "subtipo": "Insetoide",
        "papel": "Emboscador",
        "tamanho": "Grande",
        "nivel_poder": 4,
        "ambientes": ["Estradas", "Campos", "Florestas"],
        "descricao": "Inseto escavador blindado do tamanho de um boi que abre túneis sob estradas rurais e cospe jatos de ácido.",
        "tatica": "Irrompe de baixo da terra agarrando um viajante e usa o ácido em linha se cercado.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 20, adaptado para M&M 3e",
        "ficha": ficha(
            For=4, Vig=4, Agi=1, Des=1, Lut=4, Int=-4, Pro=1, Pre=-2,
            Esq=3, Apa=3, Fort=5, Res=5, Von=3,
            pericias={"Furtividade": 4, "Atletismo": 3, "Percepção": 3},
            vantagens=["Agarrar Aprimorado"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Escavador Subterrâneo", "Escavação 2."),
                pod("Quitina Espessa", "Proteção 1."),
                pod("Jato Ácido", "Dano 4 em Área Linha (Ácido; Esquiva CD 14)."),
                pod("Sentido Sísmico", "Sentidos 3 (Sentido Sísmico, Visão no Escuro 2)."),
            ],
            ataques=[
                atk("Mandíbulas Ácidas", 4, 4, descricao="Agarra o alvo"),
                atk("Jato Ácido", 0, 4, descricao="Área Linha (Esquiva CD 14)"),
            ],
        ),
    }),
    ("mortos_vivos/inumano", {
        "nome": "Inumano (Wight)",
        "familia": "Inumano",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Morto-Vivo",
        "subtipo": "Corpóreo",
        "papel": "Soldado / Líder",
        "tamanho": "Médio",
        "nivel_poder": 5,
        "ambientes": ["Ruínas", "Criptas", "Pântanos", "Campos de Batalha"],
        "descricao": "Guerreiro morto-vivo inteligente com olhos acesos por ódio frio que comanda esqueletos e zumbis e drena a vitalidade de vivos.",
        "tatica": "Dispara flechas de cobertura enquanto seus capangas mortos seguram a linha, reservando o toque drenante para quem chega perto.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 197, adaptado para M&M 3e",
        "ficha": ficha(
            For=3, Vig=-5, Agi=2, Des=2, Lut=5, Int=0, Pro=2, Pre=2,
            Esq=4, Apa=5, Fort=0, Res=5, Von=5,
            pericias={"Percepção": 5, "Furtividade": 4, "Intimidação": 5},
            vantagens=["Liderança", "Ataque à Distância"],
            poderes=[
                pod("Cota de Malha Antiga", "Proteção 5."),
                pod("Fisiologia de Morto-Vivo", "Imunidade 30 (efeitos de Fortitude)."),
                pod("Dreno de Vida", "Enfraquecer Vigor 5 (Fortitude CD 15; Ligado ao Toque)."),
                pod("Visão no Escuro", "Sentidos 4 (Visão no Escuro 4)."),
            ],
            ataques=[
                atk("Espada Longa e Dreno", 5, 5, critico=19, descricao="Pode usar Dreno de Vida"),
                atk("Arco Longo", 5, 4, descricao="Ataque à distância"),
            ],
            equipamento=["Cota de malha gasta", "Espada longa", "Arco longo"],
        ),
    }),
    ("mortos_vivos/banshee", {
        "nome": "Banshee",
        "familia": "Espectro",
        "variante": "Banshee",
        "padrao": False,
        "tipo": "Morto-Vivo",
        "subtipo": "Incorpóreo",
        "papel": "Controlador / Chefe",
        "tamanho": "Médio",
        "nivel_poder": 6,
        "ambientes": ["Ruínas", "Florestas", "Criptas", "Pântanos"],
        "descricao": "Espírito élfico feminino translúcido consumido pela vaidade e amargura cujo lamento gela o sangue e pode derrubar um grupo inteiro.",
        "tatica": "Surge de paredes ou névoa soltando o Lamento Mortal assim que o grupo se reúne, depois persegue sobreviventes.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 23, adaptado para M&M 3e",
        "ficha": ficha(
            For=-5, Vig=-5, Agi=3, Des=1, Lut=4, Int=1, Pro=2, Pre=3,
            Esq=6, Apa=6, Fort=0, Res=6, Von=6,
            pericias={"Furtividade": 6, "Percepção": 5, "Intimidação": 8},
            vantagens=["Iniciativa Aprimorada", "Assustar"],
            poderes=[
                pod("Forma Espectral", "Insubstancial 4 (Incorpóreo, Afeta Corpóreo); Voo 3; Proteção 6."),
                pod("Fisiologia de Morto-Vivo", "Imunidade 30 (efeitos de Fortitude)."),
                pod("Lamento Mortal", "Aflição 6 em Área Auditiva (Resistido por Fortitude ou Vontade; Tonto, Atordoado, Incapacitado)."),
                pod("Visão no Escuro", "Sentidos 4 (Visão no Escuro 4)."),
            ],
            ataques=[
                atk("Toque Corruptor", 6, 6, descricao="Dano incorpóreo"),
                atk("Lamento Mortal", 0, 6, descricao="Área Auditiva (CD 16)"),
            ],
        ),
    }),
    ("mortos_vivos/fantasma", {
        "nome": "Fantasma",
        "familia": "Espectro",
        "variante": "Fantasma",
        "padrao": False,
        "tipo": "Morto-Vivo",
        "subtipo": "Incorpóreo",
        "papel": "Emboscador / Controlador",
        "tamanho": "Médio",
        "nivel_poder": 6,
        "ambientes": ["Ruínas", "Criptas", "Masmorras", "Castelos"],
        "descricao": "Alma presa ao mundo dos vivos por uma tarefa inacabada, capaz de envelhecer mortais com o olhar e possuir corpos vivos.",
        "tatica": "Tenta possuir o guerreiro mais forte do grupo ou aterrorizar com o Olhar Horripilante antes de desaparecer pela parede.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 140, adaptado para M&M 3e",
        "ficha": ficha(
            For=-5, Vig=-5, Agi=3, Des=1, Lut=4, Int=0, Pro=2, Pre=3,
            Esq=6, Apa=6, Fort=0, Res=6, Von=6,
            pericias={"Furtividade": 6, "Percepção": 4, "Intimidação": 6},
            vantagens=["Esconder-se à Plena Vista"],
            poderes=[
                pod("Corpo Etéreo", "Insubstancial 4 (Incorpóreo, Afeta Corpóreo); Voo 3; Proteção 6."),
                pod("Fisiologia de Morto-Vivo", "Imunidade 30 (efeitos de Fortitude)."),
                pod("Olhar Horripilante", "Aflição 6 (Vontade CD 16; Prejudicado, Atordoado, Paralisado; Desc. Medo)."),
                pod("Possessão", "Aflição 6 (Vontade CD 16; Tonto, Compelido, Controlado; Desaparece dentro do alvo)."),
                pod("Visão no Escuro", "Sentidos 4 (Visão no Escuro 4)."),
            ],
            ataques=[atk("Toque Definhador", 6, 6, descricao="Dano incorpóreo")],
        ),
    }),
    ("monstruosidades/bulete", {
        "nome": "Bulete (Tubarão Terrestre)",
        "familia": "Bulete",
        "variante": "Comum",
        "padrao": True,
        "tipo": "Monstruosidade",
        "subtipo": "Subterrâneo",
        "papel": "Bruto / Predador",
        "tamanho": "Grande",
        "nivel_poder": 6,
        "ambientes": ["Colinas", "Estradas", "Montanhas", "Campos"],
        "descricao": "Predador blindado de placas calcificadas que nada por terra e rocha solta como um tubarão, saltando sobre cavalos e viajantes.",
        "tatica": "Detecta passos pelo solo, irrompe com um salto esmagador sobre montarias e mergulha de volta na terra.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 33, adaptado para M&M 3e",
        "ficha": ficha(
            For=6, Vig=6, Agi=1, Des=0, Lut=6, Int=-4, Pro=2, Pre=-2,
            Esq=4, Apa=4, Fort=7, Res=8, Von=4,
            pericias={"Percepção": 6, "Atletismo": 5},
            vantagens=["Ataque Poderoso", "Derrubar Aprimorado"],
            poderes=[
                pod("Porte Grande", "Crescimento 2 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Couraça de Placas", "Proteção 2."),
                pod("Nadar na Terra", "Escavação 3; Salto 2."),
                pod("Sentido Sísmico", "Sentidos 4 (Sentido Sísmico 18 m, Visão no Escuro 3)."),
            ],
            ataques=[atk("Mandíbula e Salto Mortal", 6, 6, critico=20, descricao="Pode derrubar alvos no impacto")],
        ),
    }),
    ("monstruosidades/ciclope", {
        "nome": "Ciclope",
        "familia": "Gigante",
        "variante": "Ciclope",
        "padrao": False,
        "tipo": "Monstruosidade",
        "subtipo": "Gigante",
        "papel": "Bruto",
        "tamanho": "Enorme",
        "nivel_poder": 7,
        "ambientes": ["Montanhas", "Colinas", "Ruínas", "Ilhas"],
        "descricao": "Gigante rústico de um único olho central com falta de percepção de profundidade, mas força bruta devastadora.",
        "tatica": "Erra tiros longos pela falta de profundidade, por isso corre para fechar distância e golpear duas vezes com a clava.",
        "fonte": "Manual dos Monstros (D&D 5e), p. 41, adaptado para M&M 3e",
        "ficha": ficha(
            For=8, Vig=7, Agi=0, Des=-1, Lut=6, Int=-1, Pro=0, Pre=-1,
            Esq=4, Apa=5, Fort=8, Res=9, Von=4,
            pericias={"Atletismo": 5, "Intimidação": 6},
            vantagens=["Ataque Poderoso", "Duro de Matar"],
            poderes=[
                pod("Porte Enorme", "Crescimento 6 (já somado em tamanho e defesas; Permanente, Inato)."),
                pod("Pele Dura", "Proteção 2."),
                pod("Olho Único", "–2 em ataques à distância além de alcance curto."),
            ],
            ataques=[
                atk("Clava Grande", 6, 8),
                atk("Pedra Arremessada", 5, 8, descricao="–2 além de alcance curto"),
            ],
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
