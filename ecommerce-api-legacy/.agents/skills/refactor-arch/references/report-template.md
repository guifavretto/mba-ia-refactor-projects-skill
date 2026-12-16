# Output & Report Templates (Phases 1, 2, and 3)

Use these exact templates to standardize output across every project and stack.

---

## Phase 1 Output Template

```text
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <Language + Runtime Version if known>
Framework:     <Framework + Version>
Dependencies:  <Comma-separated secondary dependencies>
Domain:        <Concise domain description and main entities>
Architecture:  <Topology classification — brief factual description>
Source files:  <N> files analyzed (~<LOC> lines of code)
DB tables:     <Comma-separated table/collection names>
================================
```

---

## Phase 2 Output Template (Architecture Audit Report)

Rules for Phase 2 report:
- Include exact counts per severity in `## Summary`.
- Order all entries in `## Findings` strictly from **`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`**.
- Every finding MUST include all 4 fields: `File`, `Description`, `Impact`, `Recommendation`.
- `File` MUST specify exact path and line numbers (`path/to/file.ext:line` or `path/to/file.ext:start-end`).
- End with `Total: <N> findings` (matching the sum of Summary counts) followed immediately by the confirmation prompt.

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <project-directory-name>
Stack:   <Language> + <Framework>
Files:   <N> analyzed | ~<LOC> lines of code

## Summary
CRITICAL: <c> | HIGH: <h> | MEDIUM: <m> | LOW: <l>

## Findings

### [CRITICAL] <Anti-Pattern Name (AP-XX)>
File: <relative/path:line-or-range>
Description: <Concrete factual description of what the code does and why it matches the anti-pattern.>
Impact: <Security, reliability, performance, or maintainability consequence.>
Recommendation: <Actionable MVC/refactoring fix referencing target layer or modern API.>

### [HIGH] <Anti-Pattern Name (AP-XX)>
File: <relative/path:line-or-range>
Description: ...
Impact: ...
Recommendation: ...

### [MEDIUM] <Anti-Pattern Name (AP-XX)>
File: <relative/path:line-or-range>
Description: ...
Impact: ...
Recommendation: ...

### [LOW] <Anti-Pattern Name (AP-XX)>
File: <relative/path:line-or-range>
Description: ...
Impact: ...
Recommendation: ...

================================
Total: <total> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

---

## Phase 3 Output Template (Refactoring Complete)

```markdown
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<directory tree of refactored project>

## Key Refactorings Applied
- <Summary of architectural, security, performance, and API modernization changes>

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Security and deprecated API checks passed
================================
```
