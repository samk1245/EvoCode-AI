"""Service layer managing the lifecycle of optimization runs."""
import asyncio
from datetime import datetime, timezone
import json
import logging
from typing import Optional
import uuid

from sqlalchemy.orm import Session
from backend.app.db.session import SessionLocal
from backend.app.models.optimization_run import CandidateModel, OptimizationRun
from backend.app.optimization.evolutionary import EvolutionaryOptimizer
from backend.app.optimization.models import OptimizationConfig
from backend.app.schemas.run import RunCreateRequest

logger = logging.getLogger(__name__)


def create_and_start_run(
    db: Session,
    request: RunCreateRequest,
    owner_id: Optional[str] = None,
) -> OptimizationRun:
    """Create a new run record and launch execution in a background task."""
    run_id = str(uuid.uuid4())
    config_dict = {
        "population_size": request.population_size,
        "max_generations": request.max_generations,
        "benchmark_size": request.benchmark_size,
        "timed_runs": request.timed_runs,
        "random_seed": request.random_seed,
    }

    visibility = request.visibility
    if not owner_id:
        visibility = "public_demo"
    elif request.workspace_id:
        visibility = "workspace"
    elif visibility == "public_demo":
        visibility = "private"

    run = OptimizationRun(
        id=run_id,
        title=request.title or f"{request.algorithm_family.title()} Optimization",
        algorithm_family=request.algorithm_family,
        status="PENDING",
        baseline_code=request.baseline_code,
        baseline_entrypoint=request.baseline_entrypoint,
        config_json=json.dumps(config_dict),
        owner_id=owner_id,
        workspace_id=request.workspace_id,
        visibility=visibility,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    # Launch execution asynchronously if event loop is running
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(run_optimization_background(run_id, request))
    except RuntimeError:
        # In synchronous context / test without running loop
        pass
    return run


async def run_optimization_background(run_id: str, request: RunCreateRequest):
    """Background task executing the evolutionary loop and persisting candidate results."""
    # Use dedicated DB session for background task
    db = SessionLocal()
    try:
        run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
        if not run:
            return

        run.status = "RUNNING"
        db.commit()

        config = OptimizationConfig(
            algorithm_family=request.algorithm_family,
            population_size=request.population_size,
            max_generations=request.max_generations,
            benchmark_size=request.benchmark_size,
            timed_runs=request.timed_runs,
            random_seed=request.random_seed,
        )

        optimizer = EvolutionaryOptimizer(config)

        # Run optimization (in thread pool to prevent blocking event loop)
        loop = asyncio.get_running_loop()
        reports = await loop.run_in_executor(
            None,
            lambda: optimizer.run_optimization(
                baseline_code=request.baseline_code,
                baseline_entrypoint=request.baseline_entrypoint,
            ),
        )

        # Persist all candidates
        best_cand_id = None
        best_speedup = 1.0

        for report in reports:
            for cand in report.candidates:
                cand_model = CandidateModel(
                    id=f"{run_id}_{cand.id}",
                    run_id=run_id,
                    generation=cand.generation,
                    entrypoint=cand.entrypoint,
                    source_code=cand.source_code,
                    source_hash=cand.source_hash,
                    is_verified=cand.is_verified,
                    verification_pass_rate=cand.verification_pass_rate,
                    verification_error=cand.verification_error,
                    median_duration_ms=cand.median_duration_ms,
                    peak_memory_kb=cand.peak_memory_kb,
                    speedup_vs_baseline=cand.speedup_vs_baseline,
                    fitness_score=cand.fitness_score,
                    transformations_json=json.dumps(cand.transformations_applied),
                )
                db.merge(cand_model)

                if cand.is_verified and cand.speedup_vs_baseline and cand.speedup_vs_baseline > best_speedup:
                    best_speedup = cand.speedup_vs_baseline
                    best_cand_id = cand_model.id

        db.refresh(run)
        if run.status == "CANCELLED":
            return

        run.status = "COMPLETED"
        run.completed_at = datetime.now(timezone.utc)
        run.best_candidate_id = best_cand_id
        run.best_speedup = best_speedup
        db.commit()

    except Exception as e:
        logger.exception(f"Run {run_id} failed: {e}")
        run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
        if run:
            run.status = "FAILED"
            run.error_message = str(e)
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()
