# Ben 10: Encanadores — preparação

**Implementado:** gerador de PJ e de Ameaças (`ferramentas/criar_ben10_base.py`, testes em `tests/test_ben10.py`).
Falta: escudo do mestre, bestiário e livros (veja o fim).

## Fonte

`referencias/ben10/` (fora do git): *Ben 10 Beyond RPG — Quickstart* (playtest gratuito, Entropy System, d20 + Dado
Omni d10) e a ficha de herói. O livro completo ainda não saiu: o playtest traz só o grau 1 das Aptidões, 7 espécies
e 5 arquétipos. Não há livro de M&M para Ben 10, então **toda a conversão é [Casa]**.

## Premissa

A nova geração dos Encanadores: recrutas de várias espécies (e alguns humanos) em missões pela galáxia. Ninguém
precisa de Omnitrix; o herói vem da biologia da espécie, do arquétipo e do equipamento dos Encanadores.

## Decisões

| Livro | M&M | Observação |
|----|----|----|
| Tier D / C / B / A / S | NP 6 / 8 / 10 / 12 / 14 | `nps_jogador` do gênero; NP padrão 6 |
| Força, Agilidade, Resistência | Força, Agilidade, Vigor | |
| Precisão | Destreza | mira e trabalho fino |
| Mente | Intelecto e Prontidão | |
| Espírito | Presença (e Vontade) | |
| Energia, Defesa, Bônus de Ataque, Dado de Tier | não existem | o NP e as graduações fazem esse papel |
| Condições Cansado → Ferido → Derrotado | condições de dano do M&M | |
| Pontos Heroicos | Pontos Heroicos | iguais; Pontos de Vilão ficam para o escudo |
| Dado Omni (d10) e Hora do Herói | não convertidos | candidatos a regra opcional no escudo |
| PAX | Pontos de Poder (15 por NP) | equipamento pela vantagem Equipamento |

### Espécies (raças)

- **Usos Criativos** (grau 0, de graça no livro) → poderes raciais baratos e sempre ligados (`r_*` no
  `powers.json`, `so_racial`), pagos no custo da espécie: sentidos, movimento, imunidades.
- **Habilidades de grau 1+** das Aptidões → poderes compráveis **da espécie**: a raça tem `implantes`
  (`essenciais` e `opcionais`), e o gerador os soma aos da classe (`player.implantes_da_escolha(..., raca)`). Os da
  classe e do estilo entram primeiro; se o teto de 35% do orçamento apertar, o que define a classe fica.
- **Caminho Evolutivo** (escolha um) → está entre as aptidões opcionais da espécie, com o nome do caminho na
  descrição.
- **Complicação da espécie** (dá Ponto Heroico no livro) → complicação do M&M, que faz o mesmo. Vai em
  `complicacao` na raça e o gerador a acrescenta à ficha (como o dogma das divindades da fantasia).
- **Percepção Única** → um sentido racial (visão térmica, microdiagnóstico, mapa sonoro) ou texto da descrição.
- Habilidades raciais: só onde o livro dá número (Galvan: Mente +3 → Intelecto +3) ou onde a série deixa óbvio
  (Tetramand forte). Galvan é Pequeno.

Espécies do playtest: Auguraviano, Galvan, Humano, Kineceleran, Necrofriggiano, Pyronite, Tetramand.
Espécies [Casa], montadas com as Aptidões do playtest: Petrosapiano, Lepidopterrano, Metanosiano, Arburiano
Pelarota, Anodita, Osmosiano, Appoplexiano.

### Arquétipos

- Os 5 do livro (Brigão, Fora da Lei, Prodígio, Protetor, Tecnocérebro). **Bônus** → vantagem essencial
  (o +1 Ponto Heroico do Prodígio vira Sorte). **Falha/Código** → complicação fixa. As quatro **Habilidades de
  Arquétipo** (o livro manda escolher duas) → três estilos (focos) por arquétipo.
- **Portador do Omnitrix** [Casa], que não existe no playtest: **Morfar 2 com o extra Metamorfo** (livro básico)
  num **Dispositivo Removível**: o poder é do relógio, não do portador. Cada graduação do extra é uma forma de
  **ficha fixa** (NP, arquétipo e estilo da espécie em `FORMAS_DO_OMNITRIX`, semente fixa), gerada por
  `core/geracao/player/formas.py`. Quem limita o NP do alien é o modelo do relógio (variante do estilo,
  `MODELOS_DO_OMNITRIX`), não o NP do portador; cada alien custa metade do NP dele em PP. A forma não paga o
  relógio de novo. Nada é herdado do portador (decisão do usuário: "até o humor muda"). Formas = metade do NP.
  A transformação dura 10 rodadas e o relógio recarrega por 10 (o playtest não tem regra de Omnitrix); a Recarga
  é complicação fixa para o mestre cortar antes.

### Perícias

Acrobatics → Acrobacia · Alien Tech → Especialidade: Tecnologia Alienígena · Astro-Navigation → Especialidade:
Astronavegação · Emergency First Aid → Tratamento · Galactic History → Especialidade: História Galáctica ·
Investigation → Investigação · Piloting → Veículos · Subterfuge → Furtividade e Prestidigitação · Survival →
Especialidade: Sobrevivência · Tech → Tecnologia · Xenobiology → Especialidade: Xenobiologia · Xeno-Diplomacy →
Persuasão. Ataques das aptidões usam `Combate à Distância: Rajadas alienígenas` e
`Combate Corpo-a-Corpo: Armas naturais` / `Desarmado`.

### Ameaças (NPCs)

Os Arquétipos de Ameaça do livro viram arquétipos de NPC: **Capanga** (Minion, capanga do M&M), **Brutamontes**
(Brute), **General** (o Mercenário Sotoraggiano do episódio do playtest é a faixa de NP 6) e **Caçador de
recompensas**.

## Falta

1. **Escudo do mestre** (`ferramentas/criar_ben10_escudo.py`): Pontos de Vilão (ganhos quando um herói gasta Ponto
   Heroico; Contramedida, Brecha Dimensional, Monólogo, Pane de Poder, Supertecnologia), Cenas de Resgate com
   relógios de perigo, Tensão de cena → CD, e o Dado Omni como regra opcional. Letalidade padrão: heroica.
2. **Bestiário** (`dados/bestiario/ben10/`): Incurseanos, biodróides, Cavaleiros Eternos, feras de Undertown.
3. **Livro do Jogador** (`dados/livros/ben10_jogador.md`), seguindo `dados/generos/cthulhu/PREPARACAO_LIVROS.md`.
   O Livro do Mestre já existe e traz as regras de mesa do item 1.
4. Quando o livro completo sair: graus 2 a 5 das Aptidões (hoje as graduações acompanham o NP) e mais espécies.
