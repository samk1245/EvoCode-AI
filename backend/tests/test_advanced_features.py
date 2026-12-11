"""Automated unit and integration tests for multi-language analysis, optimization advisor, project architecture, version diff, rate limiting, and security fixes."""
import io
import json
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.core.rate_limit import rate_limiter
from backend.app.db.seed import seed_demo_runs, seed_platform_defaults
from backend.app.db.session import get_db, init_db
from backend.app.main import app
from backend.app.services import ai_service
from backend.app.services.optimization_advisor import analyze_python_optimizations, diagnose_error_traceback
from backend.app.services.static_analyzer import analyze_code_any_language, analyze_python_ast


@pytest.fixture()
def client(tmp_path):
    rate_limiter.reset()
    db_file = tmp_path / "test_advanced.db"
    test_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    init_db(test_engine)

    db = TestingSessionLocal()
    seed_demo_runs(db)
    seed_platform_defaults(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    rate_limiter.reset()


def _auth_headers(client: TestClient, email: str, username: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": username,
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_python_deep_bug_detection_and_quality_breakdown():
    buggy = """
import json
def process(list, val):
    unused_var = 42
    if val == None:
        return 0
        val = 1
    try:
        return 10 / val
    except Exception:
        pass
"""
    res = analyze_python_ast(buggy)
    assert res["syntax_valid"] is True
    rules = {i["rule"] for i in res["issues"]}
    assert "unused-import" in rules
    assert "builtin-shadowing" in rules
    assert "unused-variable" in rules
    assert "none-comparison" in rules
    assert "unreachable-code" in rules
    assert "silent-except" in rules
    assert "quality_breakdown" in res
    assert set(res["quality_breakdown"].keys()) == {
        "correctness_safety",
        "maintainability",
        "performance_efficiency",
        "security",
        "documentation",
    }
    assert res["quality_score"] < 80
    assert res["quality_grade"] in ("C", "D", "F")


def test_optimization_advisor_and_debug_diagnostics():
    slow_code = """
def find_dupes(items):
    seen = []
    dupes = []
    for x in items:
        if x in seen:
            dupes.append(x)
        seen.append(x)
    return dupes
"""
    opt = analyze_python_optimizations(slow_code)
    assert len(opt["suggestions"]) >= 1
    assert any("set" in s["title"].lower() for s in opt["suggestions"])
    assert "seen = set()" in opt["optimized_preview"]
    assert "seen.add(" in opt["optimized_preview"]

    fib_code = """
def fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)
"""
    opt_fib = analyze_python_optimizations(fib_code)
    assert any("lru_cache" in s["title"] for s in opt_fib["suggestions"])
    assert "@lru_cache" in opt_fib["optimized_preview"]

    tb = "Traceback (most recent call last):\n  File 'app.py', line 3, in div\nZeroDivisionError: division by zero"
    diag = diagnose_error_traceback("def div(a, b):\n    return a / b\n", "python", tb)
    assert diag["error_type"] == "ZeroDivisionError"
    assert diag["line"] == 3
    assert "denominator" in diag["resolution"].lower()


def test_multilang_static_analysis():
    ts_code = """
import { db } from './db';
export function renderUser(input: any) {
  var el = document.getElementById('root');
  if (input == null) {}
  el.innerHTML = input;
  eval(input);
}
"""
    ts_res = analyze_code_any_language(ts_code, "typescript")
    assert ts_res["syntax_valid"] is True
    assert any(s["cwe"] == "CWE-79" for s in ts_res["security_findings"])
    assert any(s["cwe"] == "CWE-94" for s in ts_res["security_findings"])
    assert any(i["rule"] == "no-var" for i in ts_res["issues"])
    assert any(i["rule"] == "explicit-any" for i in ts_res["issues"])

    cpp_res = analyze_code_any_language("void f(char* s) { char buf[8]; strcpy(buf, s); }", "cpp")
    assert any(s["cwe"] == "CWE-120" for s in cpp_res["security_findings"])

    rust_res = analyze_code_any_language("pub fn parse(x: Option<i32>) -> i32 { unsafe { x.unwrap() } }", "rust")
    assert any(s["cwe"] == "CWE-119" for s in rust_res["security_findings"])
    assert any(i["rule"] == "unwrap-panic" for i in rust_res["issues"])

    sql_res = analyze_code_any_language("DELETE FROM users;", "sql")
    assert any(s["cwe"] == "CWE-284" for s in sql_res["security_findings"])


def test_contextual_ai_memory_streaming_and_followups(client: TestClient, monkeypatch):
    headers = _auth_headers(client, "ctx@test.dev", "ctx_user")

    # 1. Offline static optimization & follow-ups
    opt_resp = client.post(
        "/api/v1/ai/studio",
        headers=headers,
        json={
            "mode": "optimize",
            "prompt": "Optimize quadratic duplicate detection",
            "code": "def f(arr):\n    seen = []\n    for x in arr:\n        if x in seen:\n            return True\n        seen.append(x)\n    return False\n",
            "language": "python",
        },
    )
    assert opt_resp.status_code == 200
    opt_data = opt_resp.json()
    assert opt_data["engine_mode"] == "static_ast"
    assert "seen = set()" in opt_data["code_output"]
    assert opt_data["code_validation"]["syntax_valid"] is True
    assert len(opt_data["follow_up_questions"]) >= 1
    conv_id = opt_data["conversation_id"]

    # 2. Multi-turn follow-up sends prior conversation history to live LLM
    captured_history = []
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER", "openai")
    monkeypatch.setattr(ai_service.settings, "AI_API_KEY", "sk-test-key")

    async def fake_live(sys_p: str, user_p: str, history=None):
        captured_history.extend(history or [])
        return True, "Follow-up explained:\n```python\ndef f(arr):\n    return len(set(arr)) < len(arr)\n```", "gpt-4o-mini"

    monkeypatch.setattr(ai_service, "_call_live_llm", fake_live)
    followup_resp = client.post(
        "/api/v1/ai/studio",
        headers=headers,
        json={
            "mode": "explain",
            "prompt": "Can we simplify it further?",
            "code": "def f(arr): return False",
            "language": "python",
            "conversation_id": conv_id,
        },
    )
    assert followup_resp.status_code == 200
    assert len(captured_history) >= 2

    # 3. Streaming persists conversation in a single call
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER", "deterministic")
    monkeypatch.setattr(ai_service.settings, "AI_API_KEY", "")
    stream_resp = client.post(
        "/api/v1/ai/studio/stream",
        headers=headers,
        json={
            "mode": "review",
            "prompt": "Review this TypeScript function",
            "code": "export function sum(a: number, b: number) { return a + b; }",
            "language": "typescript",
        },
    )
    assert stream_resp.status_code == 200
    assert "done" in stream_resp.text


def test_code_revisions_and_version_diff(client: TestClient):
    headers_a = _auth_headers(client, "rev_a@test.dev", "rev_a")
    headers_b = _auth_headers(client, "rev_b@test.dev", "rev_b")

    v1 = "def dupes(items):\n    seen = []\n    for x in items:\n        if x in seen:\n            return True\n        seen.append(x)\n    return False\n"
    v2 = "def dupes(items):\n    \"\"\"Check duplicates in O(N).\"\"\"\n    seen = set()\n    for x in items:\n        if x in seen:\n            return True\n        seen.add(x)\n    return False\n"

    r1 = client.post(
        "/api/v1/revisions",
        headers=headers_a,
        json={"title": "v1 list scan", "language": "python", "file_path": "dupes.py", "code": v1, "change_note": "Initial"},
    )
    r2 = client.post(
        "/api/v1/revisions",
        headers=headers_a,
        json={"title": "v2 set lookup", "language": "python", "file_path": "dupes.py", "code": v2, "change_note": "Optimized"},
    )
    assert r1.status_code == 201 and r2.status_code == 201
    assert len(client.get("/api/v1/revisions", headers=headers_a).json()) == 2
    assert len(client.get("/api/v1/revisions", headers=headers_b).json()) == 0
    assert client.delete(f"/api/v1/revisions/{r1.json()['id']}", headers=headers_b).status_code == 403

    diff_resp = client.post(
        "/api/v1/code/diff",
        headers=headers_a,
        json={"base_code": v1, "target_code": v2, "base_label": "v1", "target_label": "v2", "language": "python"},
    )
    assert diff_resp.status_code == 200
    diff = diff_resp.json()
    assert diff["lines_added"] > 0
    assert diff["lines_removed"] > 0
    assert "--- v1" in diff["unified_diff"]
    assert diff["quality_delta"] > 0


def test_multifile_project_analysis_and_architecture_docs(client: TestClient):
    headers = _auth_headers(client, "arch@test.dev", "arch_user")
    proj = client.post(
        "/api/v1/projects/generate",
        headers=headers,
        json={
            "name": "Order Processing Service",
            "description": "FastAPI order service with SQLite persistence",
            "project_type": "fullstack",
            "language": "python",
            "framework": "fastapi",
        },
    ).json()

    analyze_resp = client.post(f"/api/v1/projects/{proj['id']}/analyze", headers=headers)
    assert analyze_resp.status_code == 200
    analysis = analyze_resp.json()
    assert analysis["summary"]["files_count"] >= 4
    assert len(analysis["architecture_graph"]["nodes"]) >= 4
    assert analysis["summary"]["overall_quality_score"] > 0

    docs_resp = client.post(f"/api/v1/projects/{proj['id']}/docs", headers=headers)
    assert docs_resp.status_code == 200
    assert "```mermaid" in docs_resp.json()["markdown"]
    assert "Module Inventory" in docs_resp.json()["markdown"]


def test_security_hardening_and_bug_fixes(client: TestClient, monkeypatch):
    headers = _auth_headers(client, "sec@test.dev", "sec_user")

    # 1. Security headers + Request ID
    health = client.get("/api/v1/health")
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
    assert health.headers.get("X-Request-ID")

    # 2. Algorithm 404 instead of 200 error payload
    assert client.get("/api/v1/algorithms/does_not_exist").status_code == 404

    # 3. JSON indent=0 works without defaulting to 2
    js = client.post(
        "/api/v1/devtools/json",
        headers=headers,
        json={"raw_json": '{"a": 1, "b": 2}', "indent": 0, "generate_types": False},
    )
    assert js.status_code == 200
    assert "\n" not in js.json()["formatted"]

    # 4. SQL infinite recursive CTE aborted by step budget
    cte = client.post(
        "/api/v1/devtools/sql",
        headers=headers,
        json={
            "sql": "WITH RECURSIVE cnt(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM cnt) SELECT MAX(x) FROM cnt;",
            "execute_in_memory": True,
        },
    )
    assert cte.status_code == 200
    assert cte.json()["valid"] is False
    assert "step budget" in cte.json()["error"].lower()

    # 5. Zip Slip prevention on project ZIP export
    proj = client.post(
        "/api/v1/projects/generate",
        headers=headers,
        json={"name": "Safe Zip", "description": "Zip test", "project_type": "cli", "language": "python", "framework": "cli"},
    ).json()
    client.patch(
        f"/api/v1/projects/{proj['id']}",
        headers=headers,
        json={"file_tree": [{"path": "../../etc/evil.txt", "language": "plaintext", "content": "nope"}]},
    )
    z = client.get(f"/api/v1/projects/{proj['id']}/export", headers=headers)
    with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
        assert all(".." not in name for name in zf.namelist())

    # 6. Productivity analytics endpoint
    prod = client.get("/api/v1/analytics/productivity", headers=headers)
    assert prod.status_code == 200
    assert len(prod.json()["timeline_14d"]) == 14

    # 7. Rate limiter returns 429 when quota exceeded
    from backend.app.core import rate_limit as rl_mod
    monkeypatch.setattr(rl_mod.settings, "RATE_LIMIT_REQUESTS_PER_MINUTE", 3)
    rate_limiter.reset()
    assert client.get("/api/v1/algorithms").status_code == 200
    assert client.get("/api/v1/algorithms").status_code == 200
    assert client.get("/api/v1/algorithms").status_code == 200
    limited = client.get("/api/v1/algorithms")
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
