---
name: refactor-arch
description: Use when analyzing, auditing, or refactoring a backend codebase to the MVC architecture pattern, identifying architectural anti-patterns, security vulnerabilities, deprecated APIs, or code smells across any language or framework.
---

# Automated Architectural Refactoring (`refactor-arch`)

A technology-agnostic skill that executes a structured 3-phase workflow to analyze any backend project, audit it against MVC/SOLID/security anti-patterns (including deprecated APIs), and refactor it into a clean MVC architecture with verified runtime validation.

## Core Rules

1. **Sequential Execution:** Always execute **Phase 1 → Phase 2 → Confirmation Gate → Phase 3** in strict order. Never jump ahead.
2. **Read-Only Until Approved:** Phases 1 and 2 are strictly read-only. You MUST NOT create, edit, move, or delete any project file before the user explicitly confirms Phase 3.
3. **Evidence-Based Findings:** Every audit finding MUST cite an exact file path and line number (or line range) verified by reading the current source files. Never fabricate or estimate line numbers.
4. **Technology-Agnostic Adaptation:** Apply idiomatic conventions for the detected language, framework, and current maturity level (monolith or partially layered).
5. **Backward-Compatible Contracts:** Preserve original HTTP routes, methods, and public response structures unless removing a critical security exposure (such as leaked passwords, secrets, or arbitrary SQL execution backdoors), which must be explicitly documented.

## Knowledge References

Load each reference file at the start of its corresponding phase:

| Phase | Required Reference Files |
|---|---|
| Phase 1 — Project Analysis | [references/project-analysis.md](references/project-analysis.md), [references/report-template.md](references/report-template.md) |
| Phase 2 — Architecture Audit | [references/anti-patterns-catalog.md](references/anti-patterns-catalog.md), [references/report-template.md](references/report-template.md) |
| Phase 3 — MVC Refactoring & Validation | [references/mvc-architecture-guidelines.md](references/mvc-architecture-guidelines.md), [references/refactoring-playbook.md](references/refactoring-playbook.md), [references/report-template.md](references/report-template.md) |

---

## Phase 1: Project Analysis (Read-Only)

**Goal:** Detect the project's stack, dependencies, domain, database schema, and current architectural topology without modifying any files.

**Procedure:**
1. Read `references/project-analysis.md` and `references/report-template.md`.
2. Scan the project directory tree excluding dependency/build/skill folders (`.git/`, `node_modules/`, `.venv/`, `venv/`, `__pycache__/`, `.agents/`, `.claude/`, `.gemini/`, `dist/`, `build/`).
3. Inspect manifest files (`requirements.txt`, `pyproject.toml`, `package.json`, `go.mod`, `pom.xml`, etc.) to identify language, runtime, framework, and dependencies.
4. Read every application source file to identify:
   - Business domain and exposed API resources/endpoints
   - Current architectural style (monolith, god-class manager, partially layered, etc.)
   - Database engine, ORM/driver, and tables/collections
   - Exact count of source files and approximate total lines of code
5. Output the **Phase 1: Project Analysis** block using the exact format in `references/report-template.md`.
6. Proceed immediately to Phase 2.

---

## Phase 2: Architecture & Quality Audit (Read-Only)

**Goal:** Cross-reference every source file against the anti-patterns catalog, produce a severity-ranked audit report with exact `file:line` citations, and stop for human confirmation.

**Procedure:**
1. Read `references/anti-patterns-catalog.md` and `references/report-template.md`.
2. Systematically inspect every source file in the project against **all** catalog entries (`AP-01` through `AP-14`), paying explicit attention to:
   - Security flaws (SQL injection, hardcoded secrets, exposed credentials/passwords, weak crypto, unauthenticated destructive endpoints)
   - Architectural violations (God classes/modules, fat routes/controllers, missing layer separation, global mutable state, broken referential integrity)
   - Performance & reliability issues (N+1 queries, callback hell, unhandled errors, bare exception handlers)
   - **Deprecated APIs & obsolete patterns** (`AP-11`) for the detected language, runtime, framework, and database/ORM libraries
   - Maintainability & code quality (duplication, missing input validation, magic numbers, poor naming, dead code, unused imports)
3. Verify every finding's exact file path and line numbers (`file:line` or `file:start-end`) directly against the source files.
4. Classify each finding as `CRITICAL`, `HIGH`, `MEDIUM`, or `LOW` strictly following the severity definitions in `references/anti-patterns-catalog.md`.
5. Sort all findings strictly from highest to lowest severity: **`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`**.
6. Output the complete **Architecture Audit Report** matching the exact template in `references/report-template.md` (including Summary counts, every Finding with `File`, `Description`, `Impact`, `Recommendation`, and `Total: N findings`).

### Mandatory Confirmation Gate

After printing the Architecture Audit Report, **STOP IMMEDIATELY** and prompt the user with:

```text
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

**HARD GATE — DO NOT BYPASS:**
- Wait for explicit user approval (`y`, `yes`, `sim`, or explicit confirmation to run Phase 3) before touching any file.
- If the user declines (`n`/`no`), end the workflow cleanly without modifying any files.

| Rationalization | Why It Is Wrong |
|---|---|
| "The user invoked `/refactor-arch`, so they obviously want Phase 3 immediately." | The human MUST review the audit findings and scope before destructive/structural changes occur. |
| "I'll just create a config file or fix one tiny bug while waiting." | Phases 1 and 2 are strictly read-only. Zero file modifications are allowed before confirmation. |
| "There are only a few files, asking slows things down." | Skipping confirmation violates the audit contract and prevents the user from saving or reviewing the Phase 2 report. |

---

## Phase 3: MVC Refactoring & Validation

**Precondition:** The user has explicitly confirmed proceeding to Phase 3.

**Goal:** Refactor the codebase into a clean, idiomatic MVC architecture that resolves the audited findings while keeping the application running and original endpoints functional.

**Procedure:**
1. Read `references/mvc-architecture-guidelines.md`, `references/refactoring-playbook.md`, and `references/report-template.md`.
2. **Design Target MVC Structure:**
   - Adapt the target directory structure to the project's stack and current maturity level (full decomposition for monoliths; targeted restructuring + missing layers for partially layered apps).
   - Ensure all required MVC components are clearly separated:
     - `config/` — environment-based settings, zero hardcoded secrets
     - `models/` — data access, parameterized queries/ORM models, safe serialization, transactions
     - `controllers/` — application flow orchestration, validation, domain coordination
     - `routes/` (or `views/`) — thin HTTP routing grouped cohesively by domain
     - `middlewares/` — centralized error handling and cross-cutting concerns
     - Clear entry point / composition root (`app.py`, `src/app.js`, etc.) with an application factory where idiomatic
3. **Execute Transformations:**
   - Apply the relevant before/after patterns from `references/refactoring-playbook.md` to eliminate all `CRITICAL`, `HIGH`, `MEDIUM`, and `LOW` findings.
   - Replace all detected deprecated APIs with their modern equivalents.
   - Preserve original endpoint URLs, HTTP methods, and expected response payloads (while fixing security leaks such as removing password fields from user responses, stripping leaked secrets from health/logs, and removing/securing arbitrary raw SQL execution).
   - Update supporting scripts (e.g., database seed scripts, `package.json` scripts, `.env.example`) so they align seamlessly with the refactored modules.
   - Remove obsolete legacy files that were replaced so no dead entry points or duplicate modules remain.
4. **Validate Runtime & Endpoints (Mandatory):**
   - Install or verify dependencies in an isolated environment if needed.
   - Boot the refactored application and confirm zero startup errors and zero runtime deprecation warnings from refactored code.
   - Exercise every original endpoint (read, create, update, delete, search/reports, health, error cases like 400/404/401) using HTTP requests or the framework's test client + live server check.
   - Perform security regression checks: verify SQL injection inputs are safely parameterized, passwords are hashed and never returned in JSON, and secrets are never exposed in responses or logs.
   - If any check fails, diagnose, fix, and re-run validation until all checks pass.
5. Output the **Phase 3: Refactoring Complete** summary using the exact format in `references/report-template.md`, including the new directory tree and real validation results.
