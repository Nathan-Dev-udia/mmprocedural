# Documentação do Projeto (M&M Procedural)

Este diretório centraliza a documentação de arquitetura funcional, histórico de regras da casa e backlog do projeto.

## Índice dos documentos

- **Pendências e entregas ([GitHub Issues](https://github.com/Nathan-Dev-udia/mmprocedural/issues))**: gerenciadas via GitHub CLI (`gh issue list` / `gh issue create` / `gh issue close`), conforme regra em `ARCHITECTURES_GUIDE.md`.
- [**Ideias de novos temas**](../dados/generos/IDEIAS_DE_TEMAS.md): rascunhos para gêneros futuros (Delta Green, Samurai, Kaiju e outros).
- **Preparação por gênero (`PREPARACAO_GENERO.md`)**:
  - [Fantasia Medieval](../dados/generos/fantasia/PREPARACAO_GENERO.md)
  - [Chamado de Cthulhu](../dados/generos/cthulhu/PREPARACAO_GENERO.md)
  - [Star Wars — Era da Rebelião](../dados/generos/star_wars/PREPARACAO_GENERO.md)
  - [Escola de Magia](../dados/generos/escola_de_magia/PREPARACAO_GENERO.md)

---

## O que foi implementado

### Núcleo da aplicação (`core/`, `features/` e `app.py`)
- **Gerador de PJ e NPC** (`player.py`, `generator.py`, `validator.py`, `rules.py`, `power_profiles.py`, `complications.py`): geração procedural completa no sistema *Mutantes & Malfeitores 3ª Edição*, respeitando limites de NP, pareamentos de ataque/efeito e defesa/Resistência, tamanhos, moedas por gênero, carga/montarias e regras de Lado Sombrio no Star Wars (`lado_sombrio.py`).
- **Companheiros** (`companions.py`): geração de aliados, familiares e montarias vinculados ao personagem.
- **Exportação de fichas** (`formatter.py`, `pdf_export.py`, `docx_export.py`, `lado_sombrio_pdf.py`): visualização na interface web, texto simples, `.docx` e `.pdf` com diagrama de defesas e blocos temáticos.
- **Bestiário** (`bestiario.py`): catálogo de criaturas escalável dinamicamente por NP, com visualização na aba própria e exportação em PDF/DOCX.
- **Viagem e Eventos Aleatórios** (`viagem.py`): rolagem de encontros, clima/condições e eventos por terreno/rota. Na Fantasia Medieval, aceita **NP da campanha** e **tamanho do grupo** (*Grupo 3–5 PJs* ou *Solo 1–2 PJs*) para buscar criaturas compatíveis diretamente no Bestiário conforme o papel (*Lacaio*, *Soldado/Predador*, *Chefe*), exibindo resumo de ficha e link direto no NP sugerido.
- **Escudo do Mestre** (`escudo.py`): tabelas de consulta rápida por gênero na interface web, PDF e planilha.
- **Livros automáticos em `.docx`** (`features/materiais/livros.py` + `dados/livros/*.md`): geração dinâmica de manuais combinando texto editorial com apêndices extraídos dos catálogos (`Vantagens`, `Efeitos`, `Extras e Falhas`, arquétipos, índices do bestiário, naves/hiperespaço e comércio).
- **Planilhas de consulta em `.xlsx`** (`features/materiais/planilhas.py`): exportação formatada de armas, itens, poderes e poções/alquimia por gênero.
- **Heróis Conhecidos** (`herois.py`): consulta a 664 fichas convertidas/auditadas (116 Marvel, 536 DC, 11 Invencível e 1 Outros).

### Resumo por gênero

| Gênero | Gerador PJ/NPC | Livros (`.docx`) | Planilhas (`.xlsx`) | Escudo do Mestre | Viagem / Eventos | Bestiário |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Fantasia Medieval** | Sim | Jogador, Mestre, Classes, Magias, Alquimia, Bestiário | Armas, Itens, Poderes, Poções | Sim | Integrado ao Bestiário por NP | 115 criaturas |
| **Faroeste** | Sim | Jogador, Mestre | Armas, Itens, Poderes | Sim | Sim | — |
| **Cyberpunk** | Sim | Jogador, Mestre | Armas, Itens, Poderes | Sim | Sim | — |
| **Chamado de Cthulhu** | Sim | Jogador, Mestre, Bestiário | Armas, Itens, Poderes | Sim | Sim | 7 criaturas |
| **Escola de Magia** | Sim | Jogador, Mestre, Magias | Armas, Itens, Poderes, Poções | Sim (8 abas + Quadribol) | Sim | — |
| **Star Wars (Era da Rebelião)** | Sim (18 espécies + Força + naves) | Jogador, Mestre | Armas, Itens, Poderes | Sim (9 abas + hiperespaço/comércio) | Viagem espacial e hiperespaço | Pendente (GitHub Issues) |

---

## Interface Web (`templates/` e `static/`)
- **Passo 1 — Materiais de apoio por gênero** (`templates/abas/jogador.html`, passo Gênero): exibe em destaque os manuais principais (*Livro do Jogador* e *Livro do Mestre*) com etiqueta `DOCX` e agrupa guias suplementares (`.docx`) e planilhas de consulta (`.xlsx`) num painel expansível (`Suplementos e planilhas`).
- **Rodapé** (`templates/base.html`): biblioteca completa de todos os livros agrupada por gênero dentro de `<details>`.
- **Abas da aplicação**: Gerador de PJ, Gerador de NPC, Viagem/Eventos, Bestiário, Escudo do Mestre e Heróis Conhecidos (`templates/index.html` inclui um partial por aba em `templates/abas/`; o JS fica em `static/js/core/` e `static/js/features/`).
