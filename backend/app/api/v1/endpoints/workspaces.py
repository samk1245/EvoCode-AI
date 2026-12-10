"""Team workspace endpoints: shared projects, invitations, RBAC permissions, and activity feed."""
import json
import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.v1.endpoints.auth import log_audit
from backend.app.core.security import ROLE_WEIGHT, get_current_user, get_workspace_membership
from backend.app.db.session import get_db
from backend.app.models.optimization_run import OptimizationRun
from backend.app.models.platform import (
    AIConversation,
    Notification,
    Project,
    User,
    Workspace,
    WorkspaceActivity,
    WorkspaceInvite,
    WorkspaceMember,
)
from backend.app.schemas.platform import WorkspaceCreateRequest, WorkspaceInviteRequest

router = APIRouter()


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "workspace"
    return f"{base}-{uuid.uuid4().hex[:6]}"


@router.get("/workspaces")
def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List workspaces the user belongs to, plus pending invitations addressed to user's email."""
    memberships = (
        db.query(WorkspaceMember).filter(WorkspaceMember.user_id == current_user.id).all()
    )
    workspaces_out = []
    for m in memberships:
        ws = m.workspace
        if not ws:
            continue
        workspaces_out.append({
            "id": ws.id,
            "name": ws.name,
            "slug": ws.slug,
            "description": ws.description,
            "my_role": m.role,
            "member_count": len(ws.members),
            "created_at": ws.created_at.isoformat(),
        })

    pending_invites = (
        db.query(WorkspaceInvite)
        .filter(
            WorkspaceInvite.email == current_user.email,
            WorkspaceInvite.status == "pending",
        )
        .order_by(WorkspaceInvite.created_at.desc())
        .all()
    )

    return {
        "workspaces": workspaces_out,
        "pending_invites": [
            {
                "id": inv.id,
                "workspace_id": inv.workspace_id,
                "workspace_name": inv.workspace.name if inv.workspace else "Workspace",
                "role": inv.role,
                "invited_by": inv.invited_by.username if inv.invited_by else "member",
                "created_at": inv.created_at.isoformat(),
            }
            for inv in pending_invites
        ],
    }


@router.post("/workspaces", status_code=status.HTTP_201_CREATED)
def create_workspace(
    req: WorkspaceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new team workspace owned by the current user."""
    ws = Workspace(
        id=str(uuid.uuid4()),
        name=req.name.strip(),
        slug=_slugify(req.name),
        description=req.description.strip(),
        owner_id=current_user.id,
    )
    db.add(ws)
    db.flush()

    db.add(WorkspaceMember(workspace_id=ws.id, user_id=current_user.id, role="owner"))
    db.add(
        WorkspaceActivity(
            workspace_id=ws.id,
            actor_id=current_user.id,
            action="workspace_created",
            detail=f"{current_user.username} created workspace '{ws.name}'.",
        )
    )
    log_audit(db, current_user.id, "workspace_created", "workspace", ws.id)
    db.commit()
    db.refresh(ws)

    return {
        "id": ws.id,
        "name": ws.name,
        "slug": ws.slug,
        "description": ws.description,
        "my_role": "owner",
        "member_count": 1,
        "created_at": ws.created_at.isoformat(),
    }


@router.get("/workspaces/{workspace_id}")
def get_workspace_detail(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return full team workspace state (strictly verified member access only)."""
    membership = get_workspace_membership(db, workspace_id, current_user.id)
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this workspace.",
        )

    ws = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")

    shared_projects = (
        db.query(Project)
        .filter(Project.workspace_id == workspace_id, Project.visibility == "workspace")
        .order_by(Project.updated_at.desc())
        .all()
    )
    shared_conversations = (
        db.query(AIConversation)
        .filter(
            AIConversation.workspace_id == workspace_id,
            AIConversation.visibility == "workspace",
        )
        .order_by(AIConversation.updated_at.desc())
        .all()
    )
    shared_runs = (
        db.query(OptimizationRun)
        .filter(
            OptimizationRun.workspace_id == workspace_id,
            OptimizationRun.visibility == "workspace",
        )
        .order_by(OptimizationRun.created_at.desc())
        .all()
    )
    activities = (
        db.query(WorkspaceActivity)
        .filter(WorkspaceActivity.workspace_id == workspace_id)
        .order_by(WorkspaceActivity.created_at.desc())
        .limit(25)
        .all()
    )

    return {
        "id": ws.id,
        "name": ws.name,
        "slug": ws.slug,
        "description": ws.description,
        "my_role": membership.role,
        "members": [
            {
                "user_id": m.user_id,
                "username": m.user.username if m.user else "user",
                "full_name": m.user.full_name if m.user else "",
                "email": m.user.email if m.user else "",
                "role": m.role,
                "avatar_color": m.user.avatar_color if m.user else "from-cyan-500 to-indigo-500",
                "joined_at": m.joined_at.isoformat(),
            }
            for m in ws.members
        ],
        "invites": [
            {
                "id": inv.id,
                "email": inv.email,
                "role": inv.role,
                "status": inv.status,
                "created_at": inv.created_at.isoformat(),
            }
            for inv in ws.invites
            if inv.status == "pending"
        ],
        "shared_projects": [
            {
                "id": p.id,
                "name": p.name,
                "language": p.language,
                "framework": p.framework,
                "status": p.status,
                "completion_pct": p.completion_pct,
                "owner_id": p.owner_id,
            }
            for p in shared_projects
        ],
        "shared_conversations": [
            {
                "id": c.id,
                "title": c.title,
                "mode": c.mode,
                "language": c.language,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in shared_conversations
        ],
        "shared_runs": [
            {
                "id": r.id,
                "title": r.title,
                "algorithm_family": r.algorithm_family,
                "status": r.status,
                "best_speedup": r.best_speedup,
            }
            for r in shared_runs
        ],
        "activities": [
            {
                "id": act.id,
                "actor": act.actor.username if act.actor else "member",
                "action": act.action,
                "detail": act.detail,
                "created_at": act.created_at.isoformat(),
            }
            for act in activities
        ],
    }


@router.post("/workspaces/{workspace_id}/invite")
def invite_workspace_member(
    workspace_id: str,
    req: WorkspaceInviteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Invite another user by email to collaborate in a workspace."""
    membership = get_workspace_membership(db, workspace_id, current_user.id)
    if not membership or ROLE_WEIGHT.get(membership.role, 0) < ROLE_WEIGHT["editor"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only workspace owners or editors can send invitations.",
        )

    ws = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")

    target_email = req.email.strip().lower()
    existing_user = db.query(User).filter(User.email == target_email).first()
    if existing_user and get_workspace_membership(db, workspace_id, existing_user.id):
        raise HTTPException(status_code=409, detail="User is already a workspace member.")

    existing_invite = (
        db.query(WorkspaceInvite)
        .filter(
            WorkspaceInvite.workspace_id == workspace_id,
            WorkspaceInvite.email == target_email,
            WorkspaceInvite.status == "pending",
        )
        .first()
    )
    if existing_invite:
        raise HTTPException(status_code=409, detail="An active invitation already exists for this email.")

    inv = WorkspaceInvite(
        id=str(uuid.uuid4()),
        workspace_id=workspace_id,
        email=target_email,
        role=req.role,
        invited_by_id=current_user.id,
        status="pending",
    )
    db.add(inv)
    db.add(
        WorkspaceActivity(
            workspace_id=workspace_id,
            actor_id=current_user.id,
            action="member_invited",
            detail=f"{current_user.username} invited {target_email} as {req.role}.",
        )
    )
    if existing_user:
        db.add(
            Notification(
                user_id=existing_user.id,
                title=f"Workspace Invitation: {ws.name}",
                message=f"{current_user.username} invited you to collaborate as {req.role}.",
                category="workspace",
                link_tab="workspaces",
            )
        )
    log_audit(db, current_user.id, "workspace_invite_sent", "workspace", workspace_id)
    db.commit()
    return {"id": inv.id, "email": inv.email, "role": inv.role, "status": inv.status}


@router.post("/workspaces/invites/{invite_id}/respond")
def respond_to_invite(
    invite_id: str,
    accept: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Accept or decline a pending workspace invitation addressed to current user."""
    inv = db.query(WorkspaceInvite).filter(WorkspaceInvite.id == invite_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invitation not found")
    if inv.email != current_user.email:
        raise HTTPException(status_code=403, detail="This invitation belongs to another user.")
    if inv.status != "pending":
        raise HTTPException(status_code=400, detail="Invitation has already been processed.")

    if accept:
        inv.status = "accepted"
        if not get_workspace_membership(db, inv.workspace_id, current_user.id):
            db.add(
                WorkspaceMember(
                    workspace_id=inv.workspace_id,
                    user_id=current_user.id,
                    role=inv.role,
                )
            )
        db.add(
            WorkspaceActivity(
                workspace_id=inv.workspace_id,
                actor_id=current_user.id,
                action="member_joined",
                detail=f"{current_user.username} joined the workspace ({inv.role}).",
            )
        )
    else:
        inv.status = "declined"

    db.commit()
    return {"status": inv.status, "workspace_id": inv.workspace_id}


@router.delete("/workspaces/{workspace_id}/members/{member_user_id}")
def remove_workspace_member(
    workspace_id: str,
    member_user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow workspace owner to remove a member."""
    caller = get_workspace_membership(db, workspace_id, current_user.id)
    if not caller or caller.role != "owner":
        raise HTTPException(status_code=403, detail="Only workspace owners can remove members.")
    if member_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Workspace owner cannot remove themselves.")

    target = get_workspace_membership(db, workspace_id, member_user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Member not found")
    db.delete(target)
    db.commit()
    return {"status": "removed"}
