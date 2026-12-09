"""Blocos do Escudo do Mestre com as regras do livro básico de M&M 3e, iguais em todos os gêneros.

Texto conferido com o livro básico e com as seções 2.5 a 2.8, 5.4, 5.5, 6 e 7 dos Livros do Mestre do faroeste e do
cyberpunk. Cada gênero passa só os exemplos e as linhas próprias (recarga, dirigir, dinamite...).
Usado por ferramentas/criar_cthulhu_escudo.py e para corrigir dados/escudo/faroeste.json (que é editado à mão).
As tabelas de dano, Aflição e recuperação não ficam aqui: mudam com a letalidade e são geradas por features/escudo/escudo.py.
"""


def tabela(titulo, colunas, linhas, nota=None):
    bloco = {"tipo": "tabela", "titulo": titulo, "colunas": colunas, "linhas": linhas}
    if nota:
        bloco["nota"] = nota
    return bloco


def lista(titulo, itens):
    return {"tipo": "lista", "titulo": titulo, "itens": itens}


def acoes(extras=(), comandar="um capanga ou animal treinado"):
    """Tabela de ações do livro básico; `extras` são linhas [ação, tipo, efeito] do gênero, postas antes de
    Mover-se."""
    padrao = [
        ["Atacar", "Padrão", "Um teste de ataque contra um alvo ao alcance."],
        ["Mirar", "Padrão", "+5 no próximo ataque corpo a corpo ou à queima-roupa; +2 à distância. Fica vulnerável "
                            "enquanto mira, e a próxima ação tem de ser o ataque."],
        ["Agarrar", "Padrão", "Ataque; o alvo resiste com Força ou Esquiva. 1 grau: restrito; 2 ou mais: amarrado."],
        ["Ajudar", "Padrão", "Ataque contra CD 10; o aliado ganha +2 no ataque ou na defesa (+5 com três graus)."],
        ["Carga", "Padrão", "Move-se a toda velocidade em linha reta e ataca corpo a corpo com –2."],
        ["Defender-se", "Padrão", "Até o próximo turno, a defesa ativa vira teste oposto; 10 ou menos no dado vale +10."],
        ["Derrubar", "Padrão", "Ataque corpo a corpo com –2; depois, teste oposto de Acrobacia ou Atletismo."],
        ["Desarmar", "Padrão", "Ataque com –2 (–5 à distância), depois dano contra a Força do alvo."],
        ["Quebrar", "Padrão", "Ataque com –5 contra um objeto segurado."],
        ["Recuperar-se", "Padrão", "Uma vez por conflito: remove a pior condição de dano ou fadiga (ou dá um "
                                   "salvamento extra) e +2 nas defesas ativas até o próximo turno."],
        ["Preparar", "Padrão", "Define uma ação e o gatilho; age como reação quando ele acontecer."],
    ]
    movimento = [
        ["Mover-se", "Movimento", "Até a sua velocidade. Atletismo CD 15 (livre) dá +1 de velocidade por uma rodada. "
                                  "Sair do alcance de um inimigo provoca ataque de oportunidade."],
        ["Recuar [Casa]", "Movimento", "1,5 m para longe do inimigo sem provocar; sobra a ação padrão."],
        ["Sacar ou guardar arma", "Movimento", "Livre com a vantagem Saque Rápido."],
        ["Levantar-se", "Movimento", "Livre com Acrobacia CD 20 ou com a vantagem De Pé."],
        ["Escapar", "Movimento", "Acrobacia ou Atletismo contra a Força de quem agarra."],
        ["Comandar", "Movimento", f"Dá uma ordem a {comandar}."],
        ["Jogar-se no chão", "Livre", "Fica caído (–5 para quem atira em você de longe)."],
        ["Atrasar", "Nenhuma", "Age mais tarde na ordem de iniciativa."],
    ]
    return tabela("Ações", ["Ação", "Tipo", "Efeito"], padrao + list(extras) + movimento)


def cerco(armas, nao_vale="Não vale para fogo em área nem rajadas."):
    """Bloco "Cerco, flanco e fuga" (seção de combate dos Livros do Mestre); `armas` diz o que conta como disparo ou
    arremesso no gênero e `nao_vale` o que fica de fora do tiro em corpo a corpo."""
    return lista("Cerco, flanco e fuga [Casa]", [
        "**Oportunidade:** quem sai do alcance corpo a corpo de um inimigo que o vê provoca um ataque dele (reação, um "
        "por rodada; capanga não faz mais nada na rodada). Empurrão e teleporte não provocam. Base: Guia do Mestre.",
        "**Recuar:** ação de movimento; 1,5 m (1 hex) sem provocar e sem teste; sobra a ação padrão. Mais longe, é "
        "Mover-se: provoca, e o alvo usa o Aparar.",
        "**Flanco:** aliados em lados opostos do alvo: +2 no ataque corpo a corpo de cada um.",
        f"**Tiro em corpo a corpo:** disparo ou arremesso ({armas}) contra alvo em luta com aliado do atacante: –2. "
        f"Com 1 natural, um aliado faz direto o salvamento de Resistência contra o dano, sem ataque. {nao_vale}",
    ])


def manobras(encontrao="a cavalo, por exemplo", extras=()):
    return tabela("Manobras", ["Manobra", "Efeito"], [
        ["Ataque Acurado", "Até –2 no efeito para +2 no ataque."],
        ["Ataque Poderoso", "Até –2 no ataque para +2 no efeito."],
        ["Ataque Defensivo", "Até –2 no ataque para +2 em Esquiva e Aparar."],
        ["Ataque Imprudente", "Até –2 em Esquiva e Aparar para +2 no ataque."],
        ["Ataque de Equipe", "Atacantes atrasam para o mesmo ponto da iniciativa; cada acerto extra soma +2 (+5 com "
                             "três graus) ao efeito principal."],
        ["Ataque Surpresa", "Alvo pego de surpresa fica vulnerável."],
        ["Ataque Final", "Contra alvo indefeso ao alcance perto: ataque de rotina, ou rolado e todo acerto é crítico."],
        ["Desmoralizar", "Intimidação contra Intuição ou Vontade: alvo prejudicado (desabilitado com quatro graus) até "
                         "o fim do próximo turno dele."],
        ["Fintar", "Enganação contra Enganação ou Intuição: alvo vulnerável contra o seu próximo ataque."],
        ["Encontrão", f"Durante uma carga ({encontrao}), o dano usa a velocidade +1; você sofre metade do impacto."],
    ] + list(extras), nota="Os ajustes valem até o início do próximo turno. Com a vantagem de mesmo nome, a troca vai "
                           "até 5 pontos.")


def esforco_extra(equipamento="uma arma ou uma montaria"):
    return lista("Esforço extra", [
        "Uma vez por turno, ação livre. Escolha: **ação** padrão extra; **+2** num teste (ou +2 vira +5); "
        "**salvamento** extra contra efeito em andamento; **+1 Velocidade ou Força** até o próximo turno.",
        "**Custo:** fatigado no início do próximo turno (fatigado vira exausto; exausto vira incapacitado). Um ponto "
        "heroico anula a fadiga.",
        f"Equipamento não aceita esforço extra: para forçar {equipamento} além do limite, gaste um ponto heroico.",
    ])


PONTOS_HEROICOS = lista("Pontos heroicos", [
    "Cada jogador começa a sessão com **1 ponto heroico**; os não gastos não passam para a próxima aventura.",
    "**Melhorar uma rolagem:** rerrole o d20; de 1 a 10 no novo dado, some 10 (fica entre 11 e 20).",
    "**Feito heroico:** uma graduação de vantagem (que não seja de sorte) até o fim do próximo turno.",
    "**Recuperar-se:** remove tonto, atordoado ou fatigado sem gastar ação, ou converte exausto em fatigado.",
    "**Editar a cena**, **Inspiração** (uma pista do mestre) ou **repelir** um efeito como reação.",
])


def condicoes_basicas(compelido="Ações ditadas por outra pessoa (hipnose, feitiço, droga)."):
    return tabela("Condições básicas", ["Condição", "Efeito"], [
        ["Prejudicado", "–2 em todos os testes (ou nos indicados)."],
        ["Desabilitado", "–5 em todos os testes (ou nos indicados). Sobrepõe prejudicado."],
        ["Tonto", "Só ações livres e uma ação padrão por turno."],
        ["Atordoado", "Não pode fazer nenhuma ação, nem livre. Sobrepõe tonto."],
        ["Impedido", "Move-se à metade (–1 graduação de velocidade)."],
        ["Imóvel", "Não se move do lugar. Sobrepõe impedido."],
        ["Vulnerável", "Esquiva e Aparar pela metade, arredondando para cima."],
        ["Indefeso", "Esquiva e Aparar 0. Atacantes podem fazer ataques de rotina; um ataque rolado que acerte vira "
                     "crítico. Sobrepõe vulnerável."],
        ["Desatento", "Não percebe o ambiente nem age com base nele."],
        ["Fatigado", "Impedido. Some com 1 hora de descanso."],
        ["Compelido / Controlado", compelido],
    ])


CONDICOES_COMBINADAS = tabela("Condições combinadas", ["Condição", "Efeito"], [
    ["Abatido", "Tonto e impedido."],
    ["Exausto", "Prejudicado e impedido. Some com 1 hora de descanso em lugar confortável."],
    ["Caído", "Impedido; –5 nos ataques corpo a corpo; atacantes têm +5 corpo a corpo e –5 à distância. "
              "Levantar-se: ação de movimento."],
    ["Restrito", "Impedido e vulnerável (imóvel se preso a algo fixo)."],
    ["Amarrado", "Indefeso, imóvel e prejudicado."],
    ["Surpreso", "Atordoado e vulnerável."],
    ["Cego", "Impedido, visualmente desatento e vulnerável; tudo tem camuflagem total contra ele."],
    ["Paralisado", "Indefeso, imóvel e fisicamente atordoado; ainda percebe o que acontece."],
    ["Incapacitado", "Indefeso, atordoado e desatento; normalmente caído."],
    ["Moribundo", "Incapacitado; Fortitude CD 15 na hora e a cada rodada: dois graus de sucesso estabilizam, três "
                  "graus de falha somados matam."],
])


def tratamento(kit="maleta médica", extras=()):
    return tabela(f"Tratamento (só treinado; sem {kit}, –5)", ["Tarefa", "CD", "Efeito"], [
        ["Diagnosticar (1 minuto)", "10", "+2 nos testes seguintes de Tratamento."],
        ["Estabilizar (padrão)", "15", "Estanca o sangramento de um moribundo."],
        ["Reviver (padrão)", "15", "Remove tonto ou atordoado; não remove ferimentos."],
        ["Longo prazo (no descanso)", "15", "Reduz a recuperação em 1 graduação de tempo."],
        ["Doença ou veneno", "15", "+2 no salvamento do paciente (+5 com três graus de sucesso)."],
    ] + list(extras), nota="Tratar a si mesmo: só diagnosticar, longo prazo e doenças ou venenos, com –5.")
