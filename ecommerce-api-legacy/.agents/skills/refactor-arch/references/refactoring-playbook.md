# Refactoring Playbook (Phase 3)

Concrete before/after transformation patterns mapped to the anti-patterns in `anti-patterns-catalog.md`. Apply the patterns relevant to the findings identified in Phase 2, adapting syntax idiomatically to the project's language and framework.

---

## P-01: Parameterized Queries (Fixes AP-01 — SQL Injection)

**Before (vulnerable):**
```python
cursor.execute("SELECT * FROM products WHERE id = " + str(product_id))
cursor.execute(f"SELECT * FROM users WHERE email = '{email}'")
```

**After (safe):**
```python
cursor.execute("SELECT id, name, price, stock FROM products WHERE id = ?", (product_id,))
cursor.execute("SELECT id, name, email, password_hash FROM users WHERE email = ?", (email,))
```

Dynamic filters build a clause list + parameter list rather than interpolating values:
```python
clauses, params = ["1=1"], []
if term:
    clauses.append("(name LIKE ? OR description LIKE ?)")
    like_term = f"%{term}%"
    params.extend([like_term, like_term])
if min_price is not None:
    clauses.append("price >= ?")
    params.append(min_price)
query = f"SELECT * FROM products WHERE {' AND '.join(clauses)}"
cursor.execute(query, params)
```

---

## P-02: Environment-Driven Configuration & Secret Hygiene (Fixes AP-02, AP-12)

**Before (hardcoded secrets & debug enabled):**
```python
app.config["SECRET_KEY"] = "hardcoded-secret-123"
app.config["DEBUG"] = True
```

**After (`config/settings.py` + `.env.example`):**
```python
import os
import secrets

class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    DATABASE_PATH = os.getenv("DATABASE_PATH", "app.db")
    PORT = int(os.getenv("PORT", "5000"))
    ENVIRONMENT = os.getenv("APP_ENV", "development")
```

Never expose `SECRET_KEY`, `db_path`, passwords, or raw payment credentials in `/health` or logs (mask sensitive values like card numbers to last 4 digits `****4444` if ever logged).

---

## P-03: Strong Password Hashing, Safe Serialization & Signed Tokens (Fixes AP-02, AP-04)

**Before (plaintext / MD5 / custom Base64 loop + password leaked in response):**
```python
def set_password(self, pwd):
    self.password = hashlib.md5(pwd.encode()).hexdigest()

def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
```

**After (strong salted KDF + explicit safe fields):**
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, pwd: str) -> None:
    self.password = generate_password_hash(pwd)

def check_password(self, pwd: str) -> bool:
    return check_password_hash(self.password, pwd)

def to_dict(self) -> dict:
    return {"id": self.id, "name": self.name, "email": self.email, "role": self.role}
```

In Node.js (zero extra deps via built-in `crypto.scryptSync`):
```js
const crypto = require('crypto');

function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = crypto.scryptSync(password, salt, 64).toString('hex');
  return `${salt}:${derived}`;
}
```

For authentication tokens, replace `'fake-jwt-token-' + id` with cryptographically signed tokens (e.g., `itsdangerous.URLSafeTimedSerializer` with `SECRET_KEY` or HMAC-SHA256 signed JWT).

---

## P-04: Decomposing God Class / Monolith into MVC Composition Root (Fixes AP-03)

**Before (God Class wiring DB + routes + logic):**
```js
const manager = new LegacyAppManager();
manager.initDb();
manager.setupRoutes(app);
app.listen(3000);
```

**After (Composition Root with `createApp` factory):**
```js
function createApp(database) {
  const app = express();
  app.use(express.json());

  const checkoutController = createCheckoutController({
    userModel: createUserModel(database),
    courseModel: createCourseModel(database),
    enrollmentModel: createEnrollmentModel(database),
    paymentModel: createPaymentModel(database),
  });

  app.use('/api', createCheckoutRoutes(checkoutController));
  app.use(errorHandler);
  return app;
}
```

Export `createApp` so tests and scripts can instantiate the app without binding a port; only call `app.listen()` when `require.main === module` (or `if __name__ == "__main__":`).

---

## P-05: Thin Routes & Dedicated Controllers (Fixes AP-06)

**Before (route executing ORM queries, validation, and serialization inline):**
```python
@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': 'Deleted'}), 200
```

**After (thin route delegating to controller):**
```python
# routes/task_routes.py
@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    return task_controller.delete_task(task_id)

# controllers/task_controller.py
def delete_task(task_id: int):
    task = TaskModel.get_by_id(task_id)
    if not task:
        raise NotFoundError('Resource not found')
    TaskModel.delete(task)
    return jsonify({'message': 'Resource deleted successfully'}), 200
```

Split misplaced endpoints (e.g., secondary resource CRUD bundled inside a reports route file) into their own dedicated route + controller pair.

---

## P-06: Dependency Injection & Managed DB Lifecycle (Fixes AP-07)

**Before (global mutable connection & global cache):**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("app.db", check_same_thread=False)
    return db_connection
```

**After (request-scoped connection via Flask `g` + teardown hook):**
```python
from flask import g, current_app
import sqlite3

def get_db() -> sqlite3.Connection:
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE_PATH"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db

def close_db(exception=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()
```

In Node.js, inject the DB adapter and bounded/encapsulated cache instances into models/controllers instead of exporting mutable module-level globals.

---

## P-07: Replacing Callback Hell with Promisified `async/await` (Fixes AP-08)

**Before (nested callbacks with manual counters):**
```js
this.db.get("SELECT * FROM courses WHERE id = ?", [cid], (err, course) => {
  this.db.get("SELECT id FROM users WHERE email = ?", [e], (err, user) => {
    this.db.run("INSERT INTO enrollments ...", [...], function(err) { ... });
  });
});
```

**After (Promisified DB helper + clean `async/await`):**
```js
// config/database.js
const get = (sql, params = []) =>
  new Promise((resolve, reject) =>
    db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)))
  );

const run = (sql, params = []) =>
  new Promise((resolve, reject) =>
    db.run(sql, params, function onRun(err) {
      if (err) return reject(err);
      resolve({ lastID: this.lastID, changes: this.changes });
    })
  );

// controllers/checkoutController.js
const course = await courseModel.findActiveById(courseId);
if (!course) throw new NotFoundError('Resource not found');
```

---

## P-08: Eliminating N+1 Queries via JOINs, Eager Loading & Single-Query Aggregations (Fixes AP-10)

**Before (N+1 queries in loops):**
```python
for order in orders:
    items = cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()
    for item in items:
        product = cursor.execute("SELECT name FROM products WHERE id = ?", (item["product_id"],)).fetchone()
```

**After (single JOIN query grouped in memory):**
```sql
SELECT o.id, o.user_id, o.status, o.total, o.created_at,
       oi.product_id, oi.quantity, oi.unit_price,
       COALESCE(p.name, 'Desconhecido') AS product_name
FROM orders o
LEFT JOIN order_items oi ON oi.order_id = o.id
LEFT JOIN products p ON p.id = oi.product_id
ORDER BY o.id
```

**ORM eager loading & single-query aggregation (SQLAlchemy 2.0):**
```python
from sqlalchemy.orm import joinedload
from sqlalchemy import func, case

tasks = db.session.scalars(
    db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
).all()

counts = db.session.execute(
    db.select(
        func.count(Task.id).label("total"),
        func.sum(case((Task.status == "done", 1), else_=0)).label("done"),
    )
).one()
```

---

## P-09: Atomic Transactions & Referential Integrity (Fixes AP-05)

**Before (non-atomic writes / orphan-producing delete):**
```js
this.db.run("DELETE FROM users WHERE id = ?", [id], () => {
  res.send("Deleted, leaving orphans");
});
```

**After (foreign keys + transactional cascade):**
```sql
PRAGMA foreign_keys = ON;
CREATE TABLE enrollments (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE
);
CREATE TABLE payments (
  id INTEGER PRIMARY KEY,
  enrollment_id INTEGER NOT NULL REFERENCES enrollments(id) ON DELETE CASCADE,
  amount REAL NOT NULL,
  status TEXT NOT NULL
);
```

Wrap multi-step writes (order + items + stock deduction; user + enrollment + payment + audit log) in `BEGIN` / `COMMIT` with automatic `ROLLBACK` on error.

---

## P-10: Centralized Error Handling Middleware & Typed Exceptions (Fixes AP-09)

**Before (bare `except:` and raw `str(e)` leaked):**
```python
try:
    ...
except Exception as e:
    return jsonify({"error": str(e)}), 500
```

**After (`middlewares/error_handler.py`):**
```python
class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code

class ValidationError(AppError):
    def __init__(self, message: str):
        super().__init__(message, 400)

class NotFoundError(AppError):
    def __init__(self, message: str):
        super().__init__(message, 404)

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"error": err.message}), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Unhandled error")
        return jsonify({"error": "Internal server error"}), 500
```

In Express, define a 4-argument middleware `(err, req, res, next)` and wrap async route handlers with `asyncHandler(fn)` so rejected Promises flow cleanly into the centralized handler.

---

## P-11: Migrating Deprecated APIs to Modern Equivalents (Fixes AP-11)

| Legacy / Deprecated API | Modern Replacement |
|---|---|
| `datetime.utcnow()` (Python 3.12+) | `datetime.now(timezone.utc)` (or helper `utc_now()`) |
| `Model.query.get(pk)` (SQLAlchemy 2.0) | `db.session.get(Model, pk)` |
| `type(x) == list` | `isinstance(x, list)` |
| `new Buffer(str)` (Node.js) | `Buffer.from(str)` |
| `url.parse(str)` (Node.js) | `new URL(str)` |
| `res.send(code, body)` (Express) | `res.status(code).json(body)` |
| `req.param('id')` (Express) | `req.params.id` / `req.query.id` / `req.body.id` |
| `crypto.createCipher(...)` (Node.js) | `crypto.createCipheriv(...)` / `crypto.scryptSync(...)` |

---

## P-12: Named Constants, Reusable Validators & Structured Logging (Fixes AP-12, AP-13, AP-14)

**Before (magic numbers, duplicated checks, `print()`):**
```python
if revenue > 10000:
    discount = revenue * 0.1
print("Item created: " + str(item_id))
```

**After (`config/settings.py` + `logging`):**
```python
DISCOUNT_TIERS = (
    (10_000.0, 0.10),
    (5_000.0, 0.05),
    (1_000.0, 0.02),
)

def calculate_discount(revenue: float) -> float:
    for threshold, rate in DISCOUNT_TIERS:
        if revenue > threshold:
            return revenue * rate
    return 0.0

logger.info("Product created", extra={"product_id": product_id})
```

Consolidate duplicated validation (e.g., create/update payload checks) into dedicated validator functions, use descriptive variable names (`userName`, `email`, `courseId`, `cardNumber` while mapping cleanly from legacy HTTP request keys), and remove all unused imports and dead code.

---

## Phase 3 Validation Protocol

After applying refactorings, execute ALL checks before declaring completion:

1. **Boot Check:** Start the application in its target runtime and verify clean startup with zero uncaught errors and zero deprecation warnings from project code.
2. **Endpoint Smoke Suite:** Send real HTTP requests (or test-client + live server requests) covering:
   - Health / root endpoints (`200 OK`)
   - All `GET` list, detail, search, and report endpoints (`200 OK`, plus `404` on nonexistent ID)
   - All `POST` creation and auth endpoints (`201`/`200`, plus `400`/`401`/`409` on invalid inputs)
   - All `PUT`/`PATCH` update endpoints (`200`, plus `400`/`404`)
   - All `DELETE` endpoints (`200`, verifying cascading cleanup and subsequent `404`)
3. **Security Regression Verification:**
   - Send a SQL injection payload (e.g., `' OR '1'='1`) to search/login endpoints and verify it is safely treated as a literal string.
   - Inspect user listing/detail/login responses and confirm `password`/`senha` is never present.
   - Inspect `/health` and logs to confirm no secrets, credentials, or raw card numbers are exposed.
