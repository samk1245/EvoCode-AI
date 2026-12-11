# EvoCode AI API Reference

The platform provides a versioned REST API mounted under `/api/v1`.

## Endpoints

### 1. Health & Analytics
- **`GET /api/v1/health`** — Service status, version, configured AI provider, and timestamp.
- **`GET /api/v1/dashboard/summary`** — User-isolated project/conversation/snippet totals, language/mode distributions, average code quality score, and activity series.
- **`GET /api/v1/analytics/productivity`** — 14-day engineering telemetry timeline and saved code quality score trends.

### 2. AI Code Studio, Sandbox & Code History
- **`GET /api/v1/ai/status`** — Provider connectivity and analytical capabilities status.
- **`POST /api/v1/ai/studio`** — Contextual multi-turn AI Code Studio supporting 10 modes (`review`, `security`, `optimize`, `debug`, `explain`, `tests`, `docs`, `generate`, `convert`, `refactor`), optional multi-file project context, follow-up suggestions, and syntax validation.
- **`POST /api/v1/ai/studio/stream`** — Server-Sent Events (SSE) token stream that persists turns once on completion.
- **`POST /api/v1/sandbox/execute`** — Executes Python code inside an isolated `python -I` subprocess with AST pre-validation and wall-clock timeout.
- **`POST /api/v1/sandbox/analyze`** — Multi-language static AST/structural analysis (`python`, `typescript`, `javascript`, `go`, `rust`, `cpp`, `java`, `sql`, `json`) returning 5-axis quality breakdowns, bug/CWE findings, and optimization suggestions.
- **`POST /api/v1/revisions` / `GET /api/v1/revisions` / `DELETE /api/v1/revisions/{id}`** — Manage saved code version snapshots.
- **`POST /api/v1/code/diff`** — Compute unified diff, line hunks, similarity percentage, and quality/complexity deltas between two versions.

### 3. Multi-File Projects & Architecture Analysis
- **`POST /api/v1/projects/generate`** — Generate starter project file trees, README, SQL schema, and API spec.
- **`POST /api/v1/projects/{id}/analyze`** — Analyze every project file and return an architectural layer dependency graph and security hotspots.
- **`POST /api/v1/projects/{id}/docs`** — Generate comprehensive architecture documentation with Mermaid dependency diagrams.
- **`GET /api/v1/projects/{id}/export`** — Export sanitized ZIP archive of project files.

### 4. Developer Productivity Tools
- **`POST /api/v1/devtools/github/analyze`** — Inspect public GitHub repositories, languages, recent commits, contributors, and engineering health checks.
- **`POST /api/v1/devtools/sql`** — In-memory SQLite execution with `EXPLAIN QUERY PLAN` and VM step-budget guard.
- **`POST /api/v1/devtools/regex`** — Timeout-bounded regex evaluator with ReDoS backtracking detection.
- **`POST /api/v1/devtools/json`**, **`POST /api/v1/devtools/apidocs`**, **`POST /api/v1/devtools/git`**, **`POST /api/v1/devtools/interview/evaluate`**, **`POST /api/v1/devtools/roadmap`**.

### 5. Algorithm Lab, Benchmarking & Audit Reports
- **`GET /api/v1/algorithms` / `GET /api/v1/algorithms/{family}`** — Pre-configured baselines (`sorting`, `graphs`, `scheduling`).
- **`POST /api/v1/runs` / `GET /api/v1/runs` / `GET /api/v1/runs/{id}` / `POST /api/v1/runs/{id}/cancel`** — Evolutionary algorithm optimization runs.
- **`POST /api/v1/benchmarks/scaling`** — Isolated subprocess scaling benchmarks across input sizes with Big-O $R^2$ fitting.
- **`GET /api/v1/reports/{id}/export?format=markdown`** — Exportable Markdown/JSON optimization audit report.
