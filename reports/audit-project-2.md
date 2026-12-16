================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js v26.14.0)
Framework:     Express ^4.18.2
Dependencies:  sqlite3 ^5.1.6
Domain:        LMS / E-commerce checkout API (users, courses, enrollments, payments, audit logs, financial reports)
Architecture:  God-Class / Central Manager — single AppManager class owns DB initialization, seeding, routing, business logic, persistence, and reporting alongside shared global utility state
Source files:  3 files analyzed (~180 lines of code)
DB tables:     users, courses, enrollments, payments, audit_logs (SQLite in-memory)
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 8 | HIGH: 7 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] Hardcoded Credentials & Live API Keys (AP-02)
File: src/utils.js:1-7
Description: The `config` object hardcodes sensitive credentials directly in source code, including `dbUser: "admin_master"` (line 2), `dbPass: "senha_super_secreta_prod_123"` (line 3), `paymentGatewayKey: "pk_live_1234567890abcdef"` (line 4), and `smtpUser: "no-reply@fullcycle.com.br"` (line 5).
Impact: Committing live payment keys and database credentials to source control leads to credential compromise, unauthorized payment gateway/database access, and compliance violations.
Recommendation: Move all configuration into a dedicated `src/config/` module loaded from environment variables (`process.env`) with a `.env.example` template and zero hardcoded secrets.

### [CRITICAL] Plaintext Logging of Credit Card & Payment Gateway Key (AP-02)
File: src/AppManager.js:45
Description: The checkout handler prints the raw customer credit card number (`cc`) and the live payment gateway secret (`config.paymentGatewayKey`) directly to stdout via `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)`.
Impact: Exposes PCI-regulated cardholder data and live API credentials in application logs, log aggregators, and terminal outputs.
Recommendation: Remove raw card numbers and API keys from all log statements; log only masked/redacted identifiers (e.g., last 4 digits or tokenized reference) via a structured logger.

### [CRITICAL] God Class / Central Manager Anti-Pattern (AP-03)
File: src/AppManager.js:4-139
Description: `AppManager` centralizes five business domains (`users`, `courses`, `enrollments`, `payments`, `audit_logs`) and every architectural layer inside a single class: database instantiation (`constructor`), schema DDL and seeding (`initDb`), HTTP route registration (`setupRoutes`), input validation, payment simulation, persistence, caching, reporting, and deletion.
Impact: Violates Single Responsibility Principle (SRP), prevents isolated unit testing, and creates high coupling and regression risk on every modification.
Recommendation: Decompose `AppManager` into cohesive MVC layers: `src/config/`, `src/models/` (per domain entity + DB adapter), `src/controllers/`, `src/routes/`, and `src/middlewares/`.

### [CRITICAL] Broken Custom Password Hashing Algorithm (AP-04)
File: src/utils.js:17-23
Description: `badCrypto(pwd)` encodes the password to Base64, slices only the first 2 characters, concatenates them 10,000 times, and returns `hash.substring(0, 10)` — producing an unsalted, trivially reversible 10-character repetition derived solely from the first 1–2 bytes of the password while wasting CPU cycles.
Impact: Passwords collide across any inputs sharing the same initial bytes and can be trivially reversed or cracked in microseconds.
Recommendation: Replace `badCrypto` with Node's standard `crypto.scrypt` / `crypto.scryptSync` using a per-user random salt (`crypto.randomBytes(16)`) and constant-time comparison (`crypto.timingSafeEqual`).

### [CRITICAL] Plaintext Seed Password (AP-04)
File: src/AppManager.js:18
Description: Database seeding inserts the default user with a plaintext password literal: `INSERT INTO users (name, email, pass) VALUES ('Leonan', 'leonan@fullcycle.com.br', '123')`.
Impact: Credentials are stored unhashed in the database, exposing user passwords on any read compromise and creating an inconsistent credential format compared to newly registered users.
Recommendation: Hash all seeded passwords using the same salted `scrypt` password hashing utility used during user creation.

### [CRITICAL] Unauthenticated Administrative & Destructive Endpoints (AP-04)
File: src/AppManager.js:80-137
Description: Both `GET /api/admin/financial-report` (lines 80–129) and `DELETE /api/users/:id` (lines 131–137) are exposed with no authentication, authorization, or access-control middleware.
Impact: Any unauthenticated caller can exfiltrate complete student/revenue financial data or arbitrarily delete user records from the system.
Recommendation: Protect administrative and destructive endpoints with authentication/authorization middleware (e.g., signed token / API key verification in `src/middlewares/`) or explicitly document and guard access policy per environment.

### [CRITICAL] Broken Referential Integrity & Orphaned Records on Delete (AP-05)
File: src/AppManager.js:131-137
Description: `DELETE /api/users/:id` deletes a row from `users` without deleting related rows in `enrollments` or `payments` and without schema-level `FOREIGN KEY ... ON DELETE CASCADE` constraints or `PRAGMA foreign_keys = ON` (schema defined at `src/AppManager.js:12-16`). Line 135 explicitly acknowledges the corruption: `"Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco."`
Impact: Leaves orphaned enrollment and payment records in the database, corrupting financial reports (which then report `'Unknown'` students at line 113) and breaking relational integrity.
Recommendation: Enable `PRAGMA foreign_keys = ON`, declare `FOREIGN KEY` constraints with `ON DELETE CASCADE` in the schema DDL, and execute user deletion inside a clean transactional model method returning 404 when the user does not exist.

### [CRITICAL] Non-Atomic Multi-Step Checkout Writes (AP-05)
File: src/AppManager.js:50-75
Description: `POST /api/checkout` executes up to four separate mutations (`INSERT INTO users` at line 69, `INSERT INTO enrollments` at line 50, `INSERT INTO payments` at line 54, and `INSERT INTO audit_logs` at line 57) without wrapping them in a database transaction (`BEGIN TRANSACTION` / `COMMIT` / `ROLLBACK`).
Impact: A mid-flight failure (for example, payment insert failing at line 55 or audit insert failing at line 57) leaves partial records persisted — such as unpaid enrollments or orphaned user accounts — corrupting business and financial state.
Recommendation: Wrap the entire checkout persistence sequence inside an atomic database transaction helper in the database/model layer with automatic `ROLLBACK` on any error.

### [HIGH] Fat Routes & Misplaced Domain Responsibilities (AP-06)
File: src/AppManager.js:25-138
Description: `setupRoutes(app)` embeds request parsing, validation, payment gateway checks, user creation, enrollment persistence, audit logging, caching, financial report aggregation, and user deletion directly inside Express route handler callbacks, mixing three unrelated domains (checkout, reporting, user management) in one method.
Impact: Completely violates MVC layer separation; domain logic cannot be reused or tested independently of Express HTTP transport.
Recommendation: Split HTTP routing into thin domain route modules (`src/routes/checkoutRoutes.js`, `src/routes/reportRoutes.js`, `src/routes/userRoutes.js`) that delegate to dedicated controllers (`src/controllers/`) and data models (`src/models/`).

### [HIGH] Global Mutable State & Unbounded In-Memory Cache (AP-07)
File: src/utils.js:9-15
Description: Module-level mutable globals `globalCache = {}` (line 9) and `totalRevenue = 0` (line 10) are shared across all requests. `logAndCache(key, data)` (lines 12–15) inserts entries into `globalCache` indefinitely with no maximum capacity or TTL eviction.
Impact: Creates hidden cross-request side effects, causes unbounded memory growth (memory leak) under sustained checkout traffic, and makes request behavior stateful and harder to test.
Recommendation: Remove global mutable state; if caching is needed, inject a bounded/TTL cache instance via dependency injection rather than mutating module-level singletons.

### [HIGH] Tight Coupling & Missing Dependency Injection (AP-07)
File: src/AppManager.js:5-8
Description: `AppManager.constructor()` directly instantiates `new sqlite3.Database(':memory:')` (line 7) and the module hard-imports `config`, `logAndCache`, and `badCrypto` from `./utils` (line 2) instead of accepting dependencies via constructor or factory injection.
Impact: Impossible to swap database backends, inject test doubles, or run isolated unit tests without spawning real SQLite instances and relying on global module state.
Recommendation: Introduce a Promisified database adapter instantiated in the composition root (`src/app.js` / `src/config/database.js`) and inject models/services into controllers via constructors or factory functions.

### [HIGH] Callback Hell & Ignored Async Error in Checkout Flow (AP-08)
File: src/AppManager.js:37-77
Description: `POST /api/checkout` nests five levels of asynchronous `sqlite3` callbacks (`courses` lookup → `users` lookup → optional `users` insert → `enrollments` insert → `payments` insert → `audit_logs` insert). In addition, the `audit_logs` insert callback at line 57 accepts `(err)` but never checks `if (err)`.
Impact: Deeply nested control flow is fragile and hard to maintain, and audit logging database errors are silently swallowed while returning HTTP 200.
Recommendation: Wrap `sqlite3` methods in Promises and refactor the checkout controller/model workflow to use flat `async/await` with proper error propagation.

### [HIGH] Callback Hell, Manual Completion Counters & Unhandled Async Errors in Financial Report (AP-08)
File: src/AppManager.js:83-128
Description: `GET /api/admin/financial-report` nests four callback levels coordinated by manual decrement counters (`coursesPending` at line 86, `enrPending` at line 93). Furthermore, the inner callbacks at lines 92 (`enrollments`), 104 (`user`), and 106 (`payment`) never check `if (err)`.
Impact: If the enrollments query errors (`enrollments` is `undefined`), `enrollments.length` at line 93 throws an uncaught `TypeError`, crashing the server or leaving the HTTP request hanging indefinitely; inner query failures are silently coerced into `'Unknown'` / `0`.
Recommendation: Replace nested callbacks and manual counters with a single Promisified `async/await` SQL query with proper `try/catch` error forwarding to `next(err)`.

### [HIGH] Ignored Database Error Callback in User Deletion (AP-08)
File: src/AppManager.js:133-136
Description: The `this.db.run("DELETE FROM users WHERE id = ?", [id], (err) => { ... })` callback accepts `err` but never inspects it, unconditionally responding with HTTP 200 success text.
Impact: Database failures during user deletion are completely hidden from both callers and operators, falsely reporting successful deletion.
Recommendation: Convert the delete operation to `async/await`, check for database errors, forward errors via `next(err)`, and inspect affected row count (`changes`) to return 404 when the user is not found.

### [HIGH] Missing Centralized Error-Handling Middleware (AP-09)
File: src/app.js:5-14
Description: The Express application registers no 4-argument centralized error-handling middleware `(err, req, res, next)` and no 404 fallback route. Errors are handled ad-hoc inside individual route callbacks in `src/AppManager.js` (lines 38, 41, 48, 51, 55, 70, 84) with raw plain-text responses, while synchronous throws fall through to Express's default HTML error page.
Impact: Produces inconsistent error contracts (HTML, plain text, and JSON mixed), risks leaking stack traces on unexpected exceptions, and duplicates error-handling boilerplate across handlers.
Recommendation: Add centralized `notFoundHandler` and `errorHandler(err, req, res, next)` middleware in `src/middlewares/errorHandler.js` paired with typed application error classes (`AppError`, `ValidationError`, `NotFoundError`).

### [MEDIUM] Nested N+1 Query Problem in Financial Report (AP-10)
File: src/AppManager.js:83-128
Description: `GET /api/admin/financial-report` executes 1 query for all courses (line 83), then 1 query per course for enrollments inside `courses.forEach` (lines 89–92), and then 2 queries per enrollment (`users` at line 104 and `payments` at line 106) inside `enrollments.forEach` (line 102) — resulting in `1 + C + 2E` queries. It also selects unused columns (`SELECT *` at lines 83 and 92; `email` at line 104).
Impact: Query count grows linearly with courses and enrollments, causing severe latency spikes and database contention as dataset size scales.
Recommendation: Replace the nested loops with a single parameterized SQL `LEFT JOIN` query across `courses`, `enrollments`, `users`, and `payments` in a dedicated reporting model method, selecting only required columns.

### [MEDIUM] Verbose Debug Driver Mode & Callback-Only Database Access (AP-11)
File: src/AppManager.js:1
Description: `const sqlite3 = require('sqlite3').verbose();` enables SQLite's verbose debug stack-trace mode unconditionally at runtime, and the application relies exclusively on raw callback-style `sqlite3` calls rather than Promises/`async-await`.
Impact: `.verbose()` adds unnecessary stack-trace capture overhead on every query in production, and callback-only access encourages nested pyramids and missed error checks.
Recommendation: Remove `.verbose()` in production runtime configuration and wrap `sqlite3` operations in a clean Promise-based database adapter consumed via `async/await`.

### [MEDIUM] Obsolete Pre-ES6 `self = this` Workaround & `let` for Immutable Bindings (AP-11)
File: src/AppManager.js:26-33
Description: `setupRoutes` uses the obsolete `const self = this;` workaround (line 26) to survive `this` rebinding inside `function(err)` callbacks, and declares never-reassigned variables with `let` instead of `const` (`u`, `e`, `p`, `cid`, `cc` at lines 29–33, as well as `processPaymentAndEnroll` at line 43, `status` at line 46, `enrId` at line 52, `hash` at line 68, `report` at line 81, `courseData` at line 90, and `id` at line 132).
Impact: Obscures mutability intent, enables accidental reassignment bugs, and reflects legacy pre-ES6/pre-Promise patterns.
Recommendation: Eliminate `self = this` by migrating to `async/await` (returning `{ lastID, changes }` from the DB adapter) and use `const` for all bindings that are not reassigned.

### [MEDIUM] Missing Input Validation & Insecure Default Password Fallback (AP-12)
File: src/AppManager.js:29-68
Description: `POST /api/checkout` only checks truthiness of `usr`, `eml`, `c_id`, and `card` (line 35) without validating data types, email format, numeric `c_id`, or card string format — causing `cc.startsWith("4")` at line 46 to throw an unhandled `TypeError` (500) if `card` is non-string (e.g., numeric). When `pwd` is omitted, line 68 silently falls back to a hardcoded weak password `"123456"`. Additionally, `DELETE /api/users/:id` (line 132) does not validate that `id` is a positive integer.
Impact: Malformed payloads trigger unhandled 500 crashes instead of 400 validation errors, and accounts created without a password receive a publicly known default credential (`"123456"`).
Recommendation: Add reusable input validators in controllers/middlewares to enforce types, email format, valid course/user IDs, and card string format, and require a valid password (or reject missing passwords with HTTP 400) when creating a new user.

### [MEDIUM] Inconsistent HTTP Response Formats Across Endpoints (AP-12)
File: src/AppManager.js:35-136
Description: The API mixes plain-text responses (`res.status(...).send("...")` at lines 35, 38, 41, 48, 51, 55, 70, 84, and `res.send(...)` at line 135) with JSON responses (`res.status(200).json(...)` at line 60 and `res.json(report)` at lines 87, 98, 121).
Impact: API clients cannot reliably parse error or delete responses as JSON, complicating frontend integration and automated error handling.
Recommendation: Standardize all endpoints and error handlers to return consistent JSON payloads (`{ error: ... }` for errors and structured JSON objects for success responses, while preserving backward-compatible keys).

### [LOW] Cryptic Variable Names & Magic Business Constants (AP-13)
File: src/AppManager.js:29-46
Description: Checkout handler uses cryptic single-letter and abbreviated identifiers (`u`, `e`, `p`, `cid`, `cc` at lines 29–33; `c` at line 89; `enr` at line 102) and embeds the unexplained magic string `"4"` (`cc.startsWith("4")` at line 46) for payment approval logic. Similarly, `src/utils.js:6,19-22` embeds magic literals (`3000`, `10000`, `2`, `10`).
Impact: Reduces code readability and forces maintainers to guess domain semantics and business rules.
Recommendation: Rename internal variables to descriptive domain names (`userName`, `email`, `password`, `courseId`, `cardNumber`) and extract business constants (e.g., `APPROVED_CARD_PREFIX = '4'`, `PAYMENT_STATUS.PAID`, `DEFAULT_PORT = 3000`) into named constants.

### [LOW] Ad-Hoc `console.log` Without Structured Logging (AP-13)
File: src/utils.js:12-15
Description: Operational events are printed using raw `console.log` calls in `logAndCache` (`src/utils.js:13`), server bootstrap (`src/app.js:13`), and checkout processing (`src/AppManager.js:45`) without log levels, timestamps, or structured formatting.
Impact: Logs cannot be filtered by severity level, correlated by request, or cleanly suppressed during tests.
Recommendation: Introduce a lightweight structured logger utility (supporting log levels and JSON/timestamped output) in `src/utils/logger.js` or `src/config/`.

### [LOW] Unused Import (`totalRevenue`) (AP-14)
File: src/AppManager.js:2
Description: `totalRevenue` is destructured and imported from `./utils` on line 2 (`const { config, logAndCache, badCrypto, totalRevenue } = require('./utils');`) but is never referenced anywhere in `src/AppManager.js`.
Impact: Adds noise and misleads readers into assuming revenue state is tracked globally during checkout.
Recommendation: Remove the unused `totalRevenue` import during refactoring.

### [LOW] Dead Code, Unused Exports & Unused Configuration Fields (AP-14)
File: src/utils.js:2-25
Description: `config.dbUser` (line 2), `config.dbPass` (line 3), and `config.smtpUser` (line 5) are defined but never used anywhere; `totalRevenue` (lines 10, 25) is declared and exported without ever being read or updated; and `globalCache` (lines 9, 25) is written to by `logAndCache` but never read anywhere in the application.
Impact: Bloats the codebase, confuses maintainers about active integrations (SMTP, external DB), and increases maintenance surface unnecessarily.
Recommendation: Remove genuinely dead variables (`totalRevenue`, unused `globalCache`) and keep only active environment-backed configuration keys in `src/config/`.

================================
Total: 24 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
