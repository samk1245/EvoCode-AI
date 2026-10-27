"""API endpoint unit and integration tests (direct function invocation)."""
from backend.app.api.v1.endpoints.health import health_check
from backend.app.api.v1.endpoints.algorithms import list_algorithms, get_algorithm
from backend.app.api.v1.endpoints.benchmarks import run_scaling_benchmark
from backend.app.api.v1.endpoints.runs import list_runs, launch_run, get_run
from backend.app.db.session import SessionLocal, init_db
from backend.app.schemas.run import BenchmarkRequest, RunCreateRequest

# Ensure tables are initialized for testing
init_db()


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
    db = SessionLocal()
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
