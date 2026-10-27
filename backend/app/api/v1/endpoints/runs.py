"""Endpoints for managing and querying optimization runs."""
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.models.optimization_run import CandidateModel, OptimizationRun
from backend.app.schemas.run import CandidateResponse, OptimizationRunResponse, RunCreateRequest
from backend.app.services.run_service import create_and_start_run

router = APIRouter()


@router.post("/runs", response_model=OptimizationRunResponse)
def launch_run(request: RunCreateRequest, db: Session = Depends(get_db)):
    """Launch a new optimization run."""
    run = create_and_start_run(db, request)
    return format_run_response(run)


@router.get("/runs", response_model=List[OptimizationRunResponse])
def list_runs(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    family: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List past and current optimization runs."""
    query = db.query(OptimizationRun)
    if family:
        query = query.filter(OptimizationRun.algorithm_family == family)
    if status:
        query = query.filter(OptimizationRun.status == status)

    runs = query.order_by(OptimizationRun.created_at.desc()).offset(offset).limit(limit).all()
    return [format_run_response(r) for r in runs]


@router.get("/runs/{run_id}", response_model=OptimizationRunResponse)
def get_run(run_id: str, db: Session = Depends(get_db)):
    """Retrieve full details of an optimization run including all generated candidates."""
    run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Optimization run not found")
    return format_run_response(run)


@router.post("/runs/{run_id}/cancel")
def cancel_run(run_id: str, db: Session = Depends(get_db)):
    """Cancel an active optimization run."""
    run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Optimization run not found")
    if run.status in ["PENDING", "RUNNING"]:
        run.status = "CANCELLED"
        db.commit()
    return {"status": run.status, "id": run.id}


def format_run_response(run: OptimizationRun) -> OptimizationRunResponse:
    candidates_list: List[CandidateResponse] = []
    for c in run.candidates:
        try:
            trans = json.loads(c.transformations_json)
        except Exception:
            trans = []
        candidates_list.append(
            CandidateResponse(
                id=c.id,
                generation=c.generation,
                entrypoint=c.entrypoint,
                source_code=c.source_code,
                source_hash=c.source_hash,
                is_verified=c.is_verified,
                verification_pass_rate=c.verification_pass_rate,
                verification_error=c.verification_error,
                median_duration_ms=c.median_duration_ms,
                peak_memory_kb=c.peak_memory_kb,
                speedup_vs_baseline=c.speedup_vs_baseline,
                fitness_score=c.fitness_score,
                transformations=trans,
            )
        )

    # Sort candidates by fitness score descending
    candidates_list.sort(key=lambda x: x.fitness_score, reverse=True)

    return OptimizationRunResponse(
        id=run.id,
        title=run.title,
        algorithm_family=run.algorithm_family,
        status=run.status,
        baseline_code=run.baseline_code,
        baseline_entrypoint=run.baseline_entrypoint,
        created_at=run.created_at,
        completed_at=run.completed_at,
        best_candidate_id=run.best_candidate_id,
        best_speedup=run.best_speedup,
        error_message=run.error_message,
        candidates=candidates_list,
    )
