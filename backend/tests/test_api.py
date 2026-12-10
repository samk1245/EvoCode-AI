"""API endpoint unit and integration tests (isolated temporary test database)."""
import tempfile
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.api.v1.endpoints.health import health_check
from backend.app.api.v1.endpoints.algorithms import list_algorithms, get_algorithm
from backend.app.api.v1.endpoints.benchmarks import run_scaling_benchmark
from backend.app.api.v1.endpoints.pipeline import (
    get_pipeline_topology,
    compare_candidate_with_baseline,
    CandidateCompareRequest,
)
from backend.app.api.v1.endpoints.runs import list_runs, launch_run, get_run
from backend.app.db.seed import seed_demo_runs
from backend.app.db.session import init_db
from backend.app.schemas.run import BenchmarkRequest, RunCreateRequest

_TEST_DB_PATH = Path(tempfile.gettempdir()) / "evocode_test_api_isolated.db"
if _TEST_DB_PATH.exists():
    _TEST_DB_PATH.unlink()

_test_engine = create_engine(f"sqlite:///{_TEST_DB_PATH}", connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_test_engine)
init_db(_test_engine)


def test_health_endpoint():
    res = health_check()
    assert res["status"] == "healthy"
    assert "version" in res
    assert "timestamp" in res


def test_algorithm_catalog():
    catalog = list_algorithms()
    assert len(catalog) >= 3
    families = [item["family"] for item in catalog]
    assert "sorting" in families
    assert "graphs" in families
    assert "scheduling" in families

    sort_info = get_algorithm("sorting")
    assert sort_info["family"] == "sorting"
    assert "baseline_code" in sort_info


def test_scaling_benchmark_endpoint():
    req = BenchmarkRequest(
        algorithm_family="sorting",
        entrypoint="sort",
        source_code="""
def sort(arr):
    return sorted(arr)
""",
        sizes=[50, 100, 200],
    )
    res = run_scaling_benchmark(req)
    assert len(res.data_points) == 3
    assert res.complexity.best_fit != ""
    assert res.algorithm_family == "sorting"


def test_create_and_query_run():
    db = TestSessionLocal()
    try:
        req = RunCreateRequest(
            title="Direct Test Sorting Run",
            algorithm_family="sorting",
            baseline_code="""
def sort(arr):
    return sorted(arr)
""",
            baseline_entrypoint="sort",
            population_size=2,
            max_generations=1,
            benchmark_size=50,
            timed_runs=2,
            random_seed=42,
        )
        created = launch_run(req, db=db)
        assert created.title == "Direct Test Sorting Run"
        assert created.algorithm_family == "sorting"

        fetched = get_run(created.id, db=db)
        assert fetched.id == created.id

        runs = list_runs(limit=5, offset=0, db=db)
        assert any(r.id == created.id for r in runs)
    finally:
        db.close()


def test_pipeline_topology_endpoint():
    res = get_pipeline_topology()
    assert res["mode"] == "3d_spatial_graph"
    assert res["stages_count"] == 7
    stages = res["stages"]
    assert any(s["category"] == "security" for s in stages)
    assert any(s["category"] == "benchmark" for s in stages)


def test_demo_seed_and_compare():
    db = TestSessionLocal()
    try:
        seed_demo_runs(db)
        runs = list_runs(limit=10, offset=0, db=db)
        assert len(runs) >= 2

        sorting_run = next((r for r in runs if "demo-run-sorting" in r.id), None)
        assert sorting_run is not None
        assert len(sorting_run.candidates) > 0

        cand = sorting_run.candidates[0]
        req = CandidateCompareRequest(run_id=sorting_run.id, candidate_id=cand.id)
        comp = compare_candidate_with_baseline(req, db=db)
        assert comp["run_id"] == sorting_run.id
        assert "delta" in comp
        assert comp["delta"]["speedup"] > 1.0
    finally:
        db.close()
