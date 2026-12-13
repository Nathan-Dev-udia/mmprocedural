# Guia de Arquiteturas

Guia de referência para começar projetos novos. Serve para duas coisas: decidir a arquitetura e dar contexto à IA que vai gerar o código.

**Contexto:** dev solo, projetos pequenos a médios, uso intenso de IA.
**Stacks:** Flutter (Android/iOS), Flask (web/APIs), Wails (Go + React, desktop).

> **Para a IA:** antes de gerar código, leia a seção 4 (Regras de Ouro). Ela vale para qualquer projeto que cite este guia. Se o projeto já tiver uma estrutura diferente, siga a do projeto e avise da divergência; não reorganize sem pedido.

---

## 1. Catálogo de Arquiteturas e seus Vieses

### 1.1 Layer-first (por camada)

**Conceito central:** o código é separado pelo papel técnico: `models/`, `services/`, `views/`, `repositories/`. Uma funcionalidade fica espalhada por todas as pastas.

**Viés principal:** velocidade de começar e familiaridade. Quase todo tutorial e todo framework começa assim.

| Quando usar | Quando evitar |
|----|----|
| Protótipos, scripts que viraram app, projetos com 3 a 5 telas ou rotas | Quando o projeto passa de ~10 funcionalidades; quando a IA precisa abrir muitas pastas para mexer numa coisa só |

**Prós**
- Zero decisão inicial: cada arquivo tem um lugar óbvio.
- Fácil de explicar para a IA ("o model fica em `models/`").

**Contras**
- Uma mudança pequena toca 4 ou 5 pastas.
- As pastas incham rápido (`services/` com 30 arquivos).
- Gasta mais tokens: para entender uma funcionalidade, a IA precisa ler arquivos espalhados.

### 1.2 Feature-first / Modular

**Conceito central:** o código é separado por funcionalidade (`auth/`, `pedidos/`, `relatorios/`). Dentro de cada uma, há uma divisão pequena de UI, lógica e dados.

**Viés principal:** manutenção e baixo consumo de tokens. Tudo de uma funcionalidade fica junto, então a IA lê só uma pasta.

| Quando usar | Quando evitar |
|----|----|
| Padrão para quase todo projeto pequeno a médio; apps comerciais; projetos que vão crescer por funcionalidades | Projetos de uma tela só ou scripts; quando as funcionalidades compartilham quase tudo e não há fronteira clara |

**Prós**
- Mudança localizada: uma funcionalidade nova é uma pasta nova.
- Contexto enxuto para a IA ("trabalhe só em `features/pedidos/`").
- Apagar uma funcionalidade é apagar uma pasta.

**Contras**
- Exige decidir o que é `core/` (compartilhado) e o que é da funcionalidade.
- Risco de duplicação entre funcionalidades se ninguém extrai o que é comum.

### 1.3 MVC / MVT

**Conceito central:** Model (dados), View (o que o usuário vê) e Controller (recebe a ação e decide o que fazer). No Django e no Flask, a variação é MVT: Model, View (a função da rota) e Template.

**Viés principal:** convenção do framework. Você segue o caminho que a documentação já mostra.

| Quando usar | Quando evitar |
|----|----|
| Apps web server-side com templates (Flask + Jinja); CRUDs; painéis administrativos | Apps móveis com muito estado de tela; quando o controller começa a acumular regra de negócio |

**Prós**
- Bem documentado e conhecido pela IA.
- Encaixa naturalmente no Flask e em frameworks web.

**Contras**
- O "controller gordo" é o defeito mais comum: a rota vira o lugar de toda a lógica.
- Sozinho, é layer-first. Combine com feature-first (Blueprints por funcionalidade) quando crescer.

### 1.4 Clean Architecture Simplificada

**Conceito central:** a regra de negócio fica no centro e não depende de framework, banco ou UI. As camadas de fora (UI, banco, APIs) dependem do centro, nunca o contrário.

**Viés principal:** testabilidade e troca de infraestrutura (trocar o banco ou a API sem mexer na regra).

**Versão simplificada para dev solo:** três camadas por funcionalidade, sem use case por arquivo e sem interface para tudo.
- `ui/`: telas e widgets.
- `logic/`: estado e regras (controller, notifier, service).
- `data/`: acesso a banco, API e cache, e os models.

Crie uma interface (classe abstrata ou interface Go) só quando existir de fato uma segunda implementação, como um mock nos testes ou um modo offline.

| Quando usar | Quando evitar |
|----|----|
| Apps comerciais com regra de negócio de verdade; quando há testes; quando o backend ou o banco pode mudar | MVPs; CRUDs simples; quando cada use case teria uma linha só |

**Prós**
- A regra de negócio é testável sem UI e sem banco.
- Trocar a fonte de dados não quebra a tela.

**Contras**
- A versão "de livro" (entities, use cases, repositories, interfaces, mappers) explode em arquivos e gasta muitos tokens.
- Cerimônia demais para telas simples.

### 1.5 Orientada a Serviços / API-first

**Conceito central:** o contrato da API (rotas, payloads, erros) é definido antes, e os clientes (app, web, desktop) consomem esse contrato. O backend é um serviço independente dos clientes.

**Viés principal:** reuso entre clientes e separação clara entre front e back.

| Quando usar | Quando evitar |
|----|----|
| Quando o mesmo backend atende app e web; integrações com terceiros; Flask servindo um app Flutter | Projeto com um cliente só e sem previsão de outro; app desktop que roda tudo localmente (Wails) |

**Prós**
- Front e back evoluem separados; o contrato documenta o sistema.
- A IA gera clientes e testes a partir do contrato (OpenAPI).

**Contras**
- Duas bases de código para manter sozinho.
- Versionar a API vira trabalho seu.
- Não confunda com microsserviços: para dev solo, **um** serviço monolítico bem dividido por dentro é o certo.

### Resumo dos vieses

| Arquitetura | Velocidade de entrega | Manutenção | Economia de tokens | Escala do projeto |
|----|----|----|----|----|
| Layer-first | Alta | Baixa | Baixa | Pequeno |
| Feature-first | Média-alta | Alta | Alta | Pequeno a médio |
| MVC / MVT | Alta | Média | Média | Pequeno a médio |
| Clean simplificada | Média | Alta | Média | Médio |
| API-first | Média | Alta | Média | Médio, vários clientes |

---

## 2. Matriz de Decisão Rápida

| Tipo de projeto | Arquitetura recomendada | Por quê |
|----|----|----|
| **MVP rápido** (validar ideia, 1–2 semanas) | Feature-first enxuto: só `ui` + `logic` por funcionalidade; `data` dentro de `logic` se for trivial | Entrega rápido sem criar dívida: se o MVP der certo, cada funcionalidade já está isolada e ganha a pasta `data/` quando precisar |
| **App comercial na Play Store** (Flutter) | Feature-first + Clean simplificada (`ui` / `logic` / `data`) | Regra de negócio testável, troca de backend sem quebrar telas, e a IA trabalha em uma funcionalidade por vez |
| **Ferramenta desktop** (Wails) | Feature-first nos dois lados: `internal/<funcionalidade>` no Go e `features/<funcionalidade>` no React, com `app.go` magro | Roda local, sem API pública: não precisa de API-first. O `app.go` só repassa chamadas, e a lógica fica testável em Go puro |
| **API web** (Flask) | MVT com Blueprints por funcionalidade (rota → service → model); API-first se tiver mais de um cliente | Blueprints já são módulos por funcionalidade. Rota magra e lógica no service evitam o "controller gordo" |
| **Site com templates / painel admin** (Flask) | MVT com Blueprints | É o caminho padrão do Flask, e o CRUD encaixa sem camadas extras |
| **Backend que atende app + web** | API-first (Flask) + Feature-first nos clientes | Um contrato, vários clientes; cada cliente organizado por funcionalidade |

**Regra de bolso:** na dúvida, **Feature-first com UI + Lógica + Dados**. Ela cobre a maior parte dos casos, e dá para simplificar ou endurecer depois sem reorganizar o projeto inteiro.

---

## 3. Templates de Pastas por Stack

Os três templates usam a mesma ideia: `core/` para o que é compartilhado e `features/` para as funcionalidades, cada uma com UI, lógica e dados.

### 3.1 Flutter

```text
lib/
├── main.dart                      # só inicializa e chama app.dart
├── app.dart                       # MaterialApp, tema, rotas
├── core/                          # compartilhado por várias features
│   ├── config/                    # env, constantes, flavors
│   ├── network/                   # cliente HTTP, interceptors
│   ├── storage/                   # banco local, shared_preferences
│   ├── router/                    # definição das rotas
│   ├── theme/                     # cores, tipografia
│   ├── errors/                    # exceções e falhas padronizadas
│   └── widgets/                   # widgets genéricos (botão, loading, campo)
└── features/
    ├── auth/
    │   ├── ui/
    │   │   ├── login_page.dart
    │   │   └── widgets/
    │   │       └── login_form.dart
    │   ├── logic/
    │   │   └── auth_controller.dart   # estado + regra (Riverpod/Bloc/ChangeNotifier)
    │   └── data/
    │       ├── auth_repository.dart   # fala com API/banco
    │       └── user_model.dart
    ├── pedidos/
    │   ├── ui/
    │   ├── logic/
    │   └── data/
    └── sobre/                         # tela estática: sem subpastas
        └── sobre_page.dart
test/
└── features/                          # espelha lib/features
    └── auth/
        └── auth_controller_test.dart
```

**Notas**
- `ui/` só chama `logic/`. Nunca chama `data/` direto.
- Uma feature não importa arquivos internos de outra. Se duas features precisam da mesma coisa, ela sobe para `core/`.
- Escolha **uma** gerência de estado por projeto e registre no README.

### 3.2 Flask

```text
projeto/
├── run.py                         # só cria o app e roda
├── config.py                      # Config, DevConfig, ProdConfig
├── requirements.txt
├── app/
│   ├── __init__.py                # create_app(): registra extensões e Blueprints
│   ├── extensions.py              # db, migrate, login_manager, etc.
│   ├── core/                      # compartilhado
│   │   ├── errors.py              # handlers de erro, exceções de domínio
│   │   ├── auth.py                # decorators (login_required, roles)
│   │   └── pagination.py
│   ├── features/
│   │   ├── auth/
│   │   │   ├── __init__.py        # cria o Blueprint
│   │   │   ├── routes.py          # recebe request, valida, chama service, responde
│   │   │   ├── services.py        # regra de negócio
│   │   │   ├── models.py          # SQLAlchemy
│   │   │   └── schemas.py         # validação/serialização (Marshmallow/Pydantic)
│   │   ├── pedidos/
│   │   │   ├── __init__.py
│   │   │   ├── routes.py
│   │   │   ├── services.py
│   │   │   ├── models.py
│   │   │   └── schemas.py
│   │   └── paginas/               # páginas estáticas: só rotas e templates
│   │       ├── __init__.py
│   │       └── routes.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── auth/
│   │   └── pedidos/
│   └── static/
├── migrations/
└── tests/
    ├── conftest.py                # fixture do app e do banco de teste
    └── features/
        ├── auth/
        └── pedidos/
```

**Notas**
- `routes.py` não faz query. Ele chama `services.py`, que usa `models.py`.
- `services.py` não conhece `request` nem `jsonify`: recebe dados puros e devolve dados puros. Isso deixa a lógica testável sem servidor.
- Para API pura (sem templates), remova `templates/` e `static/`, e use `schemas.py` para todas as respostas.

### 3.3 Wails (Go + React)

```text
projeto/
├── main.go                        # configura e roda o Wails
├── app.go                         # MAGRO: métodos expostos ao front, só repassam
├── wails.json
├── go.mod
├── internal/                      # lógica Go, não importável de fora
│   ├── config/
│   │   └── config.go
│   ├── storage/                   # SQLite, arquivos, caminhos do app
│   │   └── db.go
│   ├── arquivos/                  # uma funcionalidade
│   │   ├── service.go             # regra de negócio
│   │   ├── repository.go          # acesso a disco/banco
│   │   ├── model.go               # structs
│   │   └── service_test.go
│   └── relatorios/
│       ├── service.go
│       ├── model.go
│       └── service_test.go
├── build/                         # ícones e configs de build do Wails
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── main.tsx
        ├── App.tsx                # layout e rotas
        ├── core/
        │   ├── components/        # botões, modais, tabelas genéricas
        │   ├── hooks/
        │   └── styles/
        ├── wailsjs/               # GERADO pelo Wails: não editar
        └── features/
            ├── arquivos/
            │   ├── ui/
            │   │   ├── ArquivosPage.tsx
            │   │   └── ArquivoItem.tsx
            │   ├── logic/
            │   │   └── useArquivos.ts   # estado + chamadas ao backend
            │   └── data/
            │       └── arquivosApi.ts   # único lugar que importa wailsjs/go/...
            └── relatorios/
                ├── ui/
                ├── logic/
                └── data/
```

**O `app.go` magro, na prática:**

```go
// app.go: só repassa. Sem regra de negócio aqui.
func (a *App) ListarArquivos(pasta string) ([]arquivos.Arquivo, error) {
    return a.arquivos.Listar(pasta)
}
```

**Notas**
- Toda regra fica em `internal/<funcionalidade>/service.go`, testável com `go test` sem abrir a janela.
- No React, só `data/` importa `wailsjs/`. Os componentes chamam hooks de `logic/`. Isso permite simular o backend nos testes e trocar a ponte sem mexer nas telas.
- Se o `app.go` passar de ~150 linhas, divida em vários structs vinculados (um por funcionalidade) no `main.go`.

---

## 4. Regras de Ouro (Restrições para a IA)

Valem para qualquer código gerado nos meus projetos.

**Tamanho**
1. **Arquivo:** alvo de até **300 linhas**, limite de 400. Passou disso, divida por responsabilidade antes de continuar.
2. **Função ou método:** alvo de até **40 linhas**. Widgets do Flutter e componentes React seguem o mesmo limite no `build`/render: extraia subwidgets e subcomponentes.
3. **Por quê:** arquivos pequenos e focados cabem no contexto da IA, custam menos tokens para ler e reduzem edições erradas.

**Organização**

4. **`utils/` não guarda regra de negócio.** `utils/` (ou `core/`) só recebe funções genéricas e sem estado, que serviriam em qualquer projeto (formatar data, validar e-mail). Se a função conhece uma entidade do domínio (pedido, cliente, ficha), ela pertence à funcionalidade.
5. **Uma funcionalidade não importa os arquivos internos de outra.** O que é compartilhado sobe para `core/`.
6. **Arquivo gerado não se edita** (`wailsjs/`, `*.g.dart`, `*.freezed.dart`, migrations antigas). Mude a fonte e regenere.

**Responsabilidade única**

7. **A UI não acessa banco nem API.** O fluxo é sempre `ui → logic → data`:
   - Flutter: widget → controller/notifier → repository.
   - Flask: rota → service → model.
   - Wails/React: componente → hook → `data/*Api.ts` → `app.go` → `internal/`.
8. **A rota e o `app.go` só repassam.** Validam a entrada, chamam a lógica e formatam a resposta. Nenhuma regra de negócio ali.
9. **A lógica não conhece o framework de UI.** Services do Flask não importam `request`; services do Go não importam o runtime do Wails; a lógica do Flutter não recebe `BuildContext`.

**Simplicidade**

10. **Não crie estrutura antes da necessidade.** Uma tela estática (Sobre, Termos, Ajuda) é um arquivo só dentro da feature, sem `ui/`, `logic/` e `data/`. Uma feature com um arquivo de lógica de 30 linhas não precisa de subpastas.
11. **Não crie interface/abstração com uma implementação só.** Crie quando surgir a segunda (mock de teste, modo offline, outro provedor).
12. **Não adicione dependências sem dizer por quê.** Prefira a biblioteca padrão e o que o projeto já usa.

**Ao gerar código**

13. Siga a estrutura que o projeto já tem. Se ela divergir deste guia, avise em vez de reorganizar.
14. Mexa no menor número de arquivos possível e diga quais foram alterados.
15. Ao criar uma funcionalidade nova, crie também o teste da lógica (`logic/`, `services.py` ou `service.go`).

**Gestão de pendências e entregas (GitHub CLI)**

16. Sempre gerencie pendências e o que foi feito usando o **GitHub CLI (`gh`)** via terminal — **não use MCP** para isso, para economizar tokens:
    - Listar pendências: `gh issue list` (ou `gh issue list --state all` para ver também o que foi concluído).
    - Criar pendência: `gh issue create --title "..." --body "..."`.
    - Concluir/registrar entrega: `gh issue close <numero> --comment "..."`.
    - No Windows, se o terminal ainda não tiver recarregado o `PATH` após a instalação, use `"C:\Program Files\GitHub CLI\gh.exe"`.
