# Star Wars: preparação

**Estado (05/12/2026):** o **gerador está implementado**, assim como o **Escudo do Mestre** (`dados/escudo/star_wars.json`, via `ferramentas/criar_star_wars_escudo.py`), **naves e hiperespaço** (`naves.json`, via `ferramentas/criar_star_wars_naves.py`), **comércio e contrabando** (`comercio.json`, via `ferramentas/criar_star_wars_comercio.py`), **rolagem de viagem espacial** (`dados/viagem/star_wars.json`, via `ferramentas/criar_star_wars_viagem.py`), as **planilhas `.xlsx`** (`features/materiais/planilhas.py`) e os **Livros do Jogador e do Mestre** (`dados/livros/star_wars_jogador.md` e `star_wars_mestre.md`). A extração do Saga está em `fonte/saga/`, e `ferramentas/criar_star_wars_base.py` grava os JSON base do gênero (edite os scripts, não os JSON). Os testes ficam em `tests/test_star_wars.py` e `tests/test_viagem.py`. Falta o **bestiário** (por último; veja `doc/PENDENCIAS.md`).

## Premissa

Uma galáxia sob um império, com contrabandistas, rebeldes, caçadores de recompensas, droides e uma ordem de místicos que
usa uma energia que liga todas as coisas. Tiroteios com blasters, duelos de espadas de energia e perseguições de naves.

## O que reaproveita

| Precisa | Já existe em |
|----|----|
| Espécies (incluindo pequenas e grandes) | Raças da fantasia, com a regra de tamanho (`rules.TAMANHOS`) |
| A Força como poder opcional, com arranjo | Magias da fantasia (arranjos) e o teto de PP dos implantes do cyberpunk (~35% do orçamento) |
| Classes | Arquétipos e focos de jogador |
| Blasters, armaduras, equipamento | Equipamento em dinheiro (créditos), molde do cyberpunk |
| Droides | Construtos do bestiário, ou espécie jogável sem Vigor |
| Escudo, bestiário, livros | Mesmo formato dos outros gêneros |

## O bloqueio: naves com ficha

As naves e o combate espacial são o centro do cenário, e o projeto não tem veículos com ficha. É o mesmo bloqueio do tema
kaiju (`dados/generos/kaiju/PREPARACAO_GENERO.md`): decidir o sistema de veículos uma vez, para os dois. Até lá, dá para
começar como o cyberpunk fez com os carros: uma tabela de naves no livro e no escudo (Velocidade, Resistência, armas) e
o combate espacial como regra [Casa] simplificada.

## Decisões tomadas (aprovadas em 30/11/2026)

Toda conversão é **[Casa]**: não há livro de M&M para Star Wars. As regras de conversão estão no cabeçalho de
`ferramentas/criar_star_wars_base.py`; o resumo:

1. **Época:** a Era da Rebelião é o padrão (`genero.json`, chave `era`). O Levantar do Império e a Nova Ordem Jedi
   entram como notas nos livros.
2. **NP:** padrão 6, de 1 a 10.
3. **A Força:** os 16 poderes do Saga viram efeitos do catálogo (Perfis de Poder), num arranjo "A Força" (o mais caro
   paga cheio, cada outro custa 1 PP), dentro do teto de 35% do orçamento que vale para todos os gêneros. Só o Jedi tem
   poderes da Força entre os PJs. *Sentir o perigo* e *Sentir a Força* ficam fora do arranjo. O Lado Sombrio
   (*Relâmpago*, *Aperto*, *Fúria Sombria*) é só de NPC (`so_npc`). A trilha é a Pontuação do Lado Sombrio do Saga
   (transgressões, penitência e heroísmo dramático), com limite [Casa] de 10 + 2 × Prontidão (no Saga, o valor de
   Sabedoria). Os Pontos de Força do Saga viram pontos heroicos.
4. **Sabre de luz:** item raro (3.000 cr), Dano 4 + Força, crítico 19–20. Vem do Mestre (`de_origem`: o Jedi paga só
   parte do preço). Cortar portas e blindagem fica como nota para o Mestre: o equipamento não aceita o extra Penetrante.
5. **Espécies:** as 17 do Saga mais o Dróide, como pacotes pelo custo. Os modificadores viram graduações (+2 → +1,
   –2 → –1). Rolagens repetidas viram +2 graduações na perícia. O Wookiee é Grande e o Ewok é Pequeno. O **dróide
   jogável** paga Imunidade 10 (Suporte Vital) e **mantém o Vigor** (o chassi), porque o gerador de PJ ainda não aceita
   habilidade ausente. Os dróides de NPC seguem a regra de Construto do livro básico (Vigor ausente e Imunidade a efeitos
   de Fortitude).
6. **Classes:** as 5 classes heróicas e o Caçador de Recompensa (classe de prestígio usada como classe). Cada uma tem 4
   especializações, tiradas das árvores de aptidões do Saga.
7. **Equipamento:** o Dano segue a média dos dados do Saga (3d6 → 4, 3d8 → 5, 3d10 → 6, 3d12 → 7). A Proteção é a
   metade do bônus de armadura em Reflexo. Os preços são os do Saga em créditos. A faixa de riqueza mais pobre tem
   1.100 cr, para caber a arma principal de qualquer classe.
8. **Naves:** só os speeders pessoais entram no equipamento. As 18 naves e veículos do Saga estão em `naves.json`,
   gravado por `ferramentas/criar_star_wars_naves.py`. Âncoras da conversão (livro básico, cap. 7): o X-wing sai com
   Velocidade 14 no espaço, Defesa 6 e canhões de Dano 10, como o caça espacial do livro. As regras de combate
   (Teste de Controle, Manobra Evasiva, dano, perseguição, Veículos Capangas e Durável) seguem o M&M 3e oficial
   (*Livro Básico* + *Manual dos Mecanismos Lite*, pp. 138–141), com reparo de emergência e críticos 1d20 opcionais.
   Os speeders do equipamento usam a mesma conversão.
9. **Letalidade padrão:** Equilibrada.

## Fontes

### Extraído: *Star Wars Edição Saga* (d20, tradução em português, 288 páginas)

`referencias/star wars/star-wars-saga-edition-d20.pdf` (fora do git). Extração **fiel e sem conversão** em
`dados/generos/star_wars/fonte/saga/`, um JSON por tema, cada um com `regras_gerais`, `duvidas` e `pagina` (do PDF):

| Arquivo | Conteúdo |
|----|----|
| `especies.json` | 17 espécies (Humanos a Zabrak), Tabela 2-1, Notas da Era |
| `classes_heroicas.json` | Jedi, Nobre, Vigarista, Batedor, Soldado: 20 níveis cada, 20 árvores, 83 aptidões |
| `classes_de_prestigio.json` | 12 classes, 17 árvores, 83 aptidões |
| `pericias.json` / `talentos.json` | 19 perícias com CDs; 64 talentos (feats) |
| `a_forca.json` | 16 poderes, 6 árvores (24 aptidões), 7 técnicas, 5 segredos, 4 tradições, Lado Sombrio |
| `tracos_heroicos.json` | Detalhes, Pontos de Destino, 6 Destinos |
| `equipamento.json` | 23 armas físicas, 28 à distância, 3 explosivos, 11 armaduras, 53 itens, serviços |
| `veiculos.json` / `droides.json` | 18 veículos e naves; dróides (11 traços, 64 sistemas, 11 exemplos) |
| `bestiario.json` / `mestrando.json` | 7 bestas, 14 arquétipos, 4 espécies; encontros, ND, XP, 20 perigos |

Vocabulário da tradução: **Aptidão** = o *talent* das árvores de classe; **Talento** = o *feat* do capítulo 5; o
atributo Força (Strength) virou **Vigor**; **a Força** é o poder místico.

**Antes de converter, leia o campo `duvidas` de cada arquivo.** O livro é um scan com OCR de tradução de fã e há erros
conhecidos: Rancor (Fortitude 16 contra limiar 36), Wookiee (+2 ou +4 Con), Ataque Triplo (BBA +11 no texto, +9 na tabela),
Empurrão da Força (texto cortado, sem tabela de CDs), tabelas 7-1, 8-3, 8-4, 8-8 e 11-5 com colunas reassociadas por ordem,
só 7 técnicas da Força achadas. Números duvidosos devem ser conferidos no PDF antes de virarem regra.
Ficam fora da extração, por serem só ambientação: a Gazeta Galáctica (planetas, cap. 13) e as Eras (cap. 15). Leia-os
quando for escrever os livros.

### Adiado: *Knights of the Old Republic Campaign Guide* (Saga Edition, inglês)

`referencias/star wars/star-wars - velha-republica.pdf`, 226 páginas **escaneadas, sem camada de texto**. Decidido em
30/11/2026 deixar para depois: é expansão (espécies, classes, aptidões e naves da Velha República), não o núcleo do sistema.
O OCR (RapidOCR + PyMuPDF, em ambiente virtual temporário, ~20 s por página e com as colunas separadas) chegou a 34 das 226
páginas e foi interrompido. Para retomar: refazer o ambiente (`pip install pymupdf rapidocr-onnxruntime`) e rodar o OCR em
poucos processos, com as threads do ONNX limitadas, porque 4 processos com todas as threads disputaram os núcleos.

### Material de M&M

- `referencias/mm/mutantes malfeitores 3e perfis de poder.pdf` (poderes da Força), `Manual dos Mecanismos Lite.pdf`
  (veículos e naves na 3e).
- Sem livro de M&M para Star Wars: **toda conversão é [Casa]** e precisa dizer isso nos livros.
