# Anti-Patterns & Code Smells Catalog (Phase 2)

Cross-reference every source file against this technology-agnostic catalog during **Phase 2**. Every finding MUST cite exact `file:line` (or `file:start-end`) evidence.

## Severity Scale

| Severity | Criteria (MVC, SOLID & Security) |
|---|---|
| **CRITICAL** | Severe architectural or security failures that expose sensitive data, allow exploitation (SQL injection, hardcoded credentials, plaintext/broken passwords, arbitrary code/SQL execution), break data integrity, or completely violate separation of concerns (God Class / God Module). |
| **HIGH** | Major MVC or SOLID violations that severely hinder maintainability and testability (fat routes/controllers with heavy business logic or DB queries, global mutable state, tight coupling without DI, callback hell, missing centralized error handling / bare exception catches). |
| **MEDIUM** | Standardization, performance, or modernization problems (N+1 queries, deprecated APIs, duplicated code, missing input validation, debug mode enabled in production, inconsistent response formats). |
| **LOW** | Readability and hygiene issues (magic numbers, cryptic variable names, raw `print`/`console.log` instead of structured logging, dead code, unused imports or dependencies). |

---

## CRITICAL Anti-Patterns

### AP-01: SQL Injection & Arbitrary SQL Execution
- **Severity:** `CRITICAL`
- **Detection Signals:**
  - SQL queries built via string concatenation (`"SELECT ... " + id`, `'WHERE email = ' + email`), string formatting (`%s` with `%`, `.format()`, Python f-strings `f"SELECT ... {var}"`), or JS template literals (`` `SELECT ... ${var}` ``) passed directly to `execute()`, `query()`, `all()`, `get()`, `run()`.
  - Endpoints accepting raw SQL strings from HTTP request payloads and executing them directly against the database.
- **Impact:** Attackers can bypass authentication, exfiltrate all database contents, modify records, or destroy tables.
- **Target Refactoring:** Playbook Pattern `P-01` (Parameterized Queries) & removal of raw SQL execution endpoints.

### AP-02: Hardcoded Credentials & Sensitive Data Exposure
- **Severity:** `CRITICAL`
- **Detection Signals:**
  - Literal strings assigned to `SECRET_KEY`, `dbPass`, `password`, `apiKey`, `paymentGatewayKey`, `smtpPassword`, `token`, or connection credentials in source files.
  - Endpoints returning password fields or hashes in JSON responses (e.g., `to_dict()` including `'password'` or `'secret'`, `SELECT * FROM users` serialized directly).
  - Health or debug endpoints exposing `secret_key`, `db_path`, credentials, or internal environment flags.
  - Logging sensitive data to stdout/console (credit card numbers, payment gateway keys, passwords).
- **Impact:** Credential compromise, PCI/LGPD/GDPR violations, account takeover, and unauthorized external service access.
- **Target Refactoring:** Playbook Pattern `P-02` (Environment Config & Secret Hygiene) & `P-03` (Safe Serialization).

### AP-03: God Class / God Module
- **Severity:** `CRITICAL`
- **Detection Signals:**
  - A single class or module (>150 lines or spanning ≥ 3 unrelated business domains) responsible for multiple architectural layers simultaneously: DB schema initialization, seeding, route registration, request parsing, business logic, persistence, and response formatting.
  - Multiple domain entities (e.g., products, users, orders, reports) crammed into one `models` or `controllers` file without domain separation.
- **Impact:** Violates Single Responsibility Principle (SRP); impossible to unit test in isolation; high regression risk on every edit.
- **Target Refactoring:** Playbook Pattern `P-04` (Decompose into Cohesive MVC Layers by Domain).

### AP-04: Broken Cryptography, Weak Auth & Unauthenticated Destructive Endpoints
- **Severity:** `CRITICAL`
- **Detection Signals:**
  - Passwords stored in plaintext in database inserts or seed data.
  - Password hashing using broken or unsalted algorithms (`hashlib.md5`, `hashlib.sha1`) or custom ad-hoc loops (e.g., repeated Base64 truncation).
  - Forged/predictable authentication tokens (e.g., `'fake-jwt-token-' + str(user.id)`).
  - Destructive administrative routes (e.g., `/admin/reset-db`, `DELETE FROM ...`) exposed without authentication or environment guards.
- **Impact:** Trivial password cracking, trivial token forgery/impersonation, and unauthenticated total data loss.
- **Target Refactoring:** Playbook Pattern `P-03` (Strong Password Hashing, Signed Tokens & Protected Admin Controls).

### AP-05: Broken Referential Integrity & Non-Atomic Multi-Step Writes
- **Severity:** `CRITICAL`
- **Detection Signals:**
  - `DELETE` on a parent entity (e.g., `users`) without foreign key constraints (`ON DELETE CASCADE`) or transactional deletion of child records (`enrollments`, `payments`, `tasks`), leaving orphaned rows.
  - Multi-step state mutations (e.g., creating an order + inserting line items + decrementing stock, or creating enrollment + payment + audit log) performed across separate statements without an atomic database transaction (`BEGIN`/`COMMIT`/`ROLLBACK`) or stock-race protection.
- **Impact:** Corrupted database state, orphaned financial/domain records, negative stock, and partial writes on mid-flight errors.
- **Target Refactoring:** Playbook Pattern `P-09` (Atomic Transactions & Referential Integrity).

---

## HIGH Anti-Patterns

### AP-06: Fat Routes / Fat Controllers & Misplaced Domain Responsibilities
- **Severity:** `HIGH`
- **Detection Signals:**
  - Route definition files (`routes/*.py`, `app.js`) executing ORM/SQL queries, validation rules, business calculations, and manual dict/object serialization directly instead of delegating to Controllers and Models.
  - Controllers importing DB connection helpers directly and running raw SQL (e.g., in `/health` or reports).
  - Unrelated domain CRUD endpoints grouped into an arbitrary route module (e.g., resource CRUD mixed inside a reports route module).
  - Side effects (sending email/SMS/push notifications) hardwired inline inside HTTP handlers.
- **Impact:** Breaks MVC boundaries; routes cannot be reused or tested independently of HTTP transport.
- **Target Refactoring:** Playbook Pattern `P-05` (Thin Routes + Dedicated Domain Controllers).

### AP-07: Global Mutable State & Tight Coupling (No Dependency Injection)
- **Severity:** `HIGH`
- **Detection Signals:**
  - Module-level mutable globals shared across requests (`global db_connection`, `let globalCache = {}`, module-level counters, in-memory lists on uninjected service instances).
  - SQLite connections opened once globally with `check_same_thread=False` and never closed cleanly per request/app context.
  - Classes instantiating concrete dependencies (DB connections, SMTP clients, config) directly inside constructors instead of receiving them via Dependency Injection.
- **Impact:** Thread-safety bugs, memory leaks (unbounded global caches), hidden side effects, and untestable components.
- **Target Refactoring:** Playbook Pattern `P-06` (Dependency Injection & Managed Request/App Lifecycle).

### AP-08: Callback Hell / Pyramid of Doom & Unhandled Async Errors
- **Severity:** `HIGH`
- **Detection Signals:**
  - Deeply nested asynchronous callbacks (≥ 3 levels of indentation) chaining DB queries or I/O operations.
  - Manual completion counters (`pending--`; `if (pending === 0) res.json(...)`) to coordinate async loops.
  - Async callbacks accepting `(err, result)` that never check `if (err)` and proceed assuming `result` is valid (or silently hang the HTTP request on failure).
- **Impact:** Fragile control flow, race conditions, silent request hangs, and unreadable code.
- **Target Refactoring:** Playbook Pattern `P-07` (Promisified DB Adapter + `async/await`).

### AP-09: Missing Centralized Error Handling & Bare Exception Catching
- **Severity:** `HIGH`
- **Detection Signals:**
  - Bare `except:` clauses in Python (catching `SystemExit`/`KeyboardInterrupt` and hiding root causes).
  - Repetitive `try/except` blocks in every endpoint returning raw exception strings (`str(e)` / `err.message`) with HTTP 500 (leaking internal implementation details).
  - Express/Node apps with no 4-argument error-handling middleware `(err, req, res, next)` and inconsistent error payloads (plain text mixed with JSON).
- **Impact:** Inconsistent API error contracts, leaked stack/SQL details, silent bugs, and boilerplate clutter.
- **Target Refactoring:** Playbook Pattern `P-10` (Centralized Error Middleware & Typed Domain Exceptions).

---

## MEDIUM Anti-Patterns

### AP-10: N+1 Query Problem & Inefficient Data Access
- **Severity:** `MEDIUM`
- **Detection Signals:**
  - Executing database queries (`SELECT`, `Model.query.get()`, `Model.query.filter_by()`, `db.get()`, `db.all()`) inside a `for` / `forEach` loop over parent records.
  - Accessing lazy-loaded ORM relationships inside a loop (`len(parent.children)` per record) without eager loading or SQL aggregation.
  - Running 5–15 separate `COUNT(*)` / `SUM()` queries sequentially plus fetching every row into memory (`Model.query.all()`) to compute summary metrics that SQL `GROUP BY` / conditional `SUM(CASE WHEN ...)` handles in 1 query.
  - Querying the same record twice within a single write operation (e.g., selecting full row in a validation loop, then re-selecting a single column in an insert loop).
- **Impact:** Linear/quadratic latency growth as table size increases; DB connection exhaustion under load.
- **Target Refactoring:** Playbook Pattern `P-08` (SQL JOINs, Eager Loading & Single-Query Aggregations).

### AP-11: Deprecated APIs & Obsolete Language/Framework Patterns
- **Severity:** `MEDIUM`
- **Detection Signals:**
  - **Python:**
    - `datetime.utcnow()` or `datetime.utcfromtimestamp()` — deprecated since Python 3.12 (`DeprecationWarning`); replace with `datetime.now(timezone.utc)`.
    - `Model.query.get(pk)` — deprecated in SQLAlchemy 2.0 (`LegacyAPIWarning`); replace with `db.session.get(Model, pk)`.
    - `type(x) == list` — obsolete type comparison; replace with `isinstance(x, list)`.
    - Removed/deprecated stdlib modules (`cgi`, `distutils`, `imp`, `flask.Markup`).
  - **Node.js / Express:**
    - `new Buffer(...)` — deprecated/unsafe; replace with `Buffer.from(...)` / `Buffer.alloc(...)`.
    - `url.parse(...)` — deprecated (DEP0169); replace with `new URL(...)`.
    - `req.param(...)` or `res.send(status, body)` — deprecated in Express 4+; replace with `req.params`/`req.body`/`req.query` and `res.status(status).json(body)`.
    - `sqlite3.verbose()` in production runtime or callback-only DB access without Promises/`async-await`.
    - `crypto.createCipher(...)` — deprecated; replace with `crypto.createCipheriv(...)` or `crypto.scryptSync`.
    - `var` declarations or `let` used for immutable bindings (prefer `const`).
  - **General:** Any library call emitting runtime `DeprecationWarning` / `LegacyAPIWarning` or superseded by a safer standard API in the installed framework version.
- **Impact:** Runtime warnings, future upgrade breakage, subtle timezone/security bugs.
- **Target Refactoring:** Playbook Pattern `P-11` (Modern API Migration).

### AP-12: Code Duplication, Missing Input Validation & Unsafe Debug Configuration
- **Severity:** `MEDIUM`
- **Detection Signals:**
  - Identical or near-identical query, serialization, or business-rule blocks copy-pasted across multiple functions (e.g., list-all vs list-by-owner queries, repeated status/date checks despite an existing model method, validation duplicated between `create` and `update`).
  - Missing validation on query parameters or request bodies (e.g., unguarded `int()` / `float()` casts causing unhandled `ValueError` → 500; missing email/card format validation; insecure fallback default passwords when omitted).
  - Hardcoded `DEBUG = True` / `app.run(debug=True)` in application entry points.
  - Inconsistent response formats across endpoints (`res.send("text")` mixed with `res.json({...})`).
- **Impact:** Divergent behavior when rules change, unhandled 500 crashes on malformed input, and remote code execution risk if Werkzeug debugger is exposed in production.
- **Target Refactoring:** Playbook Pattern `P-12` (Reusable Validators, DRY Helpers & Safe Environment Config).

---

## LOW Anti-Patterns

### AP-13: Magic Numbers, Hardcoded Constants, Poor Naming & Ad-Hoc Logging
- **Severity:** `LOW`
- **Detection Signals:**
  - Unexplained numeric or string literals embedded in business logic (hardcoded discount thresholds/rates, string length bounds, priority ranges, card prefix checks, iteration counts, hardcoded ports, date windows).
  - Cryptic single-letter or heavily abbreviated variable names (`u`, `e`, `p`, `cid`, `cc`, `c`, `d`, `td`).
  - Using raw `print()` or `console.log()` for operational logging instead of a configured logger (`logging.getLogger` / structured logger).
- **Impact:** Reduced readability, harder onboarding, noisy unstructured logs that cannot be filtered by level.
- **Target Refactoring:** Playbook Pattern `P-12` (Named Constants, Descriptive Identifiers & Structured Logging).

### AP-14: Dead Code & Unused Imports / Dependencies
- **Severity:** `LOW`
- **Detection Signals:**
  - Imported modules never referenced in the file (e.g., `import os, sys, json, time, math, hashlib, sqlite3`).
  - Defined utility functions, constants, service classes, or exported variables never invoked anywhere in the application (unused validators, unused service modules, unused module-level counters).
  - Duplicate or unused dependencies declared in manifest files.
- **Impact:** Misleads maintainers into thinking utilities are enforced, bloats codebase, and increases maintenance surface.
- **Target Refactoring:** Integrate useful helpers/constants into the proper MVC layers and remove genuinely unused imports/dead code.
