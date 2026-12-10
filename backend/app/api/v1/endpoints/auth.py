"""Authentication, user profile, preferences, personal dashboard, and notifications."""
from datetime import datetime, timedelta, timezone
import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.app.db.session import get_db
from backend.app.models.optimization_run import OptimizationRun
from backend.app.models.platform import (
    AIConversation,
    AuditLog,
    CodeSnippet,
    Notification,
    Project,
    User,
    Workspace,
    WorkspaceInvite,
    WorkspaceMember,
)
from backend.app.schemas.platform import (
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdate,
    UserPublicResponse,
    UserRegisterRequest,
)

router = APIRouter()


def serialize_user(user: User) -> UserPublicResponse:
    return UserPublicResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        avatar_color=user.avatar_color or "from-cyan-500 to-indigo-500",
        bio=user.bio or "",
        preferences=user.get_preferences(),
        ai_requests_count=user.ai_requests_count,
        executions_count=user.executions_count,
        projects_count=user.projects_count,
        tokens_estimated=user.tokens_estimated,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


def log_audit(
    db: Session,
    user_id: str | None,
    action: str,
    resource_type: str = "system",
    resource_id: str | None = None,
    status_str: str = "success",
    details: dict | None = None,
    duration_ms: int = 0,
):
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        status=status_str,
        details_json=json.dumps(details or {}),
        duration_ms=duration_ms,
    )
    db.add(entry)


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(req: UserRegisterRequest, db: Session = Depends(get_db)):
    """Create a new isolated developer account and return an access token."""
    email_norm = req.email.strip().lower()
    username_norm = req.username.strip()

    existing = (
        db.query(User)
        .filter(or_(User.email == email_norm, User.username == username_norm))
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email or username already exists.",
        )

    user = User(
        id=str(uuid.uuid4()),
        email=email_norm,
        username=username_norm,
        full_name=req.full_name.strip(),
        hashed_password=hash_password(req.password),
        role="developer",  # Self-registration always assigns developer role
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to EvoCode AI",
            message="Your private developer workspace is ready. Start in AI Code Studio or Project Builder.",
            category="system",
            link_tab="studio",
        )
    )
    log_audit(db, user.id, "user_register", "user", user.id)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=serialize_user(user))


@router.post("/auth/login", response_model=TokenResponse)
def login_user(req: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticate by email or username and return a JWT access token."""
    identifier = req.email_or_username.strip()
    user = (
        db.query(User)
        .filter(or_(User.email == identifier.lower(), User.username == identifier))
        .first()
    )
    if not user or not verify_password(req.password, user.hashed_password):
        log_audit(
            db,
            user.id if user else None,
            "user_login_failed",
            "auth",
            details={"identifier": identifier},
            status_str="denied",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/username or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is currently suspended. Contact an administrator.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    log_audit(db, user.id, "user_login", "auth", user.id)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=serialize_user(user))


@router.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return current user profile along with badge counts."""
    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )
    pending_invites = (
        db.query(WorkspaceInvite)
        .filter(
            WorkspaceInvite.email == current_user.email,
            WorkspaceInvite.status == "pending",
        )
        .count()
    )
    return {
        "user": serialize_user(current_user),
        "unread_notifications": unread_notifications,
        "pending_invites": pending_invites,
    }


@router.patch("/auth/me", response_model=UserPublicResponse)
def update_profile(
    req: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update user profile details and workspace preferences."""
    if req.full_name is not None:
        current_user.full_name = req.full_name.strip()
    if req.bio is not None:
        current_user.bio = req.bio
    if req.avatar_color is not None:
        current_user.avatar_color = req.avatar_color
    if req.preferences is not None:
        merged = current_user.get_preferences()
        for k, v in req.preferences.model_dump(exclude_none=True).items():
            merged[k] = v
        current_user.preferences_json = json.dumps(merged)

    log_audit(db, current_user.id, "profile_updated", "user", current_user.id)
    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@router.get("/dashboard/summary")
def get_personal_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return personalized, strictly user-isolated dashboard metrics and recent items."""
    member_ws_ids = [
        m.workspace_id
        for m in db.query(WorkspaceMember)
        .filter(WorkspaceMember.user_id == current_user.id)
        .all()
    ]

    projects = (
        db.query(Project)
        .filter(
            or_(
                Project.owner_id == current_user.id,
                Project.workspace_id.in_(member_ws_ids) if member_ws_ids else False,
            )
        )
        .order_by(Project.updated_at.desc())
        .limit(6)
        .all()
    )

    conversations = (
        db.query(AIConversation)
        .filter(
            or_(
                AIConversation.owner_id == current_user.id,
                AIConversation.workspace_id.in_(member_ws_ids) if member_ws_ids else False,
            )
        )
        .order_by(AIConversation.updated_at.desc())
        .limit(6)
        .all()
    )

    snippets = (
        db.query(CodeSnippet)
        .filter(
            or_(
                CodeSnippet.owner_id == current_user.id,
                CodeSnippet.workspace_id.in_(member_ws_ids) if member_ws_ids else False,
            )
        )
        .order_by(CodeSnippet.updated_at.desc())
        .limit(6)
        .all()
    )

    accessible_runs = (
        db.query(OptimizationRun)
        .filter(
            or_(
                OptimizationRun.visibility == "public_demo",
                OptimizationRun.owner_id == current_user.id,
                OptimizationRun.workspace_id.in_(member_ws_ids) if member_ws_ids else False,
            )
        )
        .order_by(OptimizationRun.created_at.desc())
        .limit(8)
        .all()
    )

    # Coding activity over last 7 days from AuditLog
    today = datetime.now(timezone.utc).date()
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=6)
    recent_logs = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id, AuditLog.created_at >= seven_days_ago)
        .all()
    )
    activity_map = {(today - timedelta(days=i)).isoformat(): 0 for i in range(6, -1, -1)}
    for lg in recent_logs:
        if lg.created_at:
            day_key = lg.created_at.date().isoformat()
            if day_key in activity_map:
                activity_map[day_key] += 1

    activity_series = [{"date": k, "actions": v} for k, v in activity_map.items()]

    # Personalized recommendations based on actual user state
    recommendations = []
    if len(projects) == 0:
        recommendations.append({
            "id": "rec-first-project",
            "title": "Scaffold Your First Full-Stack Project",
            "description": "Use AI Project Builder to generate file structure, README, API routes, and SQL schema.",
            "action_tab": "projects",
            "cta": "Open Project Builder",
        })
    if current_user.ai_requests_count < 3:
        recommendations.append({
            "id": "rec-ai-studio",
            "title": "Run Security & Quality Review in AI Studio",
            "description": "Paste any Python snippet to get AST quality scoring, security checks, and automated pytest scaffolding.",
            "action_tab": "studio",
            "cta": "Launch AI Studio",
        })
    if len(snippets) == 0:
        recommendations.append({
            "id": "rec-snippets",
            "title": "Build Your Reusable Snippet Library",
            "description": "Save verified algorithms and utilities for one-click reuse across sessions.",
            "action_tab": "devtools",
            "cta": "Open Snippet Vault",
        })
    recommendations.append({
        "id": "rec-evo-lab",
        "title": "Evolve & Benchmark Sorting or Graph Algorithms",
        "description": "Measure real nanosecond latency and Big-O R² fits in the Empirical Benchmark Explorer.",
        "action_tab": "lab",
        "cta": "Open Algorithm Lab",
    })

    provider, api_key, model, _ = settings.resolve_ai_credentials()
    ai_connected = provider == "ollama" or (provider != "deterministic" and bool(api_key))

    return {
        "stats": {
            "projects_total": len(projects),
            "conversations_total": len(conversations),
            "snippets_total": len(snippets),
            "ai_requests_count": current_user.ai_requests_count,
            "executions_count": current_user.executions_count,
            "tokens_estimated": current_user.tokens_estimated,
            "workspaces_count": len(member_ws_ids),
            "ai_provider": provider,
            "ai_model": model or "static-ast-engine",
            "ai_connected": ai_connected,
        },
        "recent_projects": [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "language": p.language,
                "framework": p.framework,
                "status": p.status,
                "completion_pct": p.completion_pct,
                "visibility": p.visibility,
                "updated_at": p.updated_at.isoformat(),
            }
            for p in projects
        ],
        "recent_conversations": [
            {
                "id": c.id,
                "title": c.title,
                "mode": c.mode,
                "language": c.language,
                "updated_at": c.updated_at.isoformat(),
                "message_count": len(c.messages),
            }
            for c in conversations
        ],
        "recent_snippets": [
            {
                "id": s.id,
                "title": s.title,
                "language": s.language,
                "is_favorite": s.is_favorite,
                "updated_at": s.updated_at.isoformat(),
            }
            for s in snippets
        ],
        "activity_series": activity_series,
        "recommendations": recommendations[:3],
        "accessible_runs_count": len(accessible_runs),
    }


@router.get("/notifications")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "is_read": n.is_read,
            "link_tab": n.link_tab,
            "created_at": n.created_at.isoformat(),
        }
        for n in items
    ]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notif_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"status": "ok"}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id, Notification.is_read.is_(False)
    ).update({"is_read": True})
    db.commit()
    return {"status": "ok"}
