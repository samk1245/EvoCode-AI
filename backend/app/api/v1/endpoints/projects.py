"""AI Project Builder & Private/Workspace Code Snippet Library endpoints."""
from pathlib import PurePosixPath
import io
import json
import uuid
import zipfile
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.api.v1.endpoints.auth import log_audit
from backend.app.core.security import (
    ROLE_WEIGHT,
    ensure_resource_access,
    get_current_user,
    get_workspace_membership,
)
from backend.app.db.session import get_db
from backend.app.models.platform import (
    CodeSnippet,
    Notification,
    Project,
    User,
    WorkspaceActivity,
    WorkspaceMember,
)
from backend.app.schemas.platform import (
    ProjectGenerateRequest,
    ProjectUpdateRequest,
    SnippetCreateRequest,
    SnippetUpdateRequest,
)
from backend.app.services.project_analyzer import analyze_project_files, generate_project_documentation
from backend.app.services.project_builder import generate_project_scaffold

router = APIRouter()


def _serialize_project(p: Project) -> dict:
    return {
        "id": p.id,
        "owner_id": p.owner_id,
        "workspace_id": p.workspace_id,
        "name": p.name,
        "description": p.description,
        "language": p.language,
        "framework": p.framework,
        "tech_stack": json.loads(p.tech_stack_json or "[]"),
        "status": p.status,
        "completion_pct": p.completion_pct,
        "visibility": p.visibility,
        "file_tree": json.loads(p.file_tree_json or "[]"),
        "readme_md": p.readme_md,
        "schema_sql": p.schema_sql,
        "api_spec": json.loads(p.api_spec_json or "[]"),
        "milestones": json.loads(p.milestones_json or "[]"),
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat(),
    }


def _serialize_snippet(s: CodeSnippet) -> dict:
    return {
        "id": s.id,
        "owner_id": s.owner_id,
        "workspace_id": s.workspace_id,
        "title": s.title,
        "description": s.description,
        "language": s.language,
        "code": s.code,
        "tags": json.loads(s.tags_json or "[]"),
        "is_favorite": s.is_favorite,
        "visibility": s.visibility,
        "created_at": s.created_at.isoformat(),
        "updated_at": s.updated_at.isoformat(),
    }


@router.get("/projects")
def list_projects(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List projects owned by current user or shared in their workspaces."""
    ws_ids = [
        m.workspace_id
        for m in db.query(WorkspaceMember).filter(WorkspaceMember.user_id == current_user.id).all()
    ]
    q = db.query(Project).filter(
        or_(
            Project.owner_id == current_user.id,
            (Project.workspace_id.in_(ws_ids) & (Project.visibility == "workspace")) if ws_ids else False,
        )
    )
    total = q.count()
    rows = q.order_by(Project.updated_at.desc()).offset(offset).limit(limit).all()
    return {"total": total, "items": [_serialize_project(p) for p in rows]}


@router.post("/projects/generate", status_code=status.HTTP_201_CREATED)
def create_generated_project(
    req: ProjectGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a full multi-file project scaffold, README, API spec, and DB schema."""
    if req.workspace_id:
        member = get_workspace_membership(db, req.workspace_id, current_user.id)
        if not member or ROLE_WEIGHT.get(member.role, 0) < ROLE_WEIGHT["editor"]:
            raise HTTPException(status_code=403, detail="Insufficient workspace permissions.")

    scaffold = generate_project_scaffold(
        name=req.name,
        description=req.description,
        project_type=req.project_type,
        language=req.language,
        framework=req.framework,
        include_docker=req.include_docker,
        include_tests=req.include_tests,
    )

    proj = Project(
        id=str(uuid.uuid4()),
        owner_id=current_user.id,
        workspace_id=req.workspace_id,
        name=req.name.strip(),
        description=req.description.strip(),
        language=req.language,
        framework=req.framework,
        tech_stack_json=json.dumps(scaffold["tech_stack"]),
        status="scaffolding",
        completion_pct=50,
        visibility="workspace" if req.workspace_id else "private",
        file_tree_json=json.dumps(scaffold["file_tree"]),
        readme_md=scaffold["readme_md"],
        schema_sql=scaffold["schema_sql"],
        api_spec_json=json.dumps(scaffold["api_spec"]),
        milestones_json=json.dumps(scaffold["milestones"]),
    )
    db.add(proj)
    current_user.projects_count += 1

    if req.workspace_id:
        db.add(
            WorkspaceActivity(
                workspace_id=req.workspace_id,
                actor_id=current_user.id,
                action="project_scaffolded",
                detail=f"{current_user.username} scaffolded '{proj.name}' ({proj.language}/{proj.framework}).",
            )
        )

    db.add(
        Notification(
            user_id=current_user.id,
            title=f"Project Generated: {proj.name}",
            message=f"Scaffolded {len(scaffold['file_tree'])} starter files, SQL schema, and API docs.",
            category="system",
            link_tab="projects",
        )
    )
    log_audit(db, current_user.id, "project_generated", "project", proj.id)
    db.commit()
    db.refresh(proj)
    return _serialize_project(proj)


@router.get("/projects/{project_id}")
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    if not ensure_resource_access(db, proj.owner_id, proj.workspace_id, proj.visibility, current_user):
        raise HTTPException(status_code=403, detail="Access denied to this project.")
    return _serialize_project(proj)


@router.patch("/projects/{project_id}")
def update_project(
    project_id: str,
    req: ProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    if not ensure_resource_access(
        db, proj.owner_id, proj.workspace_id, proj.visibility, current_user, require_write=True
    ):
        raise HTTPException(status_code=403, detail="Not authorized to edit this project.")

    if req.name is not None:
        proj.name = req.name.strip()
    if req.description is not None:
        proj.description = req.description
    if req.status is not None:
        proj.status = req.status
    if req.completion_pct is not None:
        proj.completion_pct = req.completion_pct
    if req.file_tree is not None:
        proj.file_tree_json = json.dumps(req.file_tree)
    if req.readme_md is not None:
        proj.readme_md = req.readme_md
    if req.schema_sql is not None:
        proj.schema_sql = req.schema_sql
    if req.milestones is not None:
        proj.milestones_json = json.dumps(req.milestones)
        done = sum(1 for m in req.milestones if m.get("done"))
        if req.milestones:
            proj.completion_pct = int(round((done / len(req.milestones)) * 100))
            if proj.completion_pct == 100:
                proj.status = "completed"
    if req.visibility is not None and proj.owner_id == current_user.id:
        proj.visibility = req.visibility

    db.commit()
    db.refresh(proj)
    return _serialize_project(proj)


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    if proj.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the project owner can delete it.")
    db.delete(proj)
    db.commit()
    return {"status": "deleted"}


@router.get("/projects/{project_id}/export")
def export_project_zip(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Package all generated project files into a downloadable ZIP archive."""
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    if not ensure_resource_access(db, proj.owner_id, proj.workspace_id, proj.visibility, current_user):
        raise HTTPException(status_code=403, detail="Access denied.")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in json.loads(proj.file_tree_json or "[]"):
            raw_path = str(f.get("path", "file.txt")).replace("\\", "/")
            safe_parts = [p for p in PurePosixPath(raw_path).parts if p not in ("", ".", "..", "/")]
            if not safe_parts:
                continue
            zf.writestr("/".join(safe_parts), str(f.get("content", "")))
    buf.seek(0)
    filename = proj.name.lower().replace(" ", "_")
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}.zip"},
    )


@router.post("/projects/{project_id}/analyze")
def analyze_project_endpoint(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run multi-file static quality, security, and dependency architecture analysis on a project."""
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    if not ensure_resource_access(db, proj.owner_id, proj.workspace_id, proj.visibility, current_user):
        raise HTTPException(status_code=403, detail="Access denied.")

    file_tree = json.loads(proj.file_tree_json or "[]")
    result = analyze_project_files(proj.name, file_tree, schema_sql=proj.schema_sql or "")
    log_audit(db, current_user.id, "project_analyzed", "project", proj.id, details={"files": result["summary"]["files_count"]})
    db.commit()
    return result


@router.post("/projects/{project_id}/docs")
def generate_project_docs_endpoint(
    project_id: str,
    apply_to_readme: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate comprehensive project architecture & API documentation from live project analysis."""
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    if not ensure_resource_access(
        db, proj.owner_id, proj.workspace_id, proj.visibility, current_user, require_write=apply_to_readme
    ):
        raise HTTPException(status_code=403, detail="Access denied.")

    file_tree = json.loads(proj.file_tree_json or "[]")
    tech_stack = json.loads(proj.tech_stack_json or "[]")
    api_spec = json.loads(proj.api_spec_json or "[]")
    analysis = analyze_project_files(proj.name, file_tree, schema_sql=proj.schema_sql or "")
    docs_md = generate_project_documentation(proj.name, proj.description or "", tech_stack, analysis, api_spec)

    if apply_to_readme:
        proj.readme_md = docs_md
        db.commit()

    return {"markdown": docs_md, "applied_to_readme": apply_to_readme, "summary": analysis["summary"]}


# --- Code Snippet Library ---
@router.get("/snippets")
def list_snippets(
    q_text: str | None = None,
    language: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = [
        m.workspace_id
        for m in db.query(WorkspaceMember).filter(WorkspaceMember.user_id == current_user.id).all()
    ]
    q = db.query(CodeSnippet).filter(
        or_(
            CodeSnippet.owner_id == current_user.id,
            (CodeSnippet.workspace_id.in_(ws_ids) & (CodeSnippet.visibility == "workspace"))
            if ws_ids
            else False,
        )
    )
    if language:
        q = q.filter(CodeSnippet.language == language)
    if q_text:
        like = f"%{q_text}%"
        q = q.filter(or_(CodeSnippet.title.ilike(like), CodeSnippet.description.ilike(like)))

    total = q.count()
    items = q.order_by(CodeSnippet.is_favorite.desc(), CodeSnippet.updated_at.desc()).offset(offset).limit(limit).all()
    return {"total": total, "items": [_serialize_snippet(s) for s in items]}


@router.post("/snippets", status_code=201)
def create_snippet(
    req: SnippetCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.workspace_id:
        member = get_workspace_membership(db, req.workspace_id, current_user.id)
        if not member or ROLE_WEIGHT.get(member.role, 0) < ROLE_WEIGHT["editor"]:
            raise HTTPException(status_code=403, detail="Insufficient workspace permissions.")

    snip = CodeSnippet(
        id=str(uuid.uuid4()),
        owner_id=current_user.id,
        workspace_id=req.workspace_id,
        title=req.title.strip(),
        description=req.description.strip(),
        language=req.language.strip(),
        code=req.code,
        tags_json=json.dumps(req.tags),
        visibility="workspace" if req.workspace_id else req.visibility,
    )
    db.add(snip)
    log_audit(db, current_user.id, "snippet_saved", "snippet", snip.id)
    db.commit()
    db.refresh(snip)
    return _serialize_snippet(snip)


@router.patch("/snippets/{snippet_id}")
def update_snippet(
    snippet_id: str,
    req: SnippetUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    snip = db.query(CodeSnippet).filter(CodeSnippet.id == snippet_id).first()
    if not snip:
        raise HTTPException(status_code=404, detail="Snippet not found")
    if not ensure_resource_access(
        db, snip.owner_id, snip.workspace_id, snip.visibility, current_user, require_write=True
    ):
        raise HTTPException(status_code=403, detail="Not authorized to update this snippet.")

    if req.title is not None:
        snip.title = req.title.strip()
    if req.description is not None:
        snip.description = req.description
    if req.language is not None:
        snip.language = req.language
    if req.code is not None:
        snip.code = req.code
    if req.tags is not None:
        snip.tags_json = json.dumps(req.tags)
    if req.is_favorite is not None:
        snip.is_favorite = req.is_favorite

    db.commit()
    db.refresh(snip)
    return _serialize_snippet(snip)


@router.delete("/snippets/{snippet_id}")
def delete_snippet(
    snippet_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    snip = db.query(CodeSnippet).filter(CodeSnippet.id == snippet_id).first()
    if not snip:
        raise HTTPException(status_code=404, detail="Snippet not found")
    if snip.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the snippet owner can delete it.")
    db.delete(snip)
    db.commit()
    return {"status": "deleted"}
