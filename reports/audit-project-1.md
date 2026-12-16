================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3.14
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1, sqlite3 (stdlib)
Domain:        E-commerce REST API (products, users, authentication, orders, order items, sales reports, health check, admin)
Architecture:  Monolithic (Flat / Unstructured) — 4 root Python files with no domain or layer subdirectories; routing, business logic, raw SQL, and DB initialization/seeding are tightly intermixed
Source files:  4 files analyzed (~780 lines of code)
DB tables:     produtos, usuarios, pedidos, itens_pedido
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 8 | HIGH: 3 | MEDIUM: 5 | LOW: 3

## Findings

### [CRITICAL] Arbitrary SQL Execution Backdoor (AP-01)
File: app.py:59-78
Description: The `POST /admin/query` endpoint reads a raw SQL string from the request payload (`query = dados.get("sql", "")` at line 62) and executes it directly against SQLite via `cursor.execute(query)` (line 69) with zero authentication, authorization, or statement restrictions.
Impact: Any unauthenticated caller can read all tables, modify or destroy any data, or drop database tables at will.
Recommendation: Remove the `/admin/query` endpoint completely (Playbook `P-01`); database inspection and migrations must never be exposed through an HTTP API.

### [CRITICAL] SQL Injection via String Concatenation Across Data Access Layer (AP-01)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-166, 174, 188, 192, 220, 224, 279-281, 289-299
Description: Every data access function accepting parameters builds SQL statements via string concatenation with `+` and `str(...)`—including `login_usuario` (`models.py:109-111`), `criar_produto` (`47-50`), `atualizar_produto` (`57-61`), `criar_usuario` (`126-129`), `criar_pedido` (`140, 148-166`), `atualizar_status_pedido` (`279-281`), and `buscar_produtos` (`289-299`).
Impact: Attackers can bypass login authentication (e.g., `' OR '1'='1`), exfiltrate the entire database via `UNION SELECT`, tamper with prices/orders, or corrupt/delete records.
Recommendation: Replace all string-concatenated queries with parameterized SQLite queries using `?` placeholders and parameter tuples across dedicated domain model classes (Playbook `P-01`).

### [CRITICAL] Hardcoded Secret Key & Sensitive Configuration Exposure in Health Endpoint (AP-02)
File: app.py:7, controllers.py:285-290
Description: `app.config["SECRET_KEY"]` is hardcoded as `"minha-chave-super-secreta-123"` in `app.py:7`, and `health_check()` in `controllers.py:285-290` publicly returns `"secret_key": "minha-chave-super-secreta-123"`, `"db_path": "loja.db"`, `"debug": True`, and `"ambiente": "producao"` in the `GET /health` JSON response.
Impact: Leaks the application signing secret and internal infrastructure metadata to any unauthenticated caller, enabling session/token forgery and reconnaissance.
Recommendation: Move secrets and runtime settings into a `config/` module backed by environment variables with `.env.example`, and strip `secret_key`, `db_path`, and `debug` from the `/health` payload (Playbook `P-02`).

### [CRITICAL] Plaintext User Passwords Exposed in API Responses (AP-02)
File: models.py:72-103, controllers.py:128-144
Description: `get_todos_usuarios()` (`models.py:75, 83`) and `get_usuario_por_id()` (`models.py:92, 99`) execute `SELECT * FROM usuarios` and explicitly serialize `"senha": row["senha"]` into the response dictionaries returned by `GET /usuarios` (`controllers.py:128-134`) and `GET /usuarios/<id>` (`controllers.py:136-144`).
Impact: Exposes every user's credentials (including the admin account) in plaintext over unauthenticated GET endpoints, leading to immediate account takeover and privacy compliance violations.
Recommendation: Never select or serialize password fields in user read queries or response serializers; implement a safe `UserModel.to_public_dict()` that excludes credential columns (Playbook `P-03`).

### [CRITICAL] God Modules Mixing Multiple Domains and Architectural Layers (AP-03)
File: models.py:1-314, controllers.py:1-292
Description: `models.py` (314 lines) bundles 4 unrelated domains (products, users/auth, orders/order items, sales reports) together with raw SQL, stock validation, discount calculation, and dict serialization. `controllers.py` (292 lines) packs 16 handlers across 5 domains (products, users/auth, orders, reports, health) with HTTP parsing, validation, notification prints, and direct DB access in one flat module.
Impact: Violates Single Responsibility Principle (SRP), blocks isolated unit testing, creates merge conflicts across unrelated features, and increases regression risk on every edit.
Recommendation: Decompose into cohesive MVC layers separated by domain: `config/`, `models/` (per entity), `controllers/` (per domain), `routes/` (Flask Blueprints per domain), and `middlewares/` (Playbook `P-04`).

### [CRITICAL] Plaintext Password Storage, Weak Seed Credentials & Missing Authentication (AP-04)
File: database.py:75-83, models.py:105-131, controllers.py:167-186
Description: Seed users in `database.py:75-83` store weak plaintext passwords (`"admin123"`, `"123456"`, `"senha123"`). `criar_usuario()` (`models.py:122-131`) inserts plaintext passwords directly, `login_usuario()` (`models.py:105-120`) compares plaintext passwords in SQL, and `login()` (`controllers.py:167-186`) issues no signed session/token while all mutating endpoints remain unauthenticated.
Impact: Any database dump immediately compromises all accounts, and there is no verifiable authentication mechanism protecting sensitive or administrative operations.
Recommendation: Hash all passwords with Werkzeug's `generate_password_hash` / `check_password_hash` (PBKDF2/scrypt), issue signed tokens on login, and guard privileged routes with auth middleware (Playbook `P-03`).

### [CRITICAL] Unauthenticated Destructive Admin Endpoint (AP-04)
File: app.py:47-57
Description: `POST /admin/reset-db` deletes all rows from `itens_pedido`, `pedidos`, `produtos`, and `usuarios` (`app.py:51-55`) without any authentication, role check, confirmation token, or non-production environment guard.
Impact: A single unauthenticated HTTP POST permanently wipes the entire store database.
Recommendation: Remove or protect `/admin/reset-db` behind explicit admin authentication and a strict non-production environment flag (Playbook `P-03`).

### [CRITICAL] Broken Referential Integrity & Non-Atomic Multi-Step Order Creation (AP-05)
File: database.py:14-53, models.py:65-70, 133-169
Description: Table definitions in `database.py:14-53` omit `FOREIGN KEY`, `NOT NULL`, and `UNIQUE` (on `usuarios.email`, line 30) constraints, and `PRAGMA foreign_keys = ON` is never enabled. `deletar_produto()` (`models.py:65-70`) hard-deletes products referenced by `itens_pedido`, leaving orphaned items. `criar_pedido()` (`models.py:133-169`) never checks whether `usuario_id` exists, runs multi-step order insert + item inserts + stock decrements without explicit `BEGIN`/`ROLLBACK` transaction management, and lacks atomic stock checks (`WHERE id = ? AND estoque >= ?`), allowing negative stock on duplicate items or concurrent requests.
Impact: Orphaned order items, orders linked to non-existent users, partial uncommitted writes on mid-flight failures, duplicate user emails, and oversold/negative inventory.
Recommendation: Enable `PRAGMA foreign_keys = ON`, add `FOREIGN KEY`, `NOT NULL`, `UNIQUE`, and `CHECK` constraints to the schema, validate `usuario_id` existence, guard product deletion (or use soft delete via `ativo`), and wrap order creation + atomic stock deduction in a single managed DB transaction with rollback on error (Playbook `P-09`).

### [HIGH] Fat Routes, Direct DB Access in Controllers & Inline Side Effects (AP-06)
File: app.py:4, 11-30, 47-78, controllers.py:3, 208-210, 247-250, 264-292, models.py:139-146, 256-273
Description: `app.py` registers all routes imperatively in one root file (`11-30`) and runs raw SQL directly inside `/admin/reset-db` and `/admin/query` (`47-78`). `controllers.py` imports `get_db` directly (line 3), runs 4 raw SQL queries inside `health_check()` (`266-274`), and hardwires Email/SMS/Push notification prints directly inside HTTP handlers (`208-210, 247-250`). Meanwhile, business rules (stock validation in `models.py:139-146`, discount tiers in `models.py:256-273`) are embedded inside raw data-access functions.
Impact: Breaks MVC layer boundaries; routes, controllers, and persistence logic cannot be reused or unit-tested independently.
Recommendation: Move route declarations into thin domain Flask Blueprints (`routes/`), move all SQL into `models/`, keep orchestration and business rules in `controllers/` (or domain services), and decouple notification side effects behind an injectable notifier interface (Playbook `P-05`).

### [HIGH] Global Mutable Database Connection & Tight Module Coupling (AP-07)
File: database.py:4-11, 56-86, models.py:1, controllers.py:2-3, app.py:3-4
Description: `database.py:4-11` stores a single module-level mutable `db_connection` global opened with `sqlite3.connect(db_path, check_same_thread=False)` that is never closed per request or on teardown, and couples connection acquisition with schema DDL (`14-54`) and data seeding (`56-84`). `app.py`, `controllers.py`, and `models.py` directly import concrete modules instead of receiving dependencies via injection.
Impact: Concurrent requests share a single SQLite connection and transaction state (causing race conditions, `OperationalError` locks, and dirty commits/rollbacks across requests), and components cannot be tested with isolated DB instances without mutating globals.
Recommendation: Manage per-request SQLite connections via Flask's `g` context and `app.teardown_appcontext` (or a repository/DB factory injected via the application factory), and separate schema initialization/seeding into dedicated setup routines (Playbook `P-06`).

### [HIGH] Missing Centralized Error Handling & Internal Exception Leakage (AP-09)
File: controllers.py:5-292, app.py:68-78
Description: There is no centralized Flask `@app.errorhandler` middleware or domain exception hierarchy. All 16 controller functions in `controllers.py` and `executar_query` in `app.py:68-78` repeat identical `try ... except Exception as e:` blocks returning `jsonify({"erro": str(e)}), 500`.
Impact: Exposes raw SQLite/Python internal error strings to clients, masks client-side 400 errors (e.g., malformed JSON or `ValueError`) as 500 Internal Server Errors, and introduces heavy boilerplate across every handler.
Recommendation: Define typed domain exceptions (`ValidationError`, `NotFoundError`, `ConflictError`, `UnauthorizedError`) and register centralized error handlers in `middlewares/error_handler.py` that log full stack traces internally and return safe, standardized JSON errors (Playbook `P-10`).

### [MEDIUM] N+1 Queries & Redundant Multi-Scan Aggregations (AP-10)
File: models.py:139-166, 171-233, 235-254, controllers.py:268-274
Description: `get_pedidos_usuario` (`models.py:171-201`) and `get_todos_pedidos` (`models.py:203-233`) execute nested loops with `cursor2` (`188, 220`) to fetch order items per order and `cursor3` (`192, 224`) to fetch product names per item (`1 + P + P*I` queries). `relatorio_vendas()` (`models.py:239-254`) executes 5 separate full-table aggregation queries on `pedidos`, `criar_pedido()` (`models.py:140, 155`) queries every product twice, and `health_check()` (`controllers.py:268-274`) runs 4 sequential queries.
Impact: Latency and database I/O grow linearly/quadratically with order and item counts, degrading performance under load.
Recommendation: Replace nested order loops with a single `LEFT JOIN` query across `pedidos`, `itens_pedido`, and `produtos`; collapse `relatorio_vendas()` into one `COUNT(*)` / `SUM(CASE WHEN ...)` SQL query; and cache product rows fetched during `criar_pedido()` validation instead of re-querying (Playbook `P-08`).

### [MEDIUM] Obsolete Flask Wiring & Unguarded JSON Parsing Patterns (AP-11)
File: app.py:6-30, 61, controllers.py:26, 66, 148, 169, 190, 239
Description: While no deprecated stdlib/ORM methods (such as `datetime.utcnow()` or SQLAlchemy 1.x `Model.query.get()`) are called, the app relies on obsolete Flask patterns: a module-level global `Flask(__name__)` instance wired via 16 flat `app.add_url_rule(...)` calls (`app.py:6-30`) instead of `flask.Blueprint` and an application factory (`create_app()`), and bare `request.get_json()` calls (`app.py:61`, `controllers.py:26, 66, 148, 169, 190, 239`) without `silent=True`, which in Flask 3 raise `UnsupportedMediaType`/`BadRequest` that the broad `except Exception` blocks convert into HTTP 500.
Impact: Prevents clean multi-environment instantiation (e.g., isolated test apps) and causes valid HTTP 400/415 client errors to return misleading HTTP 500 responses.
Recommendation: Migrate to a Flask `create_app(config)` application factory registering domain `Blueprint`s, and parse JSON payloads with `request.get_json(silent=True)` coupled with centralized validation/error handling (Playbook `P-11`).

### [MEDIUM] Code Duplication Across Models and Controllers (AP-12)
File: models.py:12-21, 31-40, 79-86, 95-102, 171-233, 304-313, controllers.py:24-96
Description: `get_pedidos_usuario` (`models.py:171-201`) and `get_todos_pedidos` (`models.py:203-233`) are nearly identical copies differing only by a `WHERE` clause. Product dict mapping is duplicated 3 times (`models.py:12-21, 31-40, 304-313`), user dict mapping is duplicated twice (`models.py:79-86, 95-102`), and product validation logic is copy-pasted between `criar_produto` (`controllers.py:28-54`) and `atualizar_produto` (`controllers.py:72-90`), where the two copies have already drifted apart.
Impact: Bug fixes or schema changes must be applied in multiple places, leading to inconsistent rules (e.g., `atualizar_produto` accepts invalid categories and overly short/long names).
Recommendation: Extract shared row serializers (`_serialize_product`, `_serialize_user`), unify order retrieval via an optional `usuario_id` filter parameter, and centralize product payload validation in a single reusable validator (Playbook `P-12`).

### [MEDIUM] Missing Input Validation & Inconsistent API Error Formats (AP-12)
File: controllers.py:20, 29-54, 70-90, 118-121, 146-175, 183, 188-206, 237-245, 292, models.py:275-283, app.py:61-64
Description: Multiple endpoints lack input checks: `buscar_produtos` (`controllers.py:118-121`) casts `float(preco_min)` / `float(preco_max)` without catching `ValueError`; `criar_produto`/`atualizar_produto` do not validate numeric types for `preco`/`estoque` (`atualizar_produto` also omits name length and category checks); `criar_usuario` (`146-163`) skips email format and password strength checks; `login` (`169-171`), `atualizar_status_pedido` (`239-240`), and `executar_query` (`app.py:61-62`) call `dados.get(...)` without checking if `dados` is `None`; `criar_pedido` (`188-203`) does not validate item structure or enforce `quantidade > 0` (negative quantity increases stock); and `atualizar_status_pedido` (`models.py:275-283`) returns 200 even when `pedido_id` does not exist. Additionally, error responses inconsistently include/omit `"sucesso": False` (`controllers.py:20, 183, 206` vs `29-54, 70-90`) and `health_check` uses `{"status": "erro", "detalhes": ...}` (`292`).
Impact: Malformed client inputs crash handlers with HTTP 500 or corrupt inventory (via negative order quantities), and API consumers cannot rely on a uniform error contract.
Recommendation: Introduce shared request validation helpers returning HTTP 400 on invalid types/ranges/missing fields, verify entity existence (`cursor.rowcount`) before returning 200 on updates, and enforce a uniform JSON error envelope via centralized middleware (Playbook `P-12`).

### [MEDIUM] Unsafe Debug Mode Enabled on All Interfaces & Unrestricted CORS (AP-12)
File: app.py:8-9, 88
Description: `app.config["DEBUG"] = True` (`app.py:8`) and `app.run(host="0.0.0.0", port=5000, debug=True)` (`app.py:88`) hardcode Flask's debug mode bound to all network interfaces, while `CORS(app)` (`app.py:9`) permits unrestricted cross-origin requests from any origin.
Impact: Exposing the Werkzeug interactive debugger on `0.0.0.0` creates a severe remote code execution vector in non-local environments, and wildcard CORS widens cross-site attack exposure.
Recommendation: Default `DEBUG` to `False` driven by environment variables (`FLASK_DEBUG`), configure host/port and allowed CORS origins via `config/`, and run via a WSGI server in production (Playbook `P-02`, `P-12`).

### [LOW] Magic Numbers & Hardcoded Business/Config Constants (AP-13)
File: models.py:257-262, controllers.py:47-52, 242, 285-287, app.py:36, 88, database.py:5
Description: Discount revenue tiers and percentages (`10000`, `0.1`, `5000`, `0.05`, `1000`, `0.02`) are embedded directly in `models.py:257-262`. Product name bounds (`2`, `200`), valid categories (`controllers.py:52`), and valid order statuses (`controllers.py:242`) are hardcoded inside functions. API version `"1.0.0"` (`app.py:36`, `controllers.py:285`), DB path `"loja.db"` (`database.py:5`, `controllers.py:287`), and bind port `5000` (`app.py:88`) are repeated as magic literals.
Impact: Business rules and runtime settings are scattered and difficult to maintain or change consistently without searching the codebase.
Recommendation: Extract business thresholds, allowed enums/sets, and runtime constants into named constants in `config/` and domain modules (Playbook `P-12`).

### [LOW] Ad-Hoc print() Logging & Built-in Name Shadowing (AP-13)
File: app.py:56, 83-86, controllers.py:8, 11, 14, 56-57, 61, 64, 98, 106, 136, 160-161, 179, 182, 208-210, 219, 248, 250, models.py:24, 54, 65, 89, 187, 191, 219, 223
Description: Operational events and errors are emitted via raw `print()` with manual string concatenation (`app.py:56, 83-86`, `controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250`) instead of structured logging. Multiple functions shadow Python's built-in `id` (`models.py:24, 54, 65, 89`, `controllers.py:14, 56, 64, 98, 136, 160`), and order queries use numbered cursors (`cursor2`, `cursor3` at `models.py:187, 191, 219, 223`).
Impact: Logs lack timestamps, severity levels, and structured context for monitoring; shadowing built-in `id` and numbered cursor names reduce readability and can cause subtle bugs.
Recommendation: Replace `print()` calls with Python's `logging.getLogger(__name__)` configured at app startup, and rename `id` parameters/variables to descriptive names (`produto_id`, `usuario_id`) (Playbook `P-12`).

### [LOW] Unused Imports, Unused Schema Column & Unimplemented Cancellation Stub (AP-14)
File: database.py:2, 22, models.py:2, 68, controllers.py:249-250
Description: `import os` in `database.py:2` and `import sqlite3` in `models.py:2` are never referenced. The `produtos.ativo` column (`database.py:22`) is never filtered or toggled because `deletar_produto` performs a hard `DELETE` (`models.py:68`). In `controllers.py:249-250`, cancelling an order prints `"Devolver estoque."` without actually restoring product stock.
Impact: Unused imports and dead columns/stub messages clutter the codebase and mislead maintainers into assuming soft deletion and stock restoration are implemented.
Recommendation: Remove unused imports, either leverage `ativo` for soft deletion (protecting order item history) or drop unused schema fields, and implement atomic stock restoration on order cancellation inside the order controller/model.

================================
Total: 19 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
