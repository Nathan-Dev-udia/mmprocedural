"""Gera dados/escudo/star_wars.json, o Escudo do Mestre de Star Wars.

Uso: python ferramentas/criar_star_wars_escudo.py
Rode depois de criar_star_wars_base.py, criar_star_wars_naves.py e criar_star_wars_comercio.py: as tabelas de armas,
de naves e de comércio são lidas do equipment.json, do naves.json e do comercio.json, para o escudo nunca ficar
diferente do gerador.

- Regras gerais de M&M (ações, manobras, condições, tratamento): ferramentas/escudo_mm.py.
- A Força, o Lado Sombrio, itens restritos e serviços: Star Wars Edição Saga (dados/generos/star_wars/fonte/saga/),
  com a conversão [Casa] descrita em cada bloco.
- Naves e combate de naves: naves.json (Saga, cap. 10, com o livro básico e o Manual dos Mecanismos Lite).
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "ferramentas"))

import escudo_mm as mm  # noqa: E402
from core.geracao import lado_sombrio  # noqa: E402

GENERO = RAIZ / "dados" / "generos" / "star_wars"
FONTE = GENERO / "fonte" / "saga"
DESTINO = RAIZ / "dados" / "escudo" / "star_wars.json"
tabela, lista = mm.tabela, mm.lista

EQUIPAMENTO = json.loads((GENERO / "equipment.json").read_text(encoding="utf-8"))
PODERES = json.loads((GENERO / "powers.json").read_text(encoding="utf-8"))
NAVES = json.loads((GENERO / "naves.json").read_text(encoding="utf-8"))
COMERCIO_DADOS = json.loads((GENERO / "comercio.json").read_text(encoding="utf-8"))
SAGA_EQUIPAMENTO = json.loads((FONTE / "equipamento.json").read_text(encoding="utf-8"))


def creditos(valor):
    return "—" if valor is None else f"{valor:,.0f} cr".replace(",", ".")


# ---------------------------------------------------------------- Testes

TESTES = {"id": "testes", "nome": "Testes", "blocos": [
    {"tipo": "formulas", "titulo": "Fórmulas", "itens": [
        "**Teste** = d20 + graduação + modificadores, contra a CD",
        "**Rotina** = 10 + graduação (sem pressão; só com treino na perícia)",
        "**Ataque com blaster** = d20 + Combate à Distância: Blasters, contra Esquiva + 10",
        "**Ataque com sabre de luz** = d20 + Combate Corpo-a-Corpo: Sabres de Luz, contra Aparar + 10",
        "**Poder da Força** = d20 + Combate à Distância: A Força (ataques) ou salvamento contra 10 + graduação",
        "**Salvamento contra dano** = d20 + Resistência, contra 15 + Dano",
    ]},
    tabela("Classes de dificuldade", ["CD", "Dificuldade", "Exemplo na galáxia"], [
        ["0", "Muito fácil", "Ligar um comlink ou achar a cantina mais próxima do porto espacial"],
        ["5", "Fácil", "Pilotar um landspeeder numa estrada aberta"],
        ["10", "Médio", "Consertar um dróide com o kit de ferramentas"],
        ["15", "Difícil", "Saltar para o hiperespaço com o computador de navegação"],
        ["20", "Desafiador", "Fatiar a segurança de um posto imperial"],
        ["25", "Formidável", "Atravessar um campo de asteroides a toda velocidade"],
        ["30", "Heroico", "Acertar o duto de exaustão de uma estação de batalha"],
        ["35", "Super-heroico", "Erguer um X-wing do pântano com a Força"],
    ]),
    tabela("Graus de sucesso e de falha", ["Resultado", "Grau"], [
        ["CD + 15 ou mais", "4 graus de sucesso"], ["CD + 10 a + 14", "3 graus de sucesso"],
        ["CD + 5 a + 9", "2 graus de sucesso"], ["CD a CD + 4", "1 grau de sucesso"],
        ["CD – 1 a CD – 5", "1 grau de falha"], ["CD – 6 a CD – 10", "2 graus de falha"],
        ["CD – 11 a CD – 15", "3 graus de falha"], ["CD – 16 ou menos", "4 graus de falha"],
    ], nota="20 natural: o resultado sobe um grau. Em ataques, 20 sempre acerta e 1 sempre erra."),
    lista("Perícias do Saga no M&M [Casa]", [
        "**Pilotar** → Veículos. **Mecânica** e **Usar Computador** → Tecnologia.",
        "**Reunir Informação** → Investigação. **Tratar Ferimento** → Tratamento.",
        "**Enganar** → Enganação. **Persuasão** (intimidar) → Intimidação.",
        "**Escalar, Saltar, Nadar** → Atletismo. **Tolerância** → Fortitude. **Iniciativa** → Iniciativa Aprimorada.",
        "**Usar a Força** → Especialidade: A Força (conhecimento) e Combate à Distância: A Força (ataques).",
        "**Sobrevivência, Conhecimento** → Especialidade (Sobrevivência, Política, Táticas, Astronavegação, Submundo).",
    ]),
    tabela("Testes opostos", ["Situação", "Quem age", "Quem resiste"], [
        ["Passar pela patrulha de stormtroopers", "Furtividade", "Percepção"],
        ["\"Estes não são os dróides que você procura\"", "Truque Mental", "Vontade"],
        ["Blefar para o oficial da alfândega", "Enganação", "Intuição"],
        ["Fatiar o computador contra o técnico do sistema", "Tecnologia", "Tecnologia"],
        ["Perseguição de speeders ou de naves", "Veículos", "Veículos"],
    ], nota="Os dois lados rolam e vence o maior total. Empate: vence quem tem o maior bônus."),
    mm.esforco_extra("um blaster, um poder da Força ou uma nave"),
    mm.PONTOS_HEROICOS,
]}

# ---------------------------------------------------------------- Combate

COMBATE = {"id": "combate", "nome": "Combate", "blocos": [
    lista("Turno de combate", [
        "**Iniciativa:** d20 + Agilidade + 4 por graduação de Iniciativa Aprimorada.",
        "**Modo atordoar:** pistolas e rifles blaster com esse modo trocam de Dano para Aflição (Fortitude: tonto, "
        "atordoado, incapacitado) com uma ação livre; o alcance fica curto.",
        "**Sabre de luz:** acender ou apagar é ação livre. Defletir disparos usa o poder da Força do Jedi.",
        "**Dróides:** comandar um dróide é ação de movimento. Armas de íon desligam dróides e eletrônicos.",
    ]),
    mm.acoes([
        ["Trocar o modo do blaster", "Livre", "Entre letal e atordoar (uma vez por turno)."],
        ["Trocar de poder da Força", "Livre", "Muda o poder ativo do arranjo A Força (uma vez por turno)."],
        ["Pilotar", "Movimento", "Move o veículo até a Velocidade dele; manobras arriscadas pedem Veículos."],
    ], comandar="um dróide ou um capanga"),
    mm.manobras("de speeder, por exemplo"),
    tabela("Camuflagem e cobertura", ["Situação", "Ataque", "Exemplos"], [
        ["Camuflagem parcial", "–2", "Fumaça de granada, tempestade de areia, cantina mal iluminada"],
        ["Camuflagem total", "–5", "Escuridão total, campo de força de camuflagem"],
        ["Cobertura parcial", "–2", "Caixotes de carga, painel de controle, porta meio aberta"],
        ["Cobertura total", "–5", "Antepara blindada, casco de nave"],
    ]),
    mm.cerco("blaster, arco ou lâmina arremessada", "Não vale para poderes da Força, granadas nem fogo em área."),
]}

# ---------------------------------------------------------------- Armas (do equipment.json)

def _linhas_de_armas(categorias):
    linhas = []
    for i in EQUIPAMENTO:
        if i["categoria"] not in categorias or not i.get("ataque"):
            continue
        a = i["ataque"]
        efeito = "Aflição" if a.get("efeito_nome") == "Aflição" else "Dano"
        texto = f"{efeito} {a['efeito']}" + (" + Força" if a.get("soma_forca") else "")
        extras = [m for m, ok in (("Multiataque", a.get("multiataque")), ("Área", a["tipo"] == "area"),
                                  (f"crítico {a['critico']}–20", a["critico"] < 20)) if ok]
        linhas.append([i["nome"], texto + (f" ({', '.join(extras)})" if extras else ""), creditos(i.get("preco")),
                       ", ".join(i.get("restricao") or []) or "—"])
    return linhas


ARMAS = {"id": "armas", "nome": "Armas", "blocos": [
    tabela("Blasters e armas à distância", ["Arma", "Efeito", "Preço", "Restrição"],
           _linhas_de_armas({"Pistola blaster", "Rifle blaster", "Arma de projéteis", "Arma pesada", "Arma primitiva"}),
           nota="Dano pela média dos dados do Saga: 3d6 → 4, 3d8 → 5, 3d10 → 6, 3d12 → 7 [Casa]. Íon só afeta "
                "máquinas, dróides e eletrônicos."),
    tabela("Armas corpo a corpo", ["Arma", "Efeito", "Preço", "Restrição"],
           _linhas_de_armas({"Arma branca", "Vibroarma", "Sabre de luz"}),
           nota="O sabre de luz corta portas, blindagem e quase qualquer objeto comum (o Mestre decide)."),
    tabela("Granadas e explosivos", ["Arma", "Efeito", "Preço", "Restrição"],
           _linhas_de_armas({"Granada", "Explosivo"}),
           nota="Área: quem está na área faz Esquiva (CD 10 + graduação) para sofrer só metade do efeito."),
]}

# ---------------------------------------------------------------- Condições

CONDICOES = {"id": "condicoes", "nome": "Condições e graus", "blocos": [
    {"tipo": "gerado", "fonte": "aflicao"},
    {"tipo": "gerado", "fonte": "dano"},
    mm.condicoes_basicas("Ações ditadas pela fonte (Truque Mental, bloqueador de restrição num dróide)."),
    mm.CONDICOES_COMBINADAS,
    {"tipo": "gerado", "fonte": "recuperacao"},
    mm.tratamento("medpac", extras=[
        ["Tanque de bacta", "—", "Recupera 1 condição de dano por hora (300 cr por hora, Saga)."],
        ["Consertar um dróide", "20", "Tecnologia com kit de ferramentas; mesmas condições de uma nave (aba Naves)."],
    ]),
]}

# ---------------------------------------------------------------- A Força e o Lado Sombrio

def _linhas_da_forca(lado_sombrio):
    return [[p["nome"], p["estatistica"], p["descricao"]] for p in PODERES
            if p.get("categoria") != "racial" and bool(p.get("so_npc")) == lado_sombrio]


FORCA = {"id": "forca", "nome": "A Força e o Lado Sombrio", "blocos": [
    lista("O arranjo A Força [Casa]", [
        "**Um poder por vez:** os poderes da Força formam um arranjo. O mais caro paga o custo cheio e cada outro custa "
        "**1 PP**. Trocar o poder ativo é ação livre, uma vez por turno.",
        "**Sempre ligados:** Sentir o perigo e Sentir a Força ficam fora do arranjo.",
        "**Teto:** no máximo 35% do orçamento do personagem em poderes.",
        "**Pontos de Força do Saga = Pontos heroicos:** gastar um para melhorar um teste, evitar a morte ou fazer "
        "penitência.",
    ]),
    tabela("Poderes da Força", ["Poder", "Efeito no M&M", "Descrição"], _linhas_da_forca(False)),
    tabela("Poderes do Lado Sombrio", ["Poder", "Efeito no M&M", "Descrição"], _linhas_da_forca(True),
           nota="Usar qualquer um deles sobe a Pontuação do Lado Sombrio em 1, sempre."),
    tabela("Pontuação do Lado Sombrio (Saga, cap. 6)", ["Pontuação", "Estado", "Efeito"],
           [list(l) for l in lado_sombrio.ESTADOS_LADO_SOMBRIO],
           nota=lado_sombrio.NOTA_LIMITE),
    tabela("Transgressões", ["Gravidade", "Ato", "Pontuação"],
           [list(l) for l in lado_sombrio.TRANSGRESSOES]),
    lista("Voltando para a luz", lado_sombrio.VOLTANDO_PARA_A_LUZ),
]}

# ---------------------------------------------------------------- Naves (do naves.json)

def _velocidade(nave):
    v = nave["velocidade"]
    partes = [f"{rotulo} {v[chave]}" for chave, rotulo in (("chao", "chão"), ("atmosfera", "ar"), ("espaco", "espaço"))
              if chave in v]
    return ", ".join(partes)


def _arma_curta(arma):
    """'Canhões laser: Dano 10, Multiataque' (toda arma de nave é À Distância; íon vira uma palavra)."""
    extras = [m for m in arma["modificadores"] if m != "À Distância"] + (["íon"] if arma["ion"] else [])
    return f"{arma['nome']}: Dano {arma['dano']}" + (f", {', '.join(extras)}" if extras else "")


def _linhas_das_naves(filtro):
    linhas = []
    for n in NAVES["naves"]:
        if not filtro(n):
            continue
        resistencia = str(n["resistencia"]) + (f" ({n['escudos']} de escudos)" if n["escudos"] else "") \
            + (", Impenetrável" if n["impenetravel"] else "")
        armas = "; ".join(_arma_curta(a) for a in n["armas"]) or "—"
        linhas.append([n["nome"], n["tamanho"], _velocidade(n), str(n["defesa"]), resistencia, armas,
                       creditos(n.get("preco"))])
    return linhas


COLUNAS_DAS_NAVES = ["Nave", "Tamanho", "Velocidade", "Defesa", "Resistência", "Armas", "Preço"]
R = NAVES["regras"]
NAVES_ABA = {"id": "naves", "nome": "Naves", "blocos": [
    tabela("Caças e transportes", COLUNAS_DAS_NAVES,
           _linhas_das_naves(lambda n: "espaco" in n["velocidade"] and n["tamanho"] != "Incrível"),
           nota="Todas as armas de nave são À Distância; íon só afeta máquinas. Velocidade no espaço = 10 + o "
                "deslocamento em escala de nave do Saga; na atmosfera, pela velocidade máxima em km/h. "
                "Hiperpropulsor: Movimento 2 (Viagem Espacial 2) [Casa]."),
    tabela("Naves capitais", COLUNAS_DAS_NAVES, _linhas_das_naves(lambda n: n["tamanho"] == "Incrível"),
           nota=("Escala de nave capital: armas de caças e de personagens não a ferem, a não ser num ponto fraco, "
                 "e as armas dela miram caças com –5.")),
    tabela("Veículos terrestres e speeders", COLUNAS_DAS_NAVES,
           _linhas_das_naves(lambda n: "espaco" not in n["velocidade"])),
    tabela("Testes de manobra (Veículos)", ["Manobra", "CD"],
           [[c["manobra"], str(c["cd"])] for c in R["testes_de_manobra"]["cds"]],
           nota=R["testes_de_manobra"]["texto"]),
    lista("Combate de naves (M&M 3e, Manual dos Mecanismos)",
          [f"**Pilotagem:** {R['pilotagem']}", f"**Teste de Controle:** {R['controle']}"]
          + [f"**{m['nome']}:** {m['texto']}" for m in R["manobras"]]
          + [f"**Escudos:** {R['escudos']}"]),
    tabela("Acerto crítico numa nave (1d20, opcional)", ["d20", "Parte", "Efeito"],
           [[c["resultado"], c["parte"], c["efeito"]] for c in R["criticos"]["tabela"]], nota=R["criticos"]["texto"]),
    lista("Dano, conserto e hiperespaço", [f"**{d['condicao']}:** {d['texto']}" for d in R["dano"]]
          + [f"**Conserto:** {R['conserto']}", f"**Hiperespaço:** {R['hiperespaco']}"]),
]}

# ---------------------------------------------------------------- Viagem

HIPER = NAVES["hiperespaco"]
ROTAS_NOTA = " ".join(f"**{r['nome']}:** {r['texto']}" for r in HIPER["rotas"])
VIAGEM = {"id": "viagem", "nome": "Viagem", "blocos": [
    {"tipo": "gerado", "fonte": "tempo_de_viagem"},
    tabela("Tempos de viagem no hiperespaço [Casa]",
           ["Distância", "Exemplos", "×0,5", "×1", "×2", "×3", "×4"],
           [[t["trecho"], t["exemplos"], t["por_classe"]["0.5"], t["por_classe"]["1"],
             t["por_classe"]["2"], t["por_classe"]["3"], t["por_classe"]["4"]] for t in HIPER["tempos"]],
           nota=f"Distância em anéis entre as regiões (aba Comércio). {ROTAS_NOTA}"),
    tabela("Astronavegação (Saga, Tabela 13-1)", ["Situação", "CD / Mod.", "Observação"],
           [[c["situacao"], c["cd"], c["observacao"]] for c in HIPER["astronavegacao"]["cds"]],
           nota=f"Perícia: {HIPER['astronavegacao']['pericia']}. {HIPER['astronavegacao']['falha']}"),
    {"tipo": "gerado", "fonte": "montarias"},
    {"tipo": "gerado", "fonte": "carga"},
    {"tipo": "gerado", "fonte": "queda"},
    {"tipo": "gerado", "fonte": "medidas"},
]}

# ---------------------------------------------------------------- Galáxia e créditos

RESTRICAO = SAGA_EQUIPAMENTO["itens_restritos"]["tabela_8_2_objetos_restritos"]["linhas"]
SERVICOS = SAGA_EQUIPAMENTO["servicos_e_despesas"]["linhas"]
GALAXIA = {"id": "galaxia", "nome": "Galáxia e créditos", "blocos": [
    tabela("Objetos restritos (Saga, Tabela 8-2)", ["Restrição", "Licença", "Mercado negro", "CD", "Tempo"],
           [[r["categoria_da_restricao"], f"{r['taxa_da_licenca_percentual_do_custo_base']}% do preço",
             f"preço × {r['custo_no_mercado_negro_multiplicador']}", str(r["cd_da_pericia"]),
             r["tempo_requerido_texto"]] for r in RESTRICAO],
           nota="Licença: Especialidade: Política (burocracia) contra a CD. Suborno: Persuasão; identidade falsa: "
                "Enganação (falhar por 5 ou mais alerta as autoridades). Achar um vendedor no mercado negro: "
                "Investigação contra a mesma CD."),
    tabela("Serviços e despesas (Saga, Tabela 8-9)", ["Serviço", "Opção", "Preço"],
           [[s["grupo"], s["servico"], creditos(s["custo"])] for s in SERVICOS]),
    lista("A Era da Rebelião", [
        "**O Império** governa pelo medo: stormtroopers nos portos, oficiais em cada mundo e a frota de Destróieres "
        "Estelares. Os Jedi foram caçados quase até o fim.",
        "**A Aliança Rebelde** luta escondida, com pouca gente, naves velhas e muita coragem.",
        "**O submundo:** Hutts, sindicatos do crime e caçadores de recompensas lucram com os dois lados.",
        "**Mundos:** Coruscant (capital imperial), Tatooine e o Anel Exterior (sem lei), Hoth, Endor, Bespin.",
    ]),
]}

# ---------------------------------------------------------------- Comércio e contrabando (do comercio.json)

def _fator(valor):
    return f"×{valor:g}".replace(".", ",")


def _nomes_das_regioes(ids):
    nomes = {r["id"]: r["nome"] for r in COMERCIO_DADOS["regioes"]}
    return ", ".join(nomes[i] for i in ids)


def _percentual(fracao):
    return "toda a carga" if fracao >= 1 else f"{fracao * 100:g}% da carga da nave"


F = COMERCIO_DADOS["fatores"]
COMERCIO = {"id": "comercio", "nome": "Comércio e contrabando", "blocos": [
    {"tipo": "formulas", "titulo": "Contas de uma corrida [Casa]", "itens": [
        f"**Preço por tonelada** = preço base × mercado (região que produz {_fator(F['produz'])}, comum "
        f"{_fator(F['comum'])}, que procura {_fator(F['procura'])}) × humor do mercado",
        "**Negociação** = ±10% por grau de Persuasão contra Intuição do comerciante (máximo 30%)",
        "**Lucro** = venda − compra − tarifa do destino − atracação − combustível (1% do preço da nave por salto)",
        "**Receptador** paga o preço de mercado × multiplicador do mercado negro do Saga ÷ 2",
    ]},
    tabela("Regiões da galáxia", ["Região", "Mundos", "Tarifa", "Fiscalização", "Atracação"],
           [[r["nome"], r["mundos"], f"{r['tarifa']}%", f"+{r['fiscalizacao']}", f"{creditos(r['atracacao'])}/dia"]
            for r in COMERCIO_DADOS["regioes"]],
           nota="Fiscalização: bônus do fiscal em Percepção e Intuição e dos sensores da patrulha. Distância para o "
                "frete e para o hiperespaço (aba Viagem): Núcleo, Colônias, Orla Interior, Expansão, Orla Média e "
                "Orla Exterior/Espaço Hutt são anéis seguidos, uma região por anel."),
    tabela("Mercadorias", ["Mercadoria", "Preço base (t)", "Restrição", "Barata em", "Procurada em"],
           [[m["nome"], creditos(m["preco"]), m["restricao"] or "—", _nomes_das_regioes(m["produz"]),
             _nomes_das_regioes(m["procura"])] for m in COMERCIO_DADOS["mercadorias"]],
           nota="Restrição pela Tabela 8-2 do Saga (aba Galáxia e créditos): sem licença, só no mercado negro."),
    tabela("Humor do mercado (d20, opcional)", ["d20", "Estado", "Fator", "Por quê"],
           [[h["d20"], h["estado"], _fator(h["fator"]), h["texto"]] for h in COMERCIO_DADOS["humor_do_mercado"]],
           nota="Role uma vez por mercadoria quando a nave chega ao porto; vale até ela partir."),
    lista("Comprar, vender e fretar", COMERCIO_DADOS["negociacao"] + COMERCIO_DADOS["frete"]),
    tabela("Esconderijos na nave", ["Esconderijo", "CD da busca", "Guarda", "Preço", "Instalar"],
           [[e["nome"], str(e["cd"]), _percentual(e["capacidade"]), creditos(e["preco"]), e["instalar"]]
            for e in COMERCIO_DADOS["esconderijos"]],
           nota="Um YT-1300 (100 t) esconde 5 t num compartimento profissional."),
    lista("Inspeção na alfândega", COMERCIO_DADOS["inspecao"]),
    tabela("Pego com a carga", ["Carga", "Consequência"],
           [[c["restricao"], c["efeito"]] for c in COMERCIO_DADOS["consequencias"]]),
    lista("Exemplo: uma corrida do YT-1300", COMERCIO_DADOS["exemplo"]),
]}

ESCUDO = {
    "genero": "star_wars",
    "titulo": "Escudo do Mestre — Star Wars",
    "subtitulo": "Mutantes & Malfeitores 3ª edição · Era da Rebelião · convertido do Star Wars Edição Saga [Casa]",
    "letalidade": {
        "padrao": "equilibrada",
        "ataques_padrao": "socos, coronhadas e blasters no modo atordoar",
        "ataques_letais": "blasters, sabres de luz, vibroarmas, explosivos e armas de nave",
        "aflicao_exemplos": {"1": "Atordoamento da Força (tonto), Truque Mental (tonto)",
                             "2": "Blaster no modo atordoar (atordoado), Aperto da Força (exausto)",
                             "3": "Granada de atordoamento (incapacitado), Truque Mental (controlado)"},
        "recuperacao_extras": ["**Bacta:** um tanque de bacta recupera 1 condição de dano por hora em qualquer "
                               "letalidade (300 cr por hora)."],
    },
    "abas": [TESTES, COMBATE, ARMAS, CONDICOES, FORCA, NAVES_ABA, VIAGEM, GALAXIA, COMERCIO],
}

DESTINO.write_text(json.dumps(ESCUDO, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Escudo gravado em", DESTINO)
