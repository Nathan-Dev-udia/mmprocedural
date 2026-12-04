# Livro das Magias e Dons

*Fantasia medieval em Mutantes & Malfeitores · os 102 feitiços, dons, sinais, mutações e traços raciais, um a um*

---

## Sumário

- **Como funciona a magia**
  - Como ler este livro
  - Arranjos, poderes fixos e o teto de 35%
  - Conjuração e testes em combate [Básico + Casa]
- **Magia Arcana** (27 poderes: 23 no arranjo, 4 fora)
- **Magia de Pacto** (8 poderes: 7 no arranjo, 1 fora)
- **Magia Bárdica** (6 poderes no arranjo)
- **Magia Divina** (16 poderes: 12 no arranjo, 4 fora)
- **Magia da Natureza** (13 poderes: 8 no arranjo, 5 fora)
- **Infusões de Artífice** (5 poderes: 3 no arranjo, 2 fora)
- **Sinais de Bruxo** (5 poderes no arranjo)
- **Dons Marciais e de Ki** (12 poderes fora de arranjo)
- **Mutações de Bruxo** (3 poderes fora de arranjo)
- **Traços Raciais** (7 poderes)

---

## Como ler este livro

O Livro do Jogador apresenta as regras de combate e conjuração; o Livro das Classes mostra o que cada classe e subclasse recebe. Este livro reúne **todas as 102 magias, dons, sinais, mutações e traços raciais** da fantasia medieval em Mutantes & Malfeitores 3ª edição: o que cada um faz na ficção, como funciona na mesa e quem o usa no gerador.

Cada entrada traz um bloco **Na ficha**, montado automaticamente a partir dos dados do gerador no momento do download (`powers.json` e `player.json`). Assim, custos em PP, efeitos e listas de classes nunca ficam desatualizados.

### Arranjos, poderes fora do arranjo e o teto de 35%

Em Mutantes & Malfeitores, magias de uma mesma tradição formam um **Arranjo** (Poderes Alternativos, livro básico, p. 136):

- **Dentro do arranjo:** você paga o custo cheio apenas pelo poder mais caro da tradição; cada outro poder do mesmo arranjo custa **1 PP**. Você só pode manter **um** poder do arranjo ativo por vez, e trocar de magia dentro do arranjo é uma **ação livre** (uma vez por turno).
- **Fora do arranjo:** defesas sustentadas (*Armadura arcana*, *Escudo da fé*, *Pele de casca*, *Pele de pedra*, *Escamas dracônicas*), invocações (*Invocar elemental*, *Defensor de aço*, *Companheiro animal*), sentidos e dons marciais ficam **de fora do arranjo**. Isso permite mantê-los ativos ao mesmo tempo em que você conjura magias de ataque ou controle.
- **Graduação que acompanha o NP vs. graduação fixa:** magias de ataque, controle e cura escalam automaticamente com o Nível de Poder do personagem (e seu custo acompanha essa subida). Poderes utilitários de graduação fixa (*Armadura arcana*, *Visão no escuro*, *Passo sem rastro*) custam sempre o mesmo em qualquer NP.
- **Teto de orçamento:** o gerador reserva até **35% dos PP totais** para magias e dons (40% em classes puramente conjuradoras quando necessário). Abaixo do NP mínimo da subclasse, os poderes essenciais não cabem nessa fatia.

### Conjuração e testes em combate [Básico + Casa]

| Forma do poder | Como acerta | Como o alvo resiste |
|----|----|----|
| **Ataque à distância** | Teste de `Combate à Distância: Magia` (ou `Sinais`) contra `Esquiva + 10`. | Dano: `Resistência` contra `CD 15 + graduação`. Aflição: defesa indicada contra `CD 10 + graduação`. |
| **Ataque corpo a corpo** | Teste de `Combate Corpo-a-Corpo` (da perícia indicada) contra `Aparar + 10`. | Mesmo cálculo de Dano ou Aflição. |
| **Área** (Explosão, Cone, Nuvem) | Não há teste de ataque. Todos na área fazem `Esquiva` contra `CD 10 + graduação`; quem passa reduz o efeito pela metade. | `Resistência` (Dano) ou defesa da Aflição contra `CD 10 + graduação` (ou metade da graduação se passou na Esquiva). |
| **Percepção** | Não há teste de ataque: basta ver o alvo. | Apenas o teste de resistência do alvo. |

Conjurar uma magia é uma **ação padrão**. Em Aflições **cumulativas**, sucessivas falhas do alvo somam graus de falha, agravando a condição (por exemplo, de *tonto* para *compelido* e depois *controlado*). No fim de cada turno, o alvo faz um novo teste para tentar se livrar da Aflição.

---

## Magia Arcana

A tradição arcana reúne feitiços de estudo, linhagem dracônica, manipulação planar e psionismo arcano. Vinte e três feitiços compartilham o arranjo **Magia arcana**, enquanto quatro proteções e invocações permanecem ativas por fora.

### Raio de fogo

Um feixe direto de chamas lançado da ponta dos dedos. É o ataque básico mais confiável do conjurador arcano: alcance à distância, custo enxuto e descritor elemental de fogo — útil tanto para ferir inimigos quanto para incendiar objetos ou explorar vulnerabilidades.

> **Exemplo prático:** Uma maga de NP 5 tem *Raio de fogo 5* (alcance curto 37,5 m, médio 75 m, longo 150 m) e `+5` em `Combate à Distância: Magia`. Ela atira em um orc a 30 m (alcance curto, sem penalidade) com Esquiva 3 (defesa 13): rola `d20 + 5` e tira `14` → `19`, acerta. O orc rola Resistência contra `CD 20` (15 + 5): se tirar `14`, falha por 2 graus e fica *ferido* (–1 em futuras Resistências) e *tonto*.

{{poder:raio_de_fogo}}

### Mísseis mágicos

Dardos de força mágica pura que disparam em rajada contra um ou mais alvos. Por usar **Multiataque**, permite dividir os disparos entre vários inimigos ou concentrar a salva em um único alvo para aumentar o Dano com mais graus de sucesso.

{{poder:misseis_magicos}}

### Raio gélido

Um feixe azulado de frio intenso que castiga o alvo à distância. Ideal para conter criaturas vulneráveis a frio ou para variar o descritor elemental quando o inimigo resiste a fogo.

{{poder:raio_gelido}}

### Relâmpago

Uma descarga elétrica que estala entre as mãos do conjurador e o alvo. Funciona como ataque de Dano à distância com descritor elétrico, especialmente perigoso contra alvos em armadura metálica ou na água a critério do mestre.

{{poder:relampago}}

### Bola de fogo

A magia clássica de destruição em área: uma conta incandescente explode no ponto escolhido, atingindo todos na zona de efeito. Sem teste de ataque, obriga os alvos a testarem Esquiva antes de resistirem ao Dano de fogo.

> **Exemplo prático:** A mesma maga (NP 5) troca o poder ativo do arranjo como ação livre e lança *Bola de fogo 4* no centro de um grupo de quatro goblins (raio de 9 m). Não há teste de ataque. Os goblins rolam Esquiva contra `CD 14` (10 + 4): quem falha resiste ao Dano 4 (`CD 19`); quem passa reduz a graduação pela metade e resiste à `CD 17` (15 + 2).

{{poder:bola_de_fogo}}

### Sono

Uma nuvem de sonolência mágica que envolve um grupo de inimigos. Como é uma Aflição em Área Nuvem e Cumulativa, funciona muito bem contra bandos de capangas ou guardas desatentos, derrubando-os de *tonto* até *adormecido*.

> **Exemplo prático:** Um guarda passa na Esquiva (`CD 14`), mas falha por 1 grau em Vontade (`CD 12`, metade da graduação) e fica *tonto*. No turno seguinte, ele não se recupera; a maga conjura *Sono* de novo e ele falha por mais 1 grau em Vontade — como a Aflição é **cumulativa**, os 2 graus somam e ele passa para *atordoado*.

{{poder:sono}}

### Teia

Fios espessos e pegajosos que imobilizam o alvo à distância. Diferente das magias mentais, resiste-se com Esquiva; é excelente contra inimigos lentos ou brutamontes com Fortitude e Vontade altas, mas Esquiva baixa.

{{poder:teia}}

### Enfeitiçar pessoa

Distorce a percepção social do alvo para que passe a enxergar o conjurador como amigo e aliado. Por ser à Percepção e Cumulativa, não exige teste de ataque e pode escalar rapidamente para controle total se o alvo falhar repetidamente em Vontade.

> **Exemplo prático:** Basta ver o capitão da guarda no pátio: a feiticeira gasta uma ação padrão, sem rolar ataque. O capitão rola Vontade contra `CD 14` (10 + 4). Se falhar por 2 graus, fica imediatamente *compelido* e baixa as armas para ouvir o "velho amigo".

{{poder:enfeiticar_pessoa}}

### Imagem silenciosa

Projeta uma ilusão visual convincente — uma parede falsa, um tesouro, um guarda ou uma criatura. Não causa dano direto, mas resolve encontros com distração, emboscadas e fuga sem gastar recursos em combate.

{{poder:imagem_silenciosa}}

### Levitação

Permite flutuar no ar e mover-se verticalmente à vontade. Excelente para atravessar abismos, alcançar sacadas ou escapar de atacantes exclusivamente corpo a corpo.

{{poder:levitacao}}

### Passo nebuloso

O conjurador desaparece em uma névoa prateada e reaparece alguns metros adiante. Permite sair de agarrões, atravessar grades ou reposicionar-se instantaneamente no campo de batalha.

> **Exemplo prático:** Cercado por dois esqueletos, o mago usa uma ação livre para ativar *Passo nebuloso 2* no arranjo e gasta a ação de movimento para reaparecer no alto de uma escada a 30 m. No turno seguinte, volta o arranjo para *Raio de fogo* como ação livre e ataca de posição segura.

{{poder:passo_nebuloso}}

### Mãos mágicas

Cria uma mão espectral capaz de manipular objetos à distância — puxar alavancas, abrir baús suspeitos ou afastar itens sem se expor a armadilhas.

{{poder:maos_magicas}}

### Armadura arcana

Uma camada invisível de força mágica envolve o conjurador e aumenta sua Resistência sem o peso de armaduras físicas. Fica de fora do arranjo e é sustentada, permanecendo ativa enquanto você lança outras magias.

> **Exemplo prático:** Um mago com Vigor 1 tem Resistência 1. Com *Armadura arcana 2* ativa (fora do arranjo), sua Resistência sobe para 3 durante toda a cena, mesmo enquanto ele alterna entre *Raio de fogo* e *Bola de fogo* no arranjo principal.

{{poder:armadura_arcana}}

### Escamas dracônicas

O sangue de dragão endurece a pele com escamas sutis que protegem contra golpes. Fica de fora do arranjo e garante proteção permanente ou contínua sem atrapalhar a conjuração.

{{poder:escamas_draconicas}}

### Estase momentânea

Congela o alvo em um breve bolsão de tempo parado. Aflição cumulativa à distância resistida por Fortitude, ótima para neutralizar conjuradores ou combatentes ágeis.

{{poder:estase_temporal}}

### Pressão gravitacional

Multiplica o peso do alvo até esmagá-lo contra o solo. Ataque de Dano à distância com descritor de gravidade, marca registrada dos estudiosos de graviturgia.

{{poder:pressao_gravitacional}}

### Invocar elemental

Abre uma fenda planar breve para trazer um pequeno elemental que luta ao lado do mago. Por ficar fora do arranjo, o elemental continua agindo enquanto o conjurador usa outras magias do seu repertório.

{{poder:invocar_elemental}}

### Raio necrótico

Um feixe esverdeado de energia negativa que consome a vitalidade do alvo à distância. Descritor necrótico, associado a necromantes e magias proibidas.

{{poder:raio_necrotico}}

### Toque da morte

O toque gélido do necromante drena a força vital em combate corpo a corpo. Por ser uma Aflição Cumulativa que leva até *moribundo*, é letal em duelos curtos contra inimigos já enfraquecidos.

{{poder:toque_vampirico}}

### Falar com os mortos

Desperta ecos da memória de um cadáver recente para responder a perguntas breves. Ferramenta investigativa valiosa em masmorras, cenas de crime e ruínas antigas.

{{poder:falar_com_mortos}}

### Vidência

Projeta visão e audição para um local distante através de uma bola de cristal ou espelho d'água. Permite reconhecer fortalezas, vigiar rivais e planejar incursões sem se expor.

{{poder:videncia}}

### Visão verdadeira

Rasga ilusões, disfarces mágicos e véus arcanos. Garante leitura imediata do que realmente está diante do conjurador.

{{poder:visao_verdadeira}}

### Pele de pedra

Transforma a pele em rocha sólida, combinando Proteção com o extra Impenetrável contra ataques fracos. Fica fora do arranjo e sustenta a linha de frente de magos abjuradores.

{{poder:pele_de_pedra}}

### Raio sombrio

Uma lança de escuridão congelante arremessada à distância. Alternativa sombria para feiticeiros ligados às trevas e ao Plano das Sombras.

{{poder:raio_sombrio}}

### Telepatia

Abre um canal silencioso de comunicação mental entre mentes. Indispensável em missões furtivas ou negociações em que o grupo precisa coordenar ações sem falar.

{{poder:telepatia}}

### Ler mentes

Capta pensamentos superficiais de criaturas próximas. Excelente em interrogatórios, cortes reais e investigações urbanas.

{{poder:ler_mentes}}

### Lâmina arcana

Imbui uma arma corpo a corpo com energia mágica que atravessa armaduras (Penetrante). Permite que espadachins arcanos e lâminas cantantes enfrentem oponentes blindados de igual para igual.

{{poder:golpe_arcano}}

---

## Magia de Pacto

Concedida por patronos extraplanares — arquifadas, corruptores, grandes antigos, celestiais ou gênios — a magia de pacto concentra poucos feitiços de alto impacto em um arranjo próprio (**Magia de pacto**), além de bênçãos sensoriais permanentes.

### Rajada mística

O feitiço assinatura do bruxo: um raio de força mística crepitante disparado à distância. Simples, direto e compatível com qualquer patrono.

{{poder:rajada_mistica}}

### Encanto do patrono

O olhar do bruxo prende a vontade de quem o observa. Funciona à Percepção, de forma cumulativa, obrigando o alvo a resistir com Vontade para não ser compelido ou controlado.

{{poder:enfeiticar_pacto}}

### Medo

Projeta uma onda de pavor sobrenatural em área visual. Todos que veem o conjurador precisam resistir com Vontade ou recuar sob condições crescentes de terror até ficarem paralisados.

{{poder:medo_pacto}}

### Passo sombrio

O bruxo mergulha em uma sombra e emerge de outra a distância média. Teleporte acurado ligado às sombras, perfeito para emboscadas e fugas rápidas.

{{poder:passo_sombrio}}

### Visão do diabo

Dádiva permanente do patrono: visão no escuro de grau 4 (o breu sem limite), que atravessa até a escuridão mágica. Fica fora do arranjo para nunca deixar o bruxo às cegas.

{{poder:visao_diabo}}

### Tentáculo das profundezas

Invoca um tentáculo espectral de águas abissais que chicoteia o alvo à distância com frio intenso.

{{poder:tentaculo_abissal}}

### Lâmina do pacto

Materializa na mão do bruxo uma arma mágica ligada ao patrono, com efeito Penetrante em combate corpo a corpo. Usa `Combate Corpo-a-Corpo: Espadas` e dispensa carregar aço comum.

{{poder:lamina_pacto}}

### Luz curativa

Energia benigna canalizada de um patrono celestial para fechar feridas por meio de Cura. Garante suporte ao grupo mesmo em uma classe tradicionalmente ofensiva.

{{poder:cura_celestial}}

---

## Magia Bárdica

A magia do bardo nasce da música, da palavra e da presença cênica. Todos os seus seis feitiços pertencem ao arranjo **Magia bárdica**, permitindo alternar entre controle mental, cura e ilusão a cada turno.

### Zombaria cruel

Um insulto carregado de magia que fere diretamente a mente do inimigo. Ataca à Percepção e é resistido por Vontade, ignorando armaduras pesadas.

{{poder:zombaria_cruel}}

### Palavra de cura

Um verso curto e firme que fecha feridas no calor do combate sem exigir que o bardo abandone sua posição.

{{poder:palavra_de_cura}}

### Canção de ninar

Uma melodia suave que espalha sonolência em nuvem ao redor. Aflição cumulativa de sono, ideal para neutralizar sentinelas e multidões hostis.

{{poder:sono_bardico}}

### Encantar plateia

Prende a atenção e a vontade de um alvo à Percepção. Versão bárdica de encantamento cumulativo, decisiva em intrigas de corte e negociações tensas.

{{poder:encantar_plateia}}

### Truque de ilusão

Projeta imagens visuais e sons ilusórios para confundir guardas, criar distrações ou reforçar apresentações.

{{poder:ilusao_bardica}}

### Sussurros assustadores

Verdades inquietantes ou segredos inventados que enchem quem os vê e ouve de terror paralisante em área visual.

{{poder:medo_bardico}}

---

## Magia Divina

Concedida por deuses, juramentos sagrados e domínios clericais, a magia divina combina cura, proteção e julgamento radiante ou sombrio. Doze feitiços compõem o arranjo **Magia divina**; quatro bênçãos, sentidos e proteções ficam fora dele.

### Chama sagrada

Uma coluna de fogo radiante desce dos céus sobre o inimigo. Ataque à distância padrão dos clérigos, eficaz contra mortos-vivos e criaturas das trevas.

{{poder:chama_sagrada}}

### Curar ferimentos

O toque sagrado do sacerdote restaura carne e vigor com o efeito Cura. Base de sustentação de qualquer grupo de aventureiros.

> **Exemplo prático:** A clériga (NP 5) toca um guerreiro caído e gasta uma ação padrão para conjurar *Curar ferimentos 4*. O teste de Cura (`d20 + 4`) contra `CD 10` dá `16` — 2 graus de sucesso (1 + 1 extra), removendo duas penalidades de ferido ou recuperando condições de dano na ordem do livro básico (da pior para a mais leve).

{{poder:curar_ferimentos}}

### Palavra sagrada

Uma prece trovejante que atordoa e imobiliza inimigos em área de explosão ao redor. Excelente para abrir espaço quando o clérigo é cercado.

{{poder:palavra_sagrada}}

### Expulsar mortos-vivos

O clérigo ergue o símbolo sagrado e pronuncia a palavra de comando: mortos-vivos que ouvem ficam compelidos ou controlados a recuar. Limitado exclusivamente a mortos-vivos.

{{poder:expulsar_mortos_vivos}}

### Restauração menor

Purifica o corpo do alvo contra doenças e venenos. Custo baixo no arranjo e essencial em masmorras e regiões pantanosas.

{{poder:restauracao}}

### Luz do dia

Inunda a área ao redor com claridade solar verdadeira, dissipando escuridão comum e expondo criaturas sensíveis à luz.

{{poder:luz_divina}}

### Augúrio

Os deuses enviam um presságio breve sobre riscos imediatos, combinando Segunda Chance e precognição limitada. Fica fora do arranjo.

{{poder:augurio}}

### Escudo da fé

Um brilho protetor envolve o devoto e eleva sua Resistência de forma sustentada. Fica fora do arranjo para proteger o conjurador durante todo o combate.

{{poder:escudo_da_fe}}

### Destruição divina

Canaliza energia sagrada diretamente no golpe de arma corpo a corpo, atingindo a Vontade do alvo com dano radiante. O ataque clássico do paladino.

> **Exemplo prático:** Um ogro tem Resistência altíssima, mas Vontade baixa. O paladino ataca com `Combate Corpo-a-Corpo: Destruição divina` contra o Aparar + 10 do ogro. Ao acertar, o ogro não testa Resistência: testa **Vontade** contra `CD 15 + graduação`, sofrendo dano radiante direto.

{{poder:destruicao_divina}}

### Cura pelas mãos

Uma reserva de energia sagrada que o paladino transfere pelo toque para fechar ferimentos em si ou nos aliados.

{{poder:cura_pelas_maos}}

### Aura de coragem

A convicção inabalável do paladino fortalece a Vontade contra efeitos mentais e de medo. Fica fora do arranjo.

{{poder:aura_de_coragem}}

### Olhos da noite

Bênção do crepúsculo que concede visão no escuro de grau 3 (o breu até 18 m) sem depender de tochas. Fica fora do arranjo.

{{poder:olhos_da_noite}}

### Ira da tempestade

O clérigo da tempestade invoca trovões e relâmpagos diretamente contra o alvo à distância.

{{poder:onda_trovejante}}

### Invocar duplicata

Cria uma cópia ilusória visual e auditiva de si mesmo para confundir atacantes e flanquear posições em missões de trapaça.

{{poder:duplicata_divina}}

### Toque do ceifador

A versão clerical do toque letal da morte: drena a vida em combate corpo a corpo com Aflição cumulativa até *moribundo*.

{{poder:toque_sombrio_divino}}

### Presença aterradora

A autoridade implacável do conquistador impõe pavor em área visual ao redor, paralisando os fracos de Vontade.

{{poder:medo_divino}}

---

## Magia da Natureza

Ligada a druidas, patrulheiros e espíritos antigos das florestas, estrelas e tempestades. Oito magias formam o arranjo **Magia da natureza**, enquanto cinco dons de sobrevivência, metamorfose, proteção e vínculo animal operam fora dele.

### Chamar relâmpago

Invoca um raio das nuvens contra o inimigo à distância. Ataque elétrico de alta potência para combates a céu aberto.

{{poder:chamar_relampago}}

### Chicote de espinhos

Dispara espinhos perfurantes de um galho vivo em rajada de **Multiataque**, permitindo atingir vários alvos ou concentrar golpes.

{{poder:chicote_espinhos}}

### Constrição

Raízes e vinhas brotam do solo em área de explosão, agarrando e imobilizando todos os inimigos que falharem em Esquiva.

{{poder:constricao}}

### Bálsamo da natureza

Ervas, seiva e energia vital fecham feridas com o efeito Cura.

{{poder:curar_natureza}}

### Falar com animais

Permite compreender e se fazer entender por feras e bestas. Fica fora do arranjo e transforma qualquer floresta ou taverna em fonte de informação.

{{poder:falar_com_animais}}

### Passo sem rastro

O personagem atravessa matas, neve ou lama sem deixar pegadas ou cheiro. Fica fora do arranjo e é essencial para batedores e emboscadas.

{{poder:passo_sem_rastro}}

### Pele de casca

Endurece a pele como casca de árvore, garantindo Proteção constante sem penalidades de armadura. Fica fora do arranjo.

{{poder:pele_de_casca}}

### Forma selvagem

O poder emblemático do druida: assume a forma de um animal já visto (Morfar 2 com Metamorfo), adaptando corpo e capacidades à situação. Fica fora do arranjo.

{{poder:forma_selvagem}}

### Companheiro animal

Convoca e mantém um animal leal (Invocar Heroico) que luta e rastreia ao lado do patrulheiro. Fica fora do arranjo.

{{poder:companheiro_animal}}

### Enxame

Uma nuvem de insetos, pássaros ou espíritos da natureza envolve os inimigos em área, causando fadiga crescente até incapacitá-los.

{{poder:enxame}}

### Chamas selvagens

Fogo purificador que destrói para que a floresta renasça. Ataque de Dano à distância com descritor de fogo.

{{poder:chamas_selvagens}}

### Nuvem de esporos

Esporos tóxicos envolvem os alvos próximos em área de nuvem, sufocando e drenando forças por meio de Fortitude.

{{poder:nuvem_esporos}}

### Flecha estelar

Concentra a luz fria das estrelas em um disparo luminoso à distância. Assinatura dos druidas do Círculo das Estrelas.

{{poder:flecha_estelar}}

---

## Infusões de Artífice

A magia do artífice nasce da oficina, da alquimia aplicada e da engenharia arcana. Três invenções de combate compartilham o arranjo **Infusões de artífice**, enquanto dois construtos aliados ficam fora do arranjo.

### Elixir experimental

Um frasco preparado na hora que fecha feridas de quem o bebe. Funciona mecanicamente como Cura dentro do arranjo do artífice.

{{poder:elixir_experimental}}

### Canhão arcano

Um pequeno canhão mágico articulado que dispara um cone de chamas em área contra os inimigos à frente.

{{poder:canhao_arcano}}

### Manoplas trovejantes

Manoplas energizadas que liberam uma onda de trovão Penetrante em cada golpe corpo a corpo.

{{poder:manoplas_trovejantes}}

### Defensor de aço

Um construto mecânico leal que protege o artífice e o grupo em combate. Por ser Invocar Heroico fora do arranjo, age de forma independente.

{{poder:defensor_de_aco}}

### Servo homúnculo

Uma criaturinha mecânica voadora ou ágil que espia, carrega objetos pequenos e auxilia nas invenções. Fica fora do arranjo.

{{poder:servo_homunculo}}

---

## Sinais de Bruxo

Os cinco Sinais inspirados nos caçadores de monstros são gestos rápidos feitos com uma mão só, ideais para alternar entre controle, fogo e defesa em plena esgrima. Todos compartilham o arranjo **Sinais**.

### Igni

Um jato de chamas arcanas em **Área Cone** que sai da palma da mão, queimando todos à frente.

> **Exemplo prático:** Um bruxo da Escola do Grifo (NP 5) paga 11 PP por *Igni 5* como poder base do arranjo **Sinais** — os outros quatro sinais (*Aard*, *Axii*, *Yrden* e *Quen*) entram por apenas **1 PP cada**. Em combate, ele abre um cone de 18 m à frente e obriga todos na área a rolarem Esquiva contra `CD 15` antes de resistirem ao Dano de fogo (`CD 20` se falharem, `CD 17` se passarem).

{{poder:igni}}

### Aard

Uma onda telecinética em **Área Cone** que empurra, derruba e desarma quem estiver no caminho (Esquiva ou Fortitude).

{{poder:aard}}

### Axii

Sinal de influência mental à Percepção com Grau Limitado (*em Transe* e *Compelido*): acalma montarias assustadas, confunde sentinelas e abre espaço em negociações.

{{poder:axii}}

### Yrden

Traça um círculo mágico no chão à distância que prende criaturas e espectros velozes dentro da área de efeito.

{{poder:yrden}}

### Quen

Ergue um escudo cinético sustentado ao redor do corpo do bruxo, aumentando sua Resistência enquanto estiver ativo.

{{poder:quen}}

---

## Dons Marciais e de Ki

Nem todo poder sobrenatural vem de pergaminhos ou deuses. Estes doze dons representam fúria primordial, disciplina de ki, técnicas élficas de arquearia e lâminas psíquicas. Nenhum deles pertence a um arranjo: ficam sempre disponíveis na ficha.

### Retomar o fôlego

Reserva de fôlego que fecha ferimentos do próprio guerreiro quando o combate aperta (Cura engatilhada ao sofrer dois graus de dano, limitada a si mesmo).

{{poder:retomar_folego}}

### Fúria

A fúria do bárbaro concede **Destemido** e **Força Aumentada**, ao custo de –1 nas defesas ativas enquanto estiver sustentada.

> **Exemplo prático:** Ao entrar em Fúria no início do turno (ação livre), o bárbaro soma a Força Aumentada ao Dano de seu machado e ignora efeitos de medo com Destemido, mas sua Esquiva e seu Aparar caem 1 ponto enquanto a fúria durar.

{{poder:furia}}

### Golpe atordoante

Um golpe preciso em um ponto vital usando `Combate Corpo-a-Corpo: Briga`, capaz de atordoar e incapacitar o alvo via Fortitude.

{{poder:golpe_atordoante}}

### Artes marciais

Treinamento intenso de socos, chutes e chaves que transforma golpes desarmados em Dano baseado em Força equivalente ao de armas.

{{poder:artes_marciais}}

### Integridade corporal

O monge canaliza o próprio ki para fechar feridas e restaurar o corpo sem depender de poções ou clérigos.

{{poder:integridade_corporal}}

### Queda lenta

Controle de equilíbrio e ki que permite cair de grandes alturas sem se machucar e aterrissar de pé.

{{poder:queda_lenta}}

### Passo do vento

Mobilidade extrema de ki que permite correr por paredes verticais por alguns passos durante o movimento.

{{poder:corrida_parede}}

### Flecha arcana

Uma flecha marcada com runas élficas que explode em fios de energia mágica ao atingir o alvo, prendendo-o à distância (Esquiva). Disparada com o arco.

{{poder:flecha_arcana}}

### Aura da tempestade

Enquanto está em fúria, raios e trovões estalam ao redor do bárbaro em área de explosão centrada em si mesmo.

{{poder:aura_tempestade}}

### Braços do eu astral

O ki toma forma de braços espectrais que golpeiam em corpo a corpo com alcance maior e efeito Penetrante.

{{poder:bracos_astrais}}

### Lâmina psíquica

Materializa na mão uma lâmina de energia psíquica que corta a mente com efeito Penetrante usando `Combate Corpo-a-Corpo: Adagas` e se dissipa após o golpe.

{{poder:lamina_psiquica}}

### Raio solar

O monge concentra o ki em um feixe radiante disparado à distância contra o inimigo.

{{poder:raio_solar_monge}}

---

## Mutações de Bruxo

Resultado de alquimia extrema e provas físicas, as mutações alteram permanentemente o corpo do caçador de monstros. Ficam fora de arranjo e representam vantagens fisiológicas permanentes.

### Sentidos de bruxo

Pupilas fendidas, faro de cão de caça e um arrepio instintivo que denuncia magia próxima (visão no escuro de grau 3, faro aguçado, rastrear pelo faro e percepção da magia).

{{poder:sentidos_de_bruxo}}

### Olhos de gato

Versão enxuta das mutações oculares, concedendo visão no escuro de grau 3 (o breu até 18 m) mesmo em cavernas sem luz.

{{poder:olhos_de_gato}}

### Metabolismo mutante

Organismo adaptado para suportar toxinas: metade do efeito contra doenças e venenos, inclusive os dos próprios elixires.

{{poder:metabolismo_mutante}}

---

## Traços Raciais

Poderes inatos concedidos automaticamente pelas raças jogáveis da fantasia medieval. Embora fiquem registrados em `powers.json`, são aplicados pela raça escolhida e não competem pelo teto de 35% das magias de classe.

### Visão no escuro

O grau 3 da escada de visão: enxerga o breu até 18 m (12 hexes) e o luar e as estrelas como luz normal. Anões, gnomos, meio-orcs e tieflings.

{{poder:visao_escuro}}

### Visão na penumbra

O grau 1 da escada: enxerga o luar e as estrelas como luz normal, mas não vê nada no breu. Elfos e meio-elfos.

{{poder:visao_penumbra}}

### Resiliência anã

O organismo robusto dos anões reduz pela metade os efeitos de venenos e doenças.

{{poder:resiliencia_ana}}

### Ancestralidade feérica

O sangue feérico de elfos e meio-elfos concede +2 em Vontade especificamente contra efeitos mentais e encantamentos.

{{poder:ancestralidade_feerica}}

### Sentidos aguçados

Visão estendida capaz de perceber detalhes e movimentos a grandes distâncias.

{{poder:sentidos_agucados}}

### Esperteza gnômica

A mente rápida e curiosa dos gnomos oferece +2 em Vontade contra magias e efeitos mentais.

{{poder:esperteza_gnomica}}

### Sopro dracônico

Herança dos ancestrais dragões: um cone de fogo em área disparado diretamente da boca.

{{poder:sopro_draconico}}

### Legado infernal

Chamas infernais herdadas de um ancestral demoníaco, lançadas à distância como ataque mágico.

{{poder:legado_infernal}}
