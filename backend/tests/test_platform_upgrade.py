"""Comprehensive verification tests for multi-user isolation, RBAC, subprocess sandbox, AI Studio, and DevTools."""
import io
import zipfile
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db.seed import seed_demo_runs, seed_platform_defaults
from backend.app.db.session import get_db, init_db
from backend.app.main import app
from backend.app.sandbox.subprocess_runner import SubprocessSandboxRunner
from backend.app.services import ai_service


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_platform.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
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


def _register_and_headers(client: TestClient, email: str, username: str):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": f"{username} User",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, res.json()["user"]


def test_auth_isolation_and_rbac(client: TestClient):
    # Unauthenticated private route rejected
    assert client.get("/api/v1/projects").status_code == 401
    assert client.get("/api/v1/admin/overview").status_code == 401

    headers_a, user_a = _register_and_headers(client, "alice@test.dev", "alice_dev")
    headers_b, _ = _register_and_headers(client, "bob@test.dev", "bob_dev")

    assert user_a["role"] == "developer"

    # Developer blocked from admin endpoints
    assert client.get("/api/v1/admin/overview", headers=headers_a).status_code == 403

    # Alice creates a private project, snippet, AI conversation, and private run
    proj = client.post(
        "/api/v1/projects/generate",
        headers=headers_a,
        json={
            "name": "Alice Secret API",
            "description": "Private microservice",
            "project_type": "backend",
            "language": "python",
            "framework": "fastapi",
        },
    )
    assert proj.status_code == 201
    proj_id = proj.json()["id"]

    snip = client.post(
        "/api/v1/snippets",
        headers=headers_a,
        json={"title": "Alice Helper", "language": "python", "code": "def f(x): return x + 1"},
    )
    assert snip.status_code == 201
    snip_id = snip.json()["id"]

    conv = client.post(
        "/api/v1/ai/studio",
        headers=headers_a,
        json={"mode": "review", "prompt": "Review code", "code": "def f(x): return x", "language": "python"},
    )
    assert conv.status_code == 200
    conv_id = conv.json()["conversation_id"]

    # Bob CANNOT list or access Alice's private resources
    assert client.get("/api/v1/projects", headers=headers_b).json()["total"] == 0
    assert client.get(f"/api/v1/projects/{proj_id}", headers=headers_b).status_code == 403
    assert client.delete(f"/api/v1/snippets/{snip_id}", headers=headers_b).status_code == 403
    assert client.get(f"/api/v1/ai/conversations/{conv_id}", headers=headers_b).status_code == 403

    # Admin login succeeds and unlocks admin overview
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@evocode.ai", "password": "AdminEvoCode!2026"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    overview = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["metrics"]["total_users"] >= 4


def test_workspace_sharing_and_permissions(client: TestClient):
    headers_a, _ = _register_and_headers(client, "lead@test.dev", "lead_user")
    headers_b, _ = _register_and_headers(client, "peer@test.dev", "peer_user")
    headers_c, _ = _register_and_headers(client, "outsider@test.dev", "outsider_user")

    ws = client.post(
        "/api/v1/workspaces",
        headers=headers_a,
        json={"name": "Quantum Sort Team", "description": "Shared team space"},
    )
    assert ws.status_code == 201
    ws_id = ws.json()["id"]

    # Outsider cannot read workspace
    assert client.get(f"/api/v1/workspaces/{ws_id}", headers=headers_c).status_code == 403

    # Lead invites peer as viewer
    inv = client.post(
        f"/api/v1/workspaces/{ws_id}/invite",
        headers=headers_a,
        json={"email": "peer@test.dev", "role": "viewer"},
    )
    assert inv.status_code == 200
    inv_id = inv.json()["id"]

    # Peer accepts invitation
    resp = client.post(f"/api/v1/workspaces/invites/{inv_id}/respond?accept=true", headers=headers_b)
    assert resp.status_code == 200

    # Lead shares a project in workspace
    proj = client.post(
        "/api/v1/projects/generate",
        headers=headers_a,
        json={
            "name": "Shared Algo Toolkit",
            "description": "Shared python tooling",
            "project_type": "cli",
            "language": "python",
            "framework": "cli",
            "workspace_id": ws_id,
        },
    )
    assert proj.status_code == 201
    proj_id = proj.json()["id"]

    # Peer (viewer) can read the shared project, but cannot edit it!
    assert client.get(f"/api/v1/projects/{proj_id}", headers=headers_b).status_code == 200
    assert client.patch(f"/api/v1/projects/{proj_id}", headers=headers_b, json={"name": "Hijack"}).status_code == 403
    assert client.get(f"/api/v1/projects/{proj_id}", headers=headers_c).status_code == 403


def test_subprocess_sandbox_execution_and_timeout():
    runner = SubprocessSandboxRunner(timeout_sec=1.0)

    # Safe execution
    ok_res = runner.execute_python("print(sum([10, 20, 30]))")
    assert ok_res["ok"] is True
    assert ok_res["stdout"].strip() == "60"

    # Blocked import rejected by AST guard
    sec_res = runner.execute_python("import os\nprint(os.listdir('.'))")
    assert sec_res["ok"] is False
    assert sec_res["error"]["type"] == "SecurityViolationError"

    # Infinite loop cleanly terminated by timeout
    timeout_res = runner.execute_python("while True:\n    pass")
    assert timeout_res["ok"] is False
    assert timeout_res["error"]["type"] == "TimeoutError"


def test_ai_studio_honest_modes_and_mocked_llm(client: TestClient, monkeypatch):
    headers, _ = _register_and_headers(client, "studio@test.dev", "studio_user")

    # 1. Static AST Security & Quality Review works offline without fake LLM claim
    sec_resp = client.post(
        "/api/v1/ai/studio",
        headers=headers,
        json={
            "mode": "security",
            "prompt": "Audit SQL query",
            "code": "def q(cur, uid):\n    cur.execute(f'SELECT * FROM users WHERE id = {uid}')\n",
            "language": "python",
        },
    )
    assert sec_resp.status_code == 200
    data = sec_resp.json()
    assert data["engine_mode"] == "static_ast"
    assert any(f["cwe"] == "CWE-89" for f in data["analysis"]["security_findings"])

    # 2. Generative mode without key honestly reports llm_unavailable
    gen_resp = client.post(
        "/api/v1/ai/studio",
        headers=headers,
        json={"mode": "generate", "prompt": "Build a Rust HTTP router", "language": "rust"},
    )
    assert gen_resp.status_code == 200
    assert gen_resp.json()["engine_mode"] == "llm_unavailable"
    assert gen_resp.json()["provider_configured"] is False

    # 3. With live provider credentials + mocked HTTP call, Compare Mode returns dual solutions
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER", "openai")
    monkeypatch.setattr(ai_service.settings, "AI_API_KEY", "sk-test-mock")

    async def fake_llm(sys_p: str, user_p: str):
        if "alternative" in sys_p.lower():
            return True, "Alternative:\n```python\ndef add(a, b): return sum((a, b))\n```", "gpt-4o-mini"
        return True, "Primary:\n```python\ndef add(a, b): return a + b\n```", "gpt-4o-mini"

    monkeypatch.setattr(ai_service, "_call_live_llm", fake_llm)
    cmp_resp = client.post(
        "/api/v1/ai/studio",
        headers=headers,
        json={"mode": "generate", "prompt": "Write add(a,b)", "language": "python", "compare_mode": True},
    )
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert cmp_data["engine_mode"] == "llm:openai"
    assert "def add(a, b): return a + b" in cmp_data["code_output"]
    assert "Alternative" in cmp_data["compare_variant"]


def test_project_zip_and_devtools_endpoints(client: TestClient):
    headers, _ = _register_and_headers(client, "tools@test.dev", "tools_user")

    # Project generation + ZIP export
    proj = client.post(
        "/api/v1/projects/generate",
        headers=headers,
        json={
            "name": "Telemetry API",
            "description": "FastAPI service",
            "project_type": "fullstack",
            "language": "python",
            "framework": "fastapi",
        },
    ).json()
    zip_resp = client.get(f"/api/v1/projects/{proj['id']}/export", headers=headers)
    assert zip_resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        assert "README.md" in zf.namelist()
        assert "db/schema.sql" in zf.namelist()

    # SQL assistant (:memory:)
    sql_resp = client.post(
        "/api/v1/devtools/sql",
        headers=headers,
        json={
            "schema_sql": "CREATE TABLE items (id INT, name TEXT); INSERT INTO items VALUES (1, 'alpha');",
            "sql": "SELECT id, name FROM items LIMIT 10;",
            "execute_in_memory": True,
        },
    )
    assert sql_resp.status_code == 200
    assert sql_resp.json()["valid"] is True
    assert sql_resp.json()["rows"] == [[1, "alpha"]]

    # Regex tester with ReDoS check
    rx_resp = client.post(
        "/api/v1/devtools/regex",
        headers=headers,
        json={"pattern": r"(a+)+", "test_text": "aaa", "flags": ""},
    )
    assert rx_resp.status_code == 200
    assert rx_resp.json()["redos_warning"] is not None

    # JSON formatter + TS/Pydantic inference
    js_resp = client.post(
        "/api/v1/devtools/json",
        headers=headers,
        json={"raw_json": '{"user":"sam","score":99}', "generate_types": True},
    )
    assert js_resp.status_code == 200
    assert "export interface Payload" in js_resp.json()["typescript"]
    assert "class Payload(BaseModel)" in js_resp.json()["pydantic"]

    # Interview challenge evaluated in real subprocess sandbox
    iv_resp = client.post(
        "/api/v1/devtools/interview/evaluate",
        headers=headers,
        json={
            "challenge_id": "two-sum",
            "code": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
        },
    )
    assert iv_resp.status_code == 200
    assert iv_resp.json()["passed"] is True
