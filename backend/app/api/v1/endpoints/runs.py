"""Endpoints for managing and querying optimization runs with strict multi-user isolation."""
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.core.security import (
    ROLE_WEIGHT,
    ensure_resource_access,
    get_optional_user,
    get_workspace_membership,
)
from backend.app.db.session import get_db
from backend.app.models.optimization_run import OptimizationRun
from backend.app.models.platform import User, WorkspaceMember
from backend.app.schemas.run import CandidateResponse, OptimizationRunResponse, RunCreateRequest
from backend.app.services.run_service import create_and_start_run

router = APIRouter()


def _resolve_opt_user(current_user: Optional[User]) -> Optional[User]:
    return current_user if isinstance(current_user, User) else None


@router.post("/runs", response_model=OptimizationRunResponse)
def launch_run(
    request: RunCreateRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Launch a new optimization run scoped to the authenticated user or workspace."""
    user = _resolve_opt_user(current_user)
    if request.workspace_id:
        if not user:
            raise HTTPException(status_code=401, detail="Authentication required for workspace runs.")
        member = get_workspace_membership(db, request.workspace_id, user.id)
        if not member or ROLE_WEIGHT.get(member.role, 0) < ROLE_WEIGHT["editor"]:
            raise HTTPException(status_code=403, detail="Insufficient workspace permissions.")

    run = create_and_start_run(db, request, owner_id=user.id if user else None)
    if user:
        user.executions_count += 1
        db.commit()
    return format_run_response(run)


@router.get("/runs", response_model=List[OptimizationRunResponse])
def list_runs(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    family: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """List demo runs plus authenticated user's own and shared workspace optimization runs."""
    user = _resolve_opt_user(current_user)
    query = db.query(OptimizationRun)

    if user:
        ws_ids = [
            m.workspace_id
            for m in db.query(WorkspaceMember).filter(WorkspaceMember.user_id == user.id).all()
        ]
        query = query.filter(
            or_(
                OptimizationRun.visibility == "public_demo",
                OptimizationRun.owner_id == user.id,
                OptimizationRun.workspace_id.in_(ws_ids) if ws_ids else False,
            )
        )
    else:
        query = query.filter(OptimizationRun.visibility == "public_demo")

    if family:
        query = query.filter(OptimizationRun.algorithm_family == family)
    if status:
        query = query.filter(OptimizationRun.status == status)

    runs = query.order_by(OptimizationRun.created_at.desc()).offset(offset).limit(limit).all()
    return [format_run_response(r) for r in runs]


@router.get("/runs/{run_id}", response_model=OptimizationRunResponse)
def get_run(
    run_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Retrieve full details of an optimization run with access isolation."""
    user = _resolve_opt_user(current_user)
    run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Optimization run not found")
    if not ensure_resource_access(db, run.owner_id, run.workspace_id, run.visibility, user):
        raise HTTPException(status_code=403, detail="Access denied to this optimization run.")
    return format_run_response(run)


@router.post("/runs/{run_id}/cancel")
def cancel_run(
    run_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Cancel an active optimization run."""
    user = _resolve_opt_user(current_user)
    run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Optimization run not found")
    if not ensure_resource_access(
        db, run.owner_id, run.workspace_id, run.visibility, user, require_write=True
    ):
        raise HTTPException(status_code=403, detail="Not authorized to cancel this run.")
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

    candidates_list.sort(key=lambda x: x.fitness_score, reverse=True)

    return OptimizationRunResponse(
        id=run.id,
        title=run.title,
        algorithm_family=run.algorithm_family,
        status=run.status,
        baseline_code=run.baseline_code,
        baseline_entrypoint=run.baseline_entrypoint,
        owner_id=run.owner_id,
        workspace_id=run.workspace_id,
        visibility=run.visibility or "public_demo",
        created_at=run.created_at,
        completed_at=run.completed_at,
        best_candidate_id=run.best_candidate_id,
        best_speedup=run.best_speedup,
        error_message=run.error_message,
        candidates=candidates_list,
    )
