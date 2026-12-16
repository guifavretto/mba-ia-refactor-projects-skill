# Criação de Skills — Refatoração Arquitetural Automatizada (`refactor-arch`)

Implementação completa do desafio **Criação de Skills — Refatoração Arquitetural Automatizada** (MBA Full Cycle — Desenvolvimento de Software e Aplicações com IA), utilizando o padrão aberto de skills (`.agents/skills/refactor-arch/`), compatível com **Gemini CLI**, **OpenAI Codex** e **Antigravity**.

A skill `refactor-arch` automatiza a análise, auditoria e refatoração arquitetural para o padrão **MVC (Model-View-Controller)** de forma agnóstica de tecnologia, validada em 3 projetos legados distintos:

1. `code-smells-project/` — API de E-commerce em **Python / Flask + SQLite** (monolito plano)
2. `ecommerce-api-legacy/` — LMS API com checkout em **Node.js / Express + SQLite** (God Class + callbacks)
3. `task-manager-api/` — API de Task Manager em **Python / Flask + Flask-SQLAlchemy** (parcialmente organizado)

---

## Estrutura do Repositório

```text
mba-ia-refactor-projects-skill/
├── README.md
├── reports/
│   ├── audit-project-1.md                   # Saída da Fase 1 + Fase 2 (code-smells-project)
│   ├── audit-project-2.md                   # Saída da Fase 1 + Fase 2 (ecommerce-api-legacy)
│   └── audit-project-3.md                   # Saída da Fase 1 + Fase 2 (task-manager-api)
├── code-smells-project/
│   ├── .agents/skills/refactor-arch/        # Skill agnóstica (SKILL.md + 5 referências)
│   ├── config/ | database/ | models/ | controllers/ | routes/ | middlewares/ | services/
│   ├── .env.example
│   ├── app.py
│   └── requirements.txt
├── ecommerce-api-legacy/
│   ├── .agents/skills/refactor-arch/        # Cópia idêntica da skill
│   ├── src/
│   │   ├── config/ | models/ | controllers/ | routes/ | middlewares/ | utils/
│   │   └── app.js
│   ├── .env.example
│   ├── api.http
│   └── package.json
└── task-manager-api/
    ├── .agents/skills/refactor-arch/        # Cópia idêntica da skill
    ├── config/ | models/ | controllers/ | routes/ | middlewares/ | services/ | utils/
    ├── .env.example
    ├── app.py
    ├── database.py
    ├── seed.py
    └── requirements.txt
```

---

## A) Análise Manual

Antes de projetar a skill, cada projeto legado foi inspecionado manualmente para mapear seus principais problemas arquiteturais, de segurança, performance e qualidade, usando a escala oficial (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).

### 1. `code-smells-project` (Python / Flask + SQLite)

| # | Severidade | Problema | Localização Original | Justificativa / Impacto |
|---|---|---|---|---|
| 1 | **CRITICAL** | **SQL Injection generalizado e execução arbitrária de SQL** | `models.py:28, 47-50, 109-111, 289-299`; `app.py:59-78` | Todas as queries concatenam entrada do usuário com `+`, e `POST /admin/query` executa qualquer SQL enviado no body sem autenticação, permitindo bypass de login e destruição total do banco. |
| 2 | **CRITICAL** | **Credenciais hardcoded, vazamento no `/health` e senhas em texto puro** | `app.py:7`; `controllers.py:285-290`; `models.py:72-103, 122-131`; `database.py:75-83` | `SECRET_KEY` fixa em código é retornada publicamente em `GET /health`; senhas são gravadas sem hash e expostas em `GET /usuarios` e `GET /usuarios/<id>`. |
| 3 | **CRITICAL** | **God Modules misturando 4 domínios e camadas** | `models.py:1-314`; `controllers.py:1-292` | Um único `models.py` concentra SQL, validação de estoque e regra de desconto para produtos, usuários, pedidos e relatórios; `controllers.py` mistura HTTP, DB direto e notificações. |
| 4 | **HIGH** | **Conexão SQLite global mutável e ausência de tratamento centralizado de erros** | `database.py:4-11`; `controllers.py:5-292` | Um único `db_connection` global com `check_same_thread=False` gera riscos de concorrência; 16 blocos `try/except Exception` repetidos vazam `str(e)` com HTTP 500. |
| 5 | **MEDIUM** | **Queries N+1 na listagem de pedidos e agregações redundantes** | `models.py:171-254` | `get_pedidos_usuario` e `get_todos_pedidos` abrem cursores aninhados (`cursor2`/`cursor3`) por pedido e por item (`1 + P + P*I` queries); `relatorio_vendas` faz 5 scans separados em `pedidos`. |
| 6 | **MEDIUM** | **Duplicação de código, falta de validação e `DEBUG=True` em produção** | `controllers.py:24-96, 118-121, 188-206`; `app.py:8, 88` | Validação de produto copiada e divergente entre criar/atualizar, casts `float()` sem proteção, `quantidade` negativa não bloqueada e debugger Werkzeug exposto em `0.0.0.0`. |
| 7 | **LOW** | **Magic numbers e logging ad-hoc com `print()`** | `models.py:257-262`; `controllers.py:47-52, 208-210`; `app.py:83-86` | Faixas de desconto (`10000`, `0.1`, `5000`, `0.05`), limites de nome e status espalhados pelo código; `print()` concatenado em vez de `logging` estruturado. |
| 8 | **LOW** | **Imports não utilizados e stub morto de cancelamento** | `database.py:2, 22`; `models.py:2`; `controllers.py:249-250` | `os` e `sqlite3` importados sem uso, coluna `produtos.ativo` ignorada e cancelamento de pedido apenas imprime `"Devolver estoque"` sem restaurar o estoque. |

### 2. `ecommerce-api-legacy` (Node.js / Express + SQLite)

| # | Severidade | Problema | Localização Original | Justificativa / Impacto |
|---|---|---|---|---|
| 1 | **CRITICAL** | **God Class (`AppManager`) concentrando todas as camadas** | `src/AppManager.js:4-139` | Uma única classe inicializa SQLite, cria tabelas, faz seed, registra rotas Express, valida entrada, processa pagamento, grava auditoria e gera relatórios, inviabilizando testes isolados. |
| 2 | **CRITICAL** | **Credenciais hardcoded e log de cartão + chave de gateway em texto puro** | `src/utils.js:1-7`; `src/AppManager.js:45` | `dbPass` e `paymentGatewayKey` (`pk_live_...`) estão hardcoded, e o checkout imprime o número completo do cartão e a chave de pagamento no stdout (violação grave de PCI-DSS). |
| 3 | **CRITICAL** | **Criptografia caseira quebrada (`badCrypto`) e quebra de integridade referencial** | `src/utils.js:17-23`; `src/AppManager.js:18, 131-137` | `badCrypto` repete os 2 primeiros caracteres Base64 da senha sem salt; `DELETE /api/users/:id` apaga o usuário deixando matrículas e pagamentos órfãos no banco; checkout executa 4 `INSERT`s sem transação. |
| 4 | **HIGH** | **Callback Hell (5–6 níveis), estado global mutável e erros ignorados** | `src/AppManager.js:37-128, 133-136`; `src/utils.js:9-15` | Callbacks profundamente aninhados com contadores manuais (`coursesPending`, `enrPending`) e callbacks sem checagem de `err`; `globalCache` cresce sem limite (memory leak) e não há middleware de erro no Express. |
| 5 | **MEDIUM** | **Queries N+1 aninhadas no relatório financeiro** | `src/AppManager.js:83-128` | O endpoint faz 1 query para cursos, 1 por curso para matrículas e 2 por matrícula (usuário e pagamento), resultando em `1 + C + 2E` queries em vez de um único `LEFT JOIN`. |
| 6 | **MEDIUM** | **Validação ausente, padrão legado (`sqlite3.verbose()`, `self = this`) e respostas inconsistentes** | `src/AppManager.js:1, 26-35, 46, 68, 135` | `card` numérico causa `TypeError` (500), ausência de senha cai em fallback `"123456"`, `sqlite3.verbose()` ativo em runtime, `self = this` pré-Promise e mistura de `res.send(texto)` com `res.json()`. |
| 7 | **LOW** | **Nomes crípticos de variáveis e magic constants** | `src/AppManager.js:29-33, 46, 89, 102`; `src/utils.js:6, 19-22` | Variáveis `u`, `e`, `p`, `cid`, `cc`, `c`, `enr` e regra `cc.startsWith("4")` inline prejudicam legibilidade e manutenção. |
| 8 | **LOW** | **Código morto e exports/imports não utilizados** | `src/AppManager.js:2`; `src/utils.js:2-5, 9-10, 25` | `totalRevenue` é importado sem uso, `globalCache` nunca é lido e chaves como `dbUser`/`dbPass`/`smtpUser` nunca são referenciadas. |

### 3. `task-manager-api` (Python / Flask + Flask-SQLAlchemy)

| # | Severidade | Problema | Localização Original | Justificativa / Impacto |
|---|---|---|---|---|
| 1 | **CRITICAL** | **Hash MD5 sem salt + exposição do hash de senha na API + token forjado** | `models/user.py:16-32`; `routes/user_routes.py:33, 85, 129, 207-211` | Senhas são armazenadas com MD5 sem salt, `User.to_dict()` retorna `'password'` em 4 endpoints e `/login` emite `'fake-jwt-token-' + str(user.id)` trivialmente falsificável. |
| 2 | **CRITICAL** | **Segredos hardcoded (`SECRET_KEY` e credenciais SMTP) e integridade referencial quebrada** | `app.py:13`; `services/notification_service.py:7-10`; `routes/report_routes.py:211-223` | `SECRET_KEY` e senha SMTP (`'senha123'`) estão hardcoded; `DELETE /categories/<id>` deixa `tasks.category_id` órfão sem `PRAGMA foreign_keys=ON` nem `ondelete`. |
| 3 | **HIGH** | **Fat Routes sem Controllers, CRUD de Categorias deslocado e 11 `except:` nus** | `routes/task_routes.py:11-299`; `routes/report_routes.py:157-223`; `routes/user_routes.py:130, 149` | Apesar de existir pasta `routes/`, toda regra de negócio, validação e query ORM está dentro das rotas, `/categories` está acoplado em `report_routes.py` e `except:` genérico silencia falhas sem middleware de erro. |
| 4 | **MEDIUM** | **APIs deprecated (`datetime.utcnow()`, `Model.query.get()` e `type(x) == list`)** | `models/*.py`; `routes/*.py`; `seed.py`; `utils/helpers.py` | 23 chamadas a `datetime.utcnow()` (deprecated no Python 3.12+) e 16 chamadas a `Model.query.get()` (deprecated no SQLAlchemy 2.0 com `LegacyAPIWarning`), além de `type(tags) == list`. |
| 5 | **MEDIUM** | **Queries N+1 (2N+1 em `/tasks`, N+1 em `/users`, `/categories` e `/reports/summary`)** | `routes/task_routes.py:14-59`; `routes/user_routes.py:12-24`; `routes/report_routes.py:15-68, 159-164` | `/tasks` executa `User.query.get` e `Category.query.get` dentro do loop; `/reports/summary` executa `15 + N` queries e carrega todas as tasks em memória. |
| 6 | **MEDIUM** | **Duplicação extensa, validação frágil (500 em query params) e `debug=True`** | `routes/task_routes.py:30-39, 260-265`; `routes/report_routes.py:196`; `app.py:34` | Regra `overdue` copiada 6 vezes (apesar de `Task.is_overdue()` existir), `int(priority)` sem tratamento causa 500 e `app.run(debug=True, host='0.0.0.0')` expõe debugger. |
| 7 | **LOW** | **Magic numbers, variáveis crípticas e `print()` em vez de `logging`** | `routes/task_routes.py:96-114, 149-234`; `routes/report_routes.py:24-28, 45` | Literais (`3`, `200`, `1..5`, `7`), nomes (`t`, `u`, `c`, `p1..p5`) e `print()` sem nível ou timestamp. |
| 8 | **LOW** | **Código morto, imports e dependências não utilizados** | `utils/helpers.py:1-116`; `services/notification_service.py`; `requirements.txt:4-6` | Toda `utils/helpers.py` (incluindo constantes e `process_task_data`), `NotificationService`, diversos imports (`os, sys, json, time, math, hashlib`) e pacotes (`requests`, `marshmallow`, `python-dotenv`) não eram usados. |

---

## B) Construção da Skill

### 1. Decisões de Design e Estrutura

Optamos pela convenção do **padrão aberto `.agents/skills/refactor-arch/`**, que é reconhecida nativamente por **Gemini CLI**, **OpenAI Codex** e **Antigravity**, mantendo exatamente o nome obrigatório `refactor-arch` e o arquivo principal `SKILL.md`.

```text
.agents/skills/refactor-arch/
├── SKILL.md                                # Orquestração das 3 fases + Hard Gate de confirmação
└── references/
    ├── project-analysis.md                 # Área 1: Heurísticas de detecção de stack, DB e topologia
    ├── anti-patterns-catalog.md            # Área 2: Catálogo com 14 anti-patterns (CRITICAL → LOW) + APIs deprecated
    ├── report-template.md                  # Área 3: Templates padronizados das Fases 1, 2 e 3
    ├── mvc-architecture-guidelines.md      # Área 4: Diretrizes do padrão MVC alvo e adaptação por maturidade
    └── refactoring-playbook.md             # Área 5: 12 padrões concretos antes/depois + protocolo de validação
```

- **`SKILL.md` enxuto e disciplinado:** carrega cada arquivo de referência *just-in-time* por fase, impõe execução estritamente sequencial (`Fase 1 → Fase 2 → Confirmação Humana → Fase 3`), proíbe qualquer modificação de arquivo antes da confirmação (`HARD GATE` com tabela anti-racionalização) e exige citação exata de `arquivo:linha` verificada na leitura dos fontes.
- **Separação das 5 áreas de conhecimento em `references/`:** cada arquivo foca em uma responsabilidade única, mantendo o prompt principal claro e facilitando evolução incremental.

### 2. Catálogo de Anti-Patterns Incluídos (`AP-01` a `AP-14`)

Foram catalogados **14 anti-patterns** (acima do mínimo de 8) distribuídos nas 4 severidades:

- **CRITICAL (5):** `AP-01` SQL Injection & Execução Arbitrária de SQL; `AP-02` Credenciais Hardcoded & Exposição de Dados Sensíveis; `AP-03` God Class / God Module; `AP-04` Criptografia Quebrada, Auth Fraca & Endpoints Destrutivos Sem Proteção; `AP-05` Integridade Referencial Quebrada & Escritas Multi-Etapa Não Atômicas.
- **HIGH (4):** `AP-06` Fat Routes / Fat Controllers & Domínios Misturados; `AP-07` Estado Global Mutável & Alto Acoplamento (Sem DI); `AP-08` Callback Hell & Erros Assíncronos Ignorados; `AP-09` Ausência de Error Handling Centralizado & `except:` Genérico.
- **MEDIUM (3):** `AP-10` Queries N+1 & Agregações Ineficientes; `AP-11` **APIs Deprecated & Padrões Obsoletos** (Python 3.12+ `datetime.utcnow()`, SQLAlchemy 2.0 `Model.query.get()`, `type(x) == list`, Node/Express `new Buffer()`, `url.parse()`, `req.param()`, `sqlite3.verbose()`, callbacks legados); `AP-12` Duplicação de Código, Falta de Validação & Debug em Produção.
- **LOW (2):** `AP-13` Magic Numbers, Nomenclatura Ruim & Logging Ad-Hoc; `AP-14` Código Morto & Imports/Dependências Não Utilizados.

O playbook (`references/refactoring-playbook.md`) fornece **12 padrões de transformação antes/depois (`P-01` a `P-12`)** mapeados diretamente aos anti-patterns, além de um protocolo explícito de validação de boot, smoke test de endpoints e regressão de segurança.

### 3. Como Garantimos Independência de Tecnologia

- **Zero acoplamento aos projetos do desafio:** nenhum nome de arquivo, tabela, classe ou campo específico dos 3 projetos aparece no `SKILL.md` ou nos arquivos de referência.
- **Heurísticas multi-ecossistema:** `project-analysis.md` cobre manifestos e frameworks de Python, JavaScript/TypeScript, Go, Java, Ruby, PHP, Rust e C#.
- **Sinais de detecção observáveis e transversais:** cada anti-pattern descreve padrões de código concretos (ex.: concatenação de SQL, queries dentro de loops `for`/`forEach`, ausência de middleware de erro de 4 argumentos ou `@app.errorhandler`), não regras presas a uma única biblioteca.
- **Adaptação por maturidade arquitetural:** `mvc-architecture-guidelines.md` distingue explicitamente projetos monolíticos (decomposição completa) de projetos parcialmente organizados (preservar ORM/Blueprints válidos, introduzir `config/`, `controllers/`, `middlewares/` e separar domínios deslocados).
- **Portabilidade comprovada:** a pasta `.agents/skills/refactor-arch/` foi copiada de forma byte-a-byte idêntica (`diff -rq`) para os 3 projetos e testada em contexto isolado em cada um deles.

### 4. Desafios Encontrados e Soluções

1. **Preservar compatibilidade de contratos legados sem manter vulnerabilidades:**
   - No Projeto 2 (`ecommerce-api-legacy`), o `api.http` usa chaves abreviadas (`usr`, `eml`, `pwd`, `c_id`, `card`). Mantivemos 100% de compatibilidade na borda HTTP do controller (aceitando também aliases legíveis), traduzindo imediatamente para nomes descritivos internamente.
   - No Projeto 1 (`code-smells-project`), o endpoint `POST /admin/query` executava SQL arbitrário sem auth: removê-lo foi necessário por segurança crítica, enquanto `POST /admin/reset-db` foi protegido por `X-Admin-Token` via variável de ambiente.
2. **Eliminar 100% dos warnings de APIs deprecated no Python 3.12+ e SQLAlchemy 2.0:**
   - Substituir `datetime.utcnow()` por `datetime.now(timezone.utc)` exigiu padronizar a comparação com timestamps armazenados no SQLite (usando um helper único `utc_now()`), validado executando Python com `-W error::DeprecationWarning` e `LegacyAPIWarning` configurado como erro fatal.
3. **Diferenças entre projeto monolítico e parcialmente organizado:**
   - No Projeto 3 (`task-manager-api`), já havia `models/`, `routes/`, `services/` e `utils/`. A skill preservou a estrutura SQLAlchemy e `seed.py`, introduzindo os blocos ausentes (`config/`, `controllers/`, `middlewares/`), extraindo `routes/category_routes.py` de `report_routes.py` e eliminando código morto.

---

## C) Resultados

### 1. Resumo dos Relatórios de Auditoria (Fase 2)

Os relatórios completos gerados pela execução da skill estão salvos em `reports/`:

| Projeto | Stack | Arquivos | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `code-smells-project` | Python + Flask 3.1.1 | 4 (~780 LOC) | 8 | 3 | 5 | 3 | **19** | [reports/audit-project-1.md](reports/audit-project-1.md) |
| `ecommerce-api-legacy` | Node.js + Express 4 | 3 (~180 LOC) | 8 | 7 | 5 | 4 | **24** | [reports/audit-project-2.md](reports/audit-project-2.md) |
| `task-manager-api` | Python + Flask 3.0 + SQLAlchemy 2 | 15 (~1.158 LOC) | 6 | 6 | 9 | 5 | **26** | [reports/audit-project-3.md](reports/audit-project-3.md) |

### 2. Comparação Antes / Depois da Estrutura

#### Projeto 1 — `code-smells-project` (Python / Flask)

```text
ANTES (Monolito plano — 4 arquivos)           DEPOIS (MVC modular)
code-smells-project/                          code-smells-project/
├── app.py                                    ├── .env.example
├── controllers.py                            ├── app.py                     # Composition root (create_app)
├── database.py                               ├── config/
├── models.py                                 │   └── settings.py            # Env vars + constantes de domínio
└── requirements.txt                          ├── database/
                                              │   └── connection.py          # Conexão por request (Flask g) + FK + seed
                                              ├── models/
                                              │   ├── produto_model.py
                                              │   ├── usuario_model.py
                                              │   ├── pedido_model.py        # Transação atômica + LEFT JOIN único
                                              │   └── relatorio_model.py     # Agregação SQL única
                                              ├── controllers/
                                              │   ├── produto_controller.py
                                              │   ├── usuario_controller.py
                                              │   ├── pedido_controller.py
                                              │   ├── relatorio_controller.py
                                              │   └── system_controller.py
                                              ├── routes/
                                              │   ├── produto_routes.py
                                              │   ├── usuario_routes.py
                                              │   ├── pedido_routes.py
                                              │   ├── relatorio_routes.py
                                              │   └── system_routes.py
                                              ├── middlewares/
                                              │   └── error_handler.py       # Exceções tipadas + @app.errorhandler
                                              └── services/
                                                  └── notification_service.py
```

#### Projeto 2 — `ecommerce-api-legacy` (Node.js / Express)

```text
ANTES (God Class — 3 arquivos)                DEPOIS (MVC com DI + async/await)
ecommerce-api-legacy/                         ecommerce-api-legacy/
├── package.json                              ├── .env.example
├── api.http                                  ├── package.json
└── src/                                      ├── api.http
    ├── app.js                                └── src/
    ├── AppManager.js                             ├── app.js                 # Composition root (createApp)
    └── utils.js                                  ├── config/
                                                  │   ├── settings.js        # process.env + constantes
                                                  │   └── database.js        # Adapter Promisified + FK CASCADE + tx
                                                  ├── models/
                                                  │   ├── courseModel.js
                                                  │   ├── userModel.js
                                                  │   ├── checkoutModel.js   # Transação atômica
                                                  │   └── reportModel.js     # LEFT JOIN único (zero N+1)
                                                  ├── controllers/
                                                  │   ├── checkoutController.js
                                                  │   ├── reportController.js
                                                  │   ├── userController.js
                                                  │   └── healthController.js
                                                  ├── routes/
                                                  │   ├── checkoutRoutes.js
                                                  │   ├── reportRoutes.js
                                                  │   ├── userRoutes.js
                                                  │   └── systemRoutes.js
                                                  ├── middlewares/
                                                  │   └── errorHandler.js    # AppError + asyncHandler + 4-arg middleware
                                                  └── utils/
                                                      ├── crypto.js          # scrypt + salt + maskCardNumber
                                                      └── logger.js          # Logger estruturado JSON
```

#### Projeto 3 — `task-manager-api` (Python / Flask-SQLAlchemy)

```text
ANTES (Parcialmente organizado — sem MVC)     DEPOIS (MVC completo + SQLAlchemy 2.0)
task-manager-api/                             task-manager-api/
├── app.py                                    ├── .env.example
├── database.py                               ├── app.py                     # Composition root (create_app)
├── seed.py                                   ├── database.py                # PRAGMA foreign_keys=ON
├── requirements.txt                          ├── seed.py                    # Modernizado (utc_now + create_app)
├── models/ (category, task, user)            ├── requirements.txt           # Sem dependências mortas
├── routes/                                   ├── config/
│   ├── task_routes.py (fat route)            │   └── settings.py            # dotenv + constantes centralizadas
│   ├── user_routes.py (fat route)            ├── models/ (category, task, user — werkzeug hash, sem leak, FK cascade)
│   └── report_routes.py (+ categories!)      ├── controllers/
├── services/                                 │   ├── task_controller.py     # joinedload + agregação SQL
│   └── notification_service.py (hardcoded)   │   ├── user_controller.py     # token assinado + GROUP BY
└── utils/                                    │   ├── category_controller.py # domínio separado
    └── helpers.py (dead code)                │   ├── report_controller.py   # agregação SQL única
                                              │   └── system_controller.py
                                              ├── routes/ (thin blueprints: task, user, category, report, system)
                                              ├── middlewares/
                                              │   └── error_handler.py       # AppError + SQLAlchemyError rollback
                                              ├── services/
                                              │   └── notification_service.py # DI para SmtpConfig
                                              └── utils/
                                                  └── helpers.py             # Somente helpers ativos (utc_now, etc.)
```

### 3. Checklist de Validação por Projeto

#### Projeto 1 — `code-smells-project`
- **Fase 1 — Análise**
  - [x] Linguagem detectada corretamente (`Python 3.14`)
  - [x] Framework detectado corretamente (`Flask 3.1.1`)
  - [x] Domínio da aplicação descrito corretamente (E-commerce REST API)
  - [x] Número de arquivos analisados condiz com a realidade (`4 arquivos / ~780 LOC`)
- **Fase 2 — Auditoria**
  - [x] Relatório segue o template definido nos arquivos de referência
  - [x] Cada finding tem arquivo e linhas exatos
  - [x] Findings ordenados por severidade (`CRITICAL → LOW`)
  - [x] Mínimo de 5 findings identificados (`19 findings`: 8 CRITICAL, 3 HIGH, 5 MEDIUM, 3 LOW)
  - [x] Detecção de APIs deprecated / padrões obsoletos incluída (`AP-11`)
  - [x] Skill pausa e pede confirmação antes da Fase 3
- **Fase 3 — Refatoração**
  - [x] Estrutura de diretórios segue padrão MVC
  - [x] Configuração extraída para módulo de config (sem hardcoded)
  - [x] Models criados para abstrair dados
  - [x] Views/Routes separadas para roteamento (`routes/` Blueprints)
  - [x] Controllers concentram o fluxo da aplicação
  - [x] Error handling centralizado (`middlewares/error_handler.py`)
  - [x] Entry point claro (`app.py` com `create_app()`)
  - [x] Aplicação inicia sem erros
  - [x] Endpoints originais respondem corretamente (nota de segurança: backdoor `POST /admin/query` removido e `POST /admin/reset-db` protegido por `X-Admin-Token`)

#### Projeto 2 — `ecommerce-api-legacy`
- **Fase 1 — Análise**
  - [x] Linguagem detectada corretamente (`JavaScript / Node.js`)
  - [x] Framework detectado corretamente (`Express ^4.18.2`)
  - [x] Domínio da aplicação descrito corretamente (LMS / E-commerce checkout API)
  - [x] Número de arquivos analisados condiz com a realidade (`3 arquivos / ~180 LOC`)
- **Fase 2 — Auditoria**
  - [x] Relatório segue o template definido nos arquivos de referência
  - [x] Cada finding tem arquivo e linhas exatos
  - [x] Findings ordenados por severidade (`CRITICAL → LOW`)
  - [x] Mínimo de 5 findings identificados (`24 findings`: 8 CRITICAL, 7 HIGH, 5 MEDIUM, 4 LOW)
  - [x] Detecção de APIs deprecated / padrões obsoletos incluída (`AP-11`)
  - [x] Skill pausa e pede confirmação antes da Fase 3
- **Fase 3 — Refatoração**
  - [x] Estrutura de diretórios segue padrão MVC
  - [x] Configuração extraída para módulo de config (`src/config/settings.js`, sem hardcoded)
  - [x] Models criados para abstrair dados (`src/models/`)
  - [x] Views/Routes separadas para roteamento (`src/routes/`)
  - [x] Controllers concentram o fluxo da aplicação (`src/controllers/`)
  - [x] Error handling centralizado (`src/middlewares/errorHandler.js`)
  - [x] Entry point claro (`src/app.js` com `createApp()`)
  - [x] Aplicação inicia sem erros
  - [x] Endpoints originais respondem corretamente (`POST /api/checkout`, `GET /api/admin/financial-report`, `DELETE /api/users/:id`, além de `GET /health`)

#### Projeto 3 — `task-manager-api`
- **Fase 1 — Análise**
  - [x] Linguagem detectada corretamente (`Python 3`)
  - [x] Framework detectado corretamente (`Flask 3.0.0 + Flask-SQLAlchemy 3.1.1`)
  - [x] Domínio da aplicação descrito corretamente (Task Manager REST API — 22 endpoints)
  - [x] Número de arquivos analisados condiz com a realidade (`15 arquivos / ~1.158 LOC`)
- **Fase 2 — Auditoria**
  - [x] Relatório segue o template definido nos arquivos de referência
  - [x] Cada finding tem arquivo e linhas exatos
  - [x] Findings ordenados por severidade (`CRITICAL → LOW`)
  - [x] Mínimo de 5 findings identificados (`26 findings`: 6 CRITICAL, 6 HIGH, 9 MEDIUM, 5 LOW)
  - [x] Detecção de APIs deprecated incluída (`datetime.utcnow()`, `Model.query.get()`, `type(x) == list`)
  - [x] Skill pausa e pede confirmação antes da Fase 3
- **Fase 3 — Refatoração**
  - [x] Estrutura de diretórios segue padrão MVC
  - [x] Configuração extraída para módulo de config (`config/settings.py` com `python-dotenv`, sem hardcoded)
  - [x] Models criados/modernizados para abstrair dados (SQLAlchemy 2.0 + `werkzeug` hashing + FK cascade)
  - [x] Views/Routes separadas para roteamento (`routes/category_routes.py` separado de `report_routes.py`)
  - [x] Controllers concentram o fluxo da aplicação (`controllers/`)
  - [x] Error handling centralizado (`middlewares/error_handler.py`)
  - [x] Entry point claro (`app.py` com `create_app()`)
  - [x] Aplicação inicia sem erros (e zero `DeprecationWarning` / `LegacyAPIWarning`)
  - [x] Todos os 22 endpoints originais respondem corretamente

### 4. Logs de Validação das Aplicações Rodando Após Refatoração

#### Projeto 1 — `code-smells-project` (Boot live + 18 verificações de endpoints e segurança)
```text
2026-12-16 17:48:04,737 [INFO] controllers.produto_controller: Listing products count=10
2026-12-16 17:48:04,740 [INFO] controllers.produto_controller: Product created produto_id=11
2026-12-16 17:48:04,809 [INFO] controllers.usuario_controller: User created usuario_id=4
2026-12-16 17:48:04,875 [INFO] controllers.usuario_controller: User authenticated usuario_id=4
2026-12-16 17:48:04,877 [INFO] services.notification_service: Order created notification dispatched: pedido_id=1 usuario_id=4
2026-12-16 17:48:04,880 [INFO] services.notification_service: Order cancelled notification dispatched (stock restored): pedido_id=1
PROJECT 1 VALIDATION PASSED: ALL 18 CHECKS OK, ZERO DEPRECATION WARNINGS!

P1 LIVE /health: {"ambiente": "development", "counts": {"pedidos": 0, "produtos": 10, "usuarios": 3}, "database": "connected", "status": "ok", "versao": "1.0.0"}
P1 LIVE /produtos count: 10
```

#### Projeto 2 — `ecommerce-api-legacy` (Servidor Express live + 12 verificações HTTP + cascata)
```text
{"timestamp":"2026-12-16T20:49:51.384Z","level":"INFO","message":"Processing payment","meta":{"card":"****4444","courseId":2}}
{"timestamp":"2026-12-16T20:49:51.421Z","level":"INFO","message":"Checkout completed","meta":{"userId":2,"courseId":2,"enrollmentId":2}}
{"timestamp":"2026-12-16T20:49:51.425Z","level":"INFO","message":"Processing payment","meta":{"card":"****4444","courseId":1}}
{"timestamp":"2026-12-16T20:49:51.436Z","level":"INFO","message":"User deleted with cascaded records","meta":{"userId":1}}
PROJECT 2 VALIDATION PASSED: ALL 12 CHECKS OK!
```

#### Projeto 3 — `task-manager-api` (Seed + Boot live + 22 endpoints com `-W error::DeprecationWarning` e `LegacyAPIWarning`)
```text
Seed concluído com sucesso!
  3 usuários
  4 categorias
  10 tasks
2026-12-16 17:52:33,044 [INFO] controllers.task_controller: Task created task_id=11
2026-12-16 17:52:33,120 [INFO] controllers.user_controller: User created user_id=4
2026-12-16 17:52:33,189 [INFO] controllers.user_controller: User logged in user_id=4
2026-12-16 17:52:33,272 [INFO] controllers.category_controller: Category deleted category_id=4
PROJECT 3 VALIDATION PASSED: ALL 22 ENDPOINTS + SECURITY + ZERO DEPRECATION/LEGACY WARNINGS!

P3 LIVE /health: {"status": "ok", "timestamp": "2026-12-16 20:53:11.972986"}
P3 LIVE /tasks count: 10 | /categories count: 4
```

### 5. Observações sobre o Comportamento Cross-Stack da Skill

- **Python / Flask monolítico (`code-smells-project`):** a skill identificou prontamente todas as injeções SQL, o backdoor `/admin/query`, a conexão global e as consultas N+1, decompondo 4 arquivos planos em 7 pacotes MVC idiomáticos com Flask Blueprints e `g` teardown.
- **Node.js / Express (`ecommerce-api-legacy`):** sem alterar uma única linha da skill, ela detectou a God Class, callbacks aninhados com contadores manuais, `badCrypto`, log de cartão e órfãos no `DELETE`, traduzindo os mesmos conceitos MVC para Express Routers, fábricas com DI, adapter `sqlite3` Promisified e middleware de erro de 4 argumentos.
- **Python / Flask-SQLAlchemy parcialmente organizado (`task-manager-api`):** a skill reconheceu que pastas `models/` e `routes/` já existiam, mas flagrou as violações reais (fat routes, `/categories` em `report_routes.py`, MD5, `User.to_dict()` vazando senha, 2N+1, e 39 ocorrências de APIs deprecated), elevando o projeto ao padrão MVC completo sem reescrever o que já fazia sentido.

---

## D) Como Executar

### Pré-requisitos

- **Ferramenta agêntica compatível com o padrão aberto `.agents/skills/`:**
  - **Gemini CLI** (`gemini`), **OpenAI Codex** (`codex`) ou **Antigravity**
  - *(Caso utilize Claude Code, basta criar um symlink ou copiar `.agents/skills/refactor-arch` para `.claude/skills/refactor-arch`.)*
- **Runtimes para validação das aplicações:**
  - **Python 3.12+** (com `uv` ou `pip`/`venv`)
  - **Node.js 20+** (com `npm` ou `bun`)

### Invocando a Skill em Cada Projeto

```bash
# Projeto 1 — Python / Flask (E-commerce)
cd code-smells-project
gemini "Execute a skill refactor-arch neste projeto"

# Projeto 2 — Node.js / Express (LMS Checkout)
cd ../ecommerce-api-legacy
gemini "Execute a skill refactor-arch neste projeto"

# Projeto 3 — Python / Flask-SQLAlchemy (Task Manager)
cd ../task-manager-api
gemini "Execute a skill refactor-arch neste projeto"
```

> Em ferramentas com invocação direta por slash command (como Codex ou Antigravity), utilize `/refactor-arch` dentro do diretório do projeto desejado. A skill executará as Fases 1 e 2, exibirá o relatório completo e **pausará aguardando confirmação `[y/n]`** antes de modificar qualquer arquivo na Fase 3.

### Executando e Validando os 3 Projetos Refatorados

#### 1. `code-smells-project` (Python / Flask)
```bash
cd code-smells-project
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
python app.py
# Em outro terminal:
curl http://127.0.0.1:5000/health
curl http://127.0.0.1:5000/produtos
```

#### 2. `ecommerce-api-legacy` (Node.js / Express)
```bash
cd ecommerce-api-legacy
npm install   # ou: bun install
cp .env.example .env
npm start     # ou: node src/app.js
# Em outro terminal:
curl http://127.0.0.1:3000/health
curl http://127.0.0.1:3000/api/admin/financial-report
```

#### 3. `task-manager-api` (Python / Flask-SQLAlchemy)
```bash
cd task-manager-api
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
python seed.py
python app.py
# Em outro terminal:
curl http://127.0.0.1:5000/health
curl http://127.0.0.1:5000/tasks
curl http://127.0.0.1:5000/reports/summary
```
