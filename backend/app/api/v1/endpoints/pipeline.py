"""Pipeline topology, 3D workflow metadata, and candidate comparison endpoints."""
import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.app.core.security import ensure_resource_access, get_optional_user
from backend.app.db.session import get_db
from backend.app.models.optimization_run import CandidateModel, OptimizationRun
from backend.app.models.platform import User

router = APIRouter()

PIPELINE_TOPOLOGY = [
    {
        "id": "stage-ast",
        "order": 1,
        "name": "AST Source Ingestion",
        "category": "ingest",
        "position": [-18, 0, 0],
        "color": "#38bdf8",
        "description": "Deconstructs source code into abstract syntax tree nodes for semantic inspection.",
        "metrics": {"parser": "Python 3.12+ AST", "security": "Pre-Scan"},
    },
    {
        "id": "stage-sandbox",
        "order": 2,
        "name": "AST Security Sandbox Guard",
        "category": "security",
        "position": [-12, 4, 3],
        "color": "#34d399",
        "description": "Enforces zero-trust isolation: intercepts forbidden modules, eval/exec, and dunder tampering.",
        "metrics": {"policy": "Zero-Trust", "blocked_modules": 18, "status": "Enforced"},
    },
    {
        "id": "stage-mutator",
        "order": 3,
        "name": "Genetic Recombination & Mutator",
        "category": "evolution",
        "position": [-6, -2, -2],
        "color": "#818cf8",
        "description": "Applies AST transformations, threshold tuning, and algorithmic template synthesis.",
        "metrics": {"population": 8, "mutation_rate": 0.40, "crossover": "Dual-Parent AST"},
    },
    {
        "id": "stage-verifier",
        "order": 4,
        "name": "Differential Property Verifier",
        "category": "verify",
        "position": [0, 3, 2],
        "color": "#10b981",
        "description": "Rigorous property-based testing against mathematical invariants. Incorrect implementations are rejected immediately.",
        "metrics": {"monotonicity": "100%", "multiset_conservation": "Enforced"},
    },
    {
        "id": "stage-benchmark",
        "order": 5,
        "name": "Nanosecond Empirical Profiler",
        "category": "benchmark",
        "position": [6, -3, 0],
        "color": "#06b6d4",
        "description": "High-precision nanosecond latency measurement with warmup iterations and heap memory tracing.",
        "metrics": {"timer": "perf_counter_ns", "warmup_cycles": 3, "memory_tracer": "tracemalloc"},
    },
    {
        "id": "stage-pareto",
        "order": 6,
        "name": "Pareto Multi-Objective Selection",
        "category": "pareto",
        "position": [12, 3, -2],
        "color": "#f59e0b",
        "description": "Ranks valid candidates on the Pareto frontier balancing execution latency, peak memory, and asymptotic Big-O fit.",
        "metrics": {"objective": "Latency vs Memory", "elite_retention": 2},
    },
    {
        "id": "stage-deploy",
        "order": 7,
        "name": "Verified Algorithmic Artifact",
        "category": "deploy",
        "position": [18, 0, 0],
        "color": "#ec4899",
        "description": "Generates hardened production-ready algorithm candidate with mathematical verification certificate.",
        "metrics": {"export_formats": ["python", "cpp", "markdown"]},
    },
]


class CandidateCompareRequest(BaseModel):
    run_id: str
    candidate_id: str


@router.get("/pipeline/topology")
def get_pipeline_topology():
    """Returns the 3D pipeline stages and telemetry coordinates."""
    return {
        "version": "1.0.0",
        "mode": "3d_spatial_graph",
        "stages_count": len(PIPELINE_TOPOLOGY),
        "stages": PIPELINE_TOPOLOGY,
    }


@router.post("/pipeline/compare")
def compare_candidate_with_baseline(
    req: CandidateCompareRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Compares an evolved candidate with its run baseline."""
    user = current_user if isinstance(current_user, User) else None
    run = db.query(OptimizationRun).filter(OptimizationRun.id == req.run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Optimization run not found")
    if not ensure_resource_access(db, run.owner_id, run.workspace_id, run.visibility, user):
        raise HTTPException(status_code=403, detail="Access denied to this optimization run.")

    candidate = (
        db.query(CandidateModel).filter(CandidateModel.id == req.candidate_id).first()
    )
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    try:
        transformations = json.loads(candidate.transformations_json)
    except Exception:
        transformations = []

    return {
        "run_id": run.id,
        "algorithm_family": run.algorithm_family,
        "baseline": {
            "entrypoint": run.baseline_entrypoint,
            "source_code": run.baseline_code,
            "lines": len(run.baseline_code.splitlines()),
        },
        "candidate": {
            "id": candidate.id,
            "generation": candidate.generation,
            "entrypoint": candidate.entrypoint,
            "source_code": candidate.source_code,
            "source_hash": candidate.source_hash,
            "is_verified": candidate.is_verified,
            "verification_pass_rate": candidate.verification_pass_rate,
            "median_duration_ms": candidate.median_duration_ms,
            "peak_memory_kb": candidate.peak_memory_kb,
            "speedup_vs_baseline": candidate.speedup_vs_baseline,
            "fitness_score": candidate.fitness_score,
            "transformations": transformations,
        },
        "delta": {
            "speedup": candidate.speedup_vs_baseline or 1.0,
            "throughput_gain_pct": round(
                ((candidate.speedup_vs_baseline or 1.0) - 1.0) * 100, 2
            ),
            "memory_usage_kb": candidate.peak_memory_kb or 0.0,
        },
    }
