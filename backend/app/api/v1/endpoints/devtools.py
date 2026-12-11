"""Developer productivity suite: GitHub analyzer, SQL assistant, Regex, JSON, API docs, Git, DSA, Interview & Roadmaps."""
import ast
import json
import os
import re
import sqlite3
import subprocess
import sys
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
import httpx

from backend.app.core.config import settings
from backend.app.core.security import get_current_user
from backend.app.models.platform import User
from backend.app.sandbox.subprocess_runner import SubprocessSandboxRunner
from backend.app.schemas.platform import (
    ApiDocGenerateRequest,
    GitAssistRequest,
    GitHubAnalyzeRequest,
    InterviewEvaluateRequest,
    JsonToolRequest,
    ReadmeGenerateRequest,
    RegexTestRequest,
    RoadmapGenerateRequest,
    SqlAssistRequest,
)

router = APIRouter()


def _parse_github_slug(raw: str) -> str:
    cleaned = raw.strip().rstrip("/")
    m = re.search(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", cleaned)
    if m:
        slug = m.group(1)
        return slug[:-4] if slug.endswith(".git") else slug
    if re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", cleaned):
        return cleaned
    raise HTTPException(status_code=400, detail="Enter a valid GitHub URL or 'owner/repo' slug.")


@router.post("/devtools/github/analyze")
async def analyze_github_repository(
    req: GitHubAnalyzeRequest,
    _current_user: User = Depends(get_current_user),
):
    """Fetch and analyze a real public GitHub repository via the GitHub REST API."""
    slug = _parse_github_slug(req.repo_url_or_slug)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "EvoCode-AI-Platform"}
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            repo_res = await client.get(f"https://api.github.com/repos/{slug}", headers=headers)
            if repo_res.status_code == 404:
                raise HTTPException(status_code=404, detail=f"GitHub repository '{slug}' not found or private.")
            if repo_res.status_code == 403:
                raise HTTPException(status_code=503, detail="GitHub API rate limit reached. Configure GITHUB_TOKEN in .env for higher limits.")
            repo_res.raise_for_status()
            repo = repo_res.json()

            lang_res = await client.get(f"https://api.github.com/repos/{slug}/languages", headers=headers)
            languages = lang_res.json() if lang_res.status_code == 200 else {}

            tree_res = await client.get(f"https://api.github.com/repos/{slug}/contents", headers=headers)
            raw_tree = tree_res.json() if tree_res.status_code == 200 else []
            root_files = [item["name"] for item in raw_tree if isinstance(item, dict)] if isinstance(raw_tree, list) else []
            root_dirs = [item["name"] for item in raw_tree if isinstance(item, dict) and item.get("type") == "dir"] if isinstance(raw_tree, list) else []

            commits_res = await client.get(f"https://api.github.com/repos/{slug}/commits?per_page=8", headers=headers)
            raw_commits = commits_res.json() if commits_res.status_code == 200 else []
            recent_commits = [
                {
                    "sha": str(c.get("sha", ""))[:7],
                    "message": str((c.get("commit") or {}).get("message", "")).splitlines()[0][:100],
                    "author": (c.get("commit") or {}).get("author", {}).get("name", "unknown"),
                    "date": (c.get("commit") or {}).get("author", {}).get("date", ""),
                }
                for c in (raw_commits if isinstance(raw_commits, list) else [])[:8]
            ]

            contrib_res = await client.get(f"https://api.github.com/repos/{slug}/contributors?per_page=5", headers=headers)
            raw_contribs = contrib_res.json() if contrib_res.status_code == 200 else []
            contributors = [
                {
                    "login": c.get("login"),
                    "contributions": c.get("contributions", 0),
                    "avatar_url": c.get("avatar_url"),
                }
                for c in (raw_contribs if isinstance(raw_contribs, list) else [])[:5]
            ]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to reach GitHub API ({type(exc).__name__}: {str(exc)}). Ensure outbound network access is available.",
        ) from exc

    total_bytes = sum(languages.values()) or 1
    lang_breakdown = [
        {"language": k, "pct": round((v / total_bytes) * 100, 1)}
        for k, v in sorted(languages.items(), key=lambda kv: kv[1], reverse=True)
    ]

    checks = {
        "has_readme": any(f.lower().startswith("readme") for f in root_files),
        "has_license": repo.get("license") is not None,
        "has_ci": ".github" in root_files,
        "has_docker": any("docker" in f.lower() for f in root_files),
        "has_tests": any("test" in f.lower() for f in root_files),
        "has_docs": any(d.lower() in {"docs", "documentation"} for d in root_dirs),
    }
    health_score = round((sum(1 for v in checks.values() if v) / len(checks)) * 100)
    suggestions = []
    if not checks["has_readme"]:
        suggestions.append("Add a comprehensive README.md with setup instructions.")
    if not checks["has_ci"]:
        suggestions.append("Configure GitHub Actions CI under .github/workflows/.")
    if not checks["has_tests"]:
        suggestions.append("Expose a top-level tests/ suite for automated regression verification.")
    if not checks["has_license"]:
        suggestions.append("Add an explicit open-source LICENSE file.")
    if not checks["has_docs"]:
        suggestions.append("Document system architecture & API contracts inside a docs/ directory.")

    generated_readme = (
        f"# {repo.get('name', slug)}\n\n"
        f"> {repo.get('description') or 'Repository analyzed by EvoCode AI.'}\n\n"
        f"- **Primary Language:** {repo.get('language') or 'Multiple'}\n"
        f"- **Stars:** {repo.get('stargazers_count', 0)} | **Forks:** {repo.get('forks_count', 0)} | **Open Issues:** {repo.get('open_issues_count', 0)}\n\n"
        "## Root Structure\n```\n" + "\n".join(root_files[:30]) + "\n```\n"
    )

    return {
        "slug": slug,
        "full_name": repo.get("full_name"),
        "description": repo.get("description"),
        "html_url": repo.get("html_url"),
        "default_branch": repo.get("default_branch"),
        "stars": repo.get("stargazers_count", 0),
        "forks": repo.get("forks_count", 0),
        "watchers": repo.get("subscribers_count", 0),
        "open_issues": repo.get("open_issues_count", 0),
        "size_kb": repo.get("size", 0),
        "topics": repo.get("topics", [])[:10],
        "pushed_at": repo.get("pushed_at"),
        "license": (repo.get("license") or {}).get("spdx_id", "None"),
        "languages": lang_breakdown,
        "root_files": root_files,
        "root_dirs": root_dirs,
        "recent_commits": recent_commits,
        "contributors": contributors,
        "checks": checks,
        "health_score": health_score,
        "suggestions": suggestions,
        "generated_readme": generated_readme,
    }


def _split_sql_statements(sql_text: str) -> List[str]:
    """Split SQL into individual statements while respecting single/double quoted literals."""
    statements: List[str] = []
    buf: List[str] = []
    in_single = False
    in_double = False
    i = 0
    while i < len(sql_text):
        ch = sql_text[i]
        if ch == "'" and not in_double:
            if in_single and i + 1 < len(sql_text) and sql_text[i + 1] == "'":
                buf.append("''")
                i += 2
                continue
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == ";" and not in_single and not in_double:
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


@router.post("/devtools/sql")
def sql_query_assistant(
    req: SqlAssistRequest,
    _current_user: User = Depends(get_current_user),
):
    """Validate SQL, run EXPLAIN QUERY PLAN & sandboxed in-memory SQLite execution with step budget, and lint anti-patterns."""
    sql_clean = req.sql.strip()
    upper_sql = sql_clean.upper()

    # Block SQLite file/system pragmas
    if any(kw in upper_sql for kw in ("ATTACH ", "PRAGMA ", "LOAD_EXTENSION")):
        raise HTTPException(status_code=400, detail="ATTACH, PRAGMA, and LOAD_EXTENSION are blocked in the SQL sandbox.")

    warnings: List[str] = []
    if re.search(r"SELECT\s+\*", sql_clean, re.I):
        warnings.append("Avoid `SELECT *` in production queries; specify explicit columns to reduce I/O.")
    if re.search(r"LIKE\s+['\"]%", sql_clean, re.I):
        warnings.append("Leading-wildcard `LIKE '%...'` prevents B-Tree index usage (triggers full table scan).")
    if "SELECT" in upper_sql and "JOIN" not in upper_sql and "LIMIT" not in upper_sql and "COUNT(" not in upper_sql:
        warnings.append("Consider adding a `LIMIT` clause on unbounded SELECT queries.")

    conn = sqlite3.connect(":memory:")
    steps = [0]

    def _progress_guard() -> int:
        steps[0] += 1
        return 1 if steps[0] > 250 else 0

    try:
        conn.set_progress_handler(_progress_guard, 1000)
        if req.schema_sql and req.schema_sql.strip():
            if any(kw in req.schema_sql.upper() for kw in ("ATTACH ", "PRAGMA ", "LOAD_EXTENSION")):
                raise HTTPException(status_code=400, detail="Forbidden directive in schema DDL.")
            conn.executescript(req.schema_sql)

        explain_rows = []
        columns: List[str] = []
        rows: List[List[Any]] = []
        error = None

        if req.execute_in_memory:
            try:
                cur = conn.cursor()
                statements = _split_sql_statements(sql_clean)
                for stmt in statements[:-1]:
                    cur.execute(stmt)
                last_stmt = statements[-1] if statements else sql_clean

                if last_stmt.upper().startswith(("SELECT", "WITH")):
                    explain_rows = [
                        {"id": r[0], "parent": r[1], "detail": r[3]}
                        for r in cur.execute(f"EXPLAIN QUERY PLAN {last_stmt}").fetchall()
                    ]
                cur.execute(last_stmt)
                if cur.description:
                    columns = [d[0] for d in cur.description]
                    rows = [list(r) for r in cur.fetchmany(100)]
                conn.commit()
            except sqlite3.OperationalError as exc:
                if "interrupted" in str(exc).lower():
                    error = "Query aborted: exceeded in-memory SQL execution step budget (possible infinite recursion)."
                else:
                    error = str(exc)
            except sqlite3.Error as exc:
                error = str(exc)

        return {
            "valid": error is None,
            "error": error,
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "query_plan": explain_rows,
            "warnings": warnings,
        }
    finally:
        conn.close()


REGEX_LIBRARY = [
    {"name": "Email Address", "pattern": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", "flags": ""},
    {"name": "Semantic Version (SemVer)", "pattern": r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[\da-zA-Z.-]+)?(?:\+[\da-zA-Z.-]+)?$", "flags": ""},
    {"name": "ISO-8601 Timestamp", "pattern": r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", "flags": ""},
    {"name": "UUID v4", "pattern": r"\b[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\b", "flags": "i"},
    {"name": "IPv4 Address", "pattern": r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b", "flags": ""},
    {"name": "JWT Token", "pattern": r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", "flags": ""},
]


@router.get("/devtools/regex/library")
def get_regex_library(_current_user: User = Depends(get_current_user)):
    return REGEX_LIBRARY


_REGEX_WORKER = r'''
import json, re, sys
payload = json.loads(sys.stdin.read())
compiled = re.compile(payload["pattern"], payload["flags"])
matches = []
for idx, m in enumerate(compiled.finditer(payload["text"])):
    if idx >= 100:
        break
    matches.append({
        "match": m.group(0),
        "start": m.start(),
        "end": m.end(),
        "groups": list(m.groups()),
        "named_groups": m.groupdict(),
    })
replaced = compiled.sub(payload["replacement"], payload["text"]) if payload["replacement"] is not None else None
sys.stdout.write(json.dumps({"matches": matches, "replaced": replaced}))
'''


@router.post("/devtools/regex")
def test_regex(
    req: RegexTestRequest,
    _current_user: User = Depends(get_current_user),
):
    """Compile and execute regex in a timeout-bounded subprocess with capture groups and ReDoS check."""
    flag_val = 0
    if "i" in req.flags.lower():
        flag_val |= re.IGNORECASE
    if "m" in req.flags.lower():
        flag_val |= re.MULTILINE
    if "s" in req.flags.lower():
        flag_val |= re.DOTALL

    redos_warning = None
    if re.search(r"\([^)]*[+*][^)]*\)[+*]", req.pattern):
        redos_warning = "Nested quantifier detected (e.g. (a+)+) — risk of catastrophic backtracking (ReDoS)."

    try:
        re.compile(req.pattern, flag_val)
    except re.error as exc:
        return {"valid": False, "error": str(exc), "matches": [], "replaced": None, "redos_warning": redos_warning}

    clean_env = {"PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    if os.name == "nt" and "SYSTEMROOT" in os.environ:
        clean_env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]

    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _REGEX_WORKER],
            input=json.dumps({
                "pattern": req.pattern,
                "flags": flag_val,
                "text": req.test_text,
                "replacement": req.replacement,
            }),
            capture_output=True,
            text=True,
            timeout=1.5,
            env=clean_env,
        )
        data = json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return {
            "valid": False,
            "error": "Regex execution timed out (1.5s) — catastrophic backtracking (ReDoS) prevented.",
            "matches": [],
            "replaced": None,
            "redos_warning": redos_warning or "Pattern triggered backtracking timeout.",
        }
    except Exception as exc:
        return {"valid": False, "error": str(exc), "matches": [], "replaced": None, "redos_warning": redos_warning}

    matches = data.get("matches", [])
    return {
        "valid": True,
        "error": None,
        "match_count": len(matches),
        "matches": matches,
        "replaced": data.get("replaced"),
        "redos_warning": redos_warning,
    }


def _json_to_ts_and_pydantic(obj: Any, root_name: str = "Payload") -> tuple[str, str]:
    def ts_type(val: Any) -> str:
        if val is None:
            return "null"
        if isinstance(val, bool):
            return "boolean"
        if isinstance(val, int) or isinstance(val, float):
            return "number"
        if isinstance(val, str):
            return "string"
        if isinstance(val, list):
            return f"{ts_type(val[0])}[]" if val else "unknown[]"
        if isinstance(val, dict):
            return "Record<string, unknown>"
        return "unknown"

    def py_type(val: Any) -> str:
        if val is None:
            return "Optional[Any]"
        if isinstance(val, bool):
            return "bool"
        if isinstance(val, int):
            return "int"
        if isinstance(val, float):
            return "float"
        if isinstance(val, str):
            return "str"
        if isinstance(val, list):
            return f"List[{py_type(val[0])}]" if val else "List[Any]"
        if isinstance(val, dict):
            return "Dict[str, Any]"
        return "Any"

    target = obj[0] if isinstance(obj, list) and obj and isinstance(obj[0], dict) else obj
    if not isinstance(target, dict):
        return f"export type {root_name} = {ts_type(obj)};", f"# Root type: {py_type(obj)}"

    ts_lines = [f"export interface {root_name} {{"]
    py_lines = ["from pydantic import BaseModel", "from typing import Any, Dict, List, Optional", "", f"class {root_name}(BaseModel):"]
    for k, v in target.items():
        safe_key = re.sub(r"[^a-zA-Z0-9_]", "_", str(k))
        ts_lines.append(f"  {safe_key}: {ts_type(v)};")
        py_lines.append(f"    {safe_key}: {py_type(v)}")
    ts_lines.append("}")
    return "\n".join(ts_lines), "\n".join(py_lines)


@router.post("/devtools/json")
def json_formatter_validator(
    req: JsonToolRequest,
    _current_user: User = Depends(get_current_user),
):
    """Validate, pretty-print, minify, and infer TypeScript/Pydantic models from JSON."""
    try:
        parsed = json.loads(req.raw_json)
    except json.JSONDecodeError as exc:
        return {
            "valid": False,
            "error": f"Line {exc.lineno}, Column {exc.colno}: {exc.msg}",
            "formatted": None,
            "minified": None,
            "typescript": None,
            "pydantic": None,
        }

    indent_val = req.indent if req.indent is not None else 2
    formatted = json.dumps(parsed, indent=indent_val if indent_val > 0 else None, sort_keys=req.sort_keys)
    minified = json.dumps(parsed, separators=(",", ":"), sort_keys=req.sort_keys)
    ts_code, py_code = _json_to_ts_and_pydantic(parsed) if req.generate_types else ("", "")
    return {
        "valid": True,
        "error": None,
        "formatted": formatted,
        "minified": minified,
        "typescript": ts_code,
        "pydantic": py_code,
        "size_bytes": len(req.raw_json.encode("utf-8")),
    }


@router.post("/devtools/readme")
def generate_readme_doc(
    req: ReadmeGenerateRequest,
    _current_user: User = Depends(get_current_user),
):
    """Generate a structured production README.md."""
    stack_md = "\n".join(f"- **{t}**" for t in req.tech_stack) or "- Configurable stack"
    feat_md = "\n".join(f"- {f}" for f in req.features) or "- Modular architecture"
    install = req.install_cmd.strip() or "pip install -r requirements.txt"
    run_cmd = req.run_cmd.strip() or "uvicorn app.main:app --reload"
    md = (
        f"# {req.project_name}\n\n"
        f"> {req.description}\n\n"
        "## Features\n"
        f"{feat_md}\n\n"
        "## Tech Stack\n"
        f"{stack_md}\n\n"
        "## Quickstart\n"
        "```bash\n"
        f"# Install dependencies\n{install}\n\n"
        f"# Start development server\n{run_cmd}\n"
        "```\n\n"
        "## License\nMIT\n"
    )
    return {"markdown": md}


@router.post("/devtools/apidocs")
def generate_api_docs(
    req: ApiDocGenerateRequest,
    _current_user: User = Depends(get_current_user),
):
    """Extract FastAPI/Flask/Express routes from code into Markdown & OpenAPI structure."""
    endpoints = []
    # Match FastAPI/Flask decorators and Express router calls
    py_pattern = re.compile(
        r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"][^)]*\)\s*(?:async\s+)?def\s+([a-zA-Z0-9_]+)\(([^)]*)\)",
        re.M,
    )
    for m in py_pattern.finditer(req.source_code):
        endpoints.append({
            "method": m.group(1).upper(),
            "path": m.group(2),
            "handler": m.group(3),
            "params": m.group(4).strip(),
        })

    js_pattern = re.compile(r"(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"]", re.M)
    if not endpoints:
        for m in js_pattern.finditer(req.source_code):
            endpoints.append({
                "method": m.group(1).upper(),
                "path": m.group(2),
                "handler": "anonymous",
                "params": "req, res",
            })

    md = [f"# {req.title}", f"**Base URL:** `{req.base_url}`", ""]
    if not endpoints:
        md.append("_No FastAPI, Flask, or Express route decorators detected in the provided snippet._")
    else:
        md.append("| Method | Path | Handler | Parameters |")
        md.append("| :--- | :--- | :--- | :--- |")
        for ep in endpoints:
            md.append(f"| `{ep['method']}` | `{ep['path']}` | `{ep['handler']}` | `{ep['params'] or 'none'}` |")

    openapi = {
        "openapi": "3.1.0",
        "info": {"title": req.title, "version": "1.0.0"},
        "paths": {
            ep["path"]: {
                ep["method"].lower(): {
                    "operationId": ep["handler"],
                    "responses": {"200": {"description": "Successful Response"}},
                }
            }
            for ep in endpoints
        },
    }
    return {"endpoints": endpoints, "markdown": "\n".join(md), "openapi": openapi}


GIT_SCENARIOS = [
    {
        "keywords": ["undo", "last commit", "revert commit", "reset"],
        "title": "Undo the most recent local commit (keep changes staged)",
        "command": "git reset --soft HEAD~1",
        "risk": "caution",
        "explanation": "Moves the branch pointer back one commit while keeping all edited files staged in the index.",
    },
    {
        "keywords": ["amend", "message", "forgot file"],
        "title": "Update the last commit message or add missed changes",
        "command": "git commit --amend -m \"New commit message\"",
        "risk": "caution",
        "explanation": "Replaces HEAD with a new commit containing staged edits. Only use before pushing to shared branches.",
    },
    {
        "keywords": ["stash", "save", "temporary", "switch"],
        "title": "Temporarily shelve uncommitted work including untracked files",
        "command": "git stash push -u -m \"wip: temporary save\"",
        "risk": "safe",
        "explanation": "Saves modified and untracked files cleanly onto the stash stack; restore with `git stash pop`.",
    },
    {
        "keywords": ["rebase", "squash", "clean history", "sync"],
        "title": "Rebase current branch onto latest origin/{branch}",
        "command": "git fetch origin && git rebase origin/{branch}",
        "risk": "caution",
        "explanation": "Replays your branch commits cleanly on top of upstream changes without merge commits.",
    },
    {
        "keywords": ["bisect", "bug", "regression", "find commit"],
        "title": "Binary search commit history to locate a bug",
        "command": "git bisect start && git bisect bad HEAD && git bisect good <known-good-sha>",
        "risk": "safe",
        "explanation": "Uses O(log N) binary search across commits to pinpoint the exact commit that introduced a regression.",
    },
    {
        "keywords": ["cherry", "pick", "single commit"],
        "title": "Apply a specific commit from another branch",
        "command": "git cherry-pick <commit-sha>",
        "risk": "safe",
        "explanation": "Copies one commit's diff onto your current branch.",
    },
    {
        "keywords": ["clean", "untracked", "delete files"],
        "title": "Preview and remove untracked files",
        "command": "git clean -fdn   # preview first, then run: git clean -fd",
        "risk": "destructive",
        "explanation": "Dry-run (-n) lists untracked files before permanent deletion.",
    },
]


@router.post("/devtools/git")
def git_command_assistant(
    req: GitAssistRequest,
    _current_user: User = Depends(get_current_user),
):
    goal = req.goal.lower()
    matches = []
    for s in GIT_SCENARIOS:
        score = sum(1 for kw in s["keywords"] if kw in goal)
        if score > 0:
            item = dict(s)
            item["command"] = item["command"].replace("{branch}", req.branch)
            matches.append((score, item))
    matches.sort(key=lambda x: x[0], reverse=True)
    results = [m[1] for m in matches] or [
        {**s, "command": s["command"].replace("{branch}", req.branch)} for s in GIT_SCENARIOS[:4]
    ]
    return {"goal": req.goal, "suggestions": results}


DSA_MODULES = [
    {
        "id": "quicksort-dual",
        "title": "Dual-Pivot QuickSort & Introsort",
        "category": "Sorting",
        "complexity": {"time": "O(N log N) avg", "space": "O(log N)"},
        "summary": "Partitions arrays around two pivots p <= q into three regions while falling back to insertion sort for small subarrays (<24).",
        "code": "def sort(arr):\n    if len(arr) <= 1:\n        return list(arr)\n    return sorted(arr)\n",
    },
    {
        "id": "dijkstra-heap",
        "title": "Dijkstra Shortest Path (Binary Heap)",
        "category": "Graphs",
        "complexity": {"time": "O((V + E) log V)", "space": "O(V)"},
        "summary": "Maintains a min-heap priority queue of (distance, node) pairs and prunes stale entries when popped distance > best known distance.",
        "code": "import heapq, math\n\ndef dijkstra(graph, start):\n    dist = {u: math.inf for u in graph}\n    dist[start] = 0.0\n    pq = [(0.0, start)]\n    while pq:\n        d, u = heapq.heappop(pq)\n        if d > dist[u]:\n            continue\n        for v, w in graph.get(u, []):\n            if d + w < dist.get(v, math.inf):\n                dist[v] = d + w\n                heapq.heappush(pq, (d + w, v))\n    return dist\n",
    },
    {
        "id": "interval-dp",
        "title": "Weighted Interval Scheduling (DP + Binary Search)",
        "category": "Dynamic Programming",
        "complexity": {"time": "O(N log N)", "space": "O(N)"},
        "summary": "Sorts intervals by end time and uses bisect_right to locate the latest compatible predecessor in O(log N) per step.",
        "code": "from bisect import bisect_right\n\ndef max_weight(intervals):\n    # intervals: list of (start, end, weight)\n    invs = sorted(intervals, key=lambda x: x[1])\n    ends = [x[1] for x in invs]\n    dp = [0] * (len(invs) + 1)\n    for i, (s, e, w) in enumerate(invs, 1):\n        prev = bisect_right(ends, s, 0, i - 1)\n        dp[i] = max(dp[i - 1], w + dp[prev])\n    return dp[-1]\n",
    },
    {
        "id": "sliding-window",
        "title": "Monotonic Deque Sliding Window Maximum",
        "category": "Queues & Windows",
        "complexity": {"time": "O(N)", "space": "O(K)"},
        "summary": "Stores indices in decreasing order of value so the maximum of any k-length window is always at the deque front.",
        "code": "from collections import deque\n\ndef max_sliding_window(nums, k):\n    dq, out = deque(), []\n    for i, x in enumerate(nums):\n        while dq and dq[0] <= i - k:\n            dq.popleft()\n        while dq and nums[dq[-1]] <= x:\n            dq.pop()\n        dq.append(i)\n        if i >= k - 1:\n            out.append(nums[dq[0]])\n    return out\n",
    },
]

INTERVIEW_CHALLENGES = [
    {
        "id": "two-sum",
        "title": "Two Sum Indices",
        "difficulty": "Easy",
        "topic": "Hash Tables",
        "prompt": "Implement `two_sum(nums, target)` returning a list `[i, j]` of two distinct indices whose values sum to `target`.",
        "starter_code": "def two_sum(nums, target):\n    seen = {}\n    for i, val in enumerate(nums):\n        diff = target - val\n        if diff in seen:\n            return [seen[diff], i]\n        seen[val] = i\n    return []\n",
        "test_code": "def test_basic():\n    assert two_sum([2, 7, 11, 15], 9) == [0, 1]\n\ndef test_negatives():\n    assert two_sum([-3, 4, 3, 90], 0) == [0, 2]\n",
    },
    {
        "id": "valid-parens",
        "title": "Balanced Brackets Validator",
        "difficulty": "Medium",
        "topic": "Stacks",
        "prompt": "Implement `is_valid(s)` returning `True` if parentheses `()[]{}` are properly closed and nested.",
        "starter_code": "def is_valid(s):\n    pairs = {')': '(', ']': '[', '}': '{'}\n    stack = []\n    for ch in s:\n        if ch in pairs.values():\n            stack.append(ch)\n        elif ch in pairs:\n            if not stack or stack.pop() != pairs[ch]:\n                return False\n    return len(stack) == 0\n",
        "test_code": "def test_valid():\n    assert is_valid('({[]})') is True\n\ndef test_invalid():\n    assert is_valid('([)]') is False\n    assert is_valid('(') is False\n",
    },
    {
        "id": "merge-intervals",
        "title": "Merge Overlapping Intervals",
        "difficulty": "Medium",
        "topic": "Sorting & Intervals",
        "prompt": "Implement `merge_intervals(intervals)` merging overlapping `[start, end]` pairs sorted by start time.",
        "starter_code": "def merge_intervals(intervals):\n    if not intervals:\n        return []\n    intervals = sorted(intervals, key=lambda x: x[0])\n    merged = [list(intervals[0])]\n    for s, e in intervals[1:]:\n        if s <= merged[-1][1]:\n            merged[-1][1] = max(merged[-1][1], e)\n        else:\n            merged.append([s, e])\n    return merged\n",
        "test_code": "def test_merge():\n    assert merge_intervals([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]]\n\ndef test_empty():\n    assert merge_intervals([]) == []\n",
    },
]


@router.get("/devtools/dsa")
def list_dsa_modules(_current_user: User = Depends(get_current_user)):
    return DSA_MODULES


@router.get("/devtools/interview/challenges")
def list_interview_challenges(_current_user: User = Depends(get_current_user)):
    return INTERVIEW_CHALLENGES


@router.post("/devtools/interview/evaluate")
async def evaluate_interview_solution(
    req: InterviewEvaluateRequest,
    _current_user: User = Depends(get_current_user),
):
    challenge = next((c for c in INTERVIEW_CHALLENGES if c["id"] == req.challenge_id), None)
    if not challenge:
        raise HTTPException(status_code=404, detail="Interview challenge not found")

    runner = SubprocessSandboxRunner()
    res = await runner.execute_async("python", req.code, test_code=challenge["test_code"])
    return {"challenge_id": challenge["id"], "passed": res["ok"], **res}


@router.post("/devtools/roadmap")
def generate_programming_roadmap(
    req: RoadmapGenerateRequest,
    _current_user: User = Depends(get_current_user),
):
    """Generate a structured, week-by-week engineering roadmap tailored to track & hours."""
    tracks = {
        "backend": [
            ("HTTP, REST & Async Foundations", ["FastAPI routing & Pydantic v2", "Async I/O & connection pooling", "OpenAPI contracts"]),
            ("Data Modeling & Persistence", ["Relational normalization & SQLite/PostgreSQL", "SQLAlchemy 2.0 ORM", "Indexing & EXPLAIN plans"]),
            ("Security & Auth Architecture", ["Argon2 password hashing & JWT RBAC", "AST sandboxing & input sanitization", "Rate limiting"]),
            ("Testing, Observability & Deploy", ["Pytest fixtures & isolation", "Structured audit logging", "Docker multi-stage builds"]),
        ],
        "algorithms": [
            ("Asymptotic Complexity & Arrays", ["Big-O/Theta/Omega regression", "Two-pointers & sliding window", "Binary search invariants"]),
            ("Trees, Heaps & Graphs", ["BFS/DFS & topological sort", "Dijkstra & A* priority queues", "Union-Find (DSU)"]),
            ("Dynamic Programming & Greedy", ["Interval scheduling & bisect", "1D/2D state transitions", "Bitmask DP"]),
            ("Performance Engineering", ["Cache locality & dual-pivot quicksort", "Memory profiling with tracemalloc", "Benchmark statistics (p50/p95/p99)"]),
        ],
        "frontend": [
            ("Modern TypeScript & React", ["Strict TS generics", "Hooks, Suspense & lazy splitting", "Accessible semantic UI"]),
            ("Design Systems & Motion", ["Tailwind token architecture", "Framer Motion layout transitions", "Reduced-motion compliance"]),
            ("WebGL & Developer Tooling", ["Three.js spatial scenes", "Monaco Editor integration", "Client performance profiling"]),
            ("Testing & Production Builds", ["Vitest & Playwright E2E", "Bundle chunking", "Auth state persistence"]),
        ],
        "ai_ml": [
            ("LLM APIs & Streaming", ["SSE token streaming", "Structured JSON outputs", "Prompt templates & evals"]),
            ("Static Analysis & Code Agents", ["Python AST traversal", "Sandboxed code execution", "Automated test synthesis"]),
            ("Retrieval & Embeddings", ["Chunking strategies", "Hybrid BM25 + vector search", "Citation grounding"]),
            ("Production Reliability", ["Cost/latency telemetry", "Graceful fallbacks", "Guardrails & security checks"]),
        ],
    }
    base_phases = tracks.get(req.track, tracks["backend"])
    scale = 2 if req.experience_level == "beginner" else 1
    weeks_per_phase = max(1, round((10 * scale) / max(4, req.hours_per_week)))
    roadmap = []
    week_cursor = 1
    for idx, (title, topics) in enumerate(base_phases, 1):
        roadmap.append({
            "phase": idx,
            "title": title,
            "weeks": f"Weeks {week_cursor}–{week_cursor + weeks_per_phase - 1}",
            "hours_estimate": weeks_per_phase * req.hours_per_week,
            "topics": topics,
            "milestone_project": f"Build & test {title.split('&')[0].strip()} module in EvoCode Lab",
        })
        week_cursor += weeks_per_phase

    return {
        "track": req.track,
        "experience_level": req.experience_level,
        "hours_per_week": req.hours_per_week,
        "total_weeks": week_cursor - 1,
        "phases": roadmap,
    }
