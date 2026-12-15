# Gerador de fichas · M&M 3ª edição

Gera fichas de Mutantes & Malfeitores 3e para vários gêneros de campanha (hoje: **Faroeste**, **Cyberpunk**, **Fantasia medieval**, **Chamado de Cthulhu**, **Escola de Magia**, **Star Wars** e **Ben 10**). Cada gênero tem duas abas principais, mais o **Escudo do Mestre** e o **Bestiário**:

- **Ficha de jogador:** um personagem por vez, num passo a passo (Gênero → Nome → Raça, só na fantasia → Arquétipo ou Classe → Vantagens → Implantes ou Magias, nos gêneros com poderes → Armas e itens → Complicações → Ficha). O último passo resume as escolhas antes de gerar. Feito a partir dos arquétipos de jogador do gênero. Gasta exatamente 15 PP por NP e exige Motivação e mais uma complicação. O equipamento é comprado com o dinheiro inicial: dólares no faroeste e no Cthulhu, eurobucks no cyberpunk (preços do Cyberpunk RED), peças de ouro na fantasia (preços do Livro do Jogador de D&D 5e). No cyberpunk, o personagem também pode ter implantes, que custam PP e eurobucks; na fantasia, magias e dons de classe e traços raciais.
- **Fichas de NPC:** grupos a partir de fichas-base dos livros e módulos cadastrados em JSON. Escolha o arquétipo e, se quiser, o **tipo** (ex.: Dragão → branco, azul, negro…), ou deixe o gerador sortear. A ficha sobe até 70–100% dos limites do NP escolhido.

## Como rodar

```
pip install -r requirements.txt
python app.py
```

A página abre sozinha em http://127.0.0.1:5000/ (gênero padrão: faroeste; `?genero=cyberpunk` abre direto no outro). Para parar, use Ctrl+C no terminal.

Testes:

```
python -m pytest
```

## Arquivos

O código segue o `ARCHITECTURES_GUIDE.md` (Feature-first com Blueprints): `core/` guarda o motor que mais de uma aba usa (regras, validação, catálogos, geração e exportação das fichas) e `features/<aba>/` guarda as rotas e o que só aquela aba usa.

| Caminho | O que faz |
|----|----|
| `app.py` | Cria o app Flask, registra as rotas e abre o navegador. |
| `core/web.py` | Dados dos gêneros carregados ao subir o servidor, `VERSAO` do programa (suba a cada entrega), tipos MIME e funções usadas por todas as rotas. |
| `core/caminhos.py` | Pastas do projeto (`RAIZ`, `dados/`, `static/`), para os módulos acharem os dados de onde estiverem. |
| `features/<aba>/rotas.py` | O Blueprint de cada aba: `pagina` (página inicial; campos do formulário em `opcoes.py`), `npcs` (`/api/gerar`, `/api/regerar`), `jogador` (`/api/jogador/...`), `fichas` (downloads da ficha: PDF, DOCX, companheiro e .zip), `escudo`, `materiais` (livros e planilhas), `bestiario`, `herois` e `viagem`. Toda chamada leva o `genero`; a regra fica nos outros módulos. |
| `core/geracao/generator.py` | NPCs: escolhe a ficha-base, sorteia módulos conforme o estilo, aplica e tenta de novo se a combinação não servir. |
| `core/geracao/player.py` | Monta fichas de personagem de jogador (equipamento em dinheiro ou em pontos, implantes). |
| `core/escalar.py` | Sobe a ficha passo a passo (+1 por vez) seguindo prioridades, sempre dentro dos limites do NP. |
| `core/validator.py` | Calcula valores, custos e limites do NP de uma ficha pronta e define o status. Não sorteia nada. |
| `core/rules.py` | Tabelas do livro básico: custos, perícias, limites do NP. |
| `core/poderes.py` | Transforma um poder do catálogo (Perfis de Poder) em poder da ficha: custo, ajustes, ataque. |
| `core/data_loader.py` | Lê e confere os JSON de cada gênero. Mostra todos os erros de uma vez. |
| `core/formatter.py` | Monta os textos do cartão e o bloco para copiar. |
| `core/export/pdf_export.py`, `core/export/docx_export.py` | Ficha editável em PDF e fichas em Word. |
| `core/referencia.py`, `core/export/referencia_pdf.py` | Referência do personagem: páginas no fim do PDF, do DOCX e do TXT que explicam o que cada vantagem, poder (magia, sinal, implante) e item da ficha faz, o teste do alvo, quanto custa subir uma graduação e os termos de regra citados (efeitos, modificadores, condições). |
| `features/materiais/livros.py` | Livros do Jogador e do Mestre em .docx (texto de `dados/livros/` + apêndice gerado dos dados). |
| `features/materiais/planilhas.py` | Planilhas de armas, itens e poderes em .xlsx, geradas dos dados. |
| `features/escudo/escudo.py`, `features/escudo/escudo_pdf.py`, `features/escudo/escudo_xlsx.py` | Aba **Escudo do Mestre**: tabelas de consulta por gênero (veja a seção própria). |
| `core/geracao/sanidade.py`, `core/export/sanidade_pdf.py` | Sanidade d100 do Chamado de Cthulhu e a 3ª página da ficha em PDF (Registro de Sanidade). |
| `features/viagem/viagem.py` | Aba **Rolagem de Eventos**: rola clima, se algo acontece, tipo de evento, evento, criatura e intensidade de um período de viagem. |
| `core/bestiario.py`, `features/bestiario/bestiario_pdf.py`, `features/bestiario/bestiario_docx.py` | Aba **Bestiário**: fichas prontas de `dados/bestiario/<gênero>/<categoria>/*.json`, com filtros (tipo, NP, papel, só possíveis chefes) e download em PDF ou DOCX. A quantidade gera várias cópias numeradas ("Carniçal 1, 2, 3"), cada uma com a sua linha de ferimentos; em PDF elas vêm num .zip. Cada criatura abre no NP padrão do arquivo; o campo NP da ficha a leva a outro NP (1 a 20) sem mexer no arquivo: cada NP a mais vale +1 em Força, Vigor, Agilidade, Destreza, Luta e Prontidão, nas defesas, nos ataques e nas graduações dos efeitos (`bestiario.no_np`), e os downloads saem nesse NP (`?np=12`). Criaturas com `"chefe": true` (ou papel com Chefe, Líder ou Solo) contam como possíveis chefes; fraquezas, maldições e restrições ficam em `complicacoes`, como nas fichas do livro básico. Formato das fichas, escolha do NP padrão e guia de conversão do D&D: [`dados/bestiario/README.md`](dados/bestiario/README.md). |
| `dados/comum/` | O que vale para todos os gêneros: `settings.json`, `styles.json`, `vantagens.json`, a ficha editável e o catálogo de poderes. |
| `dados/generos/<id>/` | Um gênero: `genero.json`, `archetypes.json`, `modules.json`, `equipment.json`, `names.json`, `player.json`, `complications.json` e, se tiver, `powers.json`. |
| `dados/viagem/<genero>.json` | Tabelas da Rolagem de Eventos de um gênero: `fantasia.json`, com a planilha de mesa ao lado (`fantasia.xlsx`, gerada por `ferramentas/gerar_planilha_viagem_witcher.py`), e `escola_de_magia.json` (gerado por `ferramentas/criar_escola_de_magia_viagem.py`; edite o script, não o JSON). Para um gênero novo ganhar rolagens, crie o arquivo dele com os mesmos campos; ele aparece sozinho no seletor de Categoria. |
| `dados/escudo/<gênero>.json` | Conteúdo do Escudo do Mestre. Cthulhu e Cyberpunk são gerados por `ferramentas/criar_*_escudo.py`; fantasia e faroeste são editados à mão. |
| `ferramentas/comparar_resultados.py` | Backup de resultados com sementes fixas (NPCs, PJs, bestiário, escudos, livros, planilhas, PDFs) e comparação entre dois backups: confere que mexer na organização do código não mudou nenhuma conta. Backups em `.snapshots/`, fora do git. |
| `ferramentas/` | Scripts de apoio: extração do Perfis de Poder, criação da base do cyberpunk, da fantasia e do Cthulhu, e os escudos (`escudo_mm.py` guarda as regras gerais do livro básico usadas por eles). |
| `templates/`, `static/` | A página. `templates/index.html` inclui um partial por aba (`templates/abas/`). O JS é global e carrega na ordem das tags do `index.html`: `static/js/core/` (utilitários, API, downloads e o cartão da ficha), `static/js/features/` (um arquivo por aba; a do jogador é a pasta `jogador/`) e `static/js/inicio.js` (liga tudo quando a página carrega). |
| `tests/` | Testes com sementes fixas. |

## Gêneros

Cada pasta em `dados/generos/` com um `genero.json` vira uma opção na página:

```json
{
  "id": "cyberpunk",
  "nome": "Cyberpunk",
  "descricao": "Texto do seletor.",
  "perfis_de_poder": ["Blindados", "Tecnológicos", "Sensoriais", "Elétricos", "Velozes", "Fortes"],
  "configuracoes": {
    "rotulo_poderes": "Implantes",
    "equipamento": "dinheiro",
    "moeda": "eb",
    "implantes_em_dinheiro": true,
    "prioridades_gerais": ["defesa:Esquiva", "pericia:Veículos"],
    "pericias_de_reserva": ["Percepção", "Tecnologia", "Veículos"]
  }
}
```

- `perfis_de_poder`: quais capítulos do Perfis de Poder o gênero pode usar. O faroeste usa `[]` (sem poderes).
- `configuracoes` sobrescreve `dados/comum/settings.json` só para esse gênero:
  - `rotulo_poderes`: o nome da seção de poderes na ficha ("Traços naturais", "Implantes"...).
  - `equipamento`: `dinheiro` (compra com o dinheiro inicial, regra de equipamento gratuito do Guia do Mestre) ou `pontos` (vantagem Equipamento, 5 pontos por graduação, livro básico cap. 7).
  - `moeda`: `$` (padrão), `eb` ou `po`. Moeda com letras vai depois do número ("2.550eb", "15 po").
  - `rotulo_arquetipo` e `rotulo_foco`: como a tela chama arquétipo e foco ("Classe" e "Subclasse" na fantasia).
  - `np_padrao_jogador`: o NP que a tela sugere (a fantasia começa no NP 5; dá para escolher do 2 ao 10).
- **NP mínimo da subclasse:** cada subclasse (e cada variante, como as escolas do bruxo) só pode ser criada a partir do menor NP em que todos os poderes essenciais dela cabem nos pontos que o sorteio reserva para poderes (35% do orçamento, `player.PERCENTUAL_DOS_PODERES`). Abaixo disso a tela desabilita o NP e o servidor recusa a ficha. Hoje: bruxo caçador de monstros e druida do Círculo da Lua no NP 4; mago de Ilusão, Adivinhação e Invocação, artífice ferreiro de batalha e netrunner olho da rede no NP 3. Para exigir mais, ponha `"np_minimo": 6` na classe, na subclasse ou na variante do `player.json`; vale o maior.
- **Nível da campanha** (opcional, no primeiro passo da ficha de jogador): trava o NP de todas as fichas e desabilita as classes, subclasses e variantes que só cabem num NP maior (elas continuam na lista, com "a partir do NP X"). Em branco, tudo fica liberado, as opções acima do NP mostram o aviso do mínimo e o passo só avança com um NP em que a subclasse cabe. O nível fica lembrado no navegador, por gênero, e `?np=5` no endereço já abre nele (para o mestre mandar o link à mesa).
  - `itens_basicos`: itens que todo PJ leva (comida, no faroeste e na fantasia).
  - `implantes_em_dinheiro`: os implantes custam também o preço do cyberware, além dos PP.
  - `prioridades_gerais` e `pericias_de_reserva`: o que o gerador sobe quando as prioridades do arquétipo acabam.

Se um gênero tiver erro nos dados, os outros continuam funcionando e a página lista os erros.

### Faroeste

Sem poderes. Equipamento em dólares, com as condições financeiras do Guia do Mestre. 7 arquétipos de jogador e os NPCs do Oeste (pistoleiros, xerifes, capangas, cavalos...).

- **Carga e montaria:** com cavalo ou mula, a sela, os alforjes e o coldre de rifle vão no animal; se a carga ainda passar de leve, os itens mais pesados que não se usam no corpo (rações, ferramentas, bebida) também vão (`validator.py`). Armas, munição, roupas e chapéus ficam com o personagem.
- **Força mínima:** os PJs começam com Força 1 (`"forca_minima": 1` em `configuracoes` do `genero.json`); o Jogador de Pôquer e o Médico de Fronteira têm `"forca_minima": 0` no `player.json`. Se a Força 1 estourar um limite do NP ou o orçamento, ela fica em 0.

### Chamado de Cthulhu (anos 1920)

Investigadores comuns contra o horror cósmico. Tudo é gerado por `ferramentas/criar_cthulhu_base.py` (edite o script, não os JSON).

- **Jogador:** 15 ocupações do CoC 7ª edição (rótulo "Ocupação"), cada uma com 2 a 4 especialidades. NP 1 a 5, padrão 3. Equipamento em dólares dos anos 20; seis condições financeiras do Nível de Crédito (Pobretão $20 a Ricaço $50.000).
- **Sanidade d100** (`core/geracao/sanidade.py`): SAN inicial = 45 + 5 × Vontade; máxima = 99 − 5 × graduação em `Especialidade: Mythos de Cthulhu`. A ficha mostra a Sanidade, e o PDF ganha uma 3ª página com o Registro de Sanidade.
- **NPCs:** cultista e policial de ronda; o **Bestiário** traz cultistas e aberrações do Mythos com a perda de SAN.
- **Livros:** possui **Livro do Jogador** (`dados/livros/cthulhu_jogador.md`) e **Livro do Mestre** (`dados/livros/cthulhu_mestre.md`). A preparação está em `dados/generos/cthulhu/PREPARACAO_LIVROS.md`.

### Escola de Magia (inspirado em Harry Potter)

Aventuras estudantis e mistérios no mundo bruxo com o Mapa de Relacionamentos de *Mecha & Mangá* (pp. 122–124). Tudo é gerado por `ferramentas/criar_escola_de_magia_base.py` e `ferramentas/criar_escola_de_magia_escudo.py` (edite os scripts, não os JSON).

- **Jogador** (`player.json`): 4 Casas de 2 PP (*Grifinória*, *Corvinal*, *Lufa-Lufa*, *Sonserina*) + *Sem Casa (Adulto/Visitante)* (0 PP) — com quiz opcional de 10 perguntas do **Chapéu Seletor** —, combináveis livremente com 2 perfis: **Estudante** (NP 2 a 6; *Duelista*, *Estudioso*, *Encrenqueiro / Explorador*, *Herbologista / Curandeiro* e *Jogador de Quadribol*) e **Bruxo formado** (NP 7 a 10; *Auror*, *Curandeiro*, *Professor / Pesquisador*, *Inominável*, *Jogador de Quadribol Profissional* e *Comerciante / Alquimista do Beco*), além de personalização opcional de **Varinha** e **Posição de Quadribol** (`0 PP`) e os 4 pets escolares com ficha própria (**Coruja**, **Gato**, **Rato** e **Sapo**).
- **Feitiços e Arranjo da Varinha** (`powers.json`): 93 feitiços e dons (85 magias no Arranjo `"Varinha"` com falha *Removível* `-1 PP`, incluindo Maldições Imperdoáveis e *Fogo Maldito* restritos a NPCs via `so_npc: true`, mais `Aparatação` e 8 dons de nascença fora do arranjo). No arranjo, o feitiço principal paga o custo cheio e cada feitiço adicional custa **1 PP** (o jogador ganha **1 PP por missão** na escola).
- **Equipamento, poções, vassouras e planilhas** (`equipment.json`, `alquimia.json`, `pocoes.xlsx`): preços em Galeões (`G`) com comércio por loja do Beco Diagonal / Hogsmeade (*Olivaras*, *Boticário*, *Madame Malkin*, *Floreios e Borrões*, *Artigos de Qualidade para Quadribol*, *Gemialidades e Logros*, *Dedosdemel / Três Vassouras*), incluindo 10 vassouras (3 faixas básicas + 7 modelos clássicos até a *Firebolt*). Baixáveis pelo site em 4 planilhas `.xlsx` (`armas_escola_de_magia.xlsx`, `itens_escola_de_magia.xlsx`, `poderes_escola_de_magia.xlsx` e `pocoes_escola_de_magia.xlsx`).
- **NPCs, Livros e Escudo do Mestre:** 4 arquétipos de NPC (*Estudante Rival*, *Monitor Escolar*, *Bruxo das Trevas* e *Auror do Ministério*), **Livro do Jogador** (`dados/livros/escola_de_magia_jogador.md`), **Livro do Mestre** (`dados/livros/escola_de_magia_mestre.md`), **Livro das Magias e Dons** (`dados/livros/escola_de_magia_magias.md`) e **Escudo do Mestre** de 8 abas com letalidade padrão Heroica e abas dedicadas a **Magia e Varinha**, **Mapa de Relacionamentos** e **Quadribol** (*Quadribol Através dos Séculos*).

### Star Wars (Era da Rebelião)

Convertido do *Star Wars Roleplaying Game: Edição Saga* (d20). O livro foi extraído sem conversão para `dados/generos/star_wars/fonte/saga/` (um JSON por capítulo), e `ferramentas/criar_star_wars_base.py` faz a conversão [Casa] para M&M 3e (edite o script, não os JSON). As decisões estão em `dados/generos/star_wars/PREPARACAO_GENERO.md`.

- **Jogador** (`player.json`): as 17 espécies do Saga mais o **Dróide** jogável. O Wookiee é Grande e o Ewok é Pequeno. As 5 classes heróicas (*Jedi*, *Nobre*, *Vigarista*, *Batedor*, *Soldado*) e o *Caçador de recompensas*, cada uma com 4 especializações tiradas das árvores de aptidões do Saga. Dinheiro em créditos (`cr`).
- **A Força** (`powers.json`): os poderes do Saga num arranjo "A Força". O poder mais caro paga o custo cheio e cada outro custa 1 PP. *Sentir o perigo* e *Sentir a Força* ficam fora do arranjo. Os poderes do Lado Sombrio (*Relâmpago da Força*, *Aperto da Força*, *Fúria Sombria*) são só de NPCs.
- **Equipamento:** armas, armaduras e itens do Saga com os preços em créditos. O Dano segue a média dos dados (3d6 → 4, 3d8 → 5, 3d10 → 6, 3d12 → 7). O sabre de luz do Jedi vem do Mestre e é pago só em parte. Speeders entram como veículos.
- **Naves** (`naves.json`, gerado por `ferramentas/criar_star_wars_naves.py`): os 18 veículos e naves do Saga convertidos para fichas de veículo do livro básico, mais as regras de combate de naves do *Mecha & Mangá* com os nomes da 3e.
- **NPCs:** stormtrooper, oficial imperial, soldado rebelde, capanga do submundo, caçador de recompensas e agente do lado sombrio, mais 6 módulos.
- **Escudo do Mestre** (`dados/escudo/star_wars.json`, gerado por `ferramentas/criar_star_wars_escudo.py`): 8 abas, letalidade padrão Equilibrada. Inclui as tabelas de armas e de naves, lidas do `equipment.json` e do `naves.json`, e a aba **A Força e o Lado Sombrio**, com os poderes, a Pontuação do Lado Sombrio do Saga (limite 10 + 2 × Prontidão), as transgressões e a penitência. A aba Galáxia traz os objetos restritos e os serviços do Saga.
- **Ainda não tem:** bestiário (dróides como Construto). Viagem espacial, comércio, planilhas e Livros do Jogador e do Mestre já estão implementados (veja `doc/PENDENCIAS.md`).

### Ben 10: Encanadores

Convertido do playtest gratuito do *Ben 10 Beyond RPG* (`referencias/b10/`, fora do git) por `ferramentas/criar_ben10_base.py` (edite o script, não os JSON). Toda a conversão é [Casa]; as decisões estão em `dados/generos/ben10/PREPARACAO_GENERO.md`.

- **Tiers viram NP:** D 6, C 8, B 10, A 12, S 14.
- **Espécies** (`player.json`): as 7 do playtest (Auguraviano, Galvan, Humano, Kineceleran, Necrofriggiano, Pyronite, Tetramand) e 7 da série [Casa]. Os Usos Criativos são poderes raciais; as Aptidões Evolutivas são poderes compráveis **da espécie** (`implantes` na raça, somados aos da classe); a Complicação da espécie entra na ficha.
- **Arquétipos:** Brigão, Fora da Lei, Prodígio, Protetor e Tecnocérebro, com a Falha como complicação fixa e as Habilidades de Arquétipo como estilos; mais o **Portador do Omnitrix** [Casa]: um Dispositivo Removível com Morfar e Metamorfo, em que cada forma alienígena é uma ficha fixa da espécie, de NP próprio, limitada pelo modelo do relógio e paga com metade do NP dela em PP (`core/geracao/player/formas.py`).
- **Equipamento** do arsenal dos Encanadores, pago com a vantagem Equipamento. **Ameaças:** Capanga, Brutamontes, General e Caçador de recompensas.
- **Livro do Mestre** (`dados/livros/ben10_mestre.md`) com as regras de mesa [Casa]: Tensão → CD, Cenas de Resgate, Pontos de Vilão e Dado Omni.
- **Ainda não tem:** escudo, bestiário e Livro do Jogador. Tudo está em validação (veja `doc/PENDENCIAS.md`).

### Cyberpunk

- **NPCs** (`archetypes.json`): fichas-base dos coadjuvantes do livro básico adaptadas: gangue (Bandido; líder), segurança corporativa (Policial; Policial de Elite), mercenário (Soldado), netrunner (Cientista adaptado), atravessador (Informante; Senhor do Crime) e agente (Agente do Governo).
- **Módulos** (`modules.json`): implantes (blindagem, braço cibernético, olhos, reflexos, interface neural, braço-canhão a partir do NP 5, taser, camuflagem óptica, netrunner veterano), perícias (atirador, brutamontes, infiltrador, piloto, médico de rua, negociador) e o modelo **Ciborgue**, convertido do Mecha & Mangá (2ª edição) pelo guia de conversão.
- **Jogador** (`player.json`): os 10 Papéis do Cyberpunk RED (Rockerboy, Solo, Netrunner, Tech, Medtech, Media, Exec, Policial/Lawman, Fixer e Nômade), cada um com 3 focos. Os itens essenciais são o kit inicial do Papel no RED (p. 98 e 103).
- **Dinheiro inicial** (eurobucks): Hotel-cápsula 800eb (+1 PP), Contêiner 2.550eb (padrão: o Pacote Completo do RED, p. 104), Quitinete 7.500eb (1 PP), Apartamento 25.000eb (2 PP), Conapt de luxo 100.000eb (4 PP), Cobertura 500.000eb (6 PP). É a mesma escada de Riqueza/Benefício do faroeste; os nomes são da moradia típica de cada faixa no RED.
- **Armaduras** custam o conjunto corpo + cabeça (no RED são duas peças). A flak (Proteção 5 contra balísticos) é um item à parte; a "armadura militar" (Proteção 3) é a do Soldado do livro básico.
- **O Nômade** recebe a moto do clã, emprestada, por 0eb (Habilidade de Papel Moto do RED).
- **Guia do mestre:** `dados/livros/cyberpunk_mestre.md` (o Livro do Mestre, baixável pelo site) traz as regras do gênero e a conversão dos preços.
- **Equipamento** (`equipment.json`): estatísticas de M&M (livro básico, cap. 7) com o preço do RED (`preco`, `categoria_de_preco`, `fonte_preco`). Itens sem equivalente no RED (armas de energia, metralhadora, explosivo plástico, GPS...) têm o preço típico da categoria e `preco_estimado: true`; a tela marca "(estimado)". Os coletes à prova de balas valem só contra ataques balísticos (veja abaixo). NPCs continuam pagando o equipamento com a vantagem Equipamento, como as fichas do livro.
- **Implantes** (`powers.json`): 21 poderes do Perfis de Poder com nome de implante. Custam os PP do livro (por isso as fichas com implantes ficam com status "Custos calculados") **e** o preço do cyberware equivalente no RED (ex.: Reflexos turbinados = Link Neural + Sandevistan = 1.000eb). O cyberware entra no contador de dinheiro; se passar, vale a mesma regra do faroeste (subir a Riqueza com PP ou ficar devendo, de preferência a um ripperdoc).
- Os preços são aplicados por `ferramentas/precos_cyberpunk_red.py`; edite a tabela lá e rode de novo.

### Fantasia medieval

Classes, subclasses e raças do Livro do Jogador de D&D 5e, convertidas para M&M 3e. Tudo é gerado por `ferramentas/criar_fantasia_base.py` (rode de novo depois de mudar a tabela lá; ele recria os arquivos, exceto `archetypes.json` e `modules.json`).

- **Jogador** (`player.json`): as 13 classes (Guerreiro, Bárbaro, Ladino, Mago, Feiticeiro, Bruxo, Clérigo, Paladino, Patrulheiro, Druida, Monge, Bardo e Artífice), com 118 subclasses como focos: estilos de luta (Cavaleiro, Arqueiro de elite, Gladiador, Espadachim…), escolas de magia (Evocação, Ilusão, Abjuração, Necromancia, Adivinhação, Encantamento, Transmutação, **Mago rúnico**, Lâmina cantante), linhagens, pactos (incluindo o **Caçador de monstros**, um bruxo no estilo de The Witcher), domínios, juramentos, círculos, caminhos e colégios.
- **Subclasse que troca a classe** (`substitui` no foco): o foco pode substituir campos inteiros da classe (`conceito`, `vantagens_essenciais`, `vantagens_opcionais`, `prioridades`, `armas`, `itens`, `implantes`, `sugestoes`, `habilidades_de_reserva`). O Caçador de monstros segue a ficha de referência `referencias/dd/The witcher.docx` (Gaelen de Venger): não fez pacto, então os Sinais são padrão (Igni em cone como efeito principal; Quen, Aard e Axii como efeitos alternativos; Yrden opcional), tem as mutações (Sentidos 5 e Imunidade 2), uma perícia única *Especialidade: Bruxo* (magia, alquimia, ervas e saber sobre monstros), compra o **Kit de bruxo** e a sobra do orçamento não vai para Presença.
- **Variantes de subclasse** (`variantes` no foco, com `rotulo_variante`): uma terceira escolha, aplicada por cima do foco. Cada variante põe as `prioridades`, `vantagens`, `armas`, `itens` e `implantes` dela na frente dos do foco, pode trocar campos da classe com `substitui` e traz `complicacoes` sugeridas (uma delas entra no Sortear). Sem escolha, o gerador sorteia uma. O Caçador de monstros tem as 8 **escolas** de The Witcher (Lobo, Gato, Grifo, Víbora, Urso, Manticora, Lince e Garça); a Víbora troca as espadas por adagas longas (**Kit de bruxo da Víbora**) e o Urso usa cota de malha (**Kit de bruxo do Urso**).
- **Complicação fixa** (`"fixa": true` numa complicação sugerida): entra sempre, inclusive no botão Sortear. O caçador de monstros é sempre um mutante odiado e temido pela aparência (Preconceito).
- **Falhas de subclasse** (`falhas` no foco): barateiam um arranjo inteiro, como a Ativação do livro básico (cap. 6). O Mago rúnico só conjura desenhando as runas (Ativação, ação padrão: –2 PP no arranjo de Magia arcana); a falha aparece na ficha e entra no contador da tela. Só vale se o personagem tiver alguma magia daquele arranjo.
- **Raças** (`racas` no `player.json`): Humano, Anão, Elfo, Halfling, Draconato, Gnomo, Meio-elfo, Meio-orc e Tiefling. Cada raça tem ajustes de habilidade, vantagens, perícias e poderes raciais, e **tudo custa PP do orçamento** (o humano não tem traços: os pontos ficam livres). O nome sorteado segue a raça (`nomes`). Um gênero sem `racas` não mostra o passo.
- **Magias** (`powers.json`): 80 magias e dons de classe e 7 traços raciais, todos apontando para o catálogo. As magias de cada tradição (arcana, divina, da natureza, de pacto, bárdica) formam um **Arranjo**; as de ataque usam a perícia única *Combate à Distância: Magia*, como os "Feitiços" do Cultista Arcano do Guia do Mestre.
- **Equipamento** (`equipment.json`): preço e peso do Livro do Jogador em peças de ouro (1 pp = 0,1 po; 1 pc = 0,01 po). As **armas** seguem o *Gadget Guide: Archaic Weapons*: Dano pelo dado do D&D (d4 → 1, d6 → 2, d8 → 3, d10/d12/2d6 → 4), o tipo de dano como `descritor` (corte, perfuração, esmagamento, prata...) e as `qualidades` da família no guia (Perigosa, Alcance, Quebrar, Esmagar, Desarmar, Derrubar, Agarrar, Enredar, Dupla; glossário em `rules.QUALIDADES_DE_ARMA`), só onde o D&D concorda. O crítico sai da Perigosa e o custo em PP é calculado pelo guia (`custo_da_arma` no script). Armaduras pela escada do *Manual dos Mecanismos Lite*. **Escudos** dão +1/+2/+3 em Esquiva e Aparar (`defesas_ativas`); se o escudo ou a armadura estourar o limite do NP, sai da ficha e o dinheiro volta.
- **NPCs** (`archetypes.json`, `modules.json`): bestiário do Guia do Mestre (bandido, guarda, soldado, cultista, assassino, esqueleto, zumbi, lobo, urso, cavalo, demônio, fada, gárgula, árvore animada, dragão) e os **goblinoides** (goblin, hobgoblin e bugbear), com 24 tipos, a maioria convertida do *Goblestiário* (D&D 5e) pelo gerador e marcada como ilustrativa. Na tela, cada tipo é escolhível no campo Tipo.
- **Kits** (`"kit"` num item do `equipment.json`): um pacote com preço próprio. Na ficha entram o kit e cada item de dentro, com as estatísticas deles (as espadas atacam, a armadura protege). Cada entrada é um id ou `{"id": ..., "quantidade": n}`. O **Kit de bruxo** (120 po) traz espada de prata, espada de aço, armadura de couro +2, 3 elixires, 2 óleos, kit de herbalismo e bolsa de componentes; avulsos, somariam 465 po (espada de prata = espada longa + 100 po de prateamento, como no Livro do Jogador; elixir = preço da poção de cura; o óleo não tem equivalente no D&D e tem preço estimado). Se um item de dentro do kit estourar o NP, ele sai da ficha sem reembolso.
- **Dinheiro inicial**: Camponês 30 po (+1 PP), Aventureiro 150 po (padrão: dá para o kit inicial das classes, como a cota de malha do guerreiro), Burguês 400 po (1 PP), Mercador próspero 1.600 po (2 PP), Nobre menor 6.000 po (4 PP), Grande nobre 30.000 po (6 PP).

### Arranjos e magias que acompanham o NP

- **Arranjo** (livro básico, cap. 6, Efeitos Alternativos): poderes com o mesmo `"arranjo"` são usados um de cada vez. O mais caro é o efeito principal e paga o custo cheio; cada outro custa 1 PP. A ficha mostra "Arranjo Magia arcana: efeito principal" e "efeito alternativo (1 PP)", e o contador da tela faz a mesma conta. Fichas escritas à mão também podem usar `"arranjo"` (é assim que o Cultista Arcano fecha os 15 PP de poderes do livro).
- **`graduacao_np`**: a graduação do poder é o NP do personagem mais esse ajuste (mínimo 1). O Raio de fogo (`0`) é Dano 5 no NP 5 e Dano 8 no NP 8; a Armadura arcana (`-3`) é Proteção 2 no NP 5. Custo e graduação mudam na tela quando o NP muda.
- **`estatistica`** reescreve a linha do catálogo com o descritor do gênero ("Dano à Distância, Multiataque (força)" no lugar de "(Laser)"), e **`pericia`** troca a perícia do ataque.
- **`so_racial`**: o poder só vem com a raça; não aparece na lista de magias.

## Catálogo de poderes

`dados/comum/poderes/perfis_de_poder.json` tem 940 poderes extraídos do *Perfis de Poder* (`ferramentas/extrair_perfis.py`), cada um com perfil, categoria, estatística, custo do livro e o efeito-base interpretado (alcance, área, defesa). 81 entradas estão marcadas `conferir` (custo ou efeito que o extrator não entendeu) e não entram nas buscas.

Um gênero usa os poderes de duas formas:

- **Direto do catálogo**, numa ficha ou módulo: `{"catalogo": "blindados__armadura", "graduacao": 2}`.
- **Pelo `powers.json` do gênero**, que dá nome e descrição a um poder do catálogo (`"Blindagem subdérmica"`): `{"do_genero": "blindagem_subdermica"}`. Quando o livro dá dois preços (Defesa Rápida: 1 PP por graduação de uma defesa, 2 PP pelas duas), a entrada traz `custo_por_graduacao`.

O programa entende os efeitos que mudam habilidades e defesas (Força Aumentada, Esquiva/Aparar/Vontade Aumentada, Proteção) e os efeitos de ataque (Dano, Aflição, Enfraquecer, Pasmar, Armadilha, Nulificar), corpo a corpo, à distância, em área ou de percepção. Ataques de poder entram na checagem de limites do NP como qualquer arma.

## Livros do Jogador e do Mestre

Cada gênero tem um **Livro do Jogador** e um **Livro do Mestre** para baixar em .docx: botões no passo "Gênero" e links no rodapé. O texto fica em `dados/livros/<gênero>_<jogador|mestre>.md` (Markdown: títulos, listas, tabelas, citações, **negrito**, *itálico*). Ao baixar, `features/materiais/livros.py` converte o texto e acrescenta um **apêndice montado dos dados** (classes e focos, raças, poderes, equipamento com preços, condição financeira, complicações e, no livro do mestre, os NPCs e seus tipos). Assim, mudar um JSON já muda o livro; só o texto corrido é editado à mão. O livro montado fica em memória até o .md mudar (montar leva alguns segundos).

A fantasia tem ainda o **Livro das Classes e Subclasses** (`dados/livros/fantasia_classes.md`): uma explicação de como joga cada uma das 13 classes, 118 subclasses e 8 escolas do caçador de monstros. O texto tem marcadores como `{{classe:barbaro}}`, `{{subclasse:barbaro:totemico}}` e `{{escola:bruxo:cacador_monstros:lobo}}`, que viram o bloco "Na ficha" (habilidades, perícias, vantagens, magias e itens) montado dos dados na hora do download. O teste `test_livro_das_classes_explica_todas_as_classes_e_subclasses` falha se uma subclasse nova do gerador ficar sem texto.

## Escudo do Mestre

A aba **Escudo do Mestre** mostra as tabelas de mesa do gênero (testes, combate, condições, perigos, objetos e as do gênero, como Sanidade no Cthulhu e NET no cyberpunk), com botões para imprimir e baixar em PDF (uma página por aba) e em planilha. Existe para fantasia, faroeste, Cthulhu, cyberpunk, Escola de Magia e Star Wars; um gênero ganha a aba quando tem `dados/escudo/<gênero>.json`.

- **Letalidade:** um seletor na aba escolhe **Heroica** (livro básico: o 4º grau só incapacita), **Equilibrada** [Casa] (tiros deixam o –1 de ferido até a cura, mas só morre quem já está caído e é atingido de novo) ou **Mortal** (dano letal do Guia do Mestre: o 4º grau deixa moribundo). Mudam as tabelas de Dano, Aflição (o 4º grau [Casa] só no Mortal) e Moribundo e recuperação; a ficha não muda. A escolha vale para o PDF e a planilha (`/escudo/<gênero>.pdf?letalidade=heroica`). Padrão: Mortal no faroeste, Equilibrada nos outros (`"letalidade"` no JSON do escudo, com o que muda por gênero: quais ataques são letais, velocidade de cura, lesões críticas).
- Blocos `{"tipo": "gerado"}` (queda, tempo de viagem, montarias, carga e a Tabela de Medidas) são calculados por `features/escudo/escudo.py` a partir dos dados, para baterem com o gerador.
- As regras gerais (ações, manobras, condições, dano, Aflição, pontos heroicos, Tratamento) vêm de `ferramentas/escudo_mm.py`, conferido com o livro básico. O teste `test_regras_gerais_seguem_o_livro_basico` falha se voltar um termo de outro sistema.

## Planilhas

Ao lado dos livros ficam as planilhas (.xlsx) do gênero. As da fantasia (**Armas**, **Itens** e **Poderes**) são montadas na hora a partir dos JSON por `features/materiais/planilhas.py`, como o apêndice dos livros: a de poderes traz todas as magias, dons, Sinais, mutações e traços raciais, com estatística, arranjo, quem usa (classe, subclasse, escola ou raça) e o custo em cada NP. As do faroeste (**Armas** e **Itens**) também saem dos dados, com preço em dólar, classe, tiros, munição e distância das armas de fogo, e as folhas de referência das classes do *Manual dos Mecanismos*. Nos dois gêneros, a folha "Por comércio" agrupa tudo pela loja que vende (Armeiro, Armazém geral, Saloon, Ferreiro, Taberna…). Para um gênero passar a ter planilhas geradas, basta incluí-lo em `planilhas.GERADAS`.

## Heróis conhecidos

O gênero **Heróis conhecidos** (`dados/generos/herois/`) é um **catálogo** só para consulta e download de PDF editável (664 perfis no total): o `genero.json` tem `"tipo": "catalogo"`, então `data_loader.generos_disponiveis()` o deixa de fora e `catalogos_disponiveis()` o lista. Ele aparece na escolha de gênero e abre a página `templates/herois.html`, com a aba **Heróis conhecidos**: escolha a editora/universo, busque por nome, nome em português ou poder (sem diferença de acentos) e veja a ficha na tela.

- `marvel/`: 116 perfis do *Marvel Files* (M&M 2ª edição) convertidos para a 3ª edição, com custos fechados, vantagens/perícias em português e notas de conversão (veja o `README.md` da pasta).
- `dc/volume1/` e `dc/volume2/`: 536 fichas publicadas em *DC Adventures: Heroes and Villains* (3ª edição); `traducoes/dc/` traz 532 traduções em português (8 conferidas manualmente com o livro e 524 adaptadas via `ferramentas/traduzir_dc.py`), enquanto 4 perfis permanecem em inglês para testar o fallback bruto.
- `invencivel/` e `outros/`: 11 perfis de *Invencível* e 1 de *Outros* (*Kratos*), importados de `dados/livros/invencivel.md` por `ferramentas/importar_invencivel.py`.
- `features/herois/herois.py` põe os formatos num padrão comum para a tela e `features/herois/herois_pdf.py` gera a ficha em PDF editável. Os PDFs de origem da Marvel e DC ficam fora do git.
- Rotas: `/api/herois` (lista), `/api/herois/<id>` (ficha) e `/herois/<id>.pdf`.

## Peso, massa e Velocidade

`dados/comum/medidas.json` é a **Tabela de Medidas** do livro básico (graduações –5 a 30 de massa, tempo, distância e volume); `core/medidas.py` converte peso em graduação de massa (a menor graduação que alcança o valor; abaixo de –5, cada graduação divide a anterior pela metade) e Velocidade em km/h (Distância = Tempo + Velocidade, com uma hora = tempo 9). Na fantasia, cada item tem `peso` em kg, do Livro do Jogador (D&D 5e); `0` é o que o livro não pesa ("desprezível", sem graduação) e `peso_estimado` marca os que não estão no livro. Kits pesam a soma do conteúdo. Montarias têm `velocidade` (Guia do Mestre: Cavalo 4, Animal de rebanho 3) e `carga` em kg; veículos têm `peso` e `velocidade`. Os pesos ficam em `PESOS` no `ferramentas/criar_fantasia_base.py`, que avisa se algum item ficar sem peso.

## Downloads

Cada cartão tem três formatos:

- **Baixar PDF (ficha editável)** (botão em destaque): preenche a ficha de personagem editável de M&M. O PDF continua editável, e os números seguem as fórmulas do próprio formulário.
- **Baixar DOCX:** a ficha em Word, com tabelas (habilidades, defesas, ataques, perícias), vantagens, poderes, equipamento, custos, descrição, tática e validação.
- **Baixar TXT:** o mesmo bloco de texto do botão "Copiar texto".

**Baixar todas as fichas (.zip)** traz `docx/` e `pdf/` com uma ficha por NPC, mais `todas_as_fichas.docx` (uma ficha por página) e `todas_as_fichas.txt`. **Baixar JSON** traz os dados completos do grupo.

O modelo usado é `dados/comum/ficha_editavel.pdf` (campo `ficha_pdf` em `settings.json`). Se o arquivo não existir, a página mostra só o download em texto. Na cópia gerada, o programa limpa os campos que vieram preenchidos no modelo e corrige a fórmula do total do 2º Combate à Distância, que somava o nome da especialização.

Ajustes da ficha:
- **Especialidade: Cavalgar** usa Agilidade, mas a ficha soma Intelecto nas Especialidades. A diferença vai na coluna "Outros", e o total fica certo.
- Ataques além de 4, perícias especializadas além das linhas disponíveis e vantagens além de 11 vão para Notas & Condições ou para a última linha.

## Como o NP é usado

| | Ficha de jogador | Ficha de NPC |
|----|----|----|
| Pontos | Exatamente 15 × NP (+1 se a Riqueza for baixa). | Sem orçamento; o custo é só informativo, como o livro trata PdMs. |
| Como sobe | Gasta os pontos por prioridade (foco → perícias das armas que carrega → arquétipo → gerais) até fechar o total. | Depois dos módulos, sobe por prioridade até a ficha chegar a uma fração sorteada (70–100%) dos tetos do NP. |
| Limites | Todos os limites do NP; Sorte até metade do NP. | Iguais. |

Tetos que o gerador respeita ao subir vantagens: Crítico Aprimorado 4 e Sorte até metade do NP (livro); Iniciativa Aprimorada até NP ÷ 3 (escolha do gerador, porque o livro não limita a iniciativa). Habilidades até 7, o ápice humano da tabela do livro.

**Proteção:** bônus de armadura não se somam a outros bônus de Proteção; vale o maior (livro básico, cap. 7). Coletes à prova de balas ("Res 6/2" no livro) são Proteção limitada a ataques balísticos: contam para Esquiva + Resistência, mas não para Aparar + Resistência, e a ficha mostra as duas Resistências.

As prioridades ficam nos dados: `prioridades` em cada arquétipo (`archetypes.json` e `player.json`) e `prioridades_gerais` (em `settings.json` ou no `genero.json`), no formato `"tipo:nome"`, por exemplo `"pericia:Tratamento"`, `"habilidade:Des"`, `"defesa:Esquiva"` ou `"vantagem:Ataque à Distância"`. Os módulos de NPC usam como prioridade o que eles acrescentam, a menos que tenham uma lista `prioridades` própria.

## Ficha de jogador

`player.json` (em cada gênero) tem as opções de riqueza e os arquétipos. Cada arquétipo traz conceito, vantagens essenciais e opcionais, prioridades, equipamento inicial, sugestões de complicações e focos (cada foco com vantagens, prioridades, equipamento e implantes extras). Em gêneros com `powers.json`, o arquétipo também tem `implantes.essenciais` e `implantes.opcionais`. `complications.json` traz as motivações e complicações.

Vantagens, equipamento e implantes têm dois modos na tela:

| | Sortear de acordo com o arquétipo | Escolher |
|----|----|----|
| **Vantagens** | Essenciais do arquétipo e do foco, mais 0 a 2 opcionais do arquétipo. | O jogador marca as vantagens (as do arquétipo já vêm marcadas). O gerador só sobe graduações das marcadas. |
| **Armas e itens** | 1 arma principal (ou a do foco), talvez 1 secundária, a munição certa de cada arma de fogo, os itens básicos do gênero (comida, no faroeste), os itens essenciais e 1 a 3 opcionais. Armas que não cabem no NP nem entram no sorteio. (Num gênero com equipamento em pontos, no máximo ~1/6 do orçamento vai para Equipamento.) | O jogador marca o que quer, com as sugestões do arquétipo no topo e um contador de dinheiro (dólares ou eurobucks; pontos de equipamento nos gêneros em pontos). Arma que não cabe no NP fica de fora. Comida, munição e bebida têm um campo de quantidade (1 a 99 pacotes; o preço é multiplicado e a ficha mostra "×3"). |
| **Implantes** (cyberpunk) | Essenciais do arquétipo e do foco, mais 0 a 2 opcionais, até ~35% do orçamento em PP e só o que o dinheiro que sobrou dos itens paga. | O jogador marca os implantes, cada um com o custo em PP e em eurobucks; o preço entra no contador de dinheiro. |

`itens_basicos` (em `configuracoes` do `genero.json`) lista os itens que todo PJ do gênero leva: entram no sorteio e já vêm marcados no modo Escolher. No faroeste, são as rações de viagem; no cyberpunk, a comida já está no custo de vida da condição financeira.

Implantes que passariam de algum limite do NP ficam de fora, e a ficha anota quais e por quê ("Ficou de fora"). Se as escolhas (vantagens + Equipamento + implantes) já passarem do orçamento, o contador fica amarelo e o servidor recusa com uma mensagem clara.

**Como o resto do orçamento é distribuído:** depois das escolhas, o gerador sobe a ficha +1 por vez (perícias do foco e da classe, perícias de ataque, prioridades do arquétipo e do gênero, vantagens opcionais) até gastar o orçamento exato. Para a ficha ficar parecida com os arquétipos do livro básico (que gastam, sem contar poderes, ~48% em habilidades e ~20% em perícias):
- **Perícias levam no máximo 30%** dos PP sem poderes enquanto houver outra coisa para subir (perícia é o passo mais barato; sem esse teto, a sobra ia toda para elas).
- **Perícias fora da especialidade** (as das prioridades gerais e de reserva que não estão na classe, como Atletismo num mago) param em metade do NP (mínimo 2).
- **A sobra vai para as habilidades** (Vigor, Agilidade, Prontidão, Destreza, Luta, Intelecto, Presença e, por último, Força) antes das perícias de reserva.
- **Quem ataca com poderes treina a perícia do poder**, não a da arma que carrega (o mago treina a magia, não o bordão).
- **Compra automática:** primeiro a arma principal, depois os itens essenciais (armadura), e só então as outras armas.

`tests/test_distribuicao.py` confere essas faixas nos três gêneros.

**Passar do dinheiro (modo Escolher):** o contador avisa (em amarelo) quanto passou e oferece duas saídas:
- **Pagar com pontos** (padrão): sobe para a condição financeira mais barata que cobre a compra, comprando Benefício (Riqueza). Esses PP saem do orçamento. A condição nunca desce, e um Trabalhador que sobe perde o PP extra que a Riqueza baixa dava.
- **Ficar devendo:** a ficha sai com a dívida anotada no dinheiro, para resolver na história.

Condições financeiras do faroeste: Trabalhador ($75, +1 PP), Classe média ($250), Em ascensão ($750, 1 PP), Próspero ($2.500, 2 PP), Rico ($10.000, 4 PP), Muito rico ($50.000, 6 PP). As do cyberpunk estão na seção do gênero. Num gênero com equipamento em pontos, o campo some.

**Teto do NP:** perícias, ataques e defesas podem chegar ao máximo do NP, mas é raro. A chance de escolher algo cai muito conforme ele se aproxima do teto, e o passo que o leva exatamente ao teto só é aceito com 1% de chance, ou quando não sobra outra opção.

## Como o gerador decide (NPCs)

**Tipo:** os módulos com `papel` "principal" ou "ambos" de um arquétipo aparecem no campo Tipo da tela (só os que aceitam o NP escolhido). Com um tipo escolhido, todos os NPCs do grupo têm esse módulo principal; o extra, a ficha e o nome continuam variando. Sem tipo, vale o sorteio de sempre.


1. **Ficha-base:** cada arquétipo tem faixas de NP com fichas reais dos livros. O gerador usa a de maior NP que cabe no NP escolhido. NPs abaixo da menor faixa não aparecem.
2. **Módulos candidatos:** os do arquétipo cujo `requisitos.np_min`/`np_max` aceitam o NP.
3. **Sorteio pelo estilo:**
   - `uniforme` (Aleatório): todos os módulos com o mesmo peso.
   - `preferencia` (Combate, Utilidade): módulos que listam o estilo pesam `peso_preferido` vezes mais.
   - `tematico`: só módulos temáticos, sem módulo extra, sem repetir o principal enquanto houver opções.

   Pode entrar um módulo extra compatível, com a chance `chance_extra` do estilo.
4. **Aplicação:** cada módulo `remove`, depois `substitui`, depois `adiciona`. Substituir algo que a ficha não tem torna o módulo inaplicável a ela.
5. **Validação:** se a ficha passar de algum limite do NP, a combinação é descartada. Depois de `tentativas_maximas`, o gerador desiste e explica os motivos.
6. **Variedade:** na primeira metade das tentativas, combinações já usadas no grupo são recusadas.

## Status de uma ficha

| Status | Quando |
|----|----|
| **Validada (regras implementadas)** | Todos os custos foram calculados pelo programa e todos os limites do NP conferidos. |
| **Custos calculados** | Limites conferidos, mas algum custo foi copiado da fonte (traços naturais do cavalo, implantes do Perfis de Poder). |
| **Custos parciais** | Há algo sem custo cadastrado ou marcado como `pendente`. |
| **Conceitual** | Há módulo só com descrição, sem números. |
| **Inválida** | Passa de algum limite. O gerador nunca entrega fichas assim. |

"Validada" quer dizer validada **pelas regras já implementadas**: custos de habilidades, defesas, perícias, vantagens e equipamento, e os limites do NP.

Módulos com `"status_dados": "ilustrativo"` têm números criados para o protótipo. O cartão avisa isso.

## Como cadastrar

### Novo gênero

1. Crie `dados/generos/<id>/genero.json` (veja **Gêneros**).
2. Copie os outros arquivos de um gênero parecido e troque o conteúdo. Todos são obrigatórios, menos `powers.json`.
3. Rode `python -m pytest` e abra a página: os erros de dados aparecem listados no topo.

### Novo módulo (`modules.json`)

```json
{
  "id": "domador",
  "nome": "Domador",
  "epiteto": "o Domador",
  "descricao": "Texto narrativo.",
  "tatica": "Como ele age em combate.",
  "tags": ["animais"],
  "estilos": ["utilidade", "tematico"],
  "arquetipos": ["capanga"],
  "papel": "ambos",
  "requisitos": {"np_min": 3},
  "adiciona": {
    "habilidades": {"Pro": 1},
    "pericias": {"Especialidade: Cavalgar": 4},
    "vantagens": {"Empatia com Animais": 1},
    "equipamento": ["faca"],
    "poderes": {"olhos": {"do_genero": "olhos_ciberneticos"}}
  },
  "substitui": {"equipamento": {"revolver_leve": "derringer"}},
  "remove": {"pericias": ["Intimidação"]},
  "incompativel_com": ["bruto"],
  "status_dados": "ilustrativo",
  "fonte": "De onde vieram os números"
}
```

- `papel`: `principal`, `extra` ou `ambos`.
- `status_dados`: `validado` (números de um livro), `ilustrativo`, `pendente` ou `conceitual`.
- Perícias usam os nomes do livro; as que têm especialização usam `"Perícia: tipo"`.
- Vantagens precisam existir em `vantagens.json` (detalhes entre parênteses são livres: `"Ambiente Favorito (deserto)"`).
- Todo equipamento citado precisa existir em `equipment.json`.
- Poderes: `{"do_genero": id}`, `{"catalogo": id, "graduacao": n}` ou um poder escrito à mão com `nome`, `nome_curto`, `custo_informado` e `ajustes`.

### Novo arquétipo (`archetypes.json`)

Copie um arquétipo existente e troque `id`, `nome`, `descricao`, `nomes` (lista em `names.json`), `np_maximo` e as `faixas`. Cada faixa tem `np`, `nome`, `fonte`, `status_dados`, `observacao` e a `ficha`.

### Novo equipamento (`equipment.json`)

Itens com `custo` em pontos de equipamento (e `preco` em dólares, nos gêneros com dinheiro). Armas têm `ataque` (`tipo`: `corpo`, `distancia`, `area` ou `percepcao`; `efeito`; `pericia`; `soma_forca`; `critico`; `multiataque`). Armaduras têm `protecao`, e `limitada_a` quando só valem contra um tipo de ataque.

## O que ainda não existe

- Magias do *Livro da Magia* (2ª edição: precisa passar pelo conversor para a 3e) e do *Supernatural Handbook*. Hoje a fantasia usa só magias do Perfis de Poder.
- Arranjos dinâmicos (2 PP por efeito alternativo) e efeitos Variável, Invocar e Transformar nas buscas automáticas.
- Mechas e veículos do Mecha & Mangá.
- Edição de arquétipos e módulos pela interface.
- Biblioteca de fichas salvas e imagens.

## O que falta (próximos passos)

Atualizado em 06/12/2026. Resumo do projeto em `doc/README.md` e pendências detalhadas em `doc/PENDENCIAS.md`.

- **Tamanho nas fichas:** halfling e gnomo já são Pequenos por 3 PP [Casa], o saldo dos traços em vez dos 9 PP do Encolhimento (`rules.TAMANHOS`, aplicado pelo validador). Falta revisar como isso aparece na ficha:
  - hoje o +4 de Furtividade e o –2 de Intimidação somam no total e vão para "Outros" no PDF, sem dizer que vêm do tamanho;
  - só existe o tamanho Pequeno para raças: um PJ Miúdo ou Grande ainda não é possível.
- **Livro das Classes e Subclasses:** falta a leitura do usuário, principalmente as linhas "Escolha se…", que são sugestões do Claude.
- **Novos temas:** horror moderno (Delta Green), escola de magia (Harry Potter), samurai, kaiju (Pacific Rim) e Star Wars. Índice, ordem sugerida e passo a passo comum em `dados/generos/IDEIAS_DE_TEMAS.md`; cada tema tem um `PREPARACAO_GENERO.md` na própria pasta.
- **Livros de Chamado de Cthulhu:** concluídos e publicados em `dados/livros/` (`cthulhu_jogador.md` e `cthulhu_mestre.md`), aguardando leitura editorial do usuário.
- **Faroeste:**
  - revisar o texto dos livros;
  - avaliar criar um script gerador, como na fantasia (hoje o `equipment.json` é a fonte da verdade);
  - novos arquétipos (vaqueiro, pregador, garimpeiro…) e criaturas no bestiário.
- **Mais magias na fantasia:** curadoria de 60 a 80 magias do *Compêndio de Magia* do D&D 5e (`referencias/dd/`), com nível mínimo pelo NP para magias de nível alto.
- **Exportar a ficha em planilha (.xlsx)** com fórmulas (defesas, perícias, ataques, custos e limites do NP), para funcionar onde o PDF não recalcula.
- **Fantasia, pequenos ajustes:**
  - desconto do kit da escola do bruxo no modo de escolha manual de itens;
  - a Prole Estelar Bruta no bestiário.
