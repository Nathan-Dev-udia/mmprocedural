# Pendências

Rascunho do que ficou para depois (atualizado em 30/11/2026, sobre a versão 1.19.0).

## Arquitetura do código (reorganização em 4 passos, iniciada em 09/12/2026)
Objetivo: sair da organização por camada (um `app.py` com todas as rotas e um `nucleo/` com 31 módulos soltos) para **Feature-first com Blueprints**, seguindo o `ARCHITECTURES_GUIDE.md` (linha "API web / site com templates em Flask"). Nenhum passo muda regra, conta ou texto gerado: é só lugar de código.

**Como conferir que a matemática não mudou:** `ferramentas/comparar_resultados.py` grava um backup com sementes fixas de tudo o que o site produz (NPCs e PJs de todos os gêneros, arquétipos, focos e NPs; bestiário nos NPs padrão, 4, 12 e 20; heróis; escudos em todas as letalidades; livros; planilhas; rolagens de viagem; campos dos PDFs, texto dos DOCX e conteúdo dos .zip) e compara dois backups valor a valor. Os backups ficam em `.snapshots/` (fora do git). O backup `original` foi gravado a partir do commit anterior ao passo 1.

```
python ferramentas/comparar_resultados.py gravar .snapshots/depois
python ferramentas/comparar_resultados.py comparar .snapshots/original .snapshots/depois
```

1. **Dividir o `app.py` em Blueprints (feito em 09/12/2026):** as rotas saíram do `app.py` (762 linhas, agora 27), um Blueprint por funcionalidade (página, NPCs, jogador, downloads da ficha, escudo, livros e planilhas, bestiário, heróis, viagem). No passo 2 elas foram para `features/<aba>/rotas.py`, e `VERSAO` foi para `core/web.py`. Os `url_for` dos templates levam o nome do Blueprint (`materiais.baixar_livro`, `escudo.baixar_escudo`).
2. **Mover o `nucleo/` para `core/` e `features/` (feito em 09/12/2026):** `core/` tem o que mais de uma aba usa: regras, validação, poderes, medidas, formatação, referência, leitura dos dados e o catálogo do bestiário (usado também pela viagem e pelos livros); `core/geracao/` gera as fichas (NPC, jogador, companheiros, Sanidade, Lado Sombrio) e `core/export/` exporta em PDF e DOCX (usado também pelo bestiário e pelos heróis). `features/<aba>/` tem o `rotas.py` da aba e o que só ela usa (escudo, bestiário em PDF/DOCX, heróis, viagem, livros e planilhas). `core/caminhos.py` guarda a pasta raiz, para os módulos acharem `dados/` de qualquer profundidade. Exceção aceita à regra "uma aba não importa outra": `features/pagina/` monta a tela inteira e usa `escudo.montar` e `herois.lista`. Conferido: 664 testes passando e backup idêntico ao `original` (a única diferença é o Livro do Mestre do Cthulhu, que cita caminhos de código e foi atualizado). Os caminhos `nucleo/<arquivo>.py` citados nos `.md` foram trocados pelos novos.
3. **Dividir o `static/js/app.js` e o `templates/index.html` por aba (feito em 09/12/2026):** o `app.js` (1.427 linhas) foi cortado, sem mudar nenhuma linha, em `static/js/core/` (`comum.js`: utilitários, API e downloads; `cartao.js`: cartão da ficha), `static/js/features/` (`npcs.js` e a pasta `jogador/` com `escolhas.js`, `vantagens.js`, `equipamento.js`, `formulario.js` e `passos.js`) e `static/js/inicio.js`; os JS que já eram de uma aba (bestiário, viagem, escudo, heróis) também foram para `features/`. Os scripts continuam globais (sem módulos ES) e carregam na mesma ordem de antes, com o `inicio.js` antes do bestiário, da viagem e do escudo. O `index.html` ficou com 52 linhas e inclui `templates/abas/<aba>.html` (jogador, npc, bestiario, viagem, escudo). Conferido: as partes juntas reconstroem o `app.js` byte a byte; o HTML de todos os gêneros saiu igual (fora as tags `<script>`); no Chrome sem janela, o DOM depois do JS rodar ficou igual ao do passo 2 nos 6 gêneros e na página de heróis, sem erro no console; 664 testes e backup idêntico ao `original`.
4. **Quebrar os arquivos grandes, um por vez (feito em 09/12/2026):** os 5 módulos Python acima de 500 linhas viraram pacotes com `__init__.py` re-exportando a interface pública para manter todos os imports compatíveis: `features/materiais/livros/` (`docx_md.py`, `sumario.py`, `secoes_base.py`, `secoes_mestre.py`, `secoes_extras.py`, `gerador.py`), `core/geracao/player/` (`catalogo.py`, `equipamento.py`, `foco.py`, `passos.py`, `gerador.py`), `core/export/pdf_export/` (`campos.py`, `formulas.py`, `render.py`), `core/data_loader/` (`validacao.py`, `carregamento.py`) e `core/bestiario/` (`catalogo.py`, `escala.py`). Todos ficaram abaixo de 400 linhas (entre 25 e 392). No front: `static/js/features/jogador/formulario.js` (478 linhas) foi quebrado por passo com `extras.js` (199 linhas: quiz de raça, varinha e Quadribol) e `formulario.js` (314 linhas); `templates/abas/jogador.html` (329 linhas) virou 41 linhas incluindo os 10 partials em `templates/abas/jogador/`. Conferido: HTML idêntico nos 6 gêneros (exceto pela nova tag `<script>` de `extras.js`), sintaxe JS validada (`node --check`), 664 testes passando (`pytest -q`) e snapshot `.snapshots/depois_passo4` idêntico ao `.snapshots/antes_passo4` em todos os geradores, downloads, bestiário, heróis, escudos, livros, planilhas e viagem (diferença apenas na linha do `<script>` de `extras.js` em `paginas`).

## Livros
- **NP mínimo, nível da campanha e referência (feito na versão 1.19.0):** o bloco **Na ficha** de cada subclasse no Livro das Classes e a tabela de focos do apêndice de todos os gêneros mostram o NP mínimo, gerados dos dados (`features/materiais/livros.py`); numa escola, só se for diferente do da subclasse. O passo a passo dos Livros do Jogador dos cinco gêneros explica o nível da campanha, o link com `?np=` e a referência do personagem no fim dos downloads.
- **Apêndice do Livro do Mestre (feito em 30/11/2026; enxugado e separado do Bestiário em 06/12/2026):** o Livro do Mestre traz as regras completas das 74 vantagens, dos 40 efeitos de poder e dos extras e falhas (`dados/comum/regras/` e `vantagens.json`), a ficha de cada faixa dos arquétipos de NPC e um **índice compacto** do bestiário (`_secao_bestiario_indice`), sem repetir o catálogo do Jogador; as fichas completas do bestiário ganharam o **Livro do Bestiário** próprio (`/livros/<gênero>/bestiario.docx` com `fantasia_bestiario.md` e `cthulhu_bestiario.md`). No Livro do Jogador, gêneros com *Livro das Classes* separado trazem apenas uma tabela-resumo das classes (`_secao_arquetipos_resumo`).
- **Níveis de letalidade (feito em todos os gêneros com escudo, 08/12/2026):** seção 10.9 do Livro do Mestre da Fantasia, 6.5 do Faroeste (padrão Mortal) e do Cyberpunk (padrão Equilibrada, com a lesão crítica no 4º grau, ou no 3º e 4º na Mortal), seção 4 do Cthulhu (ganhou a morte instantânea e o "como escolher") e 8.4 da Escola de Magia. As tabelas de dano são as do `features/escudo/escudo.py`, conferidas por `tests/test_livros.py`. A decidir no Cyberpunk: o livro antes tratava a Mortal como a regra (seções 6.1 e 7.1), mas o Escudo usa Equilibrada como padrão; o livro agora segue o Escudo.
- **Ainda falta nos livros:** a seção de panteões e divindades no Livro das Classes e a explicação das infusões do Artífice (detalhes nas seções abaixo). O Livro do Mestre ainda não fala do nível da campanha; vale uma linha onde ele explica como escolher o NP.
- **Chamado de Cthulhu:** o Livro do Jogador (`dados/livros/cthulhu_jogador.md`) e o Livro do Mestre (`dados/livros/cthulhu_mestre.md`) foram publicados em `dados/livros/`, integrados aos testes e ao download `.docx`, e aguardam leitura editorial do usuário.
- **Cyberpunk:** os dois livros foram revisados, corrigidos e publicados em `dados/livros/`. A ficha da moto do clã, as descrições de equipamento, complicações, limites de NP, custos e opções de compra foram alinhados aos dados e ao gerador.
- **Faroeste:** revisão contra o gerador concluída. Os livros explicam comida, lotes, carga e montaria, o dinheiro guardado no sorteio, a dívida e a distribuição de pontos (nova seção 15 do Livro do Jogador). O exemplo do Jesse inclui as rações e a carga, e a tabela de locomoção usa as Velocidades do catálogo. Preços e pesos das tabelas batem com o `equipment.json`. Os livros ainda aguardam leitura editorial do usuário.
- **Carga no gerador do faroeste (resolvido):** com montaria, o que passa da carga leve e não se usa no corpo (rações, ferramentas, bebida) vai no animal (`core/validator.py`). Os PJs começam com Força 1 (`forca_minima` no `genero.json`), exceto o Jogador de Pôquer e o Médico de Fronteira; no NP 2, a Força fica em 0 quando passaria do limite do NP (a baioneta do veterano). Sobram com carga pesada só alguns jogadores de pôquer e médicos sem cavalo, por 1 ou 2 kg. Os livros do faroeste foram atualizados.
- **Dados do faroeste:** o `equipment.json` continua sendo a fonte da verdade (não há script gerador, como na fantasia); os testes de `test_player.py` conferem peso em kg, preço e comércio de todos os itens. Os pesos marcados como estimados (kits, chapéus, baioneta, cartucheira) não vêm do livro.
- **Fantasia:** revisão mecânica concluída. Custos de poderes, Axii, o exemplo de Sariel, poção de cura, complicação fixa, armaduras e exemplo do mago rúnico foram alinhados ao catálogo e ao código. Os livros ainda aguardam leitura editorial do usuário.

## Regras e dados da fantasia
- **Armaduras:** as graduações de Proteção seguem as equivalências adotadas do Manual dos Mecanismos Lite; os preços permanecem conversões do gênero. As fichas-base de hobgoblin e soldado usam cota de malha para continuar válidas com a meia-armadura em Proteção 5.
- **Fichas incomuns mas válidas:** podem surgir combinações que não pareçam adequadas ao conceito, como um Campeão com Presença 4 ou um bugbear NP 7 com Furtividade +16. Ajustar manualmente quando o resultado não combinar com a cena.
- **Mago rúnico:** o foco pode priorizar Runas e Prestidigitação em vez de uma perícia de ataque mágico; o livro agora explica como priorizar magia manualmente.
- **Itens mágicos achados (decidido e escrito em 01/12/2026):** o item achado é do personagem e **funciona de graça**, sem PP pago nem concedido; perder ou ser roubado vale para qualquer item. O bônus de item **preenche até o teto do NP e não passa dele** (Persuasão total 13 com teto 15 e um anel de +3 vira 15; nos limites pareados, de ataque + efeito e de defesa + Resistência, o excedente é perdido). Longe do teto o bônus vale inteiro (um anel de +2 em Percepção), o que é aceito de propósito: o que pesa está nos limites pareados. Vários itens para a mesma coisa só enchem o teto, então **não há limite de quantos itens se carrega** (a ideia de 3 itens ativos, tirada da sintonização do D&D, não vale mais). Um **item lendário** pode dizer na descrição que o bônus dele não conta no limite, só o dele. O Mestre escolhe os itens pelo NP do grupo. Escrito na seção 11.7 e na tabela de adaptações do Livro do Mestre da Fantasia, na 11.8 (tabela de tesouro) e na seção nova **14.12** do Livro do Jogador, com uma linha na tabela "Se você vem de D&D". Nada muda no gerador, porque as fichas geradas não têm itens achados.
- **Catálogo de itens mágicos (amostra feita em 01/12/2026, falta o resto):** a fonte é o *The Griffon's Saddlebag, Book One* (`referencias/dd/the-griffons-saddlebag.pdf`, 234 páginas, 365 itens em D&D 5e, scan sem texto). `ferramentas/extrair_griffons_saddlebag.py PRIMEIRA ULTIMA` faz o OCR com o Tesseract (`winget install UB-Mannheim.TesseractOCR`), corta as duas colunas, separa os itens pelo título e grava o texto original em `dados/generos/fantasia/fonte/griffons_saddlebag/itens_extraidos.json`; as páginas 29 a 50 (69 itens, de Abjurer's Gilder a Couatl Herald's Mantle) já foram extraídas (o texto do OCR fica guardado na pasta temporária, então rodar de novo sai rápido), e o OCR erra números às vezes ("1d4" lido como "1dq", "0" como "@"), então confira antes de converter. A conversão para M&M está em `dados/generos/fantasia/itens_magicos.json` (10 itens de exemplo: efeito na ficha, qual limite o bônus conta, NP sugerido pela raridade e uma nota do que foi mudado) e é conferida por `tests/test_itens_magicos.py`. O Perfurador do Mar Astral (lendário) é o exemplo do item que ignora o teto, só no +3 dele. Decidir: (1) o bônus **condicional** (só contra fogo, só contra voadores) conta no teto? A amostra assume que não; (2) o lendário que ignora o teto tem um limite próprio (por exemplo, até +3)? (3) 'reação', 'vantagem' e 'desvantagem' do 5e viraram vulnerável e +5/–5, conferir; (4) mostrar o catálogo na planilha de itens do site e no Livro do Mestre; (5) quais dos ~340 itens restantes valem a pena converter (extrair o resto custa só tempo de OCR, cerca de 15 segundos por página) e os outros gêneros com item mágico. Os nomes e as ilustrações do livro são Product Identity do autor: ok para a mesa, mas se o projeto virar público os nomes têm de ser próprios.
- **Cerco, flanco e fuga (escrito em 04/12/2026):** seção 9.11 do Livro do Mestre da Fantasia e 3.10 do Livro do Jogador, mais a linha na tabela "Se você vem de D&D" e a ação Recuar nas tabelas de ações. Ataque de oportunidade (reação, um por rodada, para todos; base: regra opcional de capangas do Guia do Mestre de Jogo), **Recuar** (1,5 m sem teste, gasta a ação de movimento mas sobra a padrão; mais longe é Mover-se, provoca e o alvo se defende com Aparar; invenção do projeto), flanco +2 no ataque corpo a corpo (o Guia só dá esse +2 a forças, em combate em massa) e tiro em corpo a corpo (–2, e 1 natural faz um aliado resistir direto ao dano, sem ataque; o Guia só prevê o 1 natural para explosivos). Tudo marcado [Casa] ou [Guia + Casa] e a testar na mesa. O Escudo do Mestre da Fantasia já traz as regras (aba Combate, bloco "Cerco, flanco e fuga" e a ação Recuar). **Estendido a todos os gêneros em 04/12/2026** (versão 1.20.0): Faroeste (5.9 e 3.10), Cyberpunk (5.9 e 3.11), Escola de Magia (5.4 e 3.6, sem feitiços de varinha), Cthulhu (subseção no fim do capítulo 11 do Mestre e no capítulo 14 do Jogador) e os cinco escudos mais o do Star Wars (que ainda não tem livros). No escudo, a aba Combate do Cyberpunk e a do Cthulhu já enchem a página de PDF, então o bloco foi para a aba Armas (Cyberpunk) e Perigos (Cthulhu); `ferramentas/escudo_mm.py` tem `cerco()` e a linha Recuar. A opção do Guia "Capangas como cobertura" entrou na Fantasia em 04/12/2026.
- **Escuridão, luz, queda e salto (escrito em 04/12/2026, versão 1.21.0):** a **visão no escuro** virou uma escada de 4 graus, 1 PP por grau (1 luar e estrelas, 2 breu até 4,5 m, 3 breu até 18 m, 4 breu sem limite; o grau 1 é a Visão na Penumbra do livro básico e o 4 é a Visão no Escuro dele, com preço maior). A raça paga o grau menos 1 PP: anão, gnomo, meio-orc e tiefling no grau 3 (2 PP, como antes), elfo e meio-elfo no grau 1 (0 PP, o elfo caiu de 8 para 6 PP e o meio-elfo de 7 para 5). Criatura paga no máximo 2 PP; goblinoides, ogros e trolls no grau 3, mortos-vivos, aberrações, dragões e demônios no grau 4 (57 fichas do bestiário atualizadas só no texto, com o número de Sentidos refeito). Dons: Olhos de gato e Olhos da noite grau 3 (3 PP), Visão do diabo grau 4 (4 PP, atravessa a *Escuridão*), Sentidos de bruxo 6 PP. A mesma seção 14.3 do Livro do Mestre traz os níveis de luz (normal, penumbra –2, breu –5 e sem Percepção visual), os alcances das fontes de luz em metros e hexes (a penumbra vai por mais uma vez o alcance) e a 14.4 as quedas (tabela de alturas, Acrobacia CD 15, pegar quem cai) e o salto (Atletismo ÷ 3, 6, 15 ou 30). O Livro do Jogador ganhou a 3.11 e o Escudo do Mestre, dois blocos na aba Perigos. Mexi também no exemplo da Sariel (elfo agora custa 6 PP; os 2 PP sobrando foram para Sorte 2) e corrigi o fosso de 6 m (Dano 4, não 6). Falta: conferir na mesa o preço do grau 4 e o desconto das criaturas. O `ferramentas/criar_fantasia_base.py` está desatualizado em relação aos JSON de `dados/generos/fantasia/` (perdeu `companheiros`, a sela militar e as bardas): não rode para regerar `powers.json`, `player.json` e `equipment.json`.
- **Toxicidade dos elixires (escrita em 04/12/2026):** regra no Livro do Mestre (8.5.1), no Livro do Jogador, no Escudo (aba Perigos) e na planilha/`alquimia.json`. Limite = Vigor; dose excedente pede Fortitude contra a CD do elixir + 2 por dose; falha fatigado/exausto/incapacitado; 3 doses acima do limite desmaia; Metabolismo mutante +2 ao limite e -1 grau. Heroica e Mortal têm números próprios. Falta testar na mesa e revisar a subclasse Alquimista (Artífice): limite +2, -1 grau de falha, escolha de elixires e metade do preço.
- **Lista de itens alquímicos e poções em DOCX (feito em 04/12/2026):** `dados/livros/fantasia_alquimia.md` + `features/materiais/livros.py` (`TIPOS["alquimia"]`), baixável em `/livros/fantasia/alquimia.docx` junto dos livros. Monta dinamicamente todas as regras (incluindo toxicidade), 10 poções/elixires, 8 óleos, 8 bombas, 13 reagentes, taverna, serviços/contratos e apêndice de itens do Alquimista direto de `alquimia.json` e do catálogo.
- **Bestiário expandido e integração direta na aba Viagem por NP da campanha (feito em 06/12/2026):** `ferramentas/criar_fantasia_bestiario_viagem.py` (+18 criaturas) e `ferramentas/criar_fantasia_bestiario_lote2.py` (+20 criaturas: 4 Elementais, 3 Gigantes, Armadura Animada, Banshee, Fantasma, Inumano, Bulete, Ciclope, Ankheg, Hipogrifo, Lobo Invernal, Sapo Gigante, Enxame de Ratos, Escorpião Gigante e Tigre Dente-de-Sabre) elevaram a fantasia para **115 criaturas**. Na aba Viagem, os campos opcionais **NP da campanha** e **Tamanho do grupo** (`Grupo 3–5 PJs` / `Solo 1–2 PJs`) fazem `features/viagem/viagem.py` puxar diretamente do Bestiário respeitando terreno e papel (*Lacaio* abaixo, *Soldado/Predador* próximo, *Chefe* acima), exibindo resumo de combate e link/PDF já no NP sugerido.
- **Guia do Mestre na fantasia (escrito em 04/12/2026, versão 1.23.0):** combate em massa (Mestre 9.13, Jogador 3.12, aba Batalha do Escudo), estilos de combate com 11 estilos medievais (Mestre 9.12 e Jogador 12; a opção de elementos de arma fica descrita, mas não é usada por padrão), desastres (Mestre 14.11, aba Desastres do Escudo) e balanceamento de encontros ampliado (13.9: tipos de cena e o que fazer quando o grupo perde). Regras da casa a testar na mesa: cavalaria +2 no Dano da carga, fortificação –2/–5, arqueiros contra força engajada, mortos-vivos sem mente sem moral. Os outros gêneros ainda não têm combate em massa, estilos nem desastres.
- **Forçar habilidades e recuo (feito em 04/12/2026 — Guia do Mestre, cap. 7):** Forçar habilidades (seção 2.6 do Livro do Mestre e 5.1 do Jogador) e Recuo / Recuo letal (seção 9.16 do Mestre, 3.10 do Jogador e Escudo). Rolagens alto-baixa incluídas em 05/12/2026 (seção 2.7.1).
- **Quebra de juramento sagrado (feito em 04/12/2026):** seção `5.5` do Livro do Mestre da Fantasia, com resumos no Livro das Classes (Clérigo, Paladino e Quebrador de juramento) e no Livro do Jogador (seção 13.2). Segue o Livro Básico de M&M 3e: violar o juramento/dogma ativa **Perda de Poder** (suspende os poderes divinos, mantém o lado marcial e rende 1 ponto heroico) até a penitência; na queda definitiva, usa **Realocação de Pontos de Poder** para virar Quebrador de juramento ou trocar de divindade/trilha.

## Do Guia do Mestre e Livro Básico de M&M 3e (e comparações com D&D) para a fantasia (04/12/2026)
Confronto de `referencias/mutantes/mutantes malfeitores 3a edicao.pdf`, `referencias/mutantes/Guia do Mestre de Jogo.pdf` e `referencias/dd/dd-5e-guia-do-mestre.pdf` com os livros da fantasia (foco no que o M&M 3e já oferece). Já cobertos antes de 04/12: condições, cobertura e flanco, luz e quedas, viagem, descanso, riqueza, letalidade, avanço, propriedades, reputação, combate em massa, estilos, desastres e conversão de monstros (13.7).
1. **Perseguições (feito em 04/12/2026 — regra nativa de M&M 3e):** seção 9.14 do Livro do Mestre, resumo na 3.12 do Livro do Jogador e bloco na aba **Perseguições e horror** do Escudo. Testes opostos por rodada (Atletismo, Acrobacia ou Cavalgar/Veículos usando a velocidade da montaria/veículo), bônus de Velocidade (+2/+5), 6 graus de sucesso para vencer, fuga por Furtividade e complicações 1d20 opcionais.
2. **Medo, pavor, loucura e corrupção/mácula (feito em 04/12/2026):** seção 14.12 do Livro do Mestre, resumo na 4.6 do Livro do Jogador e blocos na aba **Perseguições e horror** do Escudo. Medo (Vontade; Destemido imune), loucura (curta, longa, permanente) + **Corrupção** e **Mácula** do Apêndice III do Guia do Mestre de M&M 3e.
3. **Venenos e doenças (feito em 04/12/2026):** seções 14.4.1 e 14.4.2 do Livro do Mestre (integrados à tabela `10.1` de Aflição), resumo na 4.6 do Livro do Jogador, atualização na aba **Perigos** do Escudo e ligação no **Guia de Poções e Alquimia** (`fantasia_alquimia.md`, seção 6).
4. **Armas de cerco (feito em 04/12/2026):** seção 9.15 do Livro do Mestre, resumo na 3.12 do Livro do Jogador e tabela na aba **Batalha** do Escudo (aríete, balestra, caldeirão suspenso, manganela, trabuco e torre de cerco, integrados ao combate em massa 9.13).
5. **Veículos, navegação e combate subaquático (feito em 04/12/2026 — M&M 3e Básico + GMG):** seção 14.6.1 do Livro do Mestre, resumo na 3.12 do Livro do Jogador e tabela na aba **Objetos e medidas** do Escudo (carroça, carruagem, barco a remo, barcaça, caravela e galé com custos oficiais do livro básico, combate embarcado e regras subaquáticas).
6. **Armadilhas de captura e mortais em fases (feito em 04/12/2026 — M&M GMG cap. 5):** seção 14.5 do Livro do Mestre expandida com Contêiner, Anulação, Aprisionamento, Paredes Esmagadoras, Poço de Criaturas, Corredor Polonês, Câmara Inundada e etapas de fuga.
7. **Opções de mesa e vilões (feito em 04/12/2026 — M&M GMG):** seção 2.7.1 (**Trocando pontos heroicos**, **Reserva compartilhada** e **Jogadores fazem todas as rolagens**) e bloco em `13.9` (**Vilões: planos de fuga e façanhas**).
8. **Recuo, Recuo Letal, Forçar Habilidades e Capangas como cobertura (feito em 04/12/2026 — M&M GMG cap. 7):** seções `2.6` (Forçando habilidades), `9.11` (Capangas como cobertura) e `9.16` (Recuo e recuo letal) do Livro do Mestre, resumos em `3.10` e `5.1` do Livro do Jogador, e resumo na aba **Combate** do Escudo.
9. **Bases prontas e Quebrar Objetos/Portas (feito em 04/12/2026 — M&M Básico + GMG Apêndice I):** seção `12.6 Propriedades` expandida com características de QG e bases prontas (Torre do mago, Templo oculto, Castelo e Fortaleza em ilha); seção `14.5.1 Quebrar objetos e portas` no Livro do Mestre e resumo na aba **Objetos e medidas** do Escudo.
10. **Extras de mesa, exploração, tempo livre e recompensas (feito em 05/12/2026):** seções `2.7.1` (**Rolagens alto-baixa**, **Sucesso a todo custo** e **Iniciativa de grupo**), `10.3` (**Ferimentos persistentes** 1d10), `11.8.1` (**Outras recompensas, itens inteligentes e artefatos**), `12.7` (**Interação social em 3 passos**), `12.8` (**Tempo livre e despesas recorrentes**) e `14.9.1` (**Exploração, rastreamento e masmorras aleatórias**) do Livro do Mestre; resumos em `5.2` e `14.12` do Livro do Jogador; e bloco **Exploração, rastreamento e eventos** na aba `Viagem` do Escudo.
11. **Ataque de equipe e cenas de desafio (feito em 08/12/2026 — Livro Básico, Ataque de Equipe; Guia do Mestre, Cenas de Desafio):** seções `2.3.1` (escala 4/2, 6/3 e 10/5, sucesso e fracasso, pontos heroicos) e `9.17` (mesmo efeito e salvamento, até 5 graduações, atrasar até o mais lento, +2/+5, exemplo do ogro) do Livro do Mestre; resumos em `2.3` e `3.7` do Livro do Jogador; linha de Ataque de Equipe ampliada e item "Cena de desafio" no Escudo. Outros gêneros: a Escola de Magia já tem a sequência de desafio; Faroeste, Cthulhu, Cyberpunk e Star Wars ainda não.
- **Não adaptar:** planos e multiverso (cenário), dado de proficiência e valores de habilidade (regra de outro sistema), pólvora e armas de fogo (o Faroeste já cobre; só se surgir fantasia com pólvora).

## Divindades da fantasia (versão 1.14.0)
- **Feito:** panteões grego, nórdico, egípcio e maia em `dados/generos/fantasia/divindades.json`, só com deuses de mitologias em domínio público. Esta restrição foi levantada em 30/11/2026: os deuses de D&D vão entrar, mas num momento à parte (veja "Deuses de D&D" nas ideias novas). A divindade não dá pontos: ela direciona a arma (principal no clérigo ou quando já é principal da classe; de reserva nas outras), as perícias (no fim das prioridades da classe), o treino da arma (mesmo em quem ataca com magia) e o dogma, que entra como complicação extra. É obrigatória só no clérigo, que só pode ter um domínio do seu deus; nas outras classes o padrão é "Sem divindade".
- **Livro das Classes:** falta uma seção sobre os panteões e as divindades (como escolher, o que cada deus muda na ficha, a lista por panteão com domínios, arma e dogma).
- **Domínios do compêndio (feito na versão 1.16.0):** Natureza, Forja, Sepultura, Arcanismo, Ordem, Paz e Crepúsculo viraram subclasses do clérigo, e `dominios_pendentes` no `divindades.json` ficou vazio. Se um domínio novo for planejado antes de existir, ele entra nessa lista (o carregador acusa erro se ficar nos dois lugares). O panteão maia declara `dominios_ausentes: ["forja"]`: o clérigo maia não pode ser da Forja. O rascunho de cada um (conceito, vantagens, perícias, magias novas necessárias) está em `dados/generos/fantasia/subclasses_compendio.json` (o gerador não lê esse arquivo; é o catálogo de apoio feito a partir do `referencias/dd/compendio-de-classes-e-subclasses.pdf`).
- **Panteão maia sem Forja:** de propósito (a metalurgia chegou tarde à região). Völund entrou no nórdico como herói ferreiro, não deus.
- **Mais panteões:** celta e eslavo seriam os próximos candidatos. Evitar religiões vivas (orixás, deuses hindus).
- **Catálogo do compêndio:** o `subclasses_compendio.json` só tem o Clérigo. As subclasses das outras classes entraram direto no gerador (versões 1.15 a 1.17), então catalogar o resto serve só como documentação de apoio; não bloqueia nada.

## Classes e subclasses do compêndio
Comparação do `referencias/dd/compendio-de-classes-e-subclasses.pdf` com o gerador. Equivalentes com outro nome contam como existentes: Caminho da Besta = Coração de fera, Adepto das Sombras = Linhagem sombria, Feiticeiro da Tempestade = Alma da tempestade, Mentor = Mestre da intriga, Perseguidor Obscuro = Perseguidor sombrio. A Lâmina Maldita ficou de fora por ser parecida com o Pacto da lâmina. A "Besta do Mar" do compêndio é um animal companheiro do Mestre das Bestas, não uma subclasse.

| Classe | Falta no gerador | Qtd. | Situação |
|---|---|---|---|
| Artífice | A classe inteira, mais Alquimista, Armeiro, Artilheiro e Ferreiro de Batalha | 1 + 4 | **feito** (versão 1.17.0) |
| Clérigo | Natureza, Forja, Sepultura, Arcanismo, Ordem, Paz, Crepúsculo | 7 | **feito** (versão 1.16.0) |
| Guerreiro | Arqueiro Arcano, Samurai, Ginete, Cavaleiro do Eco, Cavaleiro Psiônico, Cavaleiro Rúnico | 6 | **feito** (versão 1.15.0; o Ginete entrou como Porta-estandarte, porque é o Cavaleiro Dragão Púrpura, não um cavaleiro montado) |
| Mago | Invocação, Mago da Guerra, Cronurgia, Graviturgia, Ordem dos Escribas | 5 | **feito** (versão 1.15.0) |
| Bárbaro | Fúria de Batalha, Arauto da Tempestade, Fanático, Caminho da Magia | 4 | **feito** (versão 1.15.0) |
| Ladino | Inquiridor, Batedor, Fantasma, Lâmina da Alma | 4 | **feito** (versão 1.16.0) |
| Monge | Kensei, Morte Extensa, Misericórdia, Eu Astral | 4 | **feito** (versão 1.15.0) |
| Paladino | Redenção, Glória, Vigilantes, Quebrador de Juramento (bom para vilões) | 4 | **feito** (versão 1.16.0) |
| Bruxo | Eterno, Abissal, Gênio | 3 | **feito** (versão 1.16.0) |
| Patrulheiro | Andarilho do Horizonte, Exterminador de Monstros, Protetor do Enxame | 3 | **feito** (versão 1.16.0) |
| Bardo | Eloquência, Criação | 2 | **feito** (versão 1.16.0) |
| Feiticeiro | Alma Favorecida, Alma Mecânica | 2 | **feito** (versão 1.16.0) |
| Druida | Círculo dos Sonhos | 1 | **feito** (versão 1.16.0) |

- **Artífice (versão 1.17.0):** classe nova com as vantagens Artífice e Inventor, Tecnologia e a tradição **Infusões de artífice** (Elixir experimental, Canhão arcano, Manoplas trovejantes; Defensor de aço e Servo homúnculo ficam fora do arranjo, como o Companheiro animal). Conferir na mesa. O Livro do Jogador e o do Mestre só citam a classe na tabela e na contagem; uma explicação maior das infusões pode entrar na próxima revisão dos livros.
- **Magias novas da versão 1.16.0** (conferir na mesa): Olhos da noite (Crepúsculo, visão no escuro fora do arranjo), Lâmina psíquica (Lâmina da alma, usa Adagas), Tentáculo das profundezas (Abissal) e Enxame (Protetor do enxame). As outras 22 subclasses da versão reaproveitam magias que já existiam.
- **Magias novas da versão 1.15.0** (conferir na mesa se não ficaram fortes demais): Flecha arcana (Arqueiro arcano, disparada com o arco), Aura da tempestade (Arauto da tempestade, dano em área sem ataque, só em fúria), Braços do eu astral (Eu Astral, usa Briga), Estase momentânea (Cronurgia), Pressão gravitacional (Graviturgia) e Invocar elemental (Invocação, fora do arranjo).

## Ficha de jogador: NP mínimo, nível da campanha e referência
- **Referência do personagem (versão 1.18.0):** o PDF, o DOCX e o TXT terminam com o que cada vantagem, poder e item faz, o teste do alvo com as CDs, quanto custa subir uma graduação e os termos de regra citados (`core/referencia.py` e `core/export/referencia_pdf.py`). Os resumos de efeitos, modificadores e condições foram escritos para o projeto: vale uma leitura. As vantagens usam o resumo curto (`efeito`) de `dados/comum/vantagens.json`; algumas ficam vagas (Ataque Acurado, por exemplo). O campo de regra completa (`descricao`) já existe desde 30/11/2026 e entra no Apêndice do Livro do Mestre; a referência do personagem ainda não o usa.
- **NP mínimo por subclasse (versão 1.19.0):** o menor NP em que todos os poderes essenciais cabem nos 35% do orçamento reservados aos poderes (`player.np_minimo`). Hoje: caçador de monstros e Círculo da Lua no NP 4; Ilusão, Adivinhação, Invocação, ferreiro de batalha e olho da rede no NP 3. `"np_minimo"` no `player.json` (classe, subclasse ou variante) pode pedir mais. A medição de força feita na mesma revisão não achou subclasse apelona: no mesmo NP, as fichas ficam entre ~0,7 e ~1,3 da mediana, conforme o papel.
- **Nível da campanha (versão 1.19.0):** campo opcional no primeiro passo. Preenchido, trava o NP e desabilita o que não cabe; em branco, deixa tudo liberado com aviso e só avança num NP válido. Fica lembrado por gênero, e `?np=5` no endereço já abre nele.
- **Fonte da página de referência (para revisar):** o novo visual da página (logo, cabeçalho, cartões de vantagens, quadros arredondados) usa Helvetica nos títulos e no texto. A ficha usa a fonte em quadrinhos NewsflashBB, que está embutida só em parte no modelo `dados/comum/ficha_editavel.pdf` (só os caracteres usados) e é comercial, então não dá para reaproveitar. Para ficar mais próximo do desenho, escolher uma fonte livre parecida (condensada, em caixa alta, estilo gibi, como Bangers, Anton ou Oswald, todas sob licença aberta), embutir o `.ttf` no projeto e registrá-la no reportlab para os títulos. Conferir também que ela tem os acentos do português. O campo "Identidade" do cabeçalho sai em branco, porque o gerador não tem esse dado.
- **Aard (resolvido em 30/11/2026):** a onda de força é resistida por **Fortitude**, como dizem os livros. O Grito de Kiai do catálogo era resistido por Vontade, então a entrada do gênero ganhou `"resistido_por": "Fortitude"`, que vale mais que o do catálogo (`core/poderes.py`).
- **Cyberpunk:** os implantes também custam eurobucks; numa condição financeira baixa, um implante essencial ainda pode ficar de fora no sorteio. Depende do dinheiro, não do NP.

## Ideias novas (25/11/2026)
- **Deuses de D&D (aprovado em 30/11/2026, para depois):** adicionar um panteão com os deuses de D&D em `dados/generos/fantasia/divindades.json`. A regra da versão 1.14.0 (só mitologias em domínio público) foi levantada: o material é de uso do próprio projeto. Falta decidir qual panteão entra primeiro (por exemplo, os Reinos Esquecidos) e como mapear domínios, arma e dogma de cada deus, como nos panteões que já existem. Atualizar o `_fonte` do `divindades.json` quando entrar.
- **Melhorar a folha de descrição:** a página de referência do personagem (`core/referencia.py`) pode ficar mais completa, sobretudo nos itens e habilidades. Ponto de partida: as vantagens usam só o resumo curto de `vantagens.json`; o campo `descricao` (regra completa) já existe e pode ser aproveitado.
- **Pets e companheiros (etapas 1 a 6 feitas, 27/11/2026):** o personagem pode ter um pet comprado, Parceiro ou invocado por um dom, e o pet ganha ficha própria (PDF à parte; no DOCX e no TXT, depois da ficha do personagem). O que ainda falta está em "Pets: o que falta", no fim da seção "Pets e companheiros (desenho)" logo abaixo.
- **Livro das Magias (feito em Fantasia e Escola de Magia):** `fantasia_magias.md` (102 poderes) e `escola_de_magia_magias.md` (93 feitiços e dons, incluindo `so_npc` em seção própria), gerados dos dados em `features/materiais/livros.py` com efeito, dano, alcance/área, teste/CD, custo em PP e focos que os usam. Aparecem junto dos outros livros no passo do gênero. Um equivalente para os implantes do Cyberpunk fica para depois.
- **Fichas de grupo:** gerar o grupo inteiro de uma vez, com papéis que se complementam (por exemplo tanque, curandeiro, furtivo e conjurador), todos no mesmo NP da campanha, e baixar tudo junto no zip. Usa o nível da campanha que já existe. A decidir: quantos personagens (de 2 a 6), se o jogador trava alguns papéis e deixa o resto sortear, e se o grupo evita repetir classe e raça.
- **Aviso de equilíbrio na ficha:** um alerta quando a ficha foge muito da mediana do NP (a medição da versão 1.19.0 mostrou que as subclasses ficam entre ~0,7 e ~1,3 da mediana, então o aviso pegaria só fichas fora do comum ou editadas à mão). Aproveita a medição de força que já foi feita.
- **Código de ficha montado por IA:** o usuário descreve o personagem para uma IA (Claude, Gemini, NotebookLM), cola junto uma documentação do sistema, recebe um código e o cola no app para gerar a ficha. O desenho está na seção "Código de ficha montado por IA (desenho)" mais abaixo.

## Pets e companheiros (desenho)
Desenho para o personagem ter um pet e o pet ganhar ficha própria. Partiu de uma pesquisa no NotebookLM
(`referencias/conv.txt`), conferida contra a 3ª edição e contra o que o projeto já tem.

### O que existia no projeto antes das etapas
- **Vantagens:** Capanga (15 PP de ficha por graduação) e Parceiro (5 PP de ficha por graduação) em `dados/comum/vantagens.json`.
- **Poder:** o perfil "Companheiro animal" (Invocar, Heroico, Movimentação Individual) em `dados/comum/poderes/perfis_de_poder.json`.
- **Animais à venda:** pônei, cavalo de montaria, de guerra e de tração e mastim em `dados/generos/fantasia/equipment.json`; cavalo e sela no `equipment.json` do Faroeste, com itens marcados `vai_na_montaria` (a carga já pressupõe o cavalo).
- **Fichas prontas:** cavalo de guerra, lobo, lobo atroz e urso em `dados/bestiario/fantasia/feras/`. O Faroeste não tem ficha de cavalo no bestiário. (Hoje as fichas dos pets ficam em `dados/comum/companheiros/`; veja a etapa 1.)

### O que corrigir na pesquisa do NotebookLM
- *Mecha & Mangá* e *Warriors & Warlocks* são da 2ª edição, e os custos tirados deles não valem. O "Lobo, 23 PP"
  por acaso bate com o lobo da 3e (Guia do Mestre, p. 227), mas a fonte certa é o Guia.
- Elo Telepático, Interpor Monstrinho e Ordem Rápida não são vantagens da 3e. Se entrarem, entram como **regra da casa**, marcadas assim no livro. A vantagem que existe é Interpor-se, em que o herói se joga na frente do aliado.
- ~~Ordem como ação de movimento falta conferir~~ **Confirmado:** Comandar é ação de movimento (Livro Básico, p. 188).

### Fontes (todas em `referencias/mm/`, 3ª edição)
Não precisa de referência externa. Os livros de M&M 3e que já temos cobrem regras, custos e fichas; D&D serve só
para conceito.

| Livro (arquivo) | Seção | O que usamos |
|---|---|---|
| Livro Básico (`mutantes malfeitores 3a edicao.pdf`) | Vantagem Parceiro, p. 85 | 5 PP de ficha por graduação; não segue as regras de capanga; **o total de PP do parceiro tem de ser menor que o do herói**; parceiro não tem pontos heroicos |
| Livro Básico | Vantagem Capanga, p. 81; Capangas, p. 186 | 15 PP de ficha por graduação; regras de capanga (cai na primeira falha de Resistência); perdidos são repostos entre aventuras |
| Livro Básico | Efeito Invocar, p. 111 | familiar e companheiro mágico; extras Ativo (age sem a condição tonto) e Capangas Múltiplos (dobra a quantidade) |
| Livro Básico | Ação Comandar, p. 188 | dar ordem ao pet é ação de movimento |
| Livro Básico | Crescimento, p. 100; perícia Veículos | ajustar porte (pônei, mastim, pantera); **montar é Especialidade: Cavalgar, com Agilidade** (Atletismo só a critério do mestre), regra que o projeto já usa |
| Guia do Mestre de Jogo (`Guia do Mestre de Jogo.pdf`) | Capítulo Animais, p. 223 a 229 | fichas prontas da 3e com o total de PP (tabela abaixo); variações (cavalo de carga +1 For, de guerra mais Luta); o Guia sugere Atletismo para montar, mas vale a regra do Livro Básico (Cavalgar) |
| Supernatural Handbook (`Mutants & Masterminds 3e - Supernatural Handbook.pdf`) | Cap. 2, modelo Familiar (homúnculo, 39 pontos), p. 45 | base de poderes do familiar mágico do mago (é um familiar independente, então é encolhido para caber como Parceiro ou Invocar) |
| D&D 5e (`referencias/dd/`: Manual dos Monstros, Livro do Jogador) | Apêndice de feras; Patrulheiro (Mestre das Bestas); magia Encontrar Familiar | **só conceito**: que bichos existem e como o companheiro se comporta na história. Os números não convertem para M&M |

Cuidado: o *Livro de Magia* (`mutantes malfeitores o livro de magia.pdf`) cita "cavalo (M&M, página 230)", que é
da 2ª edição; não usar os números de lá.

### Fichas e custos (Guia do Mestre de Jogo, 3e)
Custo como **Parceiro** = total ÷ 5, arredondado para cima. Como **Capanga** = total ÷ 15, arredondado para cima.
Os totais são os impressos no Guia; na hora de criar o JSON, recalcular com `validator.calcular_custos` e usar o
nosso número se o livro tiver erro.

| Animal | Página | NP | Total (PP de ficha) | Parceiro (PP do herói) | Capanga (PP do herói) |
|---|---|---|---|---|---|
| Cão | 223 | 2 | 10 | 2 | 1 |
| Cavalo | 223 | 3 | 9 | 2 | 1 |
| Coruja | 224 | 2 | 19 | 4 | 2 |
| Gato | 226 | 3 | 15 | 3 | 1 |
| Falcão (e outras aves de rapina) | 226 | 4 | 38 | 8 | 3 |
| Lobo | 227 | 3 | 23 | 5 | 2 |
| Rato | 227 | 3 | 12 | 3 | 1 |
| Macaco | 228 | 3 | 24 | 5 | 2 |
| Morcego | 228 | 0 | 15 | 3 | 1 |
| Leão | 227 | 6 | 48 | 10 | 4 |
| Urso | 229 | 6 | 36 | 8 | 3 |

**Derivados (não estão no Guia), montados a partir de uma ficha da 3e e com custo recalculado:**
- **Mastim:** do Cão, com +1 For e +1 Vig e sem Encolhimento.
- **Mula:** do Cavalo, como cavalo de carga (+1 For, regra do Guia), com Velocidade menor.
- **Pônei:** do Cavalo, com Crescimento menor.
- **Cavalo de guerra:** o do bestiário (`cavalo_guerra.json`, já adaptado do Guia, p. 223).
- **Pantera:** do Leão, com menos Crescimento e mais Furtividade.
- **Sapo:** do Rato, com Salto e Natação no lugar do Faro.
- **Familiar do mago:** um animal pequeno (coruja, gato, rato, morcego ou sapo) mais um pacote mágico tirado do
  modelo Familiar do Supernatural Handbook. O elo com o dono sai do efeito Comunicação (mental, limitado ao dono),
  com custo real em PP, em vez de uma vantagem da casa. Conferir o custo do pacote no Livro Básico.
- As fichas atuais de `lobo.json` e `urso.json` no bestiário devem ser comparadas com o Guia para não haver duas
  versões do mesmo bicho.

### As quatro formas de ter um pet
| Forma | Custo | Força do pet | Em combate | Uso |
|---|---|---|---|---|
| **Animal comprado** | dinheiro, 0 PP | ficha fixa do bestiário | o mestre controla; pode fugir quando ferido | cavalo de viagem, mula, cão de guarda |
| **Parceiro** | 1 PP por graduação = 5 PP de ficha | resiste como herói (não é capanga) | age sob comando do jogador | o "pet principal": cão de combate, montaria de elite |
| **Capanga** | 1 PP por graduação = 15 PP de ficha | capanga: cai na primeira falha de Resistência | age sob comando do jogador | matilha, falcões batedores, vários bichos fracos |
| **Invocar** | 2 PP por graduação (+1 com Heroico) | 15 PP de ficha por graduação | aparece com uma ação padrão | familiar, espírito animal, companheiro mágico |

**Recomendação:** o jogador escolhe entre **Nenhum**, **Animal comprado** e **Parceiro**. Capanga e Invocar ficam para as subclasses que já pedem companheiro (Mestre das Bestas, druida, familiar do mago), em que vêm automáticos no lugar de escolha.

### Opções a decidir
1. **Onde entra nos passos de criação.** ✔ **Decidido e feito:** passo próprio "Companheiro", depois de "Armas e itens".
   - (a) Passo próprio "Companheiro", opcional, depois do equipamento. **Recomendado:** não pesa nos passos que já existem e dá espaço para mostrar a ficha do bicho.
   - (b) Um campo dentro do passo da classe.
2. **Quanto PP o Parceiro custa.**
   - (a) O jogador escolhe o animal e o gerador calcula a graduação (custo da ficha ÷ 5, arredondado para cima). **Recomendado:** é mais fácil de entender.
   - (b) O jogador escolhe a graduação e o gerador monta o melhor animal que cabe.
3. **Limite para não ficar apelão.** Só vale para o Parceiro (etapa 3); o animal comprado não tem limite de NP, porque o mestre o controla e a ficha é fixa.
   - NP do pet ≤ NP do herói, e o total de PP do Parceiro menor que o do herói (Livro Básico, p. 85).
   - Teto de custo em PP do herói, por exemplo 15% a 20% do orçamento. Um cavalo de guerra de 30 PP custa 6 PP do herói, cerca de 8% no NP 5. **Decidido (etapa 3): sem teto**, só as regras do livro.
   - Animal que passa do teto aparece desabilitado com "(a partir do NP X)", como as subclasses.
4. **Sorteio ou escolha.** ✔ **Feito:** o jogador escolhe (etapa 2) e o sorteio pelo arquétipo é o próprio kit (etapa 4). O mago ainda não sorteia familiar, porque ele não tem ficha.
   - O jogador escolhe ou deixa sortear pelo arquétipo: patrulheiro → lobo ou falcão; cavaleiro → cavalo de guerra; caçador de monstros → cavalo; mago → familiar; pistoleiro do Faroeste → cavalo.
5. **Cavalo automático no Faroeste.** ✔ **Decidido (etapa 4): opção (b) com kit.** O cavalo vem no kit de quase todo arquétipo quando o dinheiro dá; o trabalhador (\$75) sai sem ele.
   - (a) Todo personagem já sai com um cavalo comprado, porque a carga `vai_na_montaria` pressupõe. **Recomendado.**
   - (b) O cavalo continua sendo só um item a comprar.
6. **Evolução na campanha.** O Parceiro sobe comprando mais graduações (+5 PP de ficha cada). O livro explica; o gerador pode aceitar "pontos extras para o pet" no futuro.
7. **Montaria.** Montar usa **Especialidade: Cavalgar, com Agilidade** (Livro Básico, perícia Veículos; já está em `rules.py` e nos livros da Fantasia, seção 9.8, e do Faroeste). Atletismo fica a critério do mestre. ✔ Carga decidida: sela e alforjes vão no animal; o resto, só se estourar a carga leve (veja as sobras da etapa 2).
8. **Regras da casa opcionais.** Truques treinados (Atacar, Defender, Buscar, Ficar, Rastrear, Proteger) para animais de Intelecto -4 ou -5, e ordem como ação livre com uma vantagem da casa. Ficam marcadas como opcionais.

### Montaria: regras e acessórios
**Feito (26/11/2026):** a proposta abaixo foi aprovada e escrita no Livro do Mestre da Fantasia (9.8 e 11.6), no do
Faroeste (nova seção 5.8) e em resumo nos dois Livros do Jogador (quadro de Cavalgar). A sela militar e as bardas
(couro, cota de malha, placas) entraram no `equipment.json` da Fantasia; a barda do dono soma na Resistência do
companheiro (`companheiros.barda_do_equipamento`), não na do cavaleiro, e o peso dela vai no animal. O sorteio do
kit não compra barda; só o jogador, em "Escolher". Falta: o Apêndice e a planilha de itens são gerados dos dados
(conferir ao baixar os livros).

**O que já existe:**
- **Livro do Mestre da Fantasia:** 9.8 Combate montado (Cavalgar; a montaria age na iniciativa do dono e obedece
  com Comandar; carga com Encontrão ou lança de montaria; +2 de cima contra quem está a pé), 11.6 Montarias e companheiros
  (preço sem PP; o passo Companheiro e a tabela dos quatro pets; montaria leal vira Parceiro), 14.8 Forçar a montaria (galope, Fortitude, falhas), comida da montaria,
  carga (sela e alforjes no animal) e estábulo.
- **Livro do Mestre do Faroeste:** Cavalgar (não Veículos), forçar o galope, carga (sela, alforjes e coldre de rifle
  no animal), estábulo e veterinário.
- **Acessórios no catálogo:** Fantasia: sela (10 po) e alforjes (4 po). Faroeste: sela (\$25), alforjes (\$5) e
  coldre de rifle (\$3). Botas e perneiras são do cavaleiro, não do cavalo.

**Regras (da casa, aprovadas):**
1. **Sem sela:** –2 em Cavalgar (montar em pelo).
2. **Montar e desmontar:** ação de movimento. Com Cavalgar CD 15, vira ação livre (pular na sela).
3. **Animal sem treino de combate** (cavalo de montaria, pônei, mula): no turno em que há luta perto, Cavalgar CD
   10 como ação livre; se falhar, ele não obedece nesse turno (empina ou recua). Cavalo de guerra não testa.
4. **Atacar a montaria:** os inimigos podem mirar no animal, que usa as defesas da própria ficha. Montaria
   incapacitada derruba o cavaleiro (regra de queda que já existe na 14.8).
5. **Acessórios novos (Fantasia, preços do Livro do Jogador de D&D 5e):** sela militar (20 po: +2 em Cavalgar para
   não cair) e barda (armadura da montaria: a Proteção da armadura equivalente, preço ×4, peso ×2). Freio e rédeas
   ficam incluídos na sela, para não criar item sem efeito.
6. **Onde escrever:** Livro do Mestre da Fantasia (9.8) e do Faroeste, com um resumo no Livro do Jogador; os itens
   novos no `equipment.json`; a barda entra no cálculo da ficha do companheiro (Resistência).

### Pets por gênero (fichas a criar ou converter)
Feitos: cão, cavalo, coruja, lobo, mula, pônei e cavalo de guerra, mais os invocados (elemental menor, defensor de
aço e homúnculo). O que falta da lista abaixo está em "Pets: o que falta".
- **Fantasia:** cão e mastim, falcão, coruja, gato, pantera, mula, pônei e cavalo de montaria (o cavalo de guerra, o lobo, o lobo atroz e o urso já existem). Fonte: Guia do Mestre e derivados acima.
- **Faroeste:** cavalo de montaria, mula e cão. Fonte: Guia do Mestre, p. 223.
- **Escola de Magia:** coruja, gato e sapo, os bichos de estimação dos alunos. Quase sempre comprados, sem PP. Fonte: Guia do Mestre (coruja e gato) e sapo derivado do rato.
- **Chamado de Cthulhu:** cão. Fonte: Guia do Mestre, p. 223.
- **Cyberpunk:** cão robô ou drone, que pode ser outro tipo de companheiro (equipamento) e fica para depois.

### Saída da ficha
- ~~Página extra "Companheiro" no PDF~~ **Mudou na etapa 4:** cada animal sai num **PDF à parte**, com botão próprio e rota `/api/companheiro.pdf`, com habilidades, defesas, ataques, perícias e poderes do pet.
- No DOCX e no TXT, uma seção depois da ficha do personagem.
- A referência do personagem também explica os poderes e as vantagens do pet, e a vantagem usada (Parceiro ou Capanga).

### Ordem sugerida de implementação
1. Fichas dos pets com o custo em PP calculado e testado (base de tudo). **Feito o básico:** os pets ficam em
   `dados/comum/companheiros/` no formato de ficha do validador (não no bestiário, que guarda só valores finais),
   lidos por `core/geracao/companheiros.py`; Crescimento e Encolhimento são aplicados pela regra do Livro Básico.
   `tests/test_companheiros.py` confere cada pet contra os valores impressos no Guia e contra os limites do NP.
   Cadastrados: cão, cavalo, cavalo de guerra, coruja, gato, lobo, mula, pônei, rato e sapo (mais elemental menor, defensor de aço e homúnculo invocados). `core/validator.py` suporta "Atletismo baseado em Agilidade" (Benefício); faltam falcão, pantera e macaco.
2. Animal comprado: escolha nos passos de criação, desconto do dinheiro e página "Companheiro" no PDF, DOCX e TXT.
   **Feito:** o passo "Companheiro" lista os animais à venda no gênero (`companheiros.disponiveis`: o animal tem de
   ter um item com preço no equipamento do gênero, ligado pelo campo `compra` do JSON). Hoje: cão (mastim) e cavalo
   (cavalo de montaria) na Fantasia, cavalo no Faroeste e coruja, gato, rato e sapo na Escola de Magia; Cthulhu e Cyberpunk não têm.
   O animal é o **primeiro item pago**, sai do dinheiro e custa 0 PP; sem dinheiro, é erro claro. Sem pedido, a
   ficha sai idêntica à de antes (os 529 testes antigos passam sem ajuste). A ficha do companheiro vai numa página
   do PDF (antes da referência), numa seção do DOCX e do TXT, e o servidor a refaz pelo id (não confia no nome
   vindo da página). Testado também num navegador de verdade (Chrome sem janela). Sobras desta etapa:
   - **Preços (decidido, 26/11/2026):** ficam como estão, porque vêm das fontes do catálogo (Livro do Jogador de
     D&D 5e na Fantasia: cavalo 75 po, mastim 25, pônei 30; guia de faroeste: cavalo \$150, mula \$50). Mexer só no
     cavalo desequilibraria o resto da tabela. Conta feita com 3 sementes por foco, NP 5: na Fantasia o Aventureiro
     (150 po) gasta em média 90 po no kit; com o cavalo perde em média 1,4 item (o guerreiro pode perder a cota de
     malha), com o cão 0,5; do Burguês para cima não perde nada. O Camponês (30 po) não paga o cavalo. No Faroeste,
     o trabalhador (\$75) não paga o cavalo de \$150. É a escolha real "cavalo ou armadura" do Livro do Jogador.
   - **Aviso de dinheiro no passo (feito):** cada animal mostra "sobram X para o resto"; no sorteio de equipamento, o
     que não cabe no dinheiro aparece desabilitado ("não cabe em 30 po"). Em "Escolher", o animal entra na conta da
     compra e o excesso segue a regra de dívida ou pontos.
   - **Poderes do companheiro explicados (feito):** a página do companheiro (PDF, DOCX e TXT) explica cada poder em
     linguagem de mesa (campo `explicacao` no JSON do pet) e cada vantagem (texto do `vantagens.json`). O tamanho se
     explica sozinho pela conta do Livro Básico ("Já somado na ficha: Força +4, ...").
   - **Sela sem cavalo (corrigido):** o sorteio comprava a sela e os alforjes mesmo quando o cavalo não cabia no
     dinheiro (no Faroeste, quase todo trabalhador saía assim). Agora eles são devolvidos e o dinheiro volta
     (`_devolver_arreios_sem_montaria` em `core/geracao/player.py`).
   - **Carga (decidido):** a regra do motor fica. Sela e alforjes vão no animal; o resto só passa para a montaria se
     o personagem estourar a carga leve, o que no sorteio quase nunca acontece (o kit respeita a carga). Só aparece
     quando o jogador marca itens a mais em "Escolher".
   - **Cavalo do kit sem página (resolvido na etapa 4).**
   - **Testes de tela:** a tela foi conferida à mão num navegador; não há teste automático de interface no projeto.
   - **Regras de montaria e acessórios (feito):** ver "Montaria: regras e acessórios" abaixo.
3. Parceiro com PP: custo, teto e desabilitar o que não cabe. **Feito (27/11/2026):** segunda lista no passo
   Companheiro com todos os animais do gênero (`companheiros.parceiros`), inclusive os que não se compram (lobo,
   coruja na Fantasia; cão no Cthulhu). Só as regras do Livro Básico (vantagem Parceiro, p. 85-86): graduação = PP
   de ficha ÷ 5 (para cima), o animal respeita o NP do personagem (acima dele fica desabilitado, "a partir do NP
   X") e tem menos PP que o herói. **Decidido: sem teto da casa** (o 15% a 20% do desenho): o PP sai do orçamento
   do herói, que fica mais fraco na mesma medida, e o animal mais caro (lobo, 5 PP) é 7% do NP 5 e 17% do NP 2.
   A graduação fica fixa (o gerador não a sobe), entra no contador de PP da tela e a ficha do parceiro sai no PDF
   próprio ("_parceiro" no nome quando o mesmo animal também foi comprado). Testado num Chrome sem janela.
4. Cavalo automático no Faroeste e sorteio por arquétipo. **Feito (27/11/2026):** todo animal com ficha que acaba
   no equipamento ganha a página, venha do passo Companheiro, do kit do arquétipo ou de "Escolher"
   (`companheiros.do_equipamento`, `player._fichas_dos_animais`). O sorteio por arquétipo é o próprio kit: cavaleiro,
   paladino e patrulheiro (Fantasia), pistoleiro, caçador, xerife, fora-da-lei, médico e veterano (Faroeste) e o
   estudante (coruja, Escola de Magia) já compram o animal. A ficha passa a ter `companheiros` (lista; o servidor
   ainda aceita o `companheiro` antigo), com uma página por animal: o cão escolhido mais o cavalo do kit dão duas.
   A barda só vai em companheiro com `"montaria": true` (o cavalo), não no cão. **Decidido:** o Faroeste não força
   o cavalo para todos, porque o trabalhador (\$75) não paga um cavalo de \$150 (a escolha "cavalo ou o resto" da
   decisão de preços). **Também feito:** a ficha do animal saiu da ficha do personagem e virou um **PDF à
   parte**, um por animal, com botão próprio no cartão ("Baixar PDF do cavalo") e rota `/api/companheiro.pdf`; o zip
   leva os dois PDFs. No DOCX e no TXT, a ficha do animal continua depois da do personagem. Fichas novas, derivadas
   do Cavalo do Guia (p. 223) e marcadas como regra da casa (bloco `esperado` no lugar de `livro`): **cavalo de
   guerra** (NP 4, 14 PP: Luta 4 e Destemido, como o tipo do gerador de NPCs), **pônei** (NP 2, 2 PP: Crescimento
   2, Velocidade 3) e **mula** (NP 3, 9 PP: +1 For de cavalo de carga, Luta 1 para caber no NP, Velocidade 3; é o
   "burro ou mula" da Fantasia e a mula do Faroeste). O `cavalo_guerra.json` do bestiário foi refeito com a mesma
   ficha (saiu o "Atropelar"). Testado num Chrome sem janela: o botão aparece e baixa o PDF de uma página.
   **Ainda sem ficha:** cavalo de tração e camelo (Fantasia), que saem só como item.
5. Companheiro automático nas subclasses (Capanga ou Invocar). **Feito (27/11/2026):** os dons de Invocar da
   Fantasia ganharam o campo `"companheiros"` no `powers.json` e a ficha da criatura sai sozinha, num PDF à parte
   ("_invocado" no nome): Companheiro animal → lobo (cão no NP 2), Invocar elemental → Elemental menor,
   Defensor de aço → Defensor de aço, Servo homúnculo → Homúnculo (`companheiros.invocado_do_poder`: a primeira
   da lista que cabe no NP do dono e nos 15 PP por graduação do Invocar). As três criaturas novas são da casa
   (`"invocado": true`, fora da lista de Parceiro). Nada muda no custo do herói: o dom já era pago (Invocar 2,
   Heroico = 6 PP para 30 PP de criatura, o mesmo preço do Parceiro). Cada ficha de companheiro agora traz a
   regra de mesa da forma de posse (comprado, Parceiro ou Invocar: ação padrão, tonto, some incapacitado).
   **Não feito:** o Capanga (nenhuma subclasse pede) e o druida (a Forma selvagem é Morfar, não criatura).
6. Livros: seção de pets no Livro do Jogador de cada gênero e as regras da casa no Livro do Mestre. **Feito (27/11/2026):** Livro do
   Jogador da Fantasia (14.11 Animais e companheiros), do Faroeste (11.9 Cavalos, mulas e cães), da Escola de Magia
   (12.4 Animais de estimação) e do Cthulhu (O cão do investigador, no capítulo 12): as formas de ter o bicho, a
   tabela com NP, preço e custo como Parceiro, e a regra de mesa. As regras da casa ficaram no Livro do Mestre
   (Fantasia 9.8 e 11.6, Faroeste 5.8). Em 07/12/2026 entraram **gato**, **rato** e **sapo** em `dados/comum/companheiros/` (com suporte a *Atletismo baseado em Agilidade* em `validator.py`), atualizando a seção `12.4` do Livro do Jogador da Escola de Magia. O Livro do Jogador do
   Cthulhu traz uma regra da casa nova: diante do Mythos, o Guardião pode pedir um teste de Vontade do cão, e com
   falha ele foge.

### Pets: o que falta
- **Mastim:** o "cão (mastim)" da Fantasia usa a ficha do cão pequeno (Encolhimento 2). Falta o mastim derivado
  (+1 For, +1 Vig, sem Encolhimento).
- **Animais sem ficha:** cavalo de tração e camelo (Fantasia, só item); falcão e pantera (o falcão tem conta do Guia que não fecha); o familiar do mago. (Gato, rato e sapo foram cadastrados em 07/12/2026.)
- **Bestiário:** comparar `lobo.json` e `urso.json` com o Guia, para não haver duas versões do mesmo bicho.
- **Evolução na campanha:** o gerador ainda não aceita "pontos extras para o pet" (opção 6).
- **Regras da casa opcionais:** truques treinados e ordem como ação livre (opção 8), ainda não escritas.
- **Cyberpunk:** cão robô ou drone.
- **Conferir ao baixar os livros:** se o Apêndice e a planilha de itens mostram a sela militar e as bardas.
- **DOCX e TXT:** a ficha do animal ainda vai no mesmo arquivo do personagem; separar como no PDF, se o usuário
  quiser.

## Código de ficha montado por IA (desenho)
Ideia: o usuário pede, em linguagem natural, algo como "um mago de combate com foco em furtividade, misturando mago
com ladrão". A IA lê a documentação do sistema e devolve um código, o usuário o cola no app e a ficha sai pronta.
Não tem custo de API para o projeto e funciona com a IA que o usuário já usa.

### Por que não serve a semente atual
- A semente que o app já aceita (`semente` em `app.py`, `_rng`) só alimenta o `random.Random`. É um número opaco:
  nenhuma IA consegue calcular qual semente gera um "mago furtivo". Ela inventaria um número e o resultado sairia
  aleatório, parecendo proposital.

### O formato: um código que descreve as escolhas
- O código lista as escolhas da ficha, como uma receita. A semente vai junto só para reproduzir a mesma ficha:
  `MMP1 fantasia | mago/combate | np8 | pericias:furtividade+,enganacao+ | vantagens:ataque_furtivo | semente:4821`
- A documentação não é um catálogo de fichas prontas, é o **vocabulário de peças** (gêneros, arquétipos, focos,
  perícias, vantagens, poderes, com os IDs). A IA combina as peças na hora, então nenhuma combinação precisa ser
  cadastrada antes.
- Texto legível, não base64: o usuário consegue ler e corrigir, e LLMs erram muito ao codificar base64.
- Prefixo com versão (`MMP1`), para que códigos antigos continuem valendo quando o formato mudar.

### Partes
1. **Formato e leitor do código:** definir a gramática, ler o código e convertê-lo nos parâmetros de
   `player.gerar_personagem` (arquétipo, foco, NP, vantagens manuais etc.).
2. **Validação tolerante:** a IA vai errar IDs. O erro deve dizer o que está errado e sugerir os parecidos
   ("vantagem `ataque-furtivo` não existe; parecidas: `ataque_furtivo`"), para o usuário colar o erro de volta na IA.
3. **Campo "Colar código" nos passos de criação** e botão **"Copiar código"** em toda ficha gerada. O caminho inverso é útil
   mesmo sem IA: gerar, gostar da ficha e compartilhar o código.
4. **Documentação gerada dos dados:** uma ferramenta em `ferramentas/` exporta um `.md` por gênero a partir de
   `dados/`, com o formato, os IDs válidos, uma linha sobre cada peça e exemplos de pedido → código. Feita à mão,
   ela desatualiza e a IA passa a sugerir IDs que não existem. Disponível para baixar junto dos livros.
5. **Pesos para híbridos:** hoje o gerador trabalha com arquétipo + foco. Para uma mistura de verdade (mago que
   "puxa" para furtividade), o código precisa de prioridades (`pericias:furtividade+`) que o motor respeite ao
   distribuir os pontos. Sem isso, a IA só escolhe o arquétipo mais próximo e força algumas vantagens.

### Cuidados para não quebrar o motor
- **Sempre passar por `player.gerar_personagem`.** O leitor só traduz o código para os parâmetros que a função já
  aceita; nunca monta a ficha por fora. Assim continuam valendo todas as verificações atuais (NP mínimo, orçamento
  de PP, itens além do dinheiro, vantagens manuais). Colar um código equivale a preencher os passos de criação.
- **O código guarda o resultado dos sorteios, não só a semente.** Se guardar só a semente, qualquer mudança em
  `dados/` (uma vantagem nova, por exemplo) muda a sequência de sorteios e o mesmo código passa a gerar outra ficha.
  O "Copiar código" grava foco, variante, raça, divindade, vantagens e equipamento que saíram; a semente cobre só o
  que sobrar.
- **Sem pesos, comportamento idêntico bit a bit.** O código dos pesos não pode fazer nenhuma chamada extra ao `rng`
  quando não há pesos, porque isso desloca todos os sorteios seguintes. Os testes atuais usam sementes fixas
  (`random.Random(42)` etc.) e têm de passar **sem nenhum ajuste**; se um teste antigo precisar mudar, algo vazou.
- **Peso empurra, não manda.** O peso só aumenta a chance de uma perícia ou vantagem ser escolhida. Orçamento de PP,
  limites do NP e custos continuam os mesmos.
- **Testes novos:** um código colado gera a mesma ficha que os passos de criação com as mesmas escolhas; copiar o código de uma
  ficha e colá-lo de volta gera a ficha idêntica (ida e volta); códigos inválidos dão erro claro, nunca exceção.

### Cuidados para não quebrar o conceito do personagem
- **O núcleo da classe é intocável.** Os poderes, perícias e vantagens fixos do arquétipo e do foco entram sempre; os
  pesos só agem sobre os pontos livres. Um "mago furtivo" continua sendo mago, com a magia de combate do foco, e
  ganha furtividade com o que sobra.
- **Teto para o peso.** Os pontos puxados por pesos para fora do perfil da classe têm um limite (por exemplo, uma
  fração dos pontos livres), para o híbrido não esvaziar a função principal.
- **Pedido incoerente vira aviso, não ficha estranha.** Se o código pede algo que a classe não pode ter (uma
  vantagem restrita, um poder de outro arquétipo), o app avisa e sugere o arquétipo ou foco que tem aquilo, em vez
  de gerar uma ficha que contradiz a classe.
- **Medição de força.** Rodar a medição da versão 1.19.0 com fichas pesadas e conferir que ficam na faixa de ~0,7 a
  ~1,3 da mediana do NP. Combina com o "Aviso de equilíbrio na ficha" das ideias novas.
- **Documentação para a IA explica os limites.** O `.md` diz o que é fixo em cada classe e até onde os pesos vão,
  para a IA não prometer ao usuário uma mistura que o motor não entrega.

### A decidir
- Quais campos o código aceita na primeira versão (só o que os passos de criação já têm, ou já com os pesos).
- O que fazer com um código parcialmente válido: recusar ou gerar ignorando as peças erradas, com aviso.
- Se a documentação para a IA sai num arquivo por gênero ou num arquivo único.
- Ordem sugerida: partes 1 a 4 primeiro (já funcionam com o que o motor tem hoje), a 5 depois.

## Aventuras a serem criadas
- **Horror moderno: Vampiro: A Máscara e Delta Green (um gênero só):** juntar os dois num mesmo gênero de horror moderno, com agentes federais (Delta Green) e vampiros (Vampiro: A Máscara), mais as aventuras de cada um. A base é a pasta `dados/generos/delta_green/` (só `PREPARACAO_GENERO.md` por enquanto) e o Cthulhu inteiro (Sanidade d100, bestiário do Mythos, escudo). Falta decidir como o lado vampírico entra: clãs e disciplinas viram arquétipos/focos com poderes, e a Fome e a Humanidade precisam de uma regra de condição própria. Seguir a regra do projeto: para a mesa não há problema usar os nomes; se o projeto virar público, nome, termos e personagens têm de ser próprios (`dados/generos/IDEIAS_DE_TEMAS.md`).

## Escudo do Mestre
- **Fantasia, Faroeste, Cthulhu e Cyberpunk:** feitos (aba no site, impressão, PDF e planilha). Conteúdo em `dados/escudo/<gênero>.json`; o de Cthulhu e o de Cyberpunk são gerados por `ferramentas/criar_*_escudo.py` (edite o script, não o JSON). O do Cyberpunk resume o Livro do Mestre do gênero em 11 abas (uma página de PDF cada), com armas e modos de disparo, lesões críticas, Humanidade, NET, dinheiro e reputação; queda, tempo de viagem, veículos/montarias, carga e medidas são calculados dinamicamente em `features/escudo/escudo.py`.
- **Impressão pelo navegador:** a aba Viagem ocupa duas folhas. O PDF baixado tem uma página por aba (teste `test_regras_gerais_seguem_o_livro_basico`).
- **Letalidade escolhível:** Heroica, Equilibrada ou Mortal, num seletor da aba (vale para PDF e planilha). As tabelas de dano, Aflição e recuperação são geradas por `features/escudo/escudo.py`; o que muda por gênero fica em `"letalidade"` no JSON do escudo. Todos os Livros do Mestre com escudo explicam os três níveis (veja "Níveis de letalidade" em Livros).
- **Regras gerais dos escudos (resolvido):** ações, manobras, condições, dano, Aflição, pontos heroicos e Tratamento vêm de `ferramentas/escudo_mm.py`, conferido com o livro básico e com os Livros do Mestre. O script do Cthulhu usa o módulo; o `faroeste.json` foi corrigido com ele (as linhas próprias do faroeste, como tipos de disparo e recuperação por hora, saem do Livro do Mestre do gênero). A Aflição do faroeste voltou a ter o 4º grau, marcado [Casa], como no livro. O Cyberpunk já seguia o livro, e a fantasia estava certa.

## Gênero Chamado de Cthulhu (anos 20)
- **Implementação base concluída:** gerador de gênero ativado com dados completos (`dados/generos/cthulhu/` contendo `genero.json`, `equipment.json`, `player.json`, `archetypes.json`, `modules.json`, `complications.json`, `names.json`).
- **15 Ocupações clássicas e 6 faixas de crédito/riqueza:** Professor, Detetive, Médico, Jornalista, Antiquário, Veterano, Policial, Bibliotecário, Diletante, Membro do Clero, Escritor, Parapsicólogo, Enfermeira, Advogado e Criminoso.
- **Mecânica de Sanidade d100 integrada (`core/geracao/sanidade.py`):** cálculo inicial derivado de Vontade (`45 + 5 * Vontade`, teto 99 reduzido por Mythos), rolagem d100 (01 sucesso automático, 100 desastre / 96-100 para SAN < 50, perda >= 5 com teste de Intelecto CD 10 para insanidade temporária, perda no dia >= 20% para insanidade indefinida).
- **Página 3 no PDF da Ficha (Registro de Sanidade):** implementada em `core/export/sanidade_pdf.py` e anexada automaticamente em `core/export/pdf_export.py`. Traz contador visual de 00 a 99, estatísticas vitais, regras resumidas de Sanidade, tabela d10 de Acessos de Loucura, registro diário de Sanidade (ponto de ruptura), registro de Fobias e Manias, e diário de Criaturas e Tomos do Mythos. Cabe numa folha mesmo com complicações longas.
- **Escudo do Mestre (Site, PDF e XLSX):** 8 abas especializadas em `dados/escudo/cthulhu.json` cobrindo testes investigativos, combate nos anos 20, condições, aba dedicada de Sanidade & Horror, viagens e veículos de 1920 (Ford Modelo T, Packard, trem), perigos/explosivos e serviços da metrópole (hotéis, hospitais, speakeasies).
- **Testes automatizados:** `tests/test_cthulhu.py` e `tests/test_escudo.py` com validação de dados, cálculos, geração de PDFs, planilhas e rotas web. Na revisão de 12/11/2026 a suíte tinha 469 testes, todos passando.
- **Bestiário do Mythos integrado ao sistema de Bestiário (`dados/bestiario/cthulhu/`):**
  - 7 criaturas cadastradas sob regras estritas de M&M 3e e testadas de NP 1 a 20:
    1. Cultista Iniciado (NP 2, Humanoide, Lacaio, padrão da família Cultista)
    2. Cultista Fanático (NP 3, Humanoide, Bruto / Lacaio)
    3. Sumo Sacerdote do Culto (NP 5, Humanoide, Líder / Conjurador / Chefe)
    4. Carniçal dos Mythos (NP 4, Aberração, Emboscador / Lacaio)
    5. Profundo (NP 5, Aberração, Soldado / Predador)
    6. Mi-Go (NP 6, Aberração, Conjurador / Voador)
    7. Shoggoth (NP 9, Aberração, Bruto / Chefe Solo, Tamanho Enorme)
  - Filtro por gênero "Chamado de Cthulhu" na aba do Bestiário, rotas de API, exportação DOCX agrupada/multi-cópia e geração de PDFs editáveis.
- **Revisão de regras (10/11/2026):** escudo, página de Sanidade e bestiário alinhados ao M&M 3e e ao CoC 7e. As tabelas de Sanidade (acessos, durações, recuperação, ponto de ruptura) têm fonte única em `core/geracao/sanidade.py`. As criaturas ganharam o campo `sanidade` (perda "x/y"). O cultista usa "Especialidade: Mythos de Cthulhu", que reduz a SAN máxima.
- **Regra própria do projeto:** a tabela d10 de acessos de loucura com efeitos em condições de M&M foi redigida para o projeto (não vem do livro).
- **Escudos conferidos com o livro básico (Moribundo, Caído, Aflição):** faroeste e Cthulhu usavam Moribundo com CD 10 (+1) e três sucessos; agora seguem o livro e os Livros do Mestre (Fortitude CD 15, dois graus de sucesso estabilizam, três graus de falha somados matam). A Aflição usa a tabela do livro (três graus); fantasia e faroeste acrescentam um 4º grau marcado [Casa], como nos livros deles. Caído dá –5 à distância contra o alvo.
- **Livros publicados (aguardam revisão editorial):** Livro do Jogador (`dados/livros/cthulhu_jogador.md`) e Livro do Mestre (`dados/livros/cthulhu_mestre.md`) criados segundo `dados/generos/cthulhu/PREPARACAO_LIVROS.md` e integrados ao download `.docx`. Aguardam leitura editorial do usuário.

## Gênero Escola de Magia (inspirado em Harry Potter)
- **Implementação base e revisão concluídas:** gênero ativado em `dados/generos/escola_de_magia/` via `ferramentas/criar_escola_de_magia_base.py` (`genero.json`, `equipment.json`, `powers.json`, `player.json`, `archetypes.json`, `modules.json`, `complications.json`, `names.json`), com os 4 pets escolares com ficha própria em `dados/comum/companheiros/` (`coruja.json`, `gato.json`, `rato.json`, `sapo.json`).
- **93 feitiços e dons com custos em M&M 3e:** feitiços de varinha baseados em `Tabela de magias.pdf` e `harry-potter-diagramado-e-expandido-biblioteca-elfica.pdf` (incluindo Maldições Imperdoáveis e *Fogo Maldito* marcados com `so_npc: true` e filtrados do seletor de jogador em `core/geracao/player.py`), mais `Aparatação` e 8 dons de nascença/talentos raros fora do arranjo (`metamorfomago`, `animago`, `ofidioglota`, `oclumencia`, `visao_profetica`, `irrastreavel`, `sangue_de_gigante`, `magia_nao_verbal`). Feitiços utilitários e dons não ofensivos usam catálogos sem ataque para não criar ataques falsos nem alterar defesas na ficha; feitiços de ataque mirados usam `Combate à Distância: Varinha`. Todos os feitiços de varinha usam o Arranjo `"Varinha"` com falha **Removível** (`-1 PP`): o jogador ganha **1 PP por missão** na escola e aprende 1 feitiço novo no arranjo.
- **4 Casas + Visitante como pacotes base (2 PP):** Grifinória, Corvinal, Lufa-Lufa, Sonserina e Sem Casa (Adulto/Visitante), livres para os 2 arquétipos (`Estudante` com 5 focos e `Bruxo formado` com 6 focos: *Auror*, *Curandeiro*, *Professor/Pesquisador*, *Inominável*, *Jogador de Quadribol Profissional* e *Comerciante/Alquimista do Beco*).
- **NPCs e módulos validados:** 4 arquétipos de NPC (`estudante_rival`, `monitor_escolar`, `bruxo_das_trevas`, `auror_patrulha`) e 3 módulos (`duelista_treinado`, `batedor_vassoura`, `especialista_azaracoes`) equilibrados nos limites de NP para todos os estilos.
- **Livros do Jogador, do Mestre e das Magias publicados (`dados/livros/escola_de_magia_jogador.md`, `escola_de_magia_mestre.md` e `escola_de_magia_magias.md`):** completos com regras de M&M 3e, Arranjo da Varinha e evolução de 1 PP/missão, os **93 feitiços e dons** detalhados um a um com blocos dinâmicos `{{poder:...}}`, Mapa de Relacionamentos de *Mecha & Mangá*, Taça das Casas, provas (N.O.M.s/N.I.E.M.s), regras completas de **Quadribol** (*Quadribol Através dos Séculos*: as 4 posições, bônus de passe, Balaços, Pomo de Ouro, as 12 Manobras Clássicas e as 10 Faltas Mais Comuns), Poções, Maldições Imperdoáveis, exemplo de ficha real (**Cedric Spinnet**, NP 2) e apêndice automático. Também atualizados os termos da segunda folha de detalhes (`core/referencia.py`: *Incurável*, *Persistente*, *Sutil*, *Incontrolável*, *Metamorfo*, *Progressivo* e varinha personalizada).
- **Planilhas `.xlsx` de Escola de Magia (`armas.xlsx`, `itens.xlsx`, `poderes.xlsx` e `pocoes.xlsx`):** geradas dinamicamente via `features/materiais/planilhas.py` (com filtro por loja do Beco Diagonal / Hogsmeade na aba *"Por comércio"*) e `ferramentas/criar_escola_de_magia_pocoes.py` (`dados/generos/escola_de_magia/pocoes.xlsx` e `alquimia.json`, sincronizados com `equipment.json`).
- **Escudo do Mestre (`dados/escudo/escola_de_magia.json`):** gerado por `ferramentas/criar_escola_de_magia_escudo.py` (8 abas, letalidade padrão Heroica). Inclui abas dedicadas de **Magia e Varinha** (progressão de 1 PP/missão), **Relacionamentos** (*Mecha & Mangá*, pp. 122–124) e **Quadribol** (posições, 12 manobras e 10 faltas).
- **Testes automatizados:** `tests/test_escola_de_magia.py`, `tests/test_livros.py` e `tests/test_escudo.py`.
- **Rolagem de Eventos (feito):** `dados/viagem/escola_de_magia.json`, gerado por `ferramentas/criar_escola_de_magia_viagem.py`. Áreas por nível de perigo (Rotina, Fora de hora, Proibida, Mortal), lugares (Corredores, Masmorras, Jardins e lago, Floresta, Vilarejo), situações de aluno (em incursão, escondido, lugar protegido), 48 eventos e 26 criaturas. As criaturas usam os arquétipos de NPC do gênero ou fichas equivalentes do bestiário de fantasia, com a adaptação descrita em `ficha_base`; quando o Bestiário Harry Potter existir, troque os `bestiario_id` no script. Ainda não há planilha `.xlsx` de mesa, como a da fantasia.
- **Próximos passos (pendências futuras de Escola de Magia):**
  - **Bestiário Harry Potter (`dados/bestiario/escola_de_magia/`):** criar `ferramentas/criar_escola_de_magia_bestiario.py` usando `referencias/harry potter/Animais Fantasticos e Onde Habitam.pdf` (classificação `X` a `XXXXX` do Ministério da Magia) e comparando com fichas equivalentes do bestiário de Fantasia/D&D (ex.: *Diabrete da Cornualha*, *Trasgo Montanhês*, *Hipogrifo*, *Acromântula*, *Lobisomem*, *Testrálio*, *Dementador* e *Basilisco*).
  - **Quiz do Chapéu Seletor (10 perguntas) no gerador (feito, 07/12/2026):** bloco recolhível opcional no passo Raça/Casa (`dados/generos/escola_de_magia/player.json` via `criar_escola_de_magia_base.py`, validação em `core/data_loader.py`, exposição em `app.py` e UI interativa com placar e desempate em `templates/abas/jogador.html`, `static/js/features/jogador/` e `static/css/style.css`), além da tabela completa e regras de condução na seção `3.7` do Livro do Mestre (`dados/livros/escola_de_magia_mestre.md`).
  - **Afinidade e Personalização da Varinha (0 PP) no gerador (feito, 07/12/2026):** escolha ou sorteio opcional de núcleo (Unicórnio, Coração de Dragão, Pena de Fênix, Serpente dos Rios, Veela, Outro), madeira (Calendário Celta + personalidade), comprimento e flexibilidade (`dados/generos/escola_de_magia/player.json`, `core/data_loader.py`, `core/geracao/player.py`, `core/formatter.py`, `app.py`, `templates/abas/jogador.html`, `static/js/features/jogador/`), custando **0 PP** sem afetar orçamento nem limites de NP, e documentada no Livro do Mestre (`5.5`), Livro do Jogador (`10.4`) e Escudo (`criar_escola_de_magia_escudo.py`).
  - **Catálogo de vassouras e posição de Quadribol na ficha (feito, 07/12/2026):** `equipment.json` (via `criar_escola_de_magia_base.py`) agora inclui os 3 níveis básicos mais **7 modelos clássicos** (*Shooting Star*, *Cleansweep 5*, *Comet 260*, *Cleansweep 7*, *Nimbus 2000*, *Nimbus 2001* e *Firebolt* com Voo 6), além do bloco opcional **Posição de Quadribol (0 PP)** no passo *Armas e itens* (`Artilheiro`, `Goleiro`, `Batedor`, `Apanhador`) exibido na ficha, no TXT e na folha de referência (`core/referencia.py`).
- **Pacote de regras básicas de M&M 3e nos livros e Escudo (feito, 07/12/2026):** adicionadas **Contramágica** (*Contra-atacando Efeitos*, Livro Básico cap. 6), **Quebrar Objetos e Portas** (cap. 8: Varinha Res 3, Porta Res 5, Fechadura Res 7, Pedra Res 9–10), **Perseguições** (de vassoura e nos corredores: 6 graus de sucesso, +2/+5 por Velocidade, fuga por Furtividade e complicações 1d10), **Luz, escuridão e quedas de vassoura** (penumbra –2, breu –5, alcance de *Lumus*/*Lumos Maxima*, Acrobacia CD 15 e *Aresto Momentum*), **Medo, Pavor e Mácula das Artes das Trevas** (Vontade / *Destemido* imune / Mácula do Apêndice III) e **Tempo livre escolar** (estudar, treinar Quadribol, poções, investigar) no Livro do Mestre (`3.6`, `5.6`, `6.4`, `6.5`, `10.6`), Livro do Jogador (`3.7`) e Escudo (`criar_escola_de_magia_escudo.py`).

### Comparação com o sistema Harry Potter da Biblioteca Élfica (07/12/2026)
Confronto de `referencias/harry potter/harry-potter-diagramado-e-expandido-biblioteca-elfica.pdf` (o *Broomstix* traduzido e expandido) com os livros, o Escudo e os dados da Escola de Magia, priorizando as mecânicas nativas de M&M 3e (**Artífice** 3e, **Sequência de Desafio** do *Guia do Mestre*, **Morfar** e modificadores do Livro Básico). Todos os 7 itens abaixo foram **implementados em 07/12/2026**:

1. **Preparar poções como invenção e Teste Estendido (feito — Livro Básico 3e pp. 79, 153–154, *Artífice*; *Guia do Mestre*, *Cenas de Desafio*):**
   - **Preparo rotineiro vs. Teste Estendido:** receitas conhecidas sem pressão usam teste único ou *Teste de Rotina*; poções difíceis, longas ou sob pressão usam **Sequência de Desafio** (`4/2`, `6/3`, `10/5`), aceitando *Teste de Equipe* e perícias auxiliares.
   - **Receita nova / personalizada:** exige a vantagem **Artífice** (usando `Especialidade: Poções` no lugar de `Tecnologia`): Projeto (`1 h/PP`, CD `10 + PP`), Construção (`4 h/PP`, CD `10 + PP`, `–5` por graduação de tempo cortada), Improviso às pressas (`1 PH`, pula Projeto, `1 rodada/PP`, CD `15 + PP`), Defeito em 3+ graus de falha ou 1 natural e duração de 1 cena/dose. Encantamentos seguem **Ritualista** (`Especialidade: Teoria Mágica`: `4 h/PP`, `10 min/PP`, improviso CD `15 + PP` com `1 PH`).
   - Aplicado no Livro do Mestre (6.3), Livro do Jogador (9.1 e 10.4), Escudo (`criar_escola_de_magia_escudo.py`), `alquimia.json` e `pocoes.xlsx` (com colunas `Custo (PP)` e `Sequência de Desafio`), além de `"Artífice"` no gerador (`criar_escola_de_magia_base.py`).
2. **Desafios em sequência / Teste Estendido (feito — *Guia do Mestre*, *Cenas de Desafio* e *Corações & Mentes*):** documentado no Livro do Mestre (2.3 e 3.5) e no Escudo (aba Testes) com escala `4/2`, `6/3` e `10/5` para N.O.M.s, N.I.E.M.s, prova de Aparatação, pesquisa na biblioteca, detenção na Floresta e poções difíceis.
3. **Modificadores de varinha e magia (feito — Livro do Mestre 5.5, Livro do Jogador 10.4 e Escudo):** *Sutil 1* (não-verbal, CD 20), varinha alheia (`–2`), quebrada (`–5` ou *Inconstante*), sem varinha (*Esforço Extra* a `–5`), afinidade (`+2/–2`), Artes das Trevas com *Incurável* (exige *Cura Persistente* / *Vulnera Sanentur*), *Exige Teste* (Patrono/Aparatação) e *Deflexão* com *Refletir*/*Redirecionar*, além de notas opcionais para manobras apressadas [Casa], *Priori Incantatem* e falha de tecnologia trouxa.
4. **Dons de nascença e talentos raros (feito — Livro do Jogador 10.5 e `powers.json`):** tabela completa no Livro do Jogador (usando **Morfar** no lugar de *Morfo* e **Artífice**/**Ritualista**), além de 8 dons adicionados em `powers.json` fora do arranjo (`metamorfomago`, `animago`, `ofidioglota`, `oclumencia`, `visao_profetica`, `irrastreavel`, `sangue_de_gigante`, `magia_nao_verbal`).
5. **Regras de mundo (feito — Livro do Mestre seção 10, Livro do Jogador 7, `complications.json` e `player.json`):** Leis de Gamp, ferimento mundano vs. mágico vs. *Incurável*, Classificação do Ministério `X`–`XXXXX` por faixa de NP, Luto (7 estágios), Dilemas e Testrálios, Virtude da Casa (`+2` ou Complicação), quadro opcional de 10 perguntas do Chapéu Seletor (Livro do Jogador 7), 3 novos focos de `Bruxo formado` (`inominavel`, `quadribol_pro`, `comerciante_beco`), complicações de adulto (`licantropia`, `desfigurado_maldicao`, `danos_psiquicos`, `ovelha_negra`, `ruina_financeira`, `luto_dilema`, `virtude_da_casa`) e notas sobre Obscurial e Inferius.
6. **Feitiços que faltam (feito — `powers.json` passou de 57 para 93 entradas):** todos os 28 feitiços adicionados no Arranjo da Varinha (`impedimenta`, `diffindo`, `confringo`, `expulso`, `flipendo`, `levicorpus`, `liberacorpus`, `locomotor_mortis`, `rennervate`, `ferula`, `vulnera_sanentur`, `sectumsempra` *Incurável*, `legilimens`, `protego_maxima`, `repello_trouxatum`, `fidelius`, `fogo_maldito` `so_npc`, `geminio`, `impervius`, `scourgify`, `relashio`, `flagrate`, `duro`, `portus`, `piertotum_locomotor`, `lumos_maxima`, `descendo`, `defodio`), mais os 8 dons.
7. **Mapa de Relacionamentos (feito — Livro do Jogador 11, Livro do Mestre 4 e Escudo):** adicionados os passos 1 a 4 do *Mecha & Mangá* (lista de elenco 1–20, atribuição unilateral, rolagem de espaços livres), corrigida a explicação da linha `19–20` (rolagens separadas para Natureza e Direção) e incluída a regra de esgotamento emocional por Presença/Prontidão. (Um bloco próprio na ficha fica opcional para o futuro.)
- **Já coberto, nada a fazer:** Quadribol (árbitro, manobras e faltas), moedas, Taça das Casas e letalidade (Livro do Mestre 8.4 já tem Heroico, Equilibrado e Mortal). Ficam pendentes apenas o **Bestiário Harry Potter** e a planilha `.xlsx` de eventos/viagem.

## Gênero Star Wars (Era da Rebelião)
- **Extração do Saga (feito, 30/11/2026):** `dados/generos/star_wars/fonte/saga/` tem 12 JSON fiéis ao *Star Wars Edição Saga*, sem conversão. Cada um tem um campo `duvidas` com erros do OCR e do livro. A lista principal está em `dados/generos/star_wars/PREPARACAO_GENERO.md`.
- **Gerador (feito, 30/11/2026):** `ferramentas/criar_star_wars_base.py` grava os JSON do gênero e `tests/test_star_wars.py` cobre o gênero. Decisões aprovadas: Era da Rebelião como padrão, a Força como arranjo limitado pelo teto de 35%, Lado Sombrio só para NPCs, espécies como pacotes pelo custo, Wookiee Grande, classes heróicas com as árvores de aptidões como especializações. O dróide jogável mantém o Vigor (o chassi), porque o gerador de PJ ainda não aceita habilidade ausente.
- **Falta / Feito:**
  - **Tabela de naves (feito, 30/11/2026; hiperespaço e M&M 3e oficial em 05/12/2026):** `ferramentas/criar_star_wars_naves.py` grava `dados/generos/star_wars/naves.json` com as 18 naves e veículos do Saga convertidos para fichas de veículo do livro básico (Tamanho, Força, Velocidade na atmosfera e no espaço, Defesa, Resistência com escudos, armas, hiperpropulsor, custo em pontos de equipamento e preço em créditos), as regras oficiais de combate de veículos do M&M 3e (*Livro Básico* caps. 4 e 7 + *Manual dos Mecanismos Lite* pp. 138–141: Teste de Controle, Manobra Evasiva, Fintar com Veículos, Perseguição com Aumentar a Aposta, Veículos Capangas e Durável; conserto improvisado e críticos 1d20 opcionais), e a tabela completa de **tempos de viagem no hiperespaço** (por distância em anéis e classe do hiperpropulsor `×0,5` a `×4`, mais rotas e astronavegação da Tabela 13-1 do Saga). Falta **mostrar a tabela no Livro do Mestre** (no Escudo já entra nas abas Naves e Viagem).
  - **Escudo do Mestre (feito, 30/11/2026; atualizado em 05/12/2026):** `ferramentas/criar_star_wars_escudo.py` grava `dados/escudo/star_wars.json`, e o escudo aparece na aba do site e no download em PDF e planilha. Tem 9 abas: Testes, Combate, Armas, Condições, A Força e o Lado Sombrio, Naves, Viagem (incluindo tempos no hiperespaço e astronavegação), Galáxia e créditos, e Comércio e contrabando. A letalidade padrão é Equilibrada. A trilha do Lado Sombrio é a Pontuação do Lado Sombrio do Saga, com limite [Casa] de 10 + 2 × Prontidão; os Pontos de Força viram pontos heroicos (a penitência custa 1).
  - **Lado Sombrio na ficha (feito, 30/11/2026):** `core/geracao/lado_sombrio.py` centraliza o cálculo (`10 + 2 × Prontidão`, estados *Na luz / Manchado / Sombrio*) e as tabelas/textos compartilhados com o escudo. Integrado aos geradores de PJ e NPC (`player.py` e `generator.py`), à tela (`static/js/app.js`), ao TXT (`formatter.py`), ao DOCX (`docx_export.py`) e ao PDF com página dedicada (`core/export/lado_sombrio_pdf.py` em `pdf_export.py`).
  - **Viagem espacial e hiperespaço (feito, 05/12/2026):** `ferramentas/criar_star_wars_viagem.py` gera `dados/viagem/star_wars.json` (48 eventos em 8 tipos, 19 encontros espaciais, 9 condições espaciais em 4 tipos de rota e rótulos temáticos opcionais em `features/viagem/viagem.py`). Enquanto o Bestiário de Star Wars não existe, os encontros apontam para os arquétipos de NPC do gênero ou para as naves de `naves.json` (`bestiario_id: null`).
  - **Comércio e contrabando (feito, 01/12/2026; ligado ao hiperespaço em 05/12/2026):** `ferramentas/criar_star_wars_comercio.py` grava `dados/generos/star_wars/comercio.json`, e o escudo ganhou a aba "Comércio e contrabando". São 7 regiões com tarifa, fiscalização e atracação, 10 mercadorias com preço por tonelada e as regiões em que são baratas ou procuradas, o humor do mercado (d20), a negociação, o frete, cinco esconderijos, a inspeção na alfândega, o suborno e o que acontece com quem é pego. Ligado aos saltos (`saltos`) e tempos de hiperespaço por classe/região. As restrições e o mercado negro vêm da Tabela 8-2 do Saga; o resto é [Casa] e precisa ser testado na mesa (preços e lucro de uma corrida). Falta levar a regra para o Livro do Mestre quando ele existir.
  - **Planilhas `.xlsx` de equipamento e poderes (feito, 05/12/2026):** `features/materiais/planilhas.py` gera `armas_star_wars.xlsx` (43 armas em 3 folhas + Como ler), `itens_star_wars.xlsx` (51 itens + Por comércio com os 94 itens + Tabela de medidas) e `poderes_star_wars.xlsx` (30 poderes com rótulos próprios da Força e do Lado Sombrio).
  - **Livros do Jogador e do Mestre (feito, 05/12/2026):** `dados/livros/star_wars_jogador.md` e `dados/livros/star_wars_mestre.md` publicados com as regras do M&M 3e, as 3 Eras (cap. 15) e Gazeta Galáctica (cap. 13) do Saga, exemplo real de ficha (Crix Varth, NP 6) e apêndice automático em `features/materiais/livros.py` incluindo catálogos de **Naves, veículos e hiperespaço** e **Comércio galáctico e contrabando**. Aguardam leitura editorial do usuário.
  - **Bestiário (por último):** `dados/bestiario/star_wars/`, com as 7 bestas, os 14 arquétipos e as 4 espécies de `fonte/saga/bestiario.json` (e dróides de `droides.json` como Construtos sem Vigor e com Imunidade a Fortitude). Depois que existir, ligar os `bestiario_id` em `criar_star_wars_viagem.py`.
  - **Velha República (adiado):** o *KOTOR Campaign Guide* é um scan em inglês sem texto. O OCR parou em 34 de 226 páginas; como retomar está no `PREPARACAO_GENERO.md`.
  - **Dróide jogável sem Vigor:** quando o gerador de PJ aceitar habilidade ausente, trocar o pacote pelo Construto do livro básico.

## Gênero Ben 10: Encanadores (em validação, 10/12/2026)
Convertido do playtest gratuito do *Ben 10 Beyond RPG* (`referencias/b10/`, fora do git). Gerador: `ferramentas/criar_ben10_base.py`; testes: `tests/test_ben10.py`; decisões: `dados/generos/ben10/PREPARACAO_GENERO.md`; Livro do Mestre: `dados/livros/ben10_mestre.md`. Tudo foi feito sem jogar. **Falta validar na mesa e no navegador:**
- **Tier → NP:** D 6, C 8, B 10, A 12, S 14 (padrão NP 6). Conferir se um recruta Tier D em NP 6 tem o tamanho certo frente às ameaças do episódio do playtest.
- **Atributos:** Precisão → Destreza; Mente → Intelecto e Prontidão; Espírito → Presença. Energia, Defesa, bônus de ataque e dado de tier não existem no M&M.
- **Espécies:** custo e poderes raciais das 7 do playtest (o Galvan é Pequeno, Int +3 e Vig –1) e das 7 [Casa] (Petrosapiano, Lepidopterrano, Metanosiano, Arburiano Pelarota, Anodita, Osmosiano, Appoplexiano). As Aptidões Evolutivas acompanham o NP; o playtest só traz o grau 1.
- **Código novo das espécies:** `implantes` (essenciais e opcionais) e `complicacao` na raça (`core/geracao/player/foco.py`, `gerador.py`, `core/data_loader/validacao.py`, `features/pagina/opcoes.py`). Na tela, `vantagens.js` e `formulario.js` mostram as aptidões da espécie junto com as da classe. **Não foi testado num navegador de verdade:** trocar de espécie com a ficha aberta e conferir se a lista de aptidões muda.
- **Arquétipos e estilos:** os 5 do playtest (Falha → complicação fixa; Bônus → vantagem; Habilidades de Arquétipo → 3 estilos cada) e o **Portador do Omnitrix** [Casa].
- **Omnitrix (refeito em 11/12/2026, decisão do usuário):** o poder é do **relógio**, não do portador: Dispositivo com a falha **Removível** (Morfar 2 + Metamorfo: 10 PP + modelo do relógio + **metade do NP de cada alien**, –1 PP a cada 5). Cada forma é uma **ficha fixa** da espécie, com NP, arquétipo e estilo fixos (`FORMAS_DO_OMNITRIX` no script) e semente própria: Quatro Braços sai igual para qualquer portador. **Quem limita o NP do alien é o modelo do relógio** (variante do estilo, `MODELOS_DO_OMNITRIX`: Protótipo até NP 8, Omnitrix 10 (+2 PP), evoluído 12 (+4), supremo 14 (+6)), não o NP do portador: um humano NP 6 pode ter um alien NP 10. Isso passa do Metamorfo do livro (forma com mais PP que o personagem), daí o preço maior por alien. Progressão: PP de aventura compram aliens novos e upgrades; o mestre pode dar modelo novo pela história. NP das espécies: 6 Pyronite, Tetramand, Galvan; 8 Kineceleran, Petrosapiano, Lepidopterrano; 10 Necrofriggiano, Metanosiano, Auguraviano; 12 Arburiano, Osmosiano, Anodita; 14 Appoplexiano. A forma não paga o Omnitrix de novo. Formas na criação = metade do NP, com as preferidas do estilo primeiro. **Recarga em rodadas [Casa]** (o playtest não tem regra de Omnitrix): a forma dura 10 rodadas (uma cena fora de combate) e o relógio recarrega por 10; a complicação deixa o mestre cortar antes. Código: `core/geracao/player/formas.py`, `custo_removivel` em `core/poderes.py`. **Conferir:** se metade do NP por alien é o preço certo para um alien mais forte que o portador, se 10 rodadas é a medida certa, a tabela de NP das espécies e os cartões das formas num navegador de verdade.
  - **Pendências do Omnitrix (11/12/2026):**
    - **Navegador:** o campo *Modelo do relógio* (variante dos estilos do Portador) e os cartões das formas não foram abertos num navegador de verdade, só testados no Python.
    - **Preços [Casa] para validar na mesa:** metade do NP por alien, +2 PP por degrau de modelo (`MODELOS_DO_OMNITRIX`) e a tabela de NP, arquétipo e estilo de cada espécie (`FORMAS_DO_OMNITRIX`). Todos foram escolhas do Claude, sem teste na mesa.
    - **Fichas dos aliens não congeladas:** saem do gerador com semente fixa. Se uma regra do gerador mudar, a ficha do alien muda junto. Se a mesa quiser fichas imutáveis, gravar as fichas prontas num JSON.
    - **Progressão no site:** o gerador só cria o portador no início (metade do NP em aliens). Comprar um alien novo com PP de aventura ou fazer upgrade do relógio é só regra de mesa; não há tela para isso.
    - **Escudo do Mestre:** levar a tabela de modelos, o preço por alien e a regra das 10 rodadas para o escudo quando ele for feito.
- **Equipamento:** custos em pontos de equipamento (blaster 7, trajes com Proteção 2 e 3 etc.).
- **Ameaças:** Capanga (NP 4/6), Brutamontes (6/10), General (6 = Mercenário Sotoraggiano; 10), Caçador (8). Conferir contra as fichas do episódio do playtest.
- **Regras de mesa só no Livro do Mestre** (seções 4 e 7, todas [Casa]): Tensão → CD (12/15/18/21/26 → 10/15/20/25/30), Cenas de Resgate com relógios de 4/6/8 partes, interlúdios, Pontos de Vilão, Dado Omni opcional, turbinadas alienígenas e os truques das ameaças.
- **Falta fazer:** Escudo do Mestre (com as regras acima), Bestiário (Incurseanos, biodróides, Cavaleiros Eternos, feras de Undertown), Livro do Jogador, planilhas e os graus 2 a 5 das Aptidões quando o livro completo sair.

### Ben 10: mecânicas do M&M a incorporar (levantamento de 10/12/2026)
Comparação de `dados/livros/ben10_mestre.md` com o Livro Básico de M&M 3e e os suplementos de `referencias/mutantes e malfeitores/` (`Guia do Mestre de Jogo.pdf`, `Manual dos Mecanismos Lite.pdf`, `Cosmic Handbook.pdf`, `superteam-handbook-pdf-pr_689cee7f63a31d94a9b68d636414d7eb.pdf`):

1. **Façanhas de Poder (*Power Stunts*) e Arranjos (Livro Básico, cap. 1 e 6):** o livro só cita "façanha de poder" em Esforço Extra sem explicar como funciona, e apenas o Necrofriggiano usa `arranjo` em `powers.json`. Explicar Façanhas de Poder e Efeitos Alternativos (1 PP) — inclusive para Pyronite, Petrosapiano, Metanosiano e Anodita — dá versatilidade à biologia alienígena e compensa o playtest só ter o grau 1 das Aptidões.
2. **Regras de Invenção (*Inventing* — Livro Básico, cap. 4 + *Manual dos Mecanismos Lite*):** Galvan e Tecnocérebro já recebem a vantagem **Inventor**, mas o livro não traz a mecânica (projetar com Tecnologia CD 10 + PP, construir e improvisar em cena gastando 1 Ponto Heroico).
3. **Veículos, Naves e Perseguições (Livro Básico, cap. 7 + *Manual dos Mecanismos Lite* + *Cosmic Handbook*):** a van Lata-Velha e a pilotagem de naves são citadas sem regras. Reaproveitar a base de `star_wars_mestre.md` adaptando para naves dos Encanadores, cruzadores Incurseanos e a Lata-Velha.
4. **Instalações / Quartéis-Generais (Livro Básico, cap. 7 + *Manual dos Mecanismos Lite*):** expandir a seção 4.4 para permitir montar o Posto dos Encanadores ou a Lata-Velha com Pontos de Equipamento compartilhados (celas de contenção, laboratório, enfermaria, computador ligado à Extranet, hangar, segurança e camuflagem).
5. **Contrapor Poderes (*Countering* — Livro Básico, cap. 6):** teste oposto de graduação de poder (ação padrão, ação preparada ou Ponto Heroico) para confrontos elementais e energéticos (fogo vs. gelo, escudo vs. rajada, hackear campo de força).
6. **Recuo (*Knockback*), Quebrar Objetos (*Smash*) e Dispositivos (*Removível*):** Recuo (*Guia do Mestre*) para impacto de desenho animado; Quebrar Objetos e resistência de materiais (Livro Básico, cap. 7/8) na tabela de combate; e regra explícita de Dispositivos (*Removível* / *Facilmente Removível*, –1 ou –2 por 5 PP) para diferenciar itens exóticos (como o *Relógio Cronossalto*) de Equipamento comum.
7. **Ambientes Cósmicos e Perigos Alienígenas (Livro Básico, cap. 8 + *Cosmic Handbook*):** regras de vácuo/sufocamento, gravidade zero/alta, radiação e temperaturas extremas para valorizar as imunidades raciais e o traje selado.
8. **Construtos e Regras de Tamanho (Livro Básico, cap. 6/7):** converter dróides/robôs como o *Biodróide de assalto* para Vigor Ausente + Imunidade 30 (Fortitude) reparados com Tecnologia, e documentar os modificadores de tamanho (para o Galvan Pequeno e espécies gigantes/minúsculas).
9. **Cenas de Desafio, Atitudes/Reputação, Progressão e extras temáticos:** Cenas de Desafio completas (4/2, 6/3, 10/5 do *Guia do Mestre*), Atitudes e Reputação (Livro Básico + *Guia do Mestre*) para Undertown e *Má reputação*, progressão de campanha (PP por episódio → subir de NP e desbloquear formas/aptidões), complicação **"Alien Errado"** do Omnitrix, regras da **Zona Nula** (*Movimento: Viagem Dimensional* e gravidade estranha) e **Complicações de Equipe** (*Superteam Handbook*).
- **Prioridade sugerida:** (1) Essenciais de mesa (itens 1, 2, 5 e 6); (2) Identidade espacial/Encanadores (itens 3, 4, 7 e Zona Nula); (3) Estrutura de campanha (itens 8 e 9).

## Cyberpunk: mecânicas do M&M a importar (levantamento de 08/12/2026)
Comparação de `dados/livros/cyberpunk_mestre.md` com os livros de `referencias/mm/`. O livro já cobre propriedades, reputação, encarada, atitudes, riqueza, invenção, perigos da cidade e drones. O *Guia de Gadgets* (`guia de gadgets.pdf`, coletânea em inglês das *Gadget Guides* da Green Ronin) ainda não é usado em nenhum gênero. Os itens 1 a 5 vêm dele: o 1 foi lido; dos outros, foram vistos só os títulos das seções.

1. **Computadores e hacking (Guia de Gadgets, "Computers"; prioridade):** regras do próprio M&M que podem virar a base mecânica do netrunning, hoje uma regra [Casa] inspirada no RED (seção 9). CD para achar arquivo pelo tamanho do site (10 a 25); segurança mínima 20, média 25, excepcional 30, total 35; falhar por mais de um grau alerta o administrador, que pode cortar o acesso ou identificar o invasor (teste oposto de Tecnologia); três graus de sucesso passam por todas as camadas seguintes; degradar programa (derrubar 10, danificar 15 com –5 em tudo que se faz no computador, destruir 20); escrever programa (CD 20, +2 numa tarefa; CD 25, +5); operar remotos (desligar 20/25, mudar parâmetros 30, trocar senhas 25, esconder a alteração +10); seção *Hacking Challenges* (site, sessão, administrador). Decidir se vira camada por baixo do netrunning atual ou alternativa a ele.
2. **Cibernética (Guia de Gadgets):** cyberpernas, *bodyware*, *headware*, arma semiautônoma, reforço de esqueleto, sistema de mira, *neural boosters* e as **complicações de implantes** (bomba no córtex, *persona backup*, dependência de suporte técnico). Comparar com o catálogo de implantes (cap. 11) e com a Humanidade (cap. 8).
3. **Infiltração (Guia de Gadgets):** perícias de arrombamento, *Infiltration Challenges*, decodificador biométrico, traje furtivo, disfarce e falsificação. Junto com as cenas de desafio (item 7), vira uma seção de golpes e infiltração (a torre da corporação).
4. **Nanotecnologia (Guia de Gadgets):** nanossangue, nanorrastreadores, nanodesmontadores e **nanotecnologia fora de controle** como ameaça de cena.
5. **Armadilhas e sistemas de segurança (Guia de Gadgets):** desarmar e contornar gatilhos, armadilhas de ação; para os prédios das corporações.
6. **Perseguições e combate de veículos (Livro Básico + *Manual dos Mecanismos Lite*, pp. 138–141; o *Manual do Malfeitor* também tem veículos):** o livro não tem perseguição nenhuma. Teste de Controle, Manobra Evasiva, Fintar com Veículos e a perseguição por graus de sucesso. Aproveitar o que o Star Wars já tem (`naves.json`, livros e escudo), trocando naves por carros e motos.
7. **Do Guia do Mestre:** cenas de desafio (como a 2.3.1 da Fantasia: 4/2, 6/3, 10/5), ataque de equipe ampliado (hoje só uma linha na tabela de manobras; como a 9.17 da Fantasia), capangas como cobertura (escudo humano), Recuo (escopetas, explosivos, borgs) e opções de pontos heroicos (reserva compartilhada, troca de pontos; ganho menor).
- **Ordem sugerida:** 1 (hacking); depois 3 + cenas de desafio (golpes e infiltração); depois 6 (perseguições).

## Outros
- **Novos temas (só preparação):** `dados/generos/IDEIAS_DE_TEMAS.md` lista Delta Green, samurai e kaiju, com um `PREPARACAO_GENERO.md` em cada pasta. O kaiju depende de decidir o sistema de mechas, que pode aproveitar a tabela de naves do Star Wars.
- Biblioteca de fichas salvas, edição de arquétipos pela interface e mechas, como já estava no README.

## Heróis conhecidos (Marvel, DC, Invencível e Outros)
- **Marvel (revisão e tradução concluídas):** todas as **116 fichas** estão convertidas para M&M 3e, com custos fechados (`0` poderes pendentes), vantagens alinhadas a `dados/comum/vantagens.json`, perícias normalizadas com acentuação canônica e **116/116 classificadas como jogáveis** em `dados/generos/herois/auditoria_marvel.json` (incluindo `chamber` e `sentinel`, cujos valores `null` por travessão na fonte representam construtos/Imunidade a Fortitude).
- **DC (glossário e traduções atualizados):** das **536 fichas**, **532 possuem tradução em `dados/generos/herois/traducoes/dc/`** (`8` revisadas manualmente contra o livro e `524` geradas via `ferramentas/traduzir_dc.py`, todas com defesas extraídas e glossário inglês→português unificado) e **4 são mantidas sem tradução** para os testes de fallback bruto em `tests/test_herois.py`. As discrepâncias herdadas do PDF original listadas em `dados/generos/herois/dc/auditoria_extracao.json` (`253 jogáveis`, `283 com ressalvas`) dependem dos PDFs brutos (`referencias/dc/`), que não estão no repositório local, para conferência editorial página a página.
- **Invencível (11 fichas) e Outros (1 ficha — Kratos):** regeneradas a partir de `dados/livros/invencivel.md` via `ferramentas/importar_invencivel.py`, livres de escapes Markdown residuais e integradas à auditoria (`9 jogáveis` e `2 ressalvas` em Invencível por limites da ficha fonte; `1 jogável` em Outros).
- **Glossário e Auditoria:** `ferramentas/tradutor_herois.py` alinhado aos termos canônicos brasileiros do M&M 3e; `python ferramentas/auditar_herois.py` cobre todas as **664 fichas** (`0` erros de leitura ou escapes residuais).
