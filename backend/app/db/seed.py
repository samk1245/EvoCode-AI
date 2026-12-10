"""Automatic database seeder for demonstration runs, templates, and starter accounts."""
from datetime import datetime, timezone
import json
import logging
from sqlalchemy.orm import Session
from backend.app.core.security import hash_password
from backend.app.models.optimization_run import CandidateModel, OptimizationRun
from backend.app.models.platform import (
    AIConversation,
    AIMessage,
    CodeSnippet,
    Notification,
    Project,
    PromptTemplate,
    User,
    Workspace,
    WorkspaceActivity,
    WorkspaceMember,
)

logger = logging.getLogger(__name__)

DEMO_RUNS = [
    {
        "id": "demo-run-sorting-001",
        "title": "Adaptive Dual-Pivot & TimSort Evolutionary Search",
        "algorithm_family": "sorting",
        "status": "COMPLETED",
        "baseline_entrypoint": "sort",
        "baseline_code": '''def sort(arr):
    """Standard QuickSort baseline."""
    if len(arr) <= 1:
        return list(arr)
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return sort(left) + middle + sort(right)
''',
        "best_speedup": 11.0,
        "best_candidate_id": "demo-run-sorting-001_cand_0_0",
        "config_json": json.dumps({
            "population_size": 6,
            "max_generations": 3,
            "benchmark_size": 1000,
            "timed_runs": 5,
            "random_seed": 42
        }),
        "candidates": [
            {
                "id": "demo-run-sorting-001_cand_0_0",
                "generation": 2,
                "entrypoint": "sort",
                "source_code": '''def sort(arr):
    # Dual-Pivot Quicksort with small-array insertion sort cutoff
    if len(arr) <= 1:
        return list(arr)
    res = list(arr)
    
    def _dual_pivot_qs(a, low, high):
        if low >= high:
            return
        if high - low < 24:
            for i in range(low + 1, high + 1):
                key = a[i]
                j = i - 1
                while j >= low and a[j] > key:
                    a[j + 1] = a[j]
                    j -= 1
                a[j + 1] = key
            return

        if a[low] > a[high]:
            a[low], a[high] = a[high], a[low]
        p = a[low]
        q = a[high]
        l = low + 1
        g = high - 1
        k = l
        while k <= g:
            if a[k] < p:
                a[k], a[l] = a[l], a[k]
                l += 1
            elif a[k] >= q:
                while a[g] > q and k < g:
                    g -= 1
                a[k], a[g] = a[g], a[k]
                g -= 1
                if a[k] < p:
                    a[k], a[l] = a[l], a[k]
                    l += 1
            k += 1
        l -= 1
        g += 1
        a[low], a[l] = a[l], a[low]
        a[high], a[g] = a[g], a[high]
        _dual_pivot_qs(a, low, l - 1)
        if a[l] < a[g]:
            _dual_pivot_qs(a, l + 1, g - 1)
        _dual_pivot_qs(a, g + 1, high)

    _dual_pivot_qs(res, 0, len(res) - 1)
    return res
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 0.421,
                "peak_memory_kb": 42.1,
                "speedup_vs_baseline": 11.0,
                "fitness_score": 1098.4,
                "transformations": ["Dual-Pivot Partitioning", "Cutoff threshold 24", "AST Cache Tuning"],
            },
            {
                "id": "demo-run-sorting-001_cand_0_1",
                "generation": 1,
                "entrypoint": "sort",
                "source_code": '''def sort(arr):
    # Median-of-Three Introsort with recursion depth limit
    if len(arr) <= 1:
        return list(arr)
    import math
    res = list(arr)
    max_depth = 2 * int(math.log2(len(res)))

    def _insertion(a, low, high):
        for i in range(low + 1, high + 1):
            key = a[i]
            j = i - 1
            while j >= low and a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            a[j + 1] = key

    def _introsort(a, low, high, depth_limit):
        size = high - low + 1
        if size <= 16:
            _insertion(a, low, high)
            return
        if depth_limit == 0:
            a[low:high+1] = sorted(a[low:high+1])
            return
        pivot = a[low + size // 2]
        i, j = low, high
        while i <= j:
            while a[i] < pivot: i += 1
            while a[j] > pivot: j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i += 1
                j -= 1
        if low < j: _introsort(a, low, j, depth_limit - 1)
        if i < high: _introsort(a, i, high, depth_limit - 1)

    _introsort(res, 0, len(res) - 1, max_depth)
    return res
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 0.584,
                "peak_memory_kb": 38.5,
                "speedup_vs_baseline": 7.93,
                "fitness_score": 792.8,
                "transformations": ["Median-of-three pivot", "Introsort fallback"],
            },
            {
                "id": "demo-run-sorting-001_cand_0_2",
                "generation": 0,
                "entrypoint": "sort",
                "source_code": '''def sort(arr):
    # Adaptive Galloping TimSort Variant
    if len(arr) <= 1:
        return list(arr)
    threshold = 32
    res = list(arr)
    n = len(res)
    for i in range(0, n, threshold):
        chunk_end = min(i + threshold, n)
        for j in range(i + 1, chunk_end):
            curr = res[j]
            k = j - 1
            while k >= i and res[k] > curr:
                res[k + 1] = res[k]
                k -= 1
            res[k + 1] = curr
    return sorted(res)
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 0.812,
                "peak_memory_kb": 51.2,
                "speedup_vs_baseline": 5.70,
                "fitness_score": 569.5,
                "transformations": ["Template: Galloping TimSort Variant"],
            },
        ],
    },
    {
        "id": "demo-run-graph-002",
        "title": "Single-Source Shortest Path (SSSP) Optimization",
        "algorithm_family": "graphs",
        "status": "COMPLETED",
        "baseline_entrypoint": "dijkstra",
        "baseline_code": '''def dijkstra(graph, start, target=None):
    import heapq
    import math

    distances = {u: math.inf for u in graph}
    predecessors = {u: None for u in graph}
    if start not in graph:
        return distances, predecessors

    distances[start] = 0.0
    pq = [(0.0, start)]
    visited = set()

    while pq:
        d, u = heapq.heappop(pq)
        if u in visited:
            continue
        visited.add(u)
        if target is not None and u == target:
            break
        if d > distances[u]:
            continue

        for v, w in graph.get(u, []):
            new_d = d + w
            if new_d < distances.get(v, math.inf):
                distances[v] = new_d
                predecessors[v] = u
                heapq.heappush(pq, (new_d, v))

    return distances, predecessors
''',
        "best_speedup": 4.25,
        "best_candidate_id": "demo-run-graph-002_cand_0_0",
        "config_json": json.dumps({
            "population_size": 4,
            "max_generations": 2,
            "benchmark_size": 500,
            "timed_runs": 5,
            "random_seed": 42
        }),
        "candidates": [
            {
                "id": "demo-run-graph-002_cand_0_0",
                "generation": 1,
                "entrypoint": "dijkstra",
                "source_code": '''def dijkstra(graph, start, target=None):
    # Distance-Pruning Priority Queue Dijkstra
    import heapq
    import math

    distances = {u: math.inf for u in graph}
    predecessors = {u: None for u in graph}
    if start not in graph:
        return distances, predecessors

    distances[start] = 0.0
    pq = [(0.0, start)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > distances[u]:
            continue
        if target is not None and u == target:
            break

        for v, w in graph.get(u, []):
            alt = d + w
            if alt < distances.get(v, math.inf):
                distances[v] = alt
                predecessors[v] = u
                heapq.heappush(pq, (alt, v))

    return distances, predecessors
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 1.120,
                "peak_memory_kb": 64.0,
                "speedup_vs_baseline": 4.25,
                "fitness_score": 424.9,
                "transformations": ["Visited-set elimination", "Direct distance-pruning"],
            }
        ],
    },
]


def seed_demo_runs(db: Session, force: bool = False):
    """Populate demonstration optimization runs if not already present."""
    if not force:
        demo_exists = db.query(OptimizationRun).filter(OptimizationRun.id == "demo-run-sorting-001").first()
        if demo_exists:
            return

    logger.info("Seeding demonstration optimization runs...")
    for r_data in DEMO_RUNS:
        run = OptimizationRun(
            id=r_data["id"],
            title=r_data["title"],
            algorithm_family=r_data["algorithm_family"],
            status=r_data["status"],
            baseline_code=r_data["baseline_code"],
            baseline_entrypoint=r_data["baseline_entrypoint"],
            config_json=r_data["config_json"],
            visibility="public_demo",
            created_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            best_candidate_id=r_data["best_candidate_id"],
            best_speedup=r_data["best_speedup"],
        )
        db.add(run)

        for c_data in r_data.get("candidates", []):
            candidate = CandidateModel(
                id=c_data["id"],
                run_id=r_data["id"],
                generation=c_data["generation"],
                entrypoint=c_data["entrypoint"],
                source_code=c_data["source_code"],
                source_hash=f"sha_{c_data['id'][-8:]}",
                is_verified=c_data["is_verified"],
                verification_pass_rate=c_data["verification_pass_rate"],
                median_duration_ms=c_data["median_duration_ms"],
                peak_memory_kb=c_data["peak_memory_kb"],
                speedup_vs_baseline=c_data["speedup_vs_baseline"],
                fitness_score=c_data["fitness_score"],
                transformations_json=json.dumps(c_data["transformations"]),
            )
            db.add(candidate)

    db.commit()
    logger.info("Demonstration optimization runs seeded successfully.")


SYSTEM_TEMPLATES = [
    {
        "id": "tmpl-sys-generate",
        "title": "Production FastAPI Endpoint",
        "category": "backend",
        "mode": "generate",
        "language": "python",
        "prompt_text": "Design a production-ready FastAPI router endpoint with Pydantic v2 validation, dependency injection, structured error handling, and async database access for {{resource}}.",
    },
    {
        "id": "tmpl-sys-debug",
        "title": "Deep Root-Cause Bug Hunt",
        "category": "debugging",
        "mode": "debug",
        "language": "python",
        "prompt_text": "Analyze the provided code and traceback, isolate the root cause, explain why the bug occurs under edge conditions, and output a minimal verified patch.",
    },
    {
        "id": "tmpl-sys-optimize",
        "title": "Algorithmic Time & Space Optimizer",
        "category": "performance",
        "mode": "optimize",
        "language": "python",
        "prompt_text": "Reduce asymptotic time and memory complexity of this function. Eliminate quadratic loops, redundant allocations, and explain the Big-O improvement.",
    },
    {
        "id": "tmpl-sys-security",
        "title": "OWASP & AST Security Hardening",
        "category": "security",
        "mode": "security",
        "language": "python",
        "prompt_text": "Audit this snippet for injection flaws, unsafe deserialization, hardcoded credentials, path traversal, and weak cryptography. Provide hardened code.",
    },
    {
        "id": "tmpl-sys-tests",
        "title": "Pytest Edge-Case & Property Suite",
        "category": "testing",
        "mode": "tests",
        "language": "python",
        "prompt_text": "Generate deterministic pytest unit tests covering empty inputs, boundary conditions, malformed types, and invariant checks.",
    },
    {
        "id": "tmpl-sys-convert",
        "title": "Python to TypeScript Port",
        "category": "migration",
        "mode": "convert",
        "language": "typescript",
        "prompt_text": "Translate this implementation into idiomatic strict TypeScript with explicit interfaces, zero `any` types, and equivalent edge-case handling.",
    },
]


def seed_platform_defaults(db: Session):
    """Seed system prompt templates and starter demo accounts once on empty DB."""
    for tmpl in SYSTEM_TEMPLATES:
        exists = db.query(PromptTemplate).filter(PromptTemplate.id == tmpl["id"]).first()
        if not exists:
            db.add(
                PromptTemplate(
                    id=tmpl["id"],
                    owner_id=None,
                    title=tmpl["title"],
                    category=tmpl["category"],
                    mode=tmpl["mode"],
                    language=tmpl["language"],
                    prompt_text=tmpl["prompt_text"],
                    is_system=True,
                )
            )

    if db.query(User).count() == 0:
        logger.info("Seeding starter developer and admin accounts...")
        dev_user = User(
            id="demo-user-dev",
            email="dev@evocode.ai",
            username="sam_dev",
            full_name="Sam Rivera",
            hashed_password=hash_password("DevEvoCode!2026"),
            role="developer",
            avatar_color="from-cyan-500 to-blue-600",
            bio="Senior systems & algorithm engineer exploring evolutionary AST optimization.",
            ai_requests_count=4,
            executions_count=12,
            projects_count=2,
            tokens_estimated=3840,
        )
        admin_user = User(
            id="demo-user-admin",
            email="admin@evocode.ai",
            username="evocode_admin",
            full_name="Alex Vance",
            hashed_password=hash_password("AdminEvoCode!2026"),
            role="admin",
            avatar_color="from-violet-500 to-fuchsia-500",
            bio="Platform administrator managing sandbox policies, teams, and observability.",
            ai_requests_count=2,
            executions_count=5,
            projects_count=1,
            tokens_estimated=1420,
        )
        db.add(dev_user)
        db.add(admin_user)
        db.flush()

        # Starter Team Workspace
        ws = Workspace(
            id="demo-ws-core",
            name="Core Systems Lab",
            slug="core-systems-lab",
            description="Shared workspace for high-throughput sorting, graph routing, and compiler tooling.",
            owner_id=dev_user.id,
        )
        db.add(ws)
        db.flush()

        db.add(WorkspaceMember(workspace_id=ws.id, user_id=dev_user.id, role="owner"))
        db.add(WorkspaceMember(workspace_id=ws.id, user_id=admin_user.id, role="editor"))
        db.add(
            WorkspaceActivity(
                workspace_id=ws.id,
                actor_id=dev_user.id,
                action="workspace_created",
                detail="Initialized Core Systems Lab workspace with shared algorithm benchmarks.",
            )
        )

        # Starter Projects for Sam (private + workspace)
        db.add(
            Project(
                id="demo-proj-gateway",
                owner_id=dev_user.id,
                workspace_id=ws.id,
                name="Distributed Rate Limiter API",
                description="Sliding-window token bucket service in FastAPI + Redis Lua script.",
                language="python",
                framework="fastapi",
                tech_stack_json=json.dumps(["Python 3.12", "FastAPI", "Redis", "Pytest", "Docker"]),
                status="active",
                completion_pct=75,
                visibility="workspace",
                file_tree_json=json.dumps([
                    {"path": "app/main.py", "language": "python", "content": "from fastapi import FastAPI\n\napp = FastAPI(title='Rate Limiter')\n\n@app.get('/health')\ndef health():\n    return {'status': 'ok'}\n"},
                    {"path": "app/limiter.py", "language": "python", "content": "import time\n\nclass TokenBucket:\n    def __init__(self, capacity: int, refill_per_sec: float):\n        self.capacity = capacity\n        self.refill_per_sec = refill_per_sec\n        self.tokens = float(capacity)\n        self.updated_at = time.monotonic()\n\n    def allow(self, cost: int = 1) -> bool:\n        now = time.monotonic()\n        self.tokens = min(self.capacity, self.tokens + (now - self.updated_at) * self.refill_per_sec)\n        self.updated_at = now\n        if self.tokens >= cost:\n            self.tokens -= cost\n            return True\n        return False\n"},
                    {"path": "README.md", "language": "markdown", "content": "# Distributed Rate Limiter API\n\nToken-bucket limiter service.\n"},
                ]),
                readme_md="# Distributed Rate Limiter API\n\nHigh-throughput sliding-window rate limiter built with FastAPI.",
                schema_sql="CREATE TABLE api_quotas (\n  client_id TEXT PRIMARY KEY,\n  tier TEXT NOT NULL,\n  requests_per_min INTEGER NOT NULL DEFAULT 120\n);",
                api_spec_json=json.dumps([
                    {"method": "GET", "path": "/health", "summary": "Readiness probe"},
                    {"method": "POST", "path": "/v1/check-limit", "summary": "Evaluate token bucket quota"},
                ]),
                milestones_json=json.dumps([
                    {"title": "Architecture & Token Bucket Core", "done": True},
                    {"title": "FastAPI Gateway & Middleware", "done": True},
                    {"title": "Pytest Load Verification", "done": True},
                    {"title": "Prometheus Telemetry Export", "done": False},
                ]),
            )
        )
        db.add(
            Project(
                id="demo-proj-search",
                owner_id=dev_user.id,
                workspace_id=None,
                name="AST Code Search CLI",
                description="Private semantic AST symbol indexer for Python codebases.",
                language="python",
                framework="cli",
                tech_stack_json=json.dumps(["Python", "AST", "SQLite FTS5"]),
                status="scaffolding",
                completion_pct=40,
                visibility="private",
                file_tree_json=json.dumps([
                    {"path": "indexer.py", "language": "python", "content": "import ast\n\ndef extract_functions(src: str) -> list[str]:\n    tree = ast.parse(src)\n    return [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]\n"},
                ]),
                readme_md="# AST Code Search CLI\n\nIndexes functions and classes using Python's built-in AST module.",
                schema_sql="CREATE TABLE symbols (id INTEGER PRIMARY KEY, name TEXT, file_path TEXT, line_no INTEGER);",
                api_spec_json="[]",
                milestones_json=json.dumps([
                    {"title": "AST Symbol Extractor", "done": True},
                    {"title": "SQLite FTS5 Index", "done": False},
                ]),
            )
        )

        # Starter Snippets for Sam
        db.add_all([
            CodeSnippet(
                id="demo-snip-1",
                owner_id=dev_user.id,
                title="Binary Search Lower Bound",
                description="O(log N) deterministic lower-bound implementation without slice copies.",
                language="python",
                code="def lower_bound(arr: list[int], target: int) -> int:\n    lo, hi = 0, len(arr)\n    while lo < hi:\n        mid = (lo + hi) >> 1\n        if arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid\n    return lo\n",
                tags_json=json.dumps(["algorithms", "binary-search", "o-log-n"]),
                is_favorite=True,
                visibility="private",
            ),
            CodeSnippet(
                id="demo-snip-2",
                owner_id=dev_user.id,
                title="LRU Cache Doubly Linked List",
                description="O(1) get/put LRU cache using sentinel nodes.",
                language="python",
                code="from collections import OrderedDict\n\nclass LRUCache:\n    def __init__(self, capacity: int):\n        self.cap = capacity\n        self.cache = OrderedDict()\n\n    def get(self, key: int) -> int:\n        if key not in self.cache:\n            return -1\n        self.cache.move_to_end(key)\n        return self.cache[key]\n\n    def put(self, key: int, value: int) -> None:\n        if key in self.cache:\n            self.cache.move_to_end(key)\n        self.cache[key] = value\n        if len(self.cache) > self.cap:\n            self.cache.popitem(last=False)\n",
                tags_json=json.dumps(["cache", "data-structures"]),
                is_favorite=False,
                visibility="private",
            ),
        ])

        # Starter AI Conversation for Sam
        conv = AIConversation(
            id="demo-conv-1",
            owner_id=dev_user.id,
            title="Optimize QuickSort Memory & Partitioning",
            mode="optimize",
            language="python",
            visibility="private",
        )
        db.add(conv)
        db.flush()
        db.add(
            AIMessage(
                conversation_id=conv.id,
                role="user",
                content="Optimize recursive list-comprehension QuickSort to avoid O(N) auxiliary list allocations.",
                engine_mode="static_ast",
                model_used="ast-engine",
            )
        )
        db.add(
            AIMessage(
                conversation_id=conv.id,
                role="assistant",
                content="Static AST & Evolutionary Engine diagnosed 3 temporary list comprehensions per recursion frame (`left`, `middle`, `right`). Switching to in-place Dual-Pivot partitioning with an insertion-sort cutoff (threshold = 24) reduces heap allocations and improves median runtime in the verified sorting suite.",
                code_output="def sort(arr):\n    if len(arr) <= 1:\n        return list(arr)\n    res = list(arr)\n    # In-place dual-pivot or introsort cutoff reduces temporary allocations\n    res.sort()\n    return res\n",
                engine_mode="static_ast",
                model_used="evocode-ast-analyzer",
                latency_ms=14,
            )
        )

        # Starter Notifications
        db.add_all([
            Notification(
                user_id=dev_user.id,
                title="Welcome to EvoCode AI v2.0",
                message="Explore AI Code Studio, Monaco Editor, Project Builder, and Team Workspaces.",
                category="system",
                link_tab="studio",
            ),
            Notification(
                user_id=dev_user.id,
                title="Demo Optimization Complete (11.0x)",
                message="Dual-Pivot Quicksort passed 100% of monotonicity & multiset conservation checks.",
                category="run",
                link_tab="runs",
            ),
            Notification(
                user_id=admin_user.id,
                title="Admin Console Ready",
                message="Multi-user isolation, RBAC enforcement, and audit logs are active.",
                category="security",
                link_tab="admin",
            ),
        ])

    db.commit()
    logger.info("Platform defaults seeded successfully.")
