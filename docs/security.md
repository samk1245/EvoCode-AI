# EvoCode AI Sandbox & Security Model

## Threat Model

EvoCode AI accepts user-defined source code, SQL queries, regex patterns, and autonomously evolved algorithms. Without strict boundaries, untrusted inputs could trigger:
- Filesystem tampering, credential exfiltration, or Zip Slip archive traversal.
- Uncontrolled process loops, infinite SQL recursive CTEs, or catastrophic regex backtracking (ReDoS).
- Unauthorized cross-user or cross-workspace data access.

## Multi-Layer Defense

### Layer 1: Static AST & Structural Inspection (`ASTSecurityValidator`, `static_analyzer`)
Before code executes in Python, the Abstract Syntax Tree is inspected:
- **Module Blacklist**: Disallows imports of `os`, `sys`, `subprocess`, `socket`, `urllib`, `requests`, `shutil`, `ctypes`, `pty`, `multiprocessing`, `threading`, and `importlib`.
- **Call Blacklist**: Rejects `eval`, `exec`, `compile`, `__import__`, `open`, `globals`, `locals`, `getattr`, `setattr`.
- **Dunder Introspection Guard**: Disallows `__class__`, `__subclasses__`, `__bases__`, `__globals__`, and `__code__`.
- **CWE & Secret Scanning**: Flags hardcoded credentials (`CWE-798`), SQL injection (`CWE-89`), shell injection (`CWE-78`), unsafe YAML/pickle (`CWE-502`), XSS sinks (`CWE-79`), and unsafe C buffers (`CWE-120`).

### Layer 2: Isolated Ephemeral Subprocesses (`SubprocessSandboxRunner`, `/benchmarks/scaling`, `/devtools/regex`)
- Untrusted Python execution and scaling benchmarks run inside ephemeral `python -I` subprocesses with sanitized environment variables (`PYTHONNOUSERSITE=1`), capped output, and wall-clock timeout termination.
- Regex evaluation executes in a 1.5s timeout-bounded worker subprocess with nested-quantifier ReDoS warnings.
- In-memory SQLite queries enforce `set_progress_handler` step limits and block `ATTACH`, `PRAGMA`, and `LOAD_EXTENSION`.

### Layer 3: API Hardening, Auth & Rate Limiting (`RateLimitAndSecurityMiddleware`)
- Passwords use Argon2 hashing; sessions use signed HS256 JWTs with strict owner/workspace RBAC checks.
- Sliding-window per-client rate limiting enforces quotas on general, auth, AI, and execution routes (`429 Too Many Requests` + `Retry-After`).
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `X-Request-ID`) and explicit CORS origin allowlists protect API consumers.
- ZIP project exports sanitize path segments to prevent directory traversal.
