"""Role-gated Administrator dashboard, user management, and audit telemetry endpoints."""
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.v1.endpoints.auth import log_audit, serialize_user
from backend.app.core.config import settings
from backend.app.core.security import require_admin
from backend.app.db.session import get_db
from backend.app.models.optimization_run import OptimizationRun
from backend.app.models.platform import (
    AIConversation,
    AuditLog,
    CodeSnippet,
    Project,
    User,
    Workspace,
)
from backend.app.schemas.platform import AdminUserUpdateRequest

router = APIRouter()


@router.get("/admin/overview")
def get_admin_overview(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return platform-wide metrics, user breakdown, and AI provider connectivity status."""
    provider, api_key, model, base_url = settings.resolve_ai_credentials()
    ai_ready = provider == "ollama" or (provider != "deterministic" and bool(api_key))

    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active.is_(True)).count()
    total_runs = db.query(OptimizationRun).count()
    total_projects = db.query(Project).count()
    total_snippets = db.query(CodeSnippet).count()
    total_conversations = db.query(AIConversation).count()
    total_workspaces = db.query(Workspace).count()
    error_logs_count = db.query(AuditLog).filter(AuditLog.status != "success").count()

    users = db.query(User).order_by(User.created_at.desc()).all()
    total_ai_requests = sum(u.ai_requests_count for u in users)
    total_executions = sum(u.executions_count for u in users)

    return {
        "metrics": {
            "total_users": total_users,
            "active_users": active_users,
            "total_runs": total_runs,
            "total_projects": total_projects,
            "total_snippets": total_snippets,
            "total_conversations": total_conversations,
            "total_workspaces": total_workspaces,
            "total_ai_requests": total_ai_requests,
            "total_executions": total_executions,
            "error_events": error_logs_count,
        },
        "ai_configuration": {
            "provider": provider,
            "model": model or "static-ast-engine",
            "base_url": base_url or "local",
            "api_key_configured": bool(api_key),
            "live_llm_ready": ai_ready,
        },
        "requested_by": admin_user.username,
    }


@router.get("/admin/users")
def list_all_users(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all platform user accounts with usage stats."""
    total = db.query(User).count()
    users = db.query(User).order_by(User.created_at.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [serialize_user(u) for u in users],
    }


@router.patch("/admin/users/{user_id}")
def admin_update_user(
    user_id: str,
    req: AdminUserUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update user role or active status."""
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if target.id == admin_user.id and req.is_active is False:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate themselves.")
    if target.id == admin_user.id and req.role and req.role != "admin":
        raise HTTPException(status_code=400, detail="Administrators cannot demote themselves.")

    if req.role is not None:
        target.role = req.role
    if req.is_active is not None:
        target.is_active = req.is_active

    log_audit(
        db,
        admin_user.id,
        "admin_user_updated",
        "user",
        target.id,
        details={"role": target.role, "is_active": target.is_active},
    )
    db.commit()
    db.refresh(target)
    return serialize_user(target)


@router.get("/admin/audit-logs")
def list_audit_logs(
    limit: int = Query(40, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status_filter: str | None = None,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Retrieve recent audit & error monitoring events."""
    q = db.query(AuditLog)
    if status_filter:
        q = q.filter(AuditLog.status == status_filter)
    total = q.count()
    logs = q.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "id": lg.id,
                "user_id": lg.user_id,
                "action": lg.action,
                "resource_type": lg.resource_type,
                "resource_id": lg.resource_id,
                "status": lg.status,
                "details": json.loads(lg.details_json or "{}"),
                "duration_ms": lg.duration_ms,
                "created_at": lg.created_at.isoformat(),
            }
            for lg in logs
        ],
    }
