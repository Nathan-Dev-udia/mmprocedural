"""Planilhas (.xlsx) de armas, itens e poderes montadas a partir dos JSON do gênero.

Como o apêndice dos livros, saem sempre iguais ao que o gerador usa: mudar um item ou um poder no JSON já muda
a planilha. Os outros gêneros não têm planilha de equipamento.
"""

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from core import formatter, medidas, rules
from core.geracao import player

# Gêneros cujas planilhas saem dos dados, e quais.
GERADAS = {
    "fantasia": ("armas", "itens", "poderes"),
    "faroeste": ("armas", "itens"),
    "escola_de_magia": ("armas", "itens", "poderes"),
    "star_wars": ("armas", "itens", "poderes"),
}

# Folhas da planilha de armas: (título, categoria(s) do equipment.json). Só entram os itens com ataque.
FOLHAS_DE_ARMAS = {
    "fantasia": (("Armas brancas", "Arma branca"), ("Armas à distância", "Arma à distância")),
    "faroeste": (("Armas de fogo", "Arma de fogo"), ("Armas brancas", "Arma branca"),
                 ("Armas de arremesso", "Arma de arremesso"), ("Explosivos", "Explosivos")),
    "escola_de_magia": (("Varinhas e armas", "Varinhas"),),
    "star_wars": (
        ("Blasters e à distância", ("Pistola blaster", "Rifle blaster", "Arma de projéteis", "Arma pesada", "Arma primitiva")),
        ("Corpo a corpo e sabres", ("Arma branca", "Vibroarma", "Sabre de luz")),
        ("Granadas e explosivos", ("Granada", "Explosivo")),
    ),
}

# Faroeste: as classes de arma de fogo do Manual dos Mecanismos (Lite), tabela de armas, p. 29; descrições nas p. 31-32.
CLASSES_DE_ARMAS_DE_FOGO = [
    ["Pistola de apoio", "Dano 2 à distância", 4, "Do tamanho da palma da mão, de baixo calibre e fácil de esconder."],
    ["Pistola leve", "Dano 3 à distância", 6, "Revólver ou pistola de pequeno calibre."],
    ["Pistola pesada", "Dano 4 à distância", 8, "Revólver ou pistola de alto calibre."],
    ["Rifle", "Dano 4 à distância", 8, "Cano longo, usado com as duas mãos: mais alcance e mira mais estável."],
    ["Rifle de alto poder", "Dano 5 à distância", 10, "Versão mais potente do rifle."],
    ["Escopeta", "Dano 5 à distância", 10, "Com chumbo: +2 no ataque, mas Dano máximo 3 contra armadura."],
    ["Submetralhadora (pistola)", "Dano 3 à distância, Multiataque", 9, "Pistola de disparo automático."],
    ["Rifle de assalto", "Dano 5 à distância, Multiataque", 15, "Arma automática de cano longo."],
]
NOTAS_DAS_ARMAS_DO_FAROESTE = [
    ["Classe", "Derringers, pepperboxes e a pistola-adaga são pistolas de apoio. Revólveres de dano 2d6 no livro de "
               "faroeste são pistolas leves; os de 2d6+1 (calibres .44 e .45), pistolas pesadas. Carabinas e rifles "
               "de 2d8 são rifles; os de 2d10, rifles de alto poder."],
    ["Gatlings", "O manual não as traz: usam Multiataque com os perfis de submetralhadora (pistola) e rifle de "
                 "assalto. Só disparam em rajada; a metralhadora fica montada num tripé ou numa carroça."],
    ["Pólvora negra", "Armas de carga pela boca recarregam devagar (ação padrão). O manual (p. 32) sugere ainda a "
                      "falha Não Confiável (1 disparo a cada 5 rodadas), se o mestre quiser mais realismo."],
    ["Munição", "O manual não controla munição: ficar sem balas é uma complicação. Tiros e Munição são referência."],
    ["Distância", "Graduação do Dano × 7,5 m (curta, sem penalidade), × 15 m (média, –2 no ataque) e × 30 m "
                  "(longa, –5 no ataque)."],
    ["Custo (PP)", "O custo em pontos de poder do manual. Com equipamento em dinheiro, as armas são pagas em dólares "
                   "e o custo em PP não sai do orçamento do personagem."],
    ["Peso", "Do livro de faroeste. \"Estimado\" quando o livro não pesa o item; \"desprezível\" quando nem conta."],
]

AZUL_CLARO = PatternFill("solid", fgColor="C7DBF1")   # o mesmo dos cabeçalhos dos livros

ROTULO_DA_CATEGORIA = {"arcana": "Magia arcana", "divina": "Magia divina", "natureza": "Magia da natureza",
                       "pacto": "Magia de pacto", "bardica": "Magia bárdica", "marcial": "Dom marcial",
                       "sinais": "Sinal de bruxo", "mutacao": "Mutação de bruxo", "racial": "Traço racial",
                       "infusao": "Infusão de artífice",
                       "utilidade": "Feitiço utilitário", "encantamento": "Encantamento",
                       "combate": "Feitiço de combate", "duelo": "Feitiço de duelo / Azaração",
                       "defesa": "Defesa contra as Artes das Trevas", "transfiguracao": "Transfiguração",
                       "cura": "Feitiço de cura", "movimento": "Movimento / Aparatação",
                       "artes_das_trevas": "Artes das Trevas (Proibido)"}
ROTULO_DA_CATEGORIA_POR_GENERO = {
    "star_wars": {
        "alteracao": "A Força · Alteração",
        "controle": "A Força · Controle",
        "cura": "A Força · Cura",
        "defesa": "A Força · Defesa",
        "movimento": "A Força · Movimento",
        "sentidos": "A Força · Sentidos",
        "lado_sombrio": "Lado Sombrio (NPC)",
        "racial": "Traço de espécie",
    },
}


def preco_em_moedas(valor):
    """1.500 po, 5 pp, 4 pc: a moeda menor quando o valor não fecha em peças de ouro."""
    if valor is None:
        return "a combinar"
    pecas_de_cobre = round(valor * 100)
    if pecas_de_cobre % 100 == 0:
        return f"{pecas_de_cobre // 100:,} po".replace(",", ".")
    if pecas_de_cobre % 10 == 0:
        return f"{pecas_de_cobre // 10} pp"
    return f"{pecas_de_cobre} pc"


def _preco(dados, valor):
    """15 po na fantasia; $15 ou 2.550eb nos outros gêneros."""
    if dados["genero"]["id"] == "fantasia":
        return preco_em_moedas(valor)
    return "a combinar" if valor is None else formatter.dolares(valor, player.moeda(dados))


def _folha(livro, titulo, cabecalho, linhas, larguras):
    folha = livro.create_sheet(titulo)
    folha.append(cabecalho)
    for linha in linhas:
        folha.append(linha)
    for celula in folha[1]:
        celula.font = Font(bold=True)
        celula.fill = AZUL_CLARO
        celula.alignment = Alignment(vertical="center", wrap_text=True)
    for coluna, largura in enumerate(larguras, start=1):
        folha.column_dimensions[get_column_letter(coluna)].width = largura
    for linha in folha.iter_rows(min_row=2):
        for celula in linha:
            celula.alignment = Alignment(vertical="top", wrap_text=True)
    folha.freeze_panes = "B2"
    folha.auto_filter.ref = folha.dimensions
    return folha


def _colunas_de_peso(dados, item):
    """[peso, graduação de massa]: a graduação fica vazia para o que pesa tão pouco que nem conta."""
    kg = player.peso_do_item(dados, item)
    graduacao = medidas.graduacao_de_massa(kg) if kg is not None else None
    return [formatter.peso(kg, item.get("peso_estimado")), "—" if graduacao is None else graduacao]


def _velocidade(item):
    if "velocidade" not in item:
        return ""
    texto = f"Velocidade {item['velocidade']} ({medidas.km_por_hora(item['velocidade']):g} km/h"
    texto += ", na água)" if item["categoria"] == "Veículos" and "barco" in item["id"] else ")"
    if item.get("carga"):
        texto += f"; carga {item['carga']} kg (massa {medidas.graduacao_de_massa(item['carga'])})"
    return texto


def _salvar(livro):
    del livro[livro.sheetnames[0]]   # a folha vazia que o Workbook cria
    saida = io.BytesIO()
    livro.save(saida)
    return saida.getvalue()


def _efeito_da_arma(ataque):
    efeito = ataque.get("efeito_nome", "Dano")
    alcance = {"distancia": "à distância", "area": "em área"}.get(ataque["tipo"], "corpo a corpo")
    texto = f"{efeito} {ataque['efeito']} {alcance}" + (" + Força" if ataque.get("soma_forca") else "")
    if ataque.get("multiataque"):
        texto += ", Multiataque"
    if ataque.get("resistido_por"):
        texto += f", resistido por {ataque['resistido_por']}"
    return texto


def _folhas_de_armas(dados):
    """[(título, [armas])] da planilha de armas; os itens que ficam nela não se repetem na planilha de itens."""
    catalogo = player.catalogo_do_jogador(dados)
    resultado = []
    for titulo, categoria in FOLHAS_DE_ARMAS.get(dados["genero"]["id"], ()):
        categorias = (categoria,) if isinstance(categoria, str) else categoria
        resultado.append((titulo, [i for i in catalogo if i["categoria"] in categorias and i.get("ataque")]))
    return resultado


def _critico(ataque):
    return f"{ataque.get('critico', 20)}–20" if ataque.get("critico", 20) < 20 else "20"


def _distancias(ataque):
    """"22,5 / 45 / 90 m": curta, média e longa, pela graduação do Dano (livro básico, cap. 6)."""
    if ataque["tipo"] != "distancia":
        return ""
    return " / ".join(f"{ataque['efeito'] * metros:g}".replace(".", ",") for metros in (7.5, 15, 30)) + " m"


def planilha_de_armas(dados):
    livro = Workbook()
    catalogo = player.catalogo_do_jogador(dados)
    genero_id = dados["genero"]["id"]
    if genero_id == "star_wars":
        cabecalho = ["Arma", "Categoria", "Comércio", "Perícia", "Efeito", "Crítico", "Restrição", "Custo (PP)",
                     "Preço", "Peso", "Massa (graduação)", "Distância (curta / média / longa)", "Notas", "Fonte"]
        larguras = [30, 18, 18, 34, 34, 9, 14, 10, 12, 11, 11, 20, 45, 55]
        for titulo, armas_da_folha in _folhas_de_armas(dados):
            linhas = []
            for i in armas_da_folha:
                ataque = i["ataque"]
                linhas.append([i["nome"], i["categoria"], i.get("comercio", ""), ataque.get("pericia", ""),
                               _efeito_da_arma(ataque), _critico(ataque), ", ".join(i.get("restricao") or []) or "—",
                               i.get("custo"), _preco(dados, i.get("preco"))] + _colunas_de_peso(dados, i)
                              + [_distancias(ataque), i.get("notas", "") or i.get("descricao", ""), i.get("fonte", "")])
            if linhas:
                _folha(livro, titulo, cabecalho, linhas, larguras)
        _folha(livro, "Como ler", ["Item / Regra", "O que faz"], [
            ["Dano [Casa]", "Convertido pela média dos dados do Star Wars Edição Saga: 3d6 → 4, 3d8 → 5, 3d10 → 6, "
                            "3d12 → 7. Armas corpo a corpo e arremessadas somam a Força."],
            ["Modo atordoar", "Blasters e armas com modo atordoar trocam o Dano por Aflição (Fortitude: tonto, "
                              "atordoado, incapacitado) com alcance curto, usando uma ação livre."],
            ["Íon", "Armas de íon só afetam máquinas, dróides, veículos e eletrônicos; seres vivos ignoram."],
            ["Sabre de luz", "Item raro (3.000 cr); o Jedi recebe de origem pagando parte do preço. Corta portas e "
                             "blindagem comum a critério do Mestre."],
            ["Restrições (Tabela 8-2)", "Licenciada (+5% / CD 10 / ×2 mercado negro), Restrita (+10% / CD 15 / ×3), "
                                        "Militar (+20% / CD 20 / ×4), Ilegal (+50% / CD 25 / ×5)."],
            ["Distância", "Graduação do Dano × 7,5 m (curta), × 15 m (média, –2) e × 30 m (longa, –5)."],
            ["Créditos (cr)", "As armas são pagas em créditos iniciais; o custo em PP não sai do orçamento."],
        ], [24, 100])
        return _salvar(livro)
    sem_fogo = genero_id in ("fantasia", "escola_de_magia")
    if sem_fogo:
        cabecalho = ["Arma", "Comércio", "Perícia", "Efeito", "Tipo de dano", "Qualidades", "Crítico", "Custo (PP)",
                     "Preço", "Peso", "Massa (graduação)", "Notas", "Fonte"]
        larguras = [28, 22, 32, 30, 18, 26, 9, 10, 11, 11, 11, 45, 60]
    else:
        cabecalho = ["Arma", "Comércio", "Classe", "Perícia", "Efeito", "Crítico", "Custo (PP)", "Preço", "Peso",
                     "Massa (graduação)", "Tiros", "Munição", "Distância (curta / média / longa)", "Notas", "Fonte"]
        larguras = [30, 18, 22, 32, 34, 9, 10, 11, 11, 11, 7, 32, 20, 40, 60]
    for titulo, armas_da_folha in _folhas_de_armas(dados):
        linhas = []
        for i in armas_da_folha:
            ataque = i["ataque"]
            if sem_fogo:
                linhas.append([i["nome"], i.get("comercio", ""), ataque.get("pericia", ""), _efeito_da_arma(ataque),
                               ataque.get("descritor", ""), ", ".join(ataque.get("qualidades", [])), _critico(ataque),
                               i.get("custo"), _preco(dados, i.get("preco"))] + _colunas_de_peso(dados, i)
                              + [i.get("notas", "") or i.get("descricao", ""), i.get("fonte", "")])
            else:
                municao = dados["equipamentos"][i["municao"]]["nome"] if i.get("municao") else ""
                linhas.append([i["nome"], i.get("comercio", ""), i.get("classe", ""), ataque.get("pericia", ""),
                               _efeito_da_arma(ataque), _critico(ataque), i.get("custo"), _preco(dados, i.get("preco"))]
                              + _colunas_de_peso(dados, i)
                              + [i.get("tiros", ""), municao, _distancias(ataque), i.get("notas", ""),
                                 i.get("fonte", "")])
        if linhas:
            _folha(livro, titulo, cabecalho, linhas, larguras)
    armas = {}
    for arma in catalogo:
        if arma.get("municao"):
            armas.setdefault(arma["municao"], []).append(arma["nome"])
    if genero_id != "escola_de_magia":
        _folha(livro, "Munição", ["Munição", "Comércio", "Preço", "Peso", "Massa (graduação)", "Para", "Descrição"],
               [[i["nome"], i.get("comercio", ""), _preco(dados, i.get("preco"))] + _colunas_de_peso(dados, i)
                + [", ".join(armas.get(i["id"], [])), i.get("descricao", "")]
                for i in catalogo if i["categoria"] == "Munição"], [30, 18, 11, 11, 11, 24, 40])
    if not sem_fogo:
        _folha(livro, "Classes de armas", ["Classe", "Efeito", "Custo (PP)", "Descrição"],
               [[c, e, custo, d] for c, e, custo, d in CLASSES_DE_ARMAS_DE_FOGO], [26, 34, 10, 70])
        _folha(livro, "Como ler", ["Coluna", "O que quer dizer"], NOTAS_DAS_ARMAS_DO_FAROESTE, [16, 100])
        return _salvar(livro)
    if genero_id == "escola_de_magia":
        _folha(livro, "Como ler", ["Item / Regra", "O que faz"], [
            ["Varinha e Arranjo", "A varinha é o foco físico exigido para conjurar os feitiços do Arranjo Varinha "
                                  "(Removível, –1 PP). Sem feitiço específico, dispara centelhas mágicas (Dano 1 à "
                                  "distância)."],
            ["Bastão de Batedor", "Usado por Batedores no Quadribol para rebater Balaços de ferro (e como arma "
                                  "improvisada de contusão em emergências)."],
            ["Preço em Galeões", "1 Galeão (G) = 17 Sicles (S) = 493 Nuques (N). Compradas com o dinheiro inicial."],
        ], [22, 100])
        return _salvar(livro)
    _folha(livro, "Qualidades", ["Qualidade", "O que faz"],
           [[nome, texto] for nome, texto in rules.QUALIDADES_DE_ARMA.items()]
           + [["Dano", "Pelo dado do Livro do Jogador (D&D 5e): d4 → 1, d6 → 2, d8 → 3, d10, d12 ou 2d6 → 4. Armas "
                       "brancas e arremessadas somam a Força."],
              ["Custo (PP)", "Pelo Gadget Guide: Archaic Weapons: 1 por graduação de Dano (2 à distância, ou 1 se a "
                             "arma tiver 5 usos ou menos), mais as qualidades. Na fantasia, as armas são pagas em ouro: "
                             "o custo em PP não sai do orçamento do personagem."],
              ["Tipo de dano", "Descritor: corte, perfuração, esmagamento, prata, ácido, fogo. Importa contra "
                               "criaturas vulneráveis ou resistentes a um tipo."]],
           [16, 100])
    return _salvar(livro)


def _conteudo_do_kit(dados, item):
    partes = []
    for entrada in item.get("kit", []):
        item_id, quantidade = (entrada["id"], entrada["quantidade"]) if isinstance(entrada, dict) else (entrada, 1)
        nome = dados["equipamentos"][item_id]["nome"]
        partes.append(f"{quantidade}× {nome}" if quantidade > 1 else nome)
    return ", ".join(partes)


def planilha_de_itens(dados):
    livro = Workbook()
    todos = player.catalogo_do_jogador(dados)
    na_planilha_de_armas = {i["id"] for _, armas in _folhas_de_armas(dados) for i in armas}
    catalogo = [i for i in todos if i["id"] not in na_planilha_de_armas and i["categoria"] != "Munição"]
    linhas = []
    for item in catalogo:
        efeito = item.get("descricao", "")
        if item.get("protecao"):
            efeito = f"Proteção {item['protecao']}"
        elif item.get("defesas_ativas"):
            efeito = f"+{item['defesas_ativas']} em Esquiva e Aparar"
        linhas.append([item["categoria"], item["nome"], item.get("comercio", ""), _preco(dados, item.get("preco"))]
                      + _colunas_de_peso(dados, item)
                      + [_velocidade(item), efeito, _conteudo_do_kit(dados, item), item.get("fonte", "")])
    _folha(livro, "Itens", ["Categoria", "Item", "Comércio", "Preço", "Peso", "Massa (graduação)",
                            "Velocidade e carga", "Efeito / descrição", "Conteúdo (kits)", "Fonte"],
           linhas, [22, 32, 18, 11, 13, 11, 30, 60, 50, 50])
    # Tudo o que se compra, armas incluídas, agrupado pela loja: filtrar "Ferreiro" mostra espadas e armaduras.
    por_comercio = sorted(todos, key=lambda i: (i.get("comercio", ""), i["categoria"], i["nome"]))
    _folha(livro, "Por comércio", ["Comércio", "Item", "Categoria", "Preço", "Peso", "Massa (graduação)"],
           [[i.get("comercio", ""), i["nome"], i["categoria"], _preco(dados, i.get("preco"))]
            + _colunas_de_peso(dados, i) for i in por_comercio], [20, 32, 22, 11, 13, 11])
    _folha_de_medidas(livro)
    return _salvar(livro)


def _folha_de_medidas(livro):
    linhas = [[g, m["massa"], m["tempo"], m["distancia"], m["volume"]] for g, m in medidas.tabela().items()]
    folha = _folha(livro, "Tabela de medidas", ["Graduação", "Massa", "Tempo", "Distância", "Volume"], linhas,
                   [11, 16, 14, 14, 16])
    notas = ["Fonte: livro básico de M&M 3ª edição, Tabela de Medidas. Fora da tabela, cada graduação dobra (ou "
             "divide pela metade) a anterior: –6 = 500 g, –7 = 250 g.",
             "Um valor pertence à menor graduação que o alcança: uma espada de 1,5 kg tem massa –4 (2 kg).",
             "Distância = Tempo + Velocidade: em uma hora (tempo 9), um cavalo com Velocidade 4 anda 60 km "
             "(graduação 13).",
             "Arremesso = Força – Massa: com Força 3, uma armadura de 27,5 kg (massa 0) voa 60 m (distância 3).",
             "Peso \"desprezível\": o Livro do Jogador não pesa o item (uma folha, um apito); ele não tem graduação."]
    for n, nota in enumerate(notas, start=len(linhas) + 3):
        folha.cell(row=n, column=1, value=nota)


def _quem_usa(dados):
    """{id do poder: ["Mago (essencial)", "Bruxo · Caçador de monstros", "Raça: Tiefling", ...]}"""
    usos = {}

    def anotar(ids, texto):
        for poder_id in ids:
            usos.setdefault(poder_id, [])
            if texto not in usos[poder_id]:
                usos[poder_id].append(texto)

    for arq in dados["jogador"]["arquetipos"].values():
        implantes = arq.get("implantes", {})
        anotar(implantes.get("essenciais", []), f"{arq['nome']} (essencial)")
        anotar(implantes.get("opcionais", []), f"{arq['nome']} (opcional)")
        for foco in arq["focos"]:
            nome = f"{arq['nome']} · {foco['nome']}"
            trocados = foco.get("substitui", {}).get("implantes", {})
            anotar(trocados.get("essenciais", []) + foco.get("implantes", []), f"{nome} (essencial)")
            anotar(trocados.get("opcionais", []) + foco.get("implantes_opcionais", []), f"{nome} (opcional)")
            for variante in foco.get("variantes", []):
                anotar(variante.get("implantes", []), f"{nome} · {variante['nome']} (essencial)")
    for raca in dados["jogador"].get("racas", {}).values():
        anotar(raca.get("poderes", []), f"Raça: {raca['nome']}")
    return usos


def planilha_de_poderes(dados):
    livro = Workbook()
    nps = dados["configuracoes"]["nps_jogador"]
    usos = _quem_usa(dados)
    rotulos = {**ROTULO_DA_CATEGORIA, **ROTULO_DA_CATEGORIA_POR_GENERO.get(dados["genero"]["id"], {})}
    linhas = []
    for item in dados["poderes_do_genero"].values():
        if "graduacao_np" in item:
            ajuste = item["graduacao_np"]
            graduacao = "NP" if ajuste == 0 else f"NP {'+' if ajuste > 0 else '–'} {abs(ajuste)}"
        else:
            graduacao = str(item["poder"].get("graduacao", "")) or "fixa"
        exemplo = player.poder_do_genero(dados, item["id"], nps[0])
        linhas.append([rotulos.get(item["categoria"], item["categoria"]), item["nome"],
                       item.get("descricao", ""), item.get("estatistica") or exemplo["nome"], graduacao,
                       item.get("arranjo", "—"), item.get("pericia", "—"), "\n".join(usos.get(item["id"], [])) or "—"]
                      + [player.poder_do_genero(dados, item["id"], np)["custo_informado"] for np in nps])
    _folha(livro, "Poderes",
           ["Tipo", "Poder", "Descrição", "Estatística", "Graduação", "Arranjo", "Perícia de ataque", "Quem usa"]
           + [f"Custo NP {np}" for np in nps],
           linhas, [18, 24, 44, 50, 11, 18, 26, 40] + [9] * len(nps))
    regras = [
        ["Custo NP x", "O custo em PP do poder sozinho, na graduação daquele NP (os de graduação fixa não mudam)."],
        ["Arranjo", "Poderes do mesmo arranjo são efeitos alternativos: o mais caro paga o custo cheio e cada um "
                    "dos outros custa só 1 PP (livro básico, cap. 6)."],
        ["Graduação", "\"NP – 2\" quer dizer duas graduações abaixo do nível de poder do personagem (mínimo 1)."],
        ["Quem usa", "Classes, subclasses, escolas e raças que já trazem o poder. Qualquer personagem pode "
                     "escolher outros no modo \"Escolher\" do gerador, se o mestre deixar."],
        ["Traço racial", "Vem com a raça e não pode ser escolhido à parte."],
    ]
    _folha(livro, "Como ler", ["Coluna", "O que quer dizer"], regras, [16, 100])
    return _salvar(livro)


GERADORES = {"armas": planilha_de_armas, "itens": planilha_de_itens, "poderes": planilha_de_poderes}


def gerar(dados, tipo):
    return GERADORES[tipo](dados)
