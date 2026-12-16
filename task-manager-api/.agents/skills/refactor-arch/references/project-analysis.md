# Project Analysis Heuristics (Phase 1)

Use these heuristics during **Phase 1** to detect language, runtime, framework, dependencies, persistence layer, business domain, and architectural topology for any backend codebase.

## 1. File Discovery & Scope Filtering

Before analyzing files, enumerate the project tree while **excluding** non-source directories:
- Version control: `.git/`
- Dependencies & virtual environments: `node_modules/`, `.venv/`, `venv/`, `env/`, `vendor/`, `target/`, `.pytest_cache/`
- Compiled/generated artifacts: `__pycache__/`, `dist/`, `build/`, `.next/`, `coverage/`
- Skill/agent metadata: `.agents/`, `.claude/`, `.gemini/`, `.codex/`
- Local databases/logs: `*.db`, `*.sqlite`, `*.sqlite3`, `instance/`, `*.log`

Count only application source files (e.g., `*.py`, `*.js`, `*.ts`, `*.go`, `*.java`, `*.rb`, `*.php`, `*.rs`, `*.cs`) when reporting `Source files` and approximate lines of code (`~N lines of code`).

## 2. Language & Framework Detection Matrix

Inspect root and nested manifest files first, then confirm with imports in entry-point files.

| Manifest / Config File | Language / Runtime | Common Frameworks (Dependencies / Imports) |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | `flask` (Flask), `fastapi` (FastAPI), `django` (Django), `starlette` (Starlette), `tornado` (Tornado) |
| `package.json`, `tsconfig.json` | JavaScript / TypeScript (Node.js) | `express` (Express), `fastify` (Fastify), `@nestjs/core` (NestJS), `koa` (Koa), `hono` (Hono) |
| `go.mod` | Go | `github.com/gin-gonic/gin` (Gin), `github.com/labstack/echo` (Echo), `github.com/gofiber/fiber` (Fiber), `net/http` |
| `pom.xml`, `build.gradle` | Java / Kotlin | `spring-boot-starter-web` (Spring Boot), `io.quarkus` (Quarkus), `io.ktor` (Ktor) |
| `Gemfile` | Ruby | `rails` (Ruby on Rails), `sinatra` (Sinatra) |
| `composer.json` | PHP | `laravel/framework` (Laravel), `symfony/framework-bundle` (Symfony), `slim/slim` (Slim) |
| `Cargo.toml` | Rust | `actix-web` (Actix Web), `axum` (Axum), `rocket` (Rocket) |
| `*.csproj` | C# (.NET) | `Microsoft.AspNetCore` (ASP.NET Core) |

**Version extraction:** Record exact pinned or semver ranges from manifests (e.g., `Flask 3.1.1`, `Express ^4.18.2`, `Flask-SQLAlchemy 3.1.1`). List secondary dependencies separately (`flask-cors`, `sqlite3`, `marshmallow`, `python-dotenv`, etc.).

## 3. Database & Persistence Detection

Scan source files and dependencies for persistence patterns:

| Signal | Persistence Engine / Layer |
|---|---|
| `sqlite3`, `sqlite:///`, `:memory:`, `*.db` | SQLite (raw driver or ORM-backed) |
| `psycopg2`, `asyncpg`, `pg`, `postgresql://` | PostgreSQL |
| `pymysql`, `mysql2`, `mysql://` | MySQL / MariaDB |
| `pymongo`, `mongoose`, `mongodb://` | MongoDB |
| `flask_sqlalchemy`, `sqlalchemy`, `sequelize`, `prisma`, `typeorm`, `knex` | ORM / Query Builder |

**Schema extraction:**
- For raw SQL: extract table names from `CREATE TABLE [IF NOT EXISTS] <table_name>` statements.
- For ORMs: extract `__tablename__`, `define('<name>')`, `@Entity('<name>')`, or model class names.
- Note any initialization/seed scripts (`seed.py`, `initDb()`, migrations) and whether persistence is file-based or in-memory.

## 4. Architecture Topology Classification

Classify the current architecture into one of the following categories based on observed file organization and responsibility boundaries:

| Architecture Style | Observable Signals |
|---|---|
| **Monolithic (Flat / Unstructured)** | Few root files (1–5 files), no subdirectories by layer or domain, routing + business logic + raw SQL tightly intermixed across files. |
| **God-Class / Central Manager** | A single giant class or module (e.g., `*Manager`, `*Service`, `*App`) initializes the DB, registers all routes, executes queries, and runs business logic. |
| **Partially Layered (Anemic / Incomplete MVC)** | Directories like `models/`, `routes/`, `services/`, `utils/` exist, **but** layer boundaries are violated: routes contain business logic and ORM queries directly, there is no `controllers/` or `config/` layer, unrelated domains share route files, or error handling is scattered. |
| **Layered MVC** | Distinct `config/`, `models/`, `controllers/`, `routes/` (or `views/`), and `middlewares/` layers with clean dependency flow and composition root. |

## 5. Business Domain & Endpoint Mapping

Read route registrations (`@app.route`, `app.add_url_rule`, `Blueprint`, `app.get/post/put/delete`, `router.*`) to summarize:
1. **Domain:** High-level purpose of the system and its core entities (e.g., *E-commerce API (products, orders, users)*, *Course platform API (users, courses, enrollments, payments)*, *Task tracker API (tasks, users, categories, reports)*).
2. **Endpoint Inventory:** Keep an internal list of all HTTP methods, URL paths, request fields, and response shapes discovered in Phase 1. This inventory is the contract that Phase 3 MUST preserve and validate.
