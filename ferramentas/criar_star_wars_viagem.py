"""Gera dados/viagem/star_wars.json: a Rolagem de Eventos de viagem espacial e de contrabando em Star Wars.

Usa os mesmos campos e as mesmas regras de features/viagem/viagem.py, com rótulos temáticos opcionais:
condição espacial (d100 por tipo de rota), acontece algo (d20 contra o limiar da zona galáctica),
tipo (d100), qual evento (d6), encontro / força (d100 pesado por zona, fase do voo e setor) e intensidade (d6).

Enquanto o Bestiário de Star Wars não existe, os encontros apontam para os arquétipos de NPC do gênero
ou para as fichas de nave em dados/generos/star_wars/naves.json (bestiario_id fica None).

Uso: python ferramentas/criar_star_wars_viagem.py  (edite este script, não o JSON)
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from features.viagem import viagem as viagem_mod  # noqa: E402

DESTINO = RAIZ / "dados" / "viagem" / "star_wars.json"

AREAS_ID = ["Segura", "Movimentada", "Fronteira", "Hostil"]


def pesos(segura, movimentada, fronteira, hostil):
    return dict(zip(AREAS_ID, (segura, movimentada, fronteira, hostil)))


ROTULOS = {
    "area": "Zona galáctica",
    "periodo": "Fase do voo",
    "estacao": "Tipo de rota",
    "terreno": "Setor",
    "situacao": "Postura da nave",
    "clima": "Condição espacial",
    "mudanca_clima": "Condição muda?",
    "criatura": "Encontro / força",
}

AREAS = [
    {"id": "Segura", "quando": "Mundos do Núcleo, Colônias leais e hipervias muito patrulhadas",
     "limiar": 17, "mod_intensidade": -1, "np": "NP 3–5",
     "exemplos": "Aproximação de Coruscant, rotas Corellianas, estaleiros de Kuat"},
    {"id": "Movimentada", "quando": "Orla Interior, Expansão e corredores comerciais regulares",
     "limiar": 14, "mod_intensidade": 0, "np": "NP 4–6",
     "exemplos": "Denon, Thyferra, entrepostos comerciais da Orla Média"},
    {"id": "Fronteira", "quando": "Orla Exterior, Espaço Hutt e desvios pouco mapeados",
     "limiar": 11, "mod_intensidade": 1, "np": "NP 5–8",
     "exemplos": "Tatooine, Kessel, Nar Shaddaa, rotas de contrabando"},
    {"id": "Hostil", "quando": "Espaço Selvagem, zona de bloqueio imperial ou campo de batalha ativo",
     "limiar": 8, "mod_intensidade": 2, "np": "NP 6–10",
     "exemplos": "Bloqueio de Destróier, base secreta descoberta, cinturão pirata"},
]

PERIODOS = [
    {"id": "Preparação", "horario": "Saída do porto, carga e cálculo de salto", "mod_evento": -1, "mod_tipo": -10,
     "notas": "Bom para mercado, boatos na cantina, inspeção aduaneira e problemas de manutenção."},
    {"id": "Em trânsito", "horario": "Cruzeiro ou trecho entre saltos no hiperespaço", "mod_evento": 0, "mod_tipo": 0,
     "notas": "Sinais de socorro, falhas no casco, contrabando a bordo e desvios de rota."},
    {"id": "Reentrada", "horario": "Saída do hiperespaço e aproximação do destino", "mod_evento": 2, "mod_tipo": 10,
     "notas": "Patrulhas na órbita, emboscadas em sombras de massa e varreduras de sensores."},
    {"id": "Turno morto", "horario": "Turno da madrugada da tripulação ou setor deserto", "mod_evento": 3, "mod_tipo": 15,
     "notas": "Sinais estranhos no sensor, sabotagem silenciosa e ameaças que atacam de surpresa."},
]

SITUACOES = [
    {"id": "Cruzeiro normal", "descricao": "Transponder em dia, rota declarada e sem carga quente à vista.",
     "mod_evento": 0},
    {"id": "Carga quente / procurados", "descricao": "Contrabando no porão, fugitivos a bordo ou recompensa ativa.",
     "mod_evento": 2},
    {"id": "Silêncio de sensores", "descricao": "Motores frios, sistemas no mínimo e desvio por fora das rotas.",
     "mod_evento": -2},
    {"id": "Porto seguro / base aliada", "descricao": "Doca amiga, esconderijo rebelde ou posto neutro protegido.",
     "mod_evento": -5},
]

ESTACOES = ["Hipervia principal", "Rota comercial", "Rota de contrabando", "Espaço Selvagem"]

TERRENOS = [
    {"id": "Espaço aberto", "inclui": "Corredor livre entre sistemas, pontos de salto e vazio interestelar"},
    {"id": "Órbita e porto", "inclui": "Órbita planetária, fila de atracação, estações e portos espaciais"},
    {"id": "Campo de asteroides", "inclui": "Cinturões densos, anéis planetários e rochas à deriva"},
    {"id": "Nebulosa", "inclui": "Nuvens de gás, poeira cósmica e interferência eletromagnética"},
    {"id": "Zona imperial", "inclui": "Postos de inspeção, bloqueios navais e corredores militares"},
]

ATIVIDADE = {
    "Portuária": {"Preparação": 1.5, "Em trânsito": 0.5, "Reentrada": 1.5, "Turno morto": 0.5},
    "Trânsito": {"Preparação": 0.5, "Em trânsito": 1.5, "Reentrada": 1.25, "Turno morto": 1.0},
    "Furtiva": {"Preparação": 0.25, "Em trânsito": 1.0, "Reentrada": 1.25, "Turno morto": 2.0},
    "Qualquer": {"Preparação": 1.0, "Em trânsito": 1.0, "Reentrada": 1.0, "Turno morto": 1.0},
}


def condicao(nome, hipervia, comercial, contrabando, selvagem, mod_evento, mod_tipo, efeito, regra):
    return {"nome": nome, "pesos": dict(zip(ESTACOES, (hipervia, comercial, contrabando, selvagem))),
            "mod_evento": mod_evento, "mod_tipo": mod_tipo, "viagem": efeito, "regra": regra}


# Pesos somam exatamente 100 em cada uma das 4 rotas.
CLIMAS = [
    condicao("Espaço limpo", 40, 30, 18, 12, 0, 0,
             "Céu escuro sem interferências; sensores varrem o setor sem ruído.",
             "Sem modificadores."),
    condicao("Tráfego intenso", 28, 22, 6, 0, 1, -5,
             "Comboios de cargueiros, escoltas e filas no controle de tráfego.",
             "+2 em Enganação para se misturar a outros cargueiros; –2 em manobras em órbita."),
    condicao("Interferência solar", 10, 12, 14, 15, 0, 0,
             "Erupções estelares sujam as comunicações e embaralham a HoloNet.",
             "–2 em Percepção de sensores e Tecnologia (comunicações e astronavegação)."),
    condicao("Chuva de micrometeoritos", 4, 8, 12, 16, 0, 5,
             "Estalos no casco e alertas constantes no escudo defletor.",
             "Sem escudos ativos ou Veículos CD 12: a nave sofre 1 condição Ferida."),
    condicao("Tempestade iônica", 2, 5, 10, 16, -1, 5,
             "Descargas azuladas varrem o setor e fazem os instrumentos piscarem.",
             "–5 em Tecnologia e sensores; falha de 5+ em Veículos desliga um sistema por 1 rodada."),
    condicao("Neblina de gás e poeira", 4, 8, 16, 15, 2, 10,
             "Visibilidade curta e ecos falsos nos sensores; perfeito para emboscadas.",
             "Camuflagem parcial (–2) além de alcance curto; +2 em Furtividade com a nave."),
    condicao("Sombras de massa", 2, 5, 10, 14, 1, 10,
             "Asteroides errantes ou poços gravitacionais fora dos mapas obrigam a abortar o salto.",
             "Saltar exige Tecnologia ou Astronavegação CD +5; saída brusca do hiperespaço."),
    condicao("Varredura imperial", 8, 7, 8, 2, 2, 15,
             "Sondas e navios-patrulha testam transponders em busca de carga ilegal ou rebeldes.",
             "Transponder adulterado ou carga escondida pede Enganação ou Tecnologia CD 15."),
    condicao("Detritos de batalha", 2, 3, 6, 10, 1, 10,
             "Cascos partidos, cápsulas à deriva e minas antigas flutuando em silêncio.",
             "Manobrar em alta velocidade pede Veículos CD 15 para evitar colisão."),
]

PISTA = "Pista / presságio"

TIPOS = [
    {"nome": "Contato e HoloNet", "pesos": pesos(35, 22, 14, 6), "categoria": None,
     "descricao": "Mensagens cifradas, boatos de porto espacial, mercadores, informantes e contratos."},
    {"nome": "Problema técnico / rota", "pesos": pesos(24, 20, 16, 14), "categoria": None,
     "descricao": "Hiperpropulsor engasgado, vazamento no suporte de vida, atualização de mapa ou taxa portuária."},
    {"nome": "Descoberta espacial", "pesos": pesos(16, 14, 12, 14), "categoria": None,
     "descricao": "Nave à deriva, sinal antigo, asteroide rico em minério, rota secreta de contrabando."},
    {"nome": PISTA, "pesos": pesos(10, 14, 15, 14), "categoria": "Ameaça espacial",
     "descricao": "Sinal de perigo antes do choque: destroços quentes, marca de sabre ou bloqueio recente."},
    {"nome": "Patrulha imperial", "pesos": pesos(10, 16, 14, 16), "categoria": "Império",
     "descricao": "Inspeção de rotina, caças TIE em ronda, bloqueio de setor ou oficial curioso."},
    {"nome": "Submundo e piratas", "pesos": pesos(3, 9, 16, 14), "categoria": "Submundo",
     "descricao": "Cobrança de cartel Hutt, corsários, interceptação de carga e receptadores nervosos."},
    {"nome": "Caçadores e mercenários", "pesos": pesos(2, 4, 9, 12), "categoria": "Caçadores",
     "descricao": "Caçadores de recompensas seguindo rastros de transponder ou mercenários contratados."},
    {"nome": "Perigo maior / Lado Sombrio", "pesos": pesos(0, 1, 4, 10), "categoria": "Ameaça espacial",
     "descricao": "Feras colossais do vácuo, anomalias, inquisidores ou armadilhas antigas."},
]


def ev(nome, descricao, opcoes, reviravolta, periodos):
    return {"nome": nome, "descricao": descricao, "opcoes": opcoes, "reviravolta": reviravolta, "periodos": periodos}


EVENTOS = {
    "Contato e HoloNet": [
        ev("Mensagem cifrada na HoloNet", "Um relé local cospe um pacote de dados com o indicativo antigo de um aliado.",
           "Decifrar (Tecnologia CD 15), responder, apagar o registro.",
           "É um pedido de socorro verdadeiro — ou um chamariz rastreado pelo Império.", "Preparação / Em trânsito"),
        ev("Informante na cantina", "Um contato oferece a rota limpa de um bloqueio ou um lote barato em troca de créditos.",
           "Pagar, negociar (Persuasão), testar se é armadilha (Intuição).",
           "A informação vale ouro, mas o informante vendeu a mesma pista para um rival.", "Preparação"),
        ev("Carga urgente de passageiro", "Dois passageiros encapuzados pagam o dobro para sair do sistema antes do amanhecer.",
           "Aceitar, exigir saber quem são, recusar.",
           "Um deles carrega códigos rebeldes ou uma recompensa Hutt pela própria cabeça.", "Preparação"),
        ev("Comboio buscando escolta", "Um cargueiro lento pede que a nave voe junto num trecho perigoso por 500 cr.",
           "Aceitar a escolta, negociar metade adiantado, seguir viagem.",
           "O cargueiro leva suprimentos médicos rebeldes — e já tem caçadores no encalço.", "Em trânsito / Reentrada"),
        ev("Atualização de cartas estelares", "Um porto oferece dados frescos de astromecânica que cortam horas do próximo salto.",
           "Comprar os dados (100 cr), copiar escondido (Tecnologia CD 15), ignorar.",
           "Os dados trazem uma rota de contrabando nova marcada em código Hutt.", "Preparação / Reentrada"),
        ev("Leilão de sucata espacial", "Mecânicos do cais desmontam um caça abatido e vendem peças raras sem nota.",
           "Barganhando (Persuasão), avaliar peças (Tecnologia CD 12), denunciar.",
           "No núcleo de memória do caça há coordenadas de uma base esquecida.", "Preparação"),
    ],
    "Problema técnico / rota": [
        ev("Oscilação no hiperpropulsor", "Um alarme amarelo acende no painel: os motivadores estão superaquecendo.",
           "Descer do hiperespaço e reparar (Tecnologia CD 15, 1 h), forçar até o destino.",
           "Forçar dobra a chance de erro no próximo salto; parar deixa a nave exposta.", "Em trânsito"),
        ev("Desvio por campo de detritos", "As cartas estavam velhas: um enxame de rochas bloqueia a saída direta do salto.",
           "Manobrar pelo meio (Veículos CD 15), dar a volta (+1 dia), abrir caminho a tiros.",
           "Entre as rochas há uma sonda imperial dormindo esperando movimento.", "Reentrada"),
        ev("Taxa portuária extra", "O oficial de doca inventa uma inspeção sanitária ou multa de emissão para liberar o reabastecimento.",
           "Subornar, argumentar com burocracia (Especialidade: Política CD 15), decolar sem abastecer.",
           "Ele não quer só créditos: quer saber quem é o dono real da nave.", "Preparação / Reentrada"),
        ev("Falha no filtro de ar", "O suporte de vida cheira a ozônio e a cabine fica pesada em poucas horas.",
           "Improvisar conserto (Tecnologia CD 12), racionar ar, pousar no mundo mais próximo.",
           "Alguém mexeu nos dutos no último porto — ou há um clandestino escondido.", "Em trânsito / Turno morto"),
        ev("Transponder com sinal errado", "Os sensores acusam que o código da nave está piscando como roubado na rede regional.",
           "Reprogramar na hora (Tecnologia CD 20), comprar código limpo, evitar portos imperiais.",
           "Um contrabandista copiou o código de vocês na semana passada.", "Reentrada"),
        ev("Computador de navegação travado", "Um vírus de porto ou pico iônico apaga as últimas rotas da memória.",
           "Restaurar com dróide astromecânico (Tecnologia CD 15), recalcular à mão (1 h).",
           "O vírus deixou uma rotina escondida que envia a posição da nave ao sair do salto.", "Em trânsito / Turno morto"),
    ],
    "Descoberta espacial": [
        ev("Cargueiro à deriva", "Um transporte antigo gira devagar sem energia nem resposta no rádio.",
           "Acoplar e embarcar, varrer com sensores (Tecnologia CD 12), seguir adiante.",
           "O porão ainda tem carga intacta — e algo vivo ou um dróide de segurança lá dentro.", "Em trânsito / Turno morto"),
        ev("Boia de socorro antiga", "Um sinalizador repetindo em loop desde as Guerras Clônicas atrai os sensores.",
           "Puxar a boia e ler os dados, seguir o vetor indicado, desligar e sair.",
           "Aponta para um esconderijo de armas antigas — ou para um campo minado intacto.", "Em trânsito"),
        ev("Asteroide oco", "Um penhasco espacial mostra sinais de hangar abandonado e marcas de propulsor.",
           "Pousar no hangar escuro, mandar um dróide olhar, marcar no mapa.",
           "Pode virar base segura temporária do grupo se limparem os antigos moradores.", "Em trânsito / Reentrada"),
        ev("Cápsula de fuga", "Um ponto metálico pisca fraco no vácuo com um ocupante em estase.",
           "Recolher a cápsula, abrir fora da nave, entregar no próximo porto.",
           "Quem está dentro oferece recompensa — ou está sendo caçado por um sindicato inteiro.", "Qualquer"),
        ev("Rota secreta de salto", "O dróide astromecânico encontra um atalho gravitacional não listado nas cartas imperiais.",
           "Testar o atalho (Astronavegação CD 20), vender a rota, guardar para emergências.",
           "Corta o tempo de viagem pela metade nesse trecho, mas só cabe em nave ágil.", "Em trânsito"),
        ev("Contêiner solto", "Um módulo de carga inteiro solto no espaço, ainda selado com trava magnética.",
           "Enganchar e abrir (Tecnologia CD 15), rebocar até um porto, deixar.",
           "Tem mercadoria cara — e um rastreador silencioso esperando alguém abri-lo.", "Em trânsito / Turno morto"),
    ],
    PISTA: [
        ev("Destroços ainda quentes", "Placas de casco chamuscadas e marcas recentes de turbolaser flutuam na saída do salto.",
           "Examinar os restos (Investigação CD 12), procurar sobreviventes, saltar rápido.",
           "A força sorteada acabou de atacar aqui e pode ainda estar no setor.", "Qualquer"),
        ev("Eco de bloqueio no rádio", "As frequências de emergência repetem ordens de parada que terminaram em estática.",
           "Ouvir as gravações (Tecnologia CD 12), mudar de vetor, desligar escudos para parecer sucata.",
           "Indica quem está patrulhando o destino antes do grupo chegar perto.", "Em trânsito / Reentrada"),
        ev("Rastro de íon no vazio", "Os sensores captam a assinatura de motor recente indo exatamente para o mesmo planeta.",
           "Seguir de longe (Percepção CD 15), cruzar o código do motor, acelerar para passar antes.",
           "São os mesmos caçadores ou patrulheiros que a ficha sorteada traz.", "Em trânsito / Reentrada"),
        ev("Sonda espiã silenciosa", "Uma pequena sonda passa longe, registra a silhueta da nave e salta ou some no escuro.",
           "Abater antes que transmita, falsificar o sinal (Tecnologia CD 15), sair da rota.",
           "Se transmitir, a força sorteada chega na próxima parada.", "Reentrada / Turno morto"),
        ev("Porto estranhamente vazio", "As docas têm luzes acesas e carga largada, mas nenhuma nave decola nem responde.",
           "Sobrevoar baixo, pousar longe do centro, chamar no canal aberto.",
           "A ameaça sorteada assumiu o porto ou espantou todo mundo há poucas horas.", "Preparação / Reentrada"),
        ev("Sussurro ou frio na Força", "Quem é sensível à Força sente um aviso súbito; os outros só notam o silêncio estranho.",
           "Mudar o rumo na hora, preparar armas e escudos, investigar a fonte.",
           "Alguém ligado ao Lado Sombrio ou uma criatura do vácuo está por perto.", "Turno morto"),
    ],
    "Patrulha imperial": [
        ev("Inspeção aduaneira surpresa", "Uma corveta ou patrulheiro exige corte de motores para conferência de manifesto.",
           "Blefar com papéis (Enganação), subornar o oficial, tentar fugir para o hiperespaço.",
           "O oficial procura especificamente uma carga ou espécie que bate com alguém do grupo.", "Preparação / Reentrada"),
        ev("Dupla de caças TIE em ronda", "Dois pontos prateados surgem na borda dos sensores pedindo código de autorização.",
           "Responder com código válido ou falso, sumir numa nebulosa, abrir fogo.",
           "Se não responder em duas rodadas, chamam reforços da guarnição próxima.", "Reentrada / Em trânsito"),
        ev("Bloqueio de setor", "Navios imperiais fecham a rota normal por 'exercício militar' e desviam todo o tráfego.",
           "Enfrentar a fila de revista, pegar rota secundária, furar o bloqueio a toda velocidade.",
           "Estão procurando uma nave rebelde exatamente do modelo da do grupo.", "Reentrada"),
        ev("Inspeção de dróides no cais", "Um esquadrão de stormtroopers entra no porto conferindo identificações de porto em porto.",
           "Fugir pelos dutos, fingir ser tripulação de manutenção, pagar taxa ao chefe de doca.",
           "Só querem achar um fugitivo — a menos que vejam um sabre de luz ou carga militar.", "Preparação"),
        ev("Interrogatório no controle de voo", "A torre segura a autorização de decolagem e faz perguntas demais sobre a última escala.",
           "Manter a história firme (Enganação), cortar a torre e decolar sob fogo.",
           "Um informante do porto denunciou a nave por alguns créditos.", "Preparação"),
        ev("Destróier no horizonte", "Uma silhueta em cunha gigantesca sai do hiperespaço longe, lançando caças em patrulha.",
           "Apagar tudo e derivar como sucata, saltar para outro sistema na hora.",
           "Não veio atrás do grupo ainda — mas qualquer sinal de motor chama atenção.", "Reentrada / Turno morto"),
    ],
    "Submundo e piratas": [
        ev("Emboscada de corsários", "Cargueiros armados saem de trás de uma lua ou asteroide exigindo metade da carga.",
           "Negociar pedágio (Persuasão), blefar que leva escolta, acelerar e lutar.",
           "Aceitam fugir se perderem um motor ou metade da resistência.", "Em trânsito / Reentrada"),
        ev("Cobrador do cartel Hutt", "Capangas bloqueiam a rampa da nave cobrando uma dívida antiga (verdadeira ou inventada).",
           "Pagar, prometer uma corrida grátis, intimidar (Intimidação), resolver no blaster.",
           "Um patrão Hutt quer testar se a tripulação serve para um serviço pesado.", "Preparação"),
        ev("Receptador desconfiado", "O comprador muda o ponto de encontro para uma estação velha e traz guarda-costas.",
           "Ir preparado, checar armadilhas (Percepção CD 15), trocar de comprador.",
           "Tem outro cartel tentando roubar a carga durante a entrega.", "Preparação / Reentrada"),
        ev("Sabotagem na doca", "Um técnico suspeito é flagrado mexendo perto do trem de pouso ou do compartimento secreto.",
           "Prender e interrogar, checar o casco (Tecnologia CD 12), perseguir pela cantina.",
           "Plantou um rastreador ou uma carga de íon com temporizador.", "Preparação / Turno morto"),
        ev("Falso pedido de socorro", "Uma nave pede socorro por falha no motor; ao se aproximar, três caças piratas acendem os reatores.",
           "Fugir de volta ao hiperespaço, desabilitar o líder, intimidar no rádio.",
           "Se virar o jogo, a nave-isca guarda suprimentos roubados no porão.", "Em trânsito"),
        ev("Guerra de gangues no porto", "Tiroteio entre contrabandistas fecha a saída da doca bem na hora em que o grupo precisa partir.",
           "Atravessar sob cobertura, ajudar um dos lados em troca de passagem, esperar.",
           "O vencedor passa a controlar o mercado negro local por um mês.", "Preparação"),
    ],
    "Caçadores e mercenários": [
        ev("Rastro de transponder", "Um caçador solitário aparece na cantina sabendo o nome de alguém do grupo.",
           "Despistar, pagar mais que o contratante, emboscar antes.",
           "Ele não trabalha sozinho: um parceiro vigia a nave no cais.", "Preparação"),
        ev("Interceptação na saída do salto", "Uma nave armada espera exatamente no ponto de chegada com feixe trator pronto.",
           "Manobra evasiva (Veículos CD 15), disparar nos projetores, negociar rendição falsa.",
           "Quer o alvo vivo — o que dá margem para barganha ou fuga de perto.", "Reentrada"),
        ev("Sniper no cais", "Um disparo de rifle longo estala perto da escotilha quando a tripulação desembarca.",
           "Buscar cobertura, localizar o atirador (Percepção CD 15), recuar para a nave.",
           "É um aviso de rival para largarem um contrato específico.", "Preparação"),
        ev("Armadilha com dróides assassinos", "Dróides compactos caem do teto do corredor de embarque bloqueando a nave.",
           "Destruir os dróides, usar arma de íon, fugir pelas plataformas.",
           "Têm ordem gravada no núcleo com o nome de quem pagou o contrato.", "Preparação / Turno morto"),
        ev("Duelo de sensores na nebulosa", "Uma nave rápida mantém distância constante dentro da poeira, esperando um erro.",
           "Usar a nebulosa para despistar (Veículos contra Percepção), preparar emboscada.",
           "Se o grupo fugir bem, o caçador desiste e procura presa mais fácil.", "Em trânsito / Turno morto"),
        ev("Proposta de aliança forçada", "Um mercenário rival propõe dividir um alvo maior — com a mira apontada.",
           "Aceitar de fachada, recusar e lutar, jogar o Império em cima dele.",
           "Ele realmente precisa de outra nave para vencer a escolta do alvo.", "Em trânsito / Reentrada"),
    ],
    "Perigo maior / Lado Sombrio": [
        ev("Fera espacial no campo de asteroides", "Um vulto imenso se move entre as rochas, engolindo sondas e pequenos cargueiros.",
           "Desligar motores e derivar em silêncio, acelerar ao máximo (Veículos CD 15).",
           "A carcaça dela guarda restos de naves antigas — e talvez peças raras.", "Em trânsito / Turno morto"),
        ev("Mina ou satélite de defesa antigo", "Um artefato militar automatizado acorda ao detectar assinatura de motor moderna.",
           "Desativar à distância (Tecnologia CD 20), destruir antes do disparo, sair do alcance.",
           "Protege a entrada de um posto antigo ou nave abandonada intacta.", "Em trânsito / Reentrada"),
        ev("Inquisidor ou agente sombrio no porto", "Stormtroopers abrem caminho para uma figura de armadura negra que parece olhar direto para a nave.",
           "Fugir em silêncio sem usar a Força, criar distração longe da doca.",
           "Se houver um Jedi ou sensível à Força no grupo, o perigo dobra.", "Preparação / Reentrada"),
        ev("Tempestade no hiperespaço / anomalia", "O túnel azul do hiperespaço distorce e os instrumentos giram sem referência.",
           "Segurar o manche (Veículos CD 20), recalcular no meio da turbulência (Astronavegação CD 20).",
           "A nave sai fora do curso perto de um sistema esquecido nos mapas.", "Em trânsito / Turno morto"),
        ev("Relíquia do Lado Sombrio a bordo", "Um objeto achado ou comprado começa a dar pesadelos e sussurros no turno morto.",
           "Isolar em caixa blindada, jogar numa estrela, entregar a um estudioso Jedi.",
           "Sobe a tentação do Lado Sombrio se alguém tentar usá-lo para ganhar bônus.", "Turno morto"),
        ev("Emboscada de esquadrão pesado", "Uma força de ataque completa fecha todas as saídas de salto do setor.",
           "Abrir brecha num flanco, sacrificar carga ou chamar reforços aliados.",
           "Não foi acaso: alguém traiu a rota do grupo antes da partida.", "Reentrada"),
    ],
}


def encontro(categoria, nome, ficha_base, np, atividade, terrenos, grupo, p, nota):
    return {"categoria": categoria, "nome": nome, "ficha_base": ficha_base, "bestiario_id": None, "np": np,
            "atividade": atividade, "terrenos": terrenos, "grupo": grupo, "pesos": pesos(*p), "nota": nota}


CRIATURAS = [
    # Império
    encontro("Império", "Esquadrão de stormtroopers no cais", "Arquétipo: Stormtrooper", "4–6", "Portuária",
             ["Órbita e porto", "Zona imperial"], "4–6 stormtroopers (capangas)", (6, 5, 3, 2),
             "Checam documentos e cargas; chamam reforços se houver tiro."),
    encontro("Império", "Oficial aduaneiro e escolta", "Arquétipo: Oficial Imperial + 2 Stormtroopers", "5–7",
             "Portuária", ["Órbita e porto", "Zona imperial"], "1 oficial + 2–4 escoltas", (6, 5, 3, 2),
             "Testa Enganação, suborno e busca nos esconderijos. Prefere apreender a destruir."),
    encontro("Império", "Dupla de caças TIE em patrulha", "Nave: Caça TIE (piloto NP 5)", "5–6", "Trânsito",
             ["Espaço aberto", "Órbita e porto", "Zona imperial", "Campo de asteroides", "Nebulosa"],
             "2 caças TIE", (4, 6, 4, 4),
             "Sem escudos nem hiperpropulsor: vêm de uma estação ou nave-mãe próxima."),
    encontro("Império", "Esquadrilha de interceptadores TIE", "Nave: Interceptador TIE (piloto NP 6)", "6–8",
             "Trânsito", ["Espaço aberto", "Zona imperial", "Campo de asteroides"],
             "2–4 interceptadores TIE", (2, 4, 5, 6),
             "Muito rápidos no espaço (Vel 15): difíceis de despistar antes do salto."),
    encontro("Império", "Corveta de patrulha imperial", "Nave: Corveta Corelliana (tripulação NP 6)", "7–9",
             "Qualquer", ["Espaço aberto", "Órbita e porto", "Zona imperial"],
             "1 corveta (+ 2 caças TIE)", (1, 3, 4, 6),
             "Nave capital pequena com feixe trator e sensores pesados."),
    encontro("Império", "Bloqueio de Destróier Estelar", "Nave: Destróier Estelar classe-Imperial I", "9–10",
             "Qualquer", ["Zona imperial", "Órbita e porto", "Espaço aberto"],
             "1 Destróier + escolta de caças", (0, 1, 2, 5),
             "Não enfrente de frente: o jogo aqui é blefar, fugir para o hiperespaço ou se esconder."),

    # Submundo
    encontro("Submundo", "Cobradores do cartel Hutt", "Arquétipo: Capanga do Submundo", "3–5", "Portuária",
             ["Órbita e porto", "Espaço aberto"], "3–5 capangas", (4, 6, 5, 2),
             "Querem créditos, informação ou um favor no próximo porto; evitam lutar até a morte."),
    encontro("Submundo", "Corsários em cargueiro armado", "Nave: Transportador YT-1300 Corelliano (pirata)", "5–7",
             "Trânsito", ["Espaço aberto", "Campo de asteroides", "Nebulosa", "Órbita e porto"],
             "1 cargueiro armado (+ 1–2 caças leves)", (1, 4, 7, 5),
             "Miram os motores e ameaçam pelo rádio para roubar a carga intacta."),
    encontro("Submundo", "Receptador e guarda-costas", "Arquétipo: Capanga do Submundo (líder + 3 capangas)",
             "4–6", "Portuária", ["Órbita e porto", "Zona imperial"], "1 chefe + 3 guardas", (3, 5, 6, 3),
             "Bom negociador no mercado negro, mas desconfia de armadilha imperial."),
    encontro("Submundo", "Sabotadores ou ladrões de doca", "Arquétipo: Capanga do Submundo (Furtividade +6)",
             "4–5", "Furtiva", ["Órbita e porto", "Campo de asteroides", "Nebulosa"], "2–3 infiltradores", (2, 4, 5, 3),
             "Tentam entrar sem combate, roubar peças ou plantar rastreador."),
    encontro("Submundo", "Bando pirata de fronteira", "Nave: Caça Estelar Y-wing / cargueiros modificados",
             "6–8", "Qualquer", ["Campo de asteroides", "Nebulosa", "Espaço aberto", "Zona imperial"],
             "3–4 naves leves piratas", (0, 2, 6, 6),
             "Usam bombas de prótons ou íon para parar a presa antes de abordar."),

    # Caçadores
    encontro("Caçadores", "Caçador de recompensas solitário", "Arquétipo: Caçador de Recompensas (NP 6)", "6–7",
             "Qualquer", ["Órbita e porto", "Espaço aberto", "Zona imperial", "Campo de asteroides", "Nebulosa"],
             "1 caçador veterano", (3, 5, 7, 5),
             "Estuda o alvo antes; usa modo atordoar, redes e rastreadores para capturar."),
    encontro("Caçadores", "Dupla de caçadores com nave armada", "Arquétipo: Caçador de Recompensas + cargueiro armado",
             "7–8", "Furtiva", ["Espaço aberto", "Nebulosa", "Campo de asteroides", "Órbita e porto"],
             "2 caçadores em nave rápida", (1, 3, 6, 7),
             "Espera na saída do salto ou em campos de poeira; tenta desabilitar os motores."),
    encontro("Caçadores", "Mercenários contratados", "Arquétipo: Soldado Rebelde / Caçador (mercenários)", "5–7",
             "Trânsito", ["Órbita e porto", "Zona imperial", "Espaço aberto"], "3–4 mercenários", (2, 4, 5, 5),
             "Lutam por dinheiro: uma oferta maior ou perda pesada os faz recuar."),
    encontro("Caçadores", "Dróides assassinos", "Arquétipo: Caçador de Recompensas (Construto sem Vigor)",
             "5–7", "Furtiva", ["Órbita e porto", "Espaço aberto", "Campo de asteroides", "Nebulosa", "Zona imperial"],
             "2–3 dróides", (2, 3, 5, 5),
             "Silenciosos, imunes a veneno/vácuo e fracos contra dano de íon."),

    # Ameaça espacial
    encontro("Ameaça espacial", "Mynocks no casco", "Enxame de parasitas de energia (Tecnologia / Combate)",
             "3–4", "Furtiva", ["Campo de asteroides", "Nebulosa", "Órbita e porto", "Espaço aberto"],
             "Enxame preso aos cabos de força", (2, 5, 6, 4),
             "Sugam a energia dos escudos e do hiperpropulsor até serem espantados ou soltos."),
    encontro("Ameaça espacial", "Sondas e minas antigas", "Armadilha armada (Percepção CD 15; Dano 10 no casco)",
             "4–6", "Qualquer", ["Campo de asteroides", "Espaço aberto", "Zona imperial", "Nebulosa"],
             "Campo de 2–4 minas ou sondas", (1, 3, 5, 6),
             "Sistemas de segurança automáticos que reagem à assinatura de energia."),
    encontro("Ameaça espacial", "Fera colossal do vácuo", "Exogorth / Purrgil (Tamanho Incrível, Resistência 16)",
             "7–9", "Qualquer", ["Campo de asteroides", "Nebulosa", "Espaço aberto"], "1 criatura colossal",
             (0, 1, 4, 7),
             "Mora em cavernas de asteroides ou viaja em bandos perto de rotas antigas; ignore se não provocar."),
    encontro("Ameaça espacial", "Inquisidor ou aprendiz Sith", "Arquétipo: Sith (sabre de luz e Lado Sombrio)",
             "8–10", "Furtiva", ["Órbita e porto", "Zona imperial", "Espaço aberto"], "1 Sith (+ 2 stormtroopers)",
             (1, 2, 4, 7),
             "Sente usuários da Força a distância; só entra em cena quando a tensão já está alta."),
]

INTENSIDADE = [
    {"nome": "Só eco nos sensores", "descricao": "Assinatura distante, transmissão cortada ou boato no porto.",
     "solo": "Ótimo para tensão; o grupo decide se investiga ou foge."},
    {"nome": "Avistamento à distância", "descricao": "A força aparece nos sensores ou do outro lado do cais, sem mirar ainda.",
     "solo": "Enganação, silêncio de sensores ou desvio de rota evitam o encontro."},
    {"nome": "Encontro menor", "descricao": "Patrulha reduzida, oficial distraído ou batedor solitário.",
     "solo": "Confronto rápido ou teste social direto."},
    {"nome": "Encontro padrão", "descricao": "Força típica da tabela, em condições normais.",
     "solo": "Use o grupo típico sem reforços."},
    {"nome": "Com vantagem tática", "descricao": "O outro lado já está em posição: bloqueio, cobertura, nebulosa ou vantagem de altitude.",
     "solo": "Fuga para o hiperespaço ou saída alternativa deve continuar aberta."},
    {"nome": "Força reforçada", "descricao": "Grupo no máximo ou reforços chegam em 2–3 rodadas se o alarme soar.",
     "solo": "Em grupo solo, troque inimigos extras por cronômetro (salto carregando, porta fechando)."},
    {"nome": "Emboscada / abordagem surpresa", "descricao": "Surpreende a tripulação (rodada de surpresa) salvo Percepção CD 15.",
     "solo": "Surpresa sim; dano extra não."},
    {"nome": "Emboscada + complicação", "descricao": "Como 7, e algo piora: um sistema cai, um civil está na linha de tiro ou outro bando aparece.",
     "solo": "A complicação é o problema; mantenha o número de inimigos no padrão."},
]


def montar():
    return {
        "genero": "star_wars",
        "nome": "Star Wars (viagem espacial)",
        "descricao": "Viagens pelo hiperespaço, escalas em portos espaciais, patrulhas imperiais e encontros de contrabando.",
        "preposicao_estacao": "em",
        "rotulos": ROTULOS,
        "areas": AREAS,
        "periodos": PERIODOS,
        "situacoes": SITUACOES,
        "estacoes": ESTACOES,
        "terrenos": TERRENOS,
        "atividade": ATIVIDADE,
        "fator_fora_do_terreno": 0.1,
        "climas": CLIMAS,
        "tipos": TIPOS,
        "eventos": EVENTOS,
        "criaturas": CRIATURAS,
        "intensidade": INTENSIDADE,
    }


def main():
    dados = montar()
    for estacao in ESTACOES:
        assert sum(c["pesos"][estacao] for c in CLIMAS) == 100, estacao
    for area in AREAS_ID:
        assert sum(t["pesos"][area] for t in TIPOS) == 100, area
    assert all(len(EVENTOS[t["nome"]]) == 6 for t in TIPOS)
    terrenos_validos = {t["id"] for t in TERRENOS}
    for c in CRIATURAS:
        assert set(c["terrenos"]) <= terrenos_validos, c["nome"]
    for cat in {t["categoria"] for t in TIPOS if t["categoria"]}:
        candidatas = [c for c in CRIATURAS if c["categoria"] == cat]
        for area in AREAS_ID:
            for periodo in ATIVIDADE["Qualquer"]:
                for terreno in terrenos_validos:
                    assert sum(viagem_mod.peso_da_criatura(dados, c, area, periodo, terreno) for c in candidatas) > 0, (
                        cat, area, periodo, terreno)
    DESTINO.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Gerado {DESTINO.relative_to(RAIZ)}: {len(CRIATURAS)} encontros, "
          f"{sum(len(v) for v in EVENTOS.values())} eventos.")


if __name__ == "__main__":
    main()
