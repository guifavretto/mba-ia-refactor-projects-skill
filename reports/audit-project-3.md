================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3 (runtime Python 3.14.10)
Framework:     Flask 3.0.0
Dependencies:  flask-sqlalchemy 3.1.1, flask-cors 4.0.0, marshmallow 3.20.1 (unused), requests 2.31.0 (unused), python-dotenv 1.0.0 (unused); SQLite (via SQLAlchemy)
Domain:        Task Manager REST API (tasks, users, categories, authentication, and productivity reports — 22 HTTP endpoints)
Architecture:  Partially Layered (Anemic / Incomplete MVC) — organizes files into models/, routes/, services/, and utils/, but lacks config/, controllers/, and middlewares/ layers; route handlers mix HTTP parsing, validation, business logic, ORM queries, and manual serialization; Category CRUD is misplaced in report_routes.py; services/ and utils/ are entirely unused
Source files:  15 files analyzed (~1,158 lines of code)
DB tables:     users, categories, tasks (SQLite tasks.db, seeded by seed.py)
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1 / SQLite)
Files:   15 analyzed | ~1,158 lines of code

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 9 | LOW: 5

## Findings

### [CRITICAL] Hardcoded Flask Secret Key (AP-02)
File: app.py:13
Description: `app.config['SECRET_KEY']` is hardcoded to the literal `'super-secret-key-123'` in source code (`app.py:13`), alongside a hardcoded database URI `'sqlite:///tasks.db'` (`app.py:11`), even though `python-dotenv` is listed in `requirements.txt`.
Impact: Anyone with repository access can forge signed Flask session cookies or tokens, compromising session integrity across all environments.
Recommendation: Introduce a dedicated `config/` layer that loads `SECRET_KEY` and `SQLALCHEMY_DATABASE_URI` from environment variables via `python-dotenv` (with a `.env.example` template) and fails fast or generates an ephemeral key in development rather than committing static secrets.

### [CRITICAL] Hardcoded SMTP Credentials in Source Code (AP-02)
File: services/notification_service.py:7-10
Description: `NotificationService.__init__` embeds plaintext SMTP connection credentials directly in source code (`email_host = 'smtp.gmail.com'`, `email_port = 587`, `email_user = 'taskmanager@gmail.com'`, `email_password = 'senha123'`).
Impact: Exposes email account credentials in version control, enabling unauthorized mail relay, phishing, and credential stuffing if reused elsewhere.
Recommendation: Move SMTP settings to environment-backed configuration in `config/` and inject them into `NotificationService` rather than hardcoding literals.

### [CRITICAL] Password Hash Exposed in User Serialization and API Responses (AP-02)
File: models/user.py:16-25
Description: `User.to_dict()` includes `'password': self.password` at `models/user.py:21`. This method is returned directly in HTTP JSON responses by `GET /users/<int:user_id>` (`routes/user_routes.py:33`), `POST /users` (`routes/user_routes.py:85-86`), `PUT /users/<int:user_id>` (`routes/user_routes.py:129`), and `POST /login` (`routes/user_routes.py:209`).
Impact: Leaks every user's password hash (currently unsalted MD5) over the API to any caller, enabling trivial offline password cracking and full account takeover.
Recommendation: Remove `'password'` from `User.to_dict()` (safe serialization) so password hashes can never be serialized in any API response.

### [CRITICAL] Broken Password Hashing Using Unsalted MD5 (AP-04)
File: models/user.py:27-32
Description: `User.set_password()` (`models/user.py:29`) and `User.check_password()` (`models/user.py:32`) hash passwords with unsalted `hashlib.md5(pwd.encode()).hexdigest()` and verify them using non-constant-time `==`. Password creation and updates also allow weak 4-character passwords (`routes/user_routes.py:64-65, 115-116`; `seed.py:19, 26, 33`).
Impact: MD5 hashes can be cracked at billions of guesses per second and reversed via rainbow tables; combined with `User.to_dict()` leaking the hash, every account password is trivial to recover.
Recommendation: Replace MD5 with `werkzeug.security.generate_password_hash` and `check_password_hash` (PBKDF2/scrypt with per-password random salt and constant-time verification), and enforce a stronger password policy.

### [CRITICAL] Forged Authentication Token & Unauthenticated Destructive/Privileged Endpoints (AP-04)
File: routes/user_routes.py:207-211
Description: `POST /login` returns a predictable, unsigned fake token (`'token': 'fake-jwt-token-' + str(user.id)` at `routes/user_routes.py:210`). No authentication or authorization middleware verifies tokens anywhere in the application, leaving destructive and privileged routes completely open: `DELETE /users/<int:user_id>` (`routes/user_routes.py:134-151`), `DELETE /tasks/<int:task_id>` (`routes/task_routes.py:225-238`), `DELETE /categories/<int:cat_id>` (`routes/report_routes.py:211-223`), and arbitrary `role: 'admin'` self-assignment/elevation on `POST /users` (`routes/user_routes.py:52, 71-78`) and `PUT /users/<int:user_id>` (`routes/user_routes.py:119-122`).
Impact: Any unauthenticated user can impersonate any account, escalate privileges to admin, or delete all users, tasks, and categories.
Recommendation: Issue cryptographically signed, expiring tokens (e.g., `itsdangerous.URLSafeTimedSerializer` or signed JWTs backed by `SECRET_KEY`) and enforce auth/RBAC guards in a `middlewares/` layer for protected and destructive operations while documenting any contract changes.

### [CRITICAL] Broken Referential Integrity & Unprotected Cascade Deletions (AP-05)
File: routes/report_routes.py:211-223
Description: `DELETE /categories/<int:cat_id>` deletes a `Category` record (`routes/report_routes.py:218`) without clearing or cascading `Task.category_id` references. `models/task.py:13-14, 20-21` defines `ForeignKey('users.id')` and `ForeignKey('categories.id')` with no `ondelete` rules or relationship `cascade` options, and SQLite's `PRAGMA foreign_keys=ON` is never enabled. Additionally, `delete_user` (`routes/user_routes.py:140-146`) deletes a user's tasks in a manual loop (`routes/user_routes.py:140-142`) outside its `try/except` block (`routes/user_routes.py:144-151`).
Impact: Deleting a category leaves orphaned `category_id` foreign keys in `tasks`, corrupting relational integrity and causing null category lookups; partial failures during manual user task deletion can bypass rollback.
Recommendation: Enable SQLite foreign key enforcement (`PRAGMA foreign_keys=ON` on connect), declare explicit `ondelete='CASCADE'`/`ondelete='SET NULL'` and ORM `cascade`/`passive_deletes` policies on `User`/`Category` relationships, and execute multi-step deletes atomically within a single managed transaction.

### [HIGH] Fat Route Handlers Mixing Routing, Validation, Business Logic, and ORM Queries (AP-06)
File: routes/task_routes.py:11-299
Description: All three route modules — `routes/task_routes.py:11-299` (7 endpoints), `routes/user_routes.py:10-211` (7 endpoints), and `routes/report_routes.py:12-155` (2 report endpoints) — execute SQLAlchemy queries, validate request payloads, compute business rules (overdue status, productivity stats, completion rates), manually build response dictionaries, and manage `db.session.commit()`/`rollback()` directly inside Flask view functions. Furthermore, `/health` and `/` are registered inline in `app.py:22-28`. There is no `controllers/` layer.
Impact: Violates MVC separation of concerns and SRP; domain logic cannot be reused or unit tested independently of Flask's HTTP layer, and route files become bloated and brittle.
Recommendation: Extract dedicated domain controllers (`controllers/task_controller.py`, `controllers/user_controller.py`, `controllers/category_controller.py`, `controllers/report_controller.py`) and keep `routes/*.py` thin so routes only bind URLs/HTTP methods and delegate to controllers.

### [HIGH] Misplaced Domain Responsibilities — Category CRUD Inside Report Routes (AP-06)
File: routes/report_routes.py:157-223
Description: All four Category CRUD endpoints (`GET /categories` at lines 157-165, `POST /categories` at lines 167-188, `PUT /categories/<int:cat_id>` at lines 190-209, and `DELETE /categories/<int:cat_id>` at lines 211-223) are registered on `report_bp` inside `routes/report_routes.py` instead of their own domain module.
Impact: Couples unrelated domains (read-only analytics reporting and category resource management), breaking cohesion and making domain navigation and maintenance unintuitive.
Recommendation: Move all `/categories` routes into a dedicated `routes/category_routes.py` blueprint backed by `controllers/category_controller.py`.

### [HIGH] Global Mutable App Singleton & Import-Time Side Effects (AP-07)
File: app.py:9-31
Description: `app = Flask(__name__)` is created at module import time with inline configuration (`app.py:11-13`), extension initialization (`app.py:15-16`), blueprint registration (`app.py:18-20`), and eager `with app.app_context(): db.create_all()` execution (`app.py:30-31`). `seed.py:2` imports this global singleton directly (`from app import app, db`).
Impact: Importing `app` triggers database schema creation and locks configuration to a global singleton, preventing isolated test instances (e.g., in-memory SQLite) and breaking dependency injection.
Recommendation: Refactor `app.py` to expose a `create_app(config_name=None)` application factory that loads settings from `config/`, initializes extensions, registers error handlers and blueprints, and avoids import-time DDL side effects.

### [HIGH] Tight Coupling & Unbounded In-Memory Mutable State in NotificationService (AP-07)
File: services/notification_service.py:4-36
Description: `NotificationService.__init__` (`services/notification_service.py:5-10`) hardcodes SMTP configuration instead of accepting injected config/dependencies, `send_email` (`services/notification_service.py:15-20`) instantiates `smtplib.SMTP` directly inside the method, and `notify_task_assigned` (`services/notification_service.py:31-36`) appends dictionaries to an unbounded in-memory `self.notifications` list (`services/notification_service.py:6`).
Impact: Impossible to unit test without monkey-patching stdlib `smtplib`, leaks memory over long-running processes, and loses notification history across restarts or multi-worker deployments.
Recommendation: Inject SMTP config and a mail transport abstraction via constructor DI (or remove the service if unused), and avoid unbounded in-process mutable state.

### [HIGH] Bare `except:` Clauses Swallowing All Exceptions (AP-09)
File: routes/task_routes.py:62-63
Description: Eleven bare `except:` clauses appear across the codebase: `routes/task_routes.py:62-63, 137-138, 204-205, 236-238`, `routes/user_routes.py:130-132, 149-151`, `routes/report_routes.py:186-188, 207-209, 221-223`, and `utils/helpers.py:46-50, 88-89`. Additionally, `routes/task_routes.py:221-223` catches `Exception as e` without logging or inspecting `e`.
Impact: Catches non-application exceptions (`SystemExit`, `KeyboardInterrupt`), silently hides root causes and programming errors (such as `AttributeError`/`TypeError`), and makes production debugging extremely difficult.
Recommendation: Replace bare `except:` blocks with specific exception types (e.g., `ValueError`, `SQLAlchemyError`), log unexpected errors via structured logging, and delegate HTTP error translation to centralized error handlers.

### [HIGH] Missing Centralized Error Handling Middleware & Inconsistent Error Responses (AP-09)
File: app.py:1-34
Description: No `@app.errorhandler` handlers or error middleware are registered anywhere in `app.py`. Unhandled exceptions (e.g., `ValueError` on invalid query params, `TypeError` on missing JSON, Flask 404/405/415 responses) return default HTML error pages instead of JSON, while repetitive `try/except` + `db.session.rollback()` blocks are duplicated across 9 write handlers (`routes/task_routes.py:146-154, 217-223, 231-238`; `routes/user_routes.py:80-90, 127-132, 144-151`; `routes/report_routes.py:182-188, 204-209, 217-223`).
Impact: Breaks the JSON API contract for clients on framework or unhandled errors, duplicates transaction rollback boilerplate, and risks inconsistent HTTP status codes.
Recommendation: Create a `middlewares/error_handler.py` module defining typed domain exceptions (`ValidationError`, `NotFoundError`, `ConflictError`, `AuthError`) and centralized `@app.errorhandler` callbacks returning uniform JSON error payloads.

### [MEDIUM] 2N+1 Query Problem in `GET /tasks` (AP-10)
File: routes/task_routes.py:14-59
Description: `get_tasks()` loads all tasks (`Task.query.all()` at line 14) and then executes two separate primary-key queries inside the loop for every task: `User.query.get(t.user_id)` (line 42) and `Category.query.get(t.category_id)` (line 51).
Impact: Produces `1 + 2N` database queries per request (e.g., 201 queries for 100 tasks), causing linear latency growth and unnecessary DB load.
Recommendation: Use SQLAlchemy eager loading (`joinedload(Task.user), joinedload(Task.category)`) in a single query via the model/controller layer.

### [MEDIUM] N+1 Query Problems in `GET /users` and `GET /categories` (AP-10)
File: routes/user_routes.py:12-24
Description: `get_users()` loads all users (`routes/user_routes.py:12`) and evaluates `len(u.tasks)` inside the loop (`routes/user_routes.py:22`), triggering a lazy-loaded `SELECT * FROM tasks` query per user (`1 + N`). Similarly, `get_categories()` (`routes/report_routes.py:159-164`) executes `Task.query.filter_by(category_id=c.id).count()` for each category inside a loop (`routes/report_routes.py:163`).
Impact: Executes `1 + N` queries on every list request and loads entire `Task` ORM instances into memory in `GET /users` solely to compute a count.
Recommendation: Replace both loops with single SQL `LEFT OUTER JOIN` + `GROUP BY` queries using `func.count(Task.id)`.

### [MEDIUM] Excessive Sequential Queries, N+1 User Loop & Full-Table Scans in Reports and Stats (AP-10)
File: routes/report_routes.py:15-68
Description: `summary_report()` executes 12 separate `COUNT(*)` queries (lines 15-28), fetches every task into memory (`Task.query.all()`, line 30) to filter overdue tasks in Python (lines 33-43), runs 2 more `COUNT(*)` queries (lines 46-51), and then loops over all users running `Task.query.filter_by(user_id=u.id).all()` per user (lines 53-68) — totaling `15 + N` queries and two full-table scans. Likewise, `task_stats()` (`routes/task_routes.py:275-288`) executes 5 `COUNT(*)` queries plus a full-table `Task.query.all()` scan (line 281), and `user_report()` (`routes/report_routes.py:109-135`) loads all user tasks into memory to compute counts in Python.
Impact: Latency and memory consumption degrade rapidly as task and user tables grow, risking connection exhaustion and timeouts on reporting endpoints.
Recommendation: Consolidate status, priority, overdue, and recent-activity counts into SQL conditional aggregations (`func.sum(case(...))` / `GROUP BY`), query only overdue rows directly in SQL, and aggregate user productivity with a single `LEFT OUTER JOIN` + `GROUP BY` query.

### [MEDIUM] Deprecated `datetime.utcnow()` Usage Across Codebase (AP-11)
File: models/task.py:15-16
Description: `datetime.utcnow()` (deprecated since Python 3.12, emitting `DeprecationWarning` and producing timezone-naive datetimes) is used 23 times across 9 files: `models/task.py:15, 16, 52`, `models/category.py:11`, `models/user.py:14`, `routes/task_routes.py:31, 72, 215, 285`, `routes/user_routes.py:172`, `routes/report_routes.py:35, 42, 45, 71, 133`, `seed.py:66, 67, 69, 70, 74`, `services/notification_service.py:35`, and `utils/helpers.py:38`. Meanwhile, `app.py:24` inconsistently uses local naive `datetime.datetime.now()`.
Impact: Emits runtime `DeprecationWarning` on Python 3.12+, risks removal in future Python versions, and introduces subtle naive/aware timezone comparison bugs.
Recommendation: Replace all `datetime.utcnow()` and `datetime.datetime.now()` calls with a consistent UTC helper using `datetime.now(timezone.utc)` (stripping/normalizing `tzinfo` cleanly at the SQLite boundary if needed for consistent comparisons).

### [MEDIUM] Deprecated SQLAlchemy 1.x `Model.query.get()` Calls (AP-11)
File: routes/task_routes.py:42-227
Description: The legacy SQLAlchemy 1.x `Model.query.get(pk)` API (deprecated in SQLAlchemy 2.0 with `LegacyAPIWarning`) is invoked 16 times across 3 route files: `routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227`, `routes/user_routes.py:29, 94, 136, 155`, and `routes/report_routes.py:105, 192, 213`.
Impact: Triggers SQLAlchemy 2.0 `LegacyAPIWarning` at runtime and breaks compatibility with future SQLAlchemy releases where the legacy Query interface is removed.
Recommendation: Migrate all primary-key lookups to `db.session.get(Model, pk)` and prefer SQLAlchemy 2.0 `db.select(...)` statements inside model/repository query methods.

### [MEDIUM] Obsolete `type(x) == list` Type Checks (AP-11)
File: routes/task_routes.py:141
Description: Exact type identity checks `type(tags) == list` / `type(data['tags']) == list` are used at `routes/task_routes.py:141`, `routes/task_routes.py:210`, and `utils/helpers.py:103` instead of `isinstance(..., list)`.
Impact: Breaks polymorphism for `list` subclasses and violates Python PEP 8 / modern type-checking conventions.
Recommendation: Replace all `type(x) == list` checks with `isinstance(x, list)`.

### [MEDIUM] Hardcoded `debug=True` Bound to All Interfaces (`0.0.0.0`) (AP-12)
File: app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` unconditionally enables Flask's interactive Werkzeug debugger while listening on all network interfaces (`0.0.0.0`).
Impact: Exposing the Werkzeug debugger on an externally reachable interface allows remote attackers to execute arbitrary Python code on the server.
Recommendation: Drive `DEBUG`, `HOST`, and `PORT` from environment configuration in `config/` with `DEBUG` defaulting to `False`.

### [MEDIUM] Extensive Code Duplication Across Routes, Models, and Helpers (AP-12)
File: routes/task_routes.py:30-39
Description: Core logic is copy-pasted across multiple files: (1) overdue checks are repeated 6 times (`routes/task_routes.py:30-39, 71-80, 284-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:34-37, 132-135`) despite `Task.is_overdue()` existing in `models/task.py:50-60`; (2) manual `Task` dict serialization is duplicated in `routes/task_routes.py:17-28` and `routes/user_routes.py:162-169` (with inconsistent fields) instead of reusing `Task.to_dict()`; (3) task validation/parsing is duplicated between `create_task` (`routes/task_routes.py:92-145`), `update_task` (`routes/task_routes.py:166-214`), and unused `utils/helpers.py:57-108`; (4) email/password/role checks are duplicated in `create_user` (`routes/user_routes.py:61-72`) and `update_user` (`routes/user_routes.py:106-122`); and (5) completion rate calculation is repeated in `routes/task_routes.py:296` and `routes/report_routes.py:67, 151` despite `calculate_percentage` existing in `utils/helpers.py:14-17`.
Impact: Bug fixes or rule changes must be applied in multiple places, creating divergent API behavior and higher maintenance cost.
Recommendation: Consolidate serialization in model `to_dict()` methods, reuse `Task.is_overdue()` and shared calculation helpers, and centralize create/update validation in controllers/validators.

### [MEDIUM] Missing & Unsafe Input Validation Causing Unhandled 500 Errors (AP-12)
File: routes/task_routes.py:260-265
Description: Multiple endpoints fail to validate input types or presence safely: (1) `GET /tasks/search` casts `int(priority)` (`routes/task_routes.py:261`) and `int(user_id)` (`routes/task_routes.py:264`) without guarding `ValueError`, crashing with HTTP 500 on non-numeric query parameters; (2) `PUT /categories/<int:cat_id>` (`routes/report_routes.py:196-202`) never checks `if not data:`, crashing with `TypeError` on empty/null JSON, and neither `POST` nor `PUT /categories` validates hex `color` format (`routes/report_routes.py:180, 201-202`); (3) `create_task`/`update_task` (`routes/task_routes.py:96, 113, 167, 182`) and `update_user` (`routes/user_routes.py:106, 115, 125`) omit type checks before `len()`, `<`/`>`, and `re.match()`; and (4) `request.get_json()` is called without `silent=True` across all POST/PUT endpoints (`routes/task_routes.py:87, 162`; `routes/user_routes.py:44, 98, 187`; `routes/report_routes.py:169, 196`).
Impact: Malformed client inputs crash handlers with unhandled HTTP 500 or HTML 415/400 responses instead of returning clean HTTP 400 JSON validation errors.
Recommendation: Add centralized request JSON parsing (`request.get_json(silent=True)`) and strict input/query parameter validators (using `marshmallow` schemas or reusable controller validators) that raise typed 400 `ValidationError` exceptions.

### [LOW] Raw `print()` Statements Used Instead of Structured Logging (AP-13)
File: routes/task_routes.py:149-234
Description: Operational and error messages are written directly to stdout via raw `print()` calls in `routes/task_routes.py:149, 153, 219, 234`, `routes/user_routes.py:83, 89, 147`, `services/notification_service.py:21, 24`, and `utils/helpers.py:39, 41`.
Impact: Logs lack severity levels, timestamps, and module context, cannot be filtered or routed to log aggregators, and clutter stdout during test runs.
Recommendation: Replace `print()` calls in runtime application code with Python's standard `logging.getLogger(__name__)` configured in the application factory.

### [LOW] Magic Numbers, Hardcoded Domain Literals & Cryptic Variable Names (AP-13)
File: routes/task_routes.py:96-114
Description: Unexplained literals (`3`, `200`, `1`, `5`, `2`, `4`, `7`, `'#000000'`, `5000`, `'0.0.0.0'`) and repeated status/role lists are embedded across `routes/task_routes.py:96, 99, 104, 110, 113, 167, 169, 177, 182`, `routes/user_routes.py:64, 71, 115, 120`, `routes/report_routes.py:24-28, 45, 129, 180`, `models/task.py:12, 39, 46`, `models/category.py:10`, and `app.py:34` despite named constants existing in `utils/helpers.py:110-116`. Cryptic single-letter/abbreviated variables (`t`, `u`, `c`, `d`, `p`, `p1`-`p5`, `n`, `s`, `td`, `u1`-`u3`, `c1`-`c4`) are used throughout `models/category.py:14`, `models/task.py:45`, `routes/task_routes.py:16, 268, 283`, `routes/user_routes.py:14, 37, 141, 161`, `routes/report_routes.py:24-28, 33, 55, 59, 119, 161`, `services/notification_service.py:45`, `utils/helpers.py:25, 83`, and `seed.py:16-89`.
Impact: Reduces code readability, slows onboarding, and makes domain constraints harder to maintain consistently.
Recommendation: Reference centralized domain constants (statuses, roles, length/priority bounds, activity window) from `config/` or models and rename cryptic loop/local identifiers to descriptive names (`task`, `user`, `category`, `priority`).

### [LOW] Unused Service Module, Utility Functions, Model Methods, and Constants (Dead Code) (AP-14)
File: utils/helpers.py:9-116
Description: Large portions of the codebase are never invoked at runtime: all 9 functions and 7 constants in `utils/helpers.py:9-116` (`format_date`, `calculate_percentage`, `validate_email`, `sanitize_string`, `generate_id`, `log_action`, `parse_date`, `is_valid_color`, `process_task_data` with unused parameter `existing_task`, and `VALID_STATUSES` through `DEFAULT_COLOR`), the entire `NotificationService` class (`services/notification_service.py:4-48`), `Task.validate_status`/`validate_priority`/`is_overdue` (`models/task.py:38-60`), and `User.is_admin` (`models/user.py:34-38`).
Impact: Misleads maintainers into believing validation and notification utilities are active, bloats the repository, and increases maintenance burden.
Recommendation: Integrate useful helpers/constants/methods (`is_overdue`, `calculate_percentage`, `validate_email`, `is_valid_color`, domain constants) into the refactored MVC controllers/models and remove genuinely dead functions/modules.

### [LOW] Unused Module Imports Across Source Files (AP-14)
File: routes/task_routes.py:7
Description: Unused imports exist in 6 source files: `routes/task_routes.py:7` (`json`, `os`, `sys`, `time`), `app.py:7` (`os`, `sys`, `json`), `models/task.py:3` (`json`), `routes/user_routes.py:6` (`hashlib`, `json`), `routes/report_routes.py:7-8` (`format_date`, `calculate_percentage`, `json`), and `utils/helpers.py:3-7` (`os`, `json`, `sys`, `math`, `hashlib`).
Impact: Clutters module headers, slows startup slightly, and obscures actual module dependencies.
Recommendation: Remove all unused imports across every module during refactoring.

### [LOW] Unused Third-Party Dependencies Declared in `requirements.txt` (AP-14)
File: requirements.txt:4-6
Description: Three packages pinned in `requirements.txt` — `marshmallow==3.20.1` (line 4), `requests==2.31.0` (line 5), and `python-dotenv==1.0.0` (line 6) — are never imported anywhere in the codebase.
Impact: Inflates dependency footprint, installation time, and potential CVE exposure without providing value.
Recommendation: Actively use `python-dotenv` in `config/` (and `marshmallow` if adopting schema validation), and remove any genuinely unused packages such as `requests` from `requirements.txt`.

================================
Total: 26 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
