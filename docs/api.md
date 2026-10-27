# EvoCode AI API Reference

The platform provides a versioned REST API mounted under `/api/v1`.

## Endpoints

### 1. Health Check
- **`GET /api/v1/health`**
- Returns service status, version, and server timestamp.

### 2. Algorithm Catalog
- **`GET /api/v1/algorithms`**
- Returns the library of supported algorithm families, theoretical bounds, and starter baselines.
- **`GET /api/v1/algorithms/{family}`**
- Returns details for a specific algorithm family (`sorting`, `graphs`, `scheduling`).

### 3. Optimization Runs
- **`POST /api/v1/runs`**
  - Submits a new optimization run.
  - Body:
    ```json
    {
      "title": "Dual Pivot Search",
      "algorithm_family": "sorting",
      "baseline_code": "def sort(arr): ...",
      "baseline_entrypoint": "sort",
      "population_size": 4,
      "max_generations": 3,
      "benchmark_size": 1000,
      "timed_runs": 5,
      "random_seed": 42
    }
    ```
- **`GET /api/v1/runs`**
  - List previous runs with status filters and pagination.
- **`GET /api/v1/runs/{id}`**
  - Returns full run details with all generated candidates, latency measurements, and verification certificates.
- **`POST /api/v1/runs/{id}/cancel`**
  - Cancels an active in-flight run.

### 4. Benchmarking
- **`POST /api/v1/benchmarks/scaling`**
  - Executes a multi-scale benchmark ($N = 100, 500, 1000, 2500, 5000$) on arbitrary source code and computes empirical Big-O regression curves.

### 5. Audit Reports
- **`GET /api/v1/reports/{id}/export?format=markdown`**
  - Exports a Markdown audit certificate containing verification results and speedup summaries.
