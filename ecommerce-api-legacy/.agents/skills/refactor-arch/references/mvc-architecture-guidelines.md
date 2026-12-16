# MVC Architecture Guidelines (Phase 3)

Use these guidelines during **Phase 3** to design and implement a clean, idiomatic Model-View-Controller (MVC) architecture adapted to the project's language, framework, and current structure.

## 1. Layer Responsibilities & Dependency Direction

Strict unidirectional dependency flow:

```text
HTTP Request
   │
   ▼
Entry Point / Composition Root (app factory + middleware registration)
   │
   ▼
Views / Routes (thin HTTP routing & Blueprint/Router mapping)
   │
   ▼
Controllers (request parsing, input validation, flow orchestration, HTTP responses)
   │
   ▼
Models (data access, parameterized queries/ORM, domain invariants, safe serialization)
   │
   ▼
Database / Config (connection management, transactions, environment settings)
```

Cross-cutting layer: **Middlewares** (centralized error handling, logging, CORS/security headers).

### Layer Contracts

| Layer | Owns | MUST NOT Contain |
|---|---|---|
| **Config (`config/`)** | Environment variable loading (`os.getenv` / `process.env`), typed defaults, domain constants (limits, valid enums, discount tiers), logger configuration. | Hardcoded production secrets, business logic, DB queries. |
| **Database (`database/` or `config/database.*`)** | Connection lifecycle, schema initialization, transaction helpers, foreign key enforcement (`PRAGMA foreign_keys = ON`), optional seed routine. | Business logic, HTTP objects (`request`/`req`, `res`). |
| **Models (`models/`)** | Entity representation, data access methods (parameterized SQL or ORM queries), eager loading / SQL aggregations, atomic transactions, password hashing helpers, safe `to_dict()` / serialization excluding secrets. | HTTP status codes, `request`/`res` objects, route definitions, `print`/`console.log` notifications. |
| **Controllers (`controllers/`)** | Extracting input from requests, validating parameters/payloads (or calling dedicated validators), orchestrating model calls and domain services, formatting consistent JSON responses and HTTP status codes. | Raw SQL queries, direct DB cursor creation, hardcoded config values, bare `except:`. |
| **Views / Routes (`routes/` or `views/`)** | Mapping URL paths and HTTP methods to controller handlers, grouping endpoints cohesively by resource/domain (1 route module per domain). | Business logic, SQL/ORM queries, validation rules, data serialization. |
| **Middlewares (`middlewares/`)** | Centralized error handler converting domain/validation/not-found/conflict/auth exceptions into uniform JSON responses with proper HTTP status codes; hiding raw stack traces in non-debug mode. | Domain persistence queries. |
| **Composition Root (`app.py`, `src/app.js`)** | Application factory (`create_app()` / `createApp()`), dependency wiring, route/blueprint registration, middleware registration, clean server startup guarded by main check. | Inline SQL, route business logic, hardcoded secrets. |

## 2. Adapting to Technology Stack

### Python / Flask
```text
project/
├── config/
│   ├── __init__.py
│   └── settings.py          # Config class from env vars + domain constants
├── database/                # (or database.py when small + SQLAlchemy db instance)
│   └── ...                  # Connection factory / SQLAlchemy db + PRAGMA foreign_keys
├── models/
│   ├── __init__.py
│   └── <domain>_model.py    # One cohesive model module per domain entity
├── controllers/
│   ├── __init__.py
│   └── <domain>_controller.py
├── routes/                  # (Views/Routes layer via Flask Blueprints)
│   ├── __init__.py
│   └── <domain>_routes.py
├── middlewares/
│   ├── __init__.py
│   └── error_handler.py     # Custom AppError hierarchy + Flask @app.errorhandler
├── services/                # Optional: external integrations (email/notifications)
├── .env.example
└── app.py                   # create_app() composition root
```

### Node.js / Express
```text
project/
├── src/
│   ├── config/
│   │   ├── settings.js      # process.env config + domain constants
│   │   └── database.js      # Promisified DB wrapper, transactions, schema/seed
│   ├── models/
│   │   └── <domain>Model.js # Parameterized queries, JOINs, transactional ops
│   ├── controllers/
│   │   └── <domain>Controller.js
│   ├── routes/
│   │   └── <domain>Routes.js # express.Router() binding paths -> controllers
│   ├── middlewares/
│   │   └── errorHandler.js  # Custom AppError classes + 4-arg Express error middleware
│   └── app.js               # createApp() factory + server bootstrap when run directly
├── .env.example
└── package.json
```

### Other Stacks (Go, Java, Ruby, PHP, etc.)
Apply the exact same layer separation using idiomatic directory/package conventions of the target language (e.g., `internal/config`, `internal/models`, `internal/controllers`, `internal/routes`, `internal/middleware` in Go; `config`, `model`, `controller`, `router`, `middleware` in Java/Spring or TypeScript/NestJS).

## 3. Adapting to Current Architectural Maturity

### Case A: Monolithic / God-Class Legacy Project
- Decompose giant files/classes into domain-scoped models, controllers, and routes.
- Extract all configuration and constants into `config/`.
- Introduce centralized `middlewares/` for error handling.
- Keep the entry-point path (`app.py`, `src/app.js`) compatible with existing start commands (`python app.py`, `npm start`) so deployment scripts continue working seamlessly.

### Case B: Partially Layered Project (Already Has `models/`, `routes/`, etc.)
- **Respect and elevate what already works** (e.g., existing ORM models, Flask Blueprints, `seed.py`) rather than rewriting unnecessarily.
- **Introduce missing MVC layers:** add `config/`, `controllers/`, and `middlewares/`.
- **Fix boundary violations:** move business logic, validation, and ORM queries out of `routes/` into `controllers/` and `models/`; split misplaced endpoints (e.g., category routes inside report routes) into their own cohesive route/controller modules.
- **Eliminate dead code & consolidate helpers:** wire useful validation/formatting helpers into controllers/models and remove unused code and imports.

## 4. Backward Compatibility & Security Trade-Offs

- **Preserve external API contracts:** Keep every existing route path, HTTP method, accepted request field names (including legacy abbreviated field names if existing clients depend on them), and response JSON keys.
- **Non-negotiable security fixes:**
  - NEVER preserve plaintext password storage or returning password/hash fields in API responses.
  - NEVER preserve secrets/credentials in health endpoints or logs.
  - NEVER preserve unauthenticated arbitrary SQL execution endpoints; remove them and document the removal clearly in the Phase 3 summary.
  - Guard destructive administrative endpoints behind an environment-configured admin token or explicitly restrict them.
