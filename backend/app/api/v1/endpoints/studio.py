"""AI Code Studio, Prompt Workspace, Conversations, Version Diffs, Templates, and Subprocess Sandbox endpoints."""
import difflib
import json
import time
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.api.v1.endpoints.auth import log_audit
from backend.app.core.config import settings
from backend.app.core.security import (
    ROLE_WEIGHT,
    ensure_resource_access,
    get_current_user,
    get_workspace_membership,
)
from backend.app.db.session import get_db
from backend.app.models.platform import (
    AIConversation,
    AIMessage,
    CodeRevision,
    Project,
    PromptTemplate,
    User,
    WorkspaceMember,
)
from backend.app.sandbox.subprocess_runner import SubprocessSandboxRunner
from backend.app.schemas.platform import (
    AIStudioRequest,
    CodeDiffRequest,
    CodeFormatRequest,
    CodeRevisionCreateRequest,
    PromptTemplateCreate,
    SandboxExecuteRequest,
)
from backend.app.services.ai_service import (
    _build_system_and_user_prompts,
    _extract_primary_code_block,
    execute_studio_request,
    generate_follow_up_questions,
    get_ai_engine_status,
    stream_live_llm,
    validate_generated_code,
)
from backend.app.services.static_analyzer import analyze_code_any_language, format_code_deterministic

router = APIRouter()


@router.get("/ai/status")
def ai_status():
    """Return honest AI provider availability and supported capabilities."""
    return get_ai_engine_status()


def _load_studio_context(
    db: Session,
    req: AIStudioRequest,
    current_user: User,
) -> tuple[AIConversation, List[Dict[str, str]], Optional[List[Dict[str, str]]]]:
    """Validate workspace/conversation/project permissions and return (conversation, history, project_files)."""
    if req.workspace_id:
        member = get_workspace_membership(db, req.workspace_id, current_user.id)
        if not member or ROLE_WEIGHT.get(member.role, 0) < ROLE_WEIGHT["editor"]:
            raise HTTPException(status_code=403, detail="Insufficient workspace permissions.")

    history: List[Dict[str, str]] = []
    conv = None
    if req.conversation_id:
        conv = db.query(AIConversation).filter(AIConversation.id == req.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        if not ensure_resource_access(
            db, conv.owner_id, conv.workspace_id, conv.visibility, current_user, require_write=True
        ):
            raise HTTPException(status_code=403, detail="Access denied to this conversation.")
        prior_msgs = sorted(conv.messages, key=lambda m: m.created_at)
        history = [{"role": m.role, "content": m.content} for m in prior_msgs if m.role in ("user", "assistant")]
    else:
        conv = AIConversation(
            id=str(uuid.uuid4()),
            owner_id=current_user.id,
            workspace_id=req.workspace_id,
            project_id=req.project_id,
            title=f"{req.mode.title()}: {req.prompt.strip()[:60]}",
            mode=req.mode,
            language=req.language,
            visibility="workspace" if req.workspace_id else "private",
        )
        db.add(conv)
        db.flush()

    project_files = req.project_files
    if not project_files and req.project_id:
        proj = db.query(Project).filter(Project.id == req.project_id).first()
        if not proj:
            raise HTTPException(status_code=404, detail="Attached project not found")
        if not ensure_resource_access(db, proj.owner_id, proj.workspace_id, proj.visibility, current_user):
            raise HTTPException(status_code=403, detail="Access denied to attached project.")
        try:
            project_files = json.loads(proj.file_tree_json or "[]")
        except Exception:
            project_files = []

    return conv, history, project_files


@router.post("/ai/studio")
async def run_ai_studio(
    req: AIStudioRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Execute an AI Code Studio task with conversation memory and persist history scoped to current user."""
    conv, history, project_files = _load_studio_context(db, req, current_user)

    db.add(
        AIMessage(
            conversation_id=conv.id,
            role="user",
            content=req.prompt,
            code_output=req.code,
            engine_mode="user",
            model_used="user",
        )
    )

    result = await execute_studio_request(
        mode=req.mode,
        prompt=req.prompt,
        code=req.code,
        language=req.language,
        target_language=req.target_language,
        explanation_level=req.explanation_level,
        error_trace=req.error_trace,
        compare_mode=req.compare_mode,
        history=history,
        project_files=project_files,
    )

    assistant_msg = AIMessage(
        id=str(uuid.uuid4()),
        conversation_id=conv.id,
        role="assistant",
        content=result["content"],
        code_output=result.get("code_output", ""),
        compare_variant=result.get("compare_variant", ""),
        engine_mode=result["engine_mode"],
        model_used=result["model_used"],
        metadata_json=json.dumps({
            "analysis": result.get("analysis"),
            "follow_up_questions": result.get("follow_up_questions", []),
            "code_validation": result.get("code_validation"),
        }),
        latency_ms=result.get("latency_ms", 0),
    )
    db.add(assistant_msg)

    current_user.ai_requests_count += 1
    current_user.tokens_estimated += max(20, (len(req.prompt) + len(result["content"])) // 4)
    log_audit(
        db,
        current_user.id,
        f"ai_studio_{req.mode}",
        "conversation",
        conv.id,
        details={"engine_mode": result["engine_mode"], "language": req.language},
        duration_ms=result.get("latency_ms", 0),
    )
    db.commit()

    return {
        "conversation_id": conv.id,
        "message_id": assistant_msg.id,
        **result,
    }


@router.post("/ai/studio/stream")
async def stream_ai_studio(
    req: AIStudioRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Stream AI Studio responses via Server-Sent Events (SSE) and persist conversation cleanly once."""
    conv, history, project_files = _load_studio_context(db, req, current_user)
    provider, api_key, model, _ = settings.resolve_ai_credentials()
    live_ready = provider == "ollama" or (provider != "deterministic" and bool(api_key))
    analysis = analyze_code_any_language(req.code, req.language) if req.code.strip() else None

    db.add(
        AIMessage(
            conversation_id=conv.id,
            role="user",
            content=req.prompt,
            code_output=req.code,
            engine_mode="user",
            model_used="user",
        )
    )
    db.flush()

    async def event_generator():
        t0 = time.perf_counter()
        if not live_ready:
            fallback = await execute_studio_request(
                mode=req.mode,
                prompt=req.prompt,
                code=req.code,
                language=req.language,
                target_language=req.target_language,
                explanation_level=req.explanation_level,
                error_trace=req.error_trace,
                compare_mode=False,
                history=history,
                project_files=project_files,
            )
            assistant_msg = AIMessage(
                id=str(uuid.uuid4()),
                conversation_id=conv.id,
                role="assistant",
                content=fallback["content"],
                code_output=fallback.get("code_output", ""),
                engine_mode=fallback["engine_mode"],
                model_used=fallback["model_used"],
                metadata_json=json.dumps({
                    "analysis": fallback.get("analysis"),
                    "follow_up_questions": fallback.get("follow_up_questions", []),
                    "code_validation": fallback.get("code_validation"),
                }),
                latency_ms=fallback.get("latency_ms", 0),
            )
            db.add(assistant_msg)
            current_user.ai_requests_count += 1
            current_user.tokens_estimated += max(20, (len(req.prompt) + len(fallback["content"])) // 4)
            log_audit(db, current_user.id, f"ai_studio_{req.mode}", "conversation", conv.id, details={"engine_mode": fallback["engine_mode"], "language": req.language})
            db.commit()

            yield f"data: {json.dumps({'type': 'meta', 'engine_mode': fallback['engine_mode'], 'model': fallback['model_used'], 'provider_configured': False, 'conversation_id': conv.id})}\n\n"
            yield f"data: {json.dumps({'type': 'delta', 'text': fallback['content']})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'conversation_id': conv.id, 'message_id': assistant_msg.id, 'code_output': fallback.get('code_output', ''), 'code_validation': fallback.get('code_validation'), 'follow_up_questions': fallback.get('follow_up_questions', []), 'analysis': fallback.get('analysis'), 'latency_ms': fallback.get('latency_ms', 0)})}\n\n"
            return

        sys_p, user_p = _build_system_and_user_prompts(
            req.mode, req.prompt, req.code, req.language, req.target_language, req.explanation_level, req.error_trace, "primary", project_files
        )
        yield f"data: {json.dumps({'type': 'meta', 'engine_mode': f'llm:{provider}', 'model': model, 'provider_configured': True, 'conversation_id': conv.id})}\n\n"
        acc_chunks: List[str] = []
        try:
            async for chunk in stream_live_llm(sys_p, user_p, history=history):
                acc_chunks.append(chunk)
                yield f"data: {json.dumps({'type': 'delta', 'text': chunk})}\n\n"

            full_text = "".join(acc_chunks).strip()
            code_out = _extract_primary_code_block(full_text)
            validation = validate_generated_code(code_out, req.target_language if req.mode == "convert" and req.target_language else req.language)
            followups = generate_follow_up_questions(req.mode, req.language, analysis, bool(req.code.strip() or code_out))
            latency_ms = int((time.perf_counter() - t0) * 1000)

            assistant_msg = AIMessage(
                id=str(uuid.uuid4()),
                conversation_id=conv.id,
                role="assistant",
                content=full_text,
                code_output=code_out,
                engine_mode=f"llm:{provider}",
                model_used=model,
                metadata_json=json.dumps({
                    "analysis": analysis,
                    "follow_up_questions": followups,
                    "code_validation": validation,
                }),
                latency_ms=latency_ms,
            )
            db.add(assistant_msg)
            current_user.ai_requests_count += 1
            current_user.tokens_estimated += max(20, (len(req.prompt) + len(full_text)) // 4)
            log_audit(db, current_user.id, f"ai_studio_{req.mode}", "conversation", conv.id, details={"engine_mode": f"llm:{provider}", "language": req.language}, duration_ms=latency_ms)
            db.commit()

            yield f"data: {json.dumps({'type': 'done', 'conversation_id': conv.id, 'message_id': assistant_msg.id, 'code_output': code_out, 'code_validation': validation, 'follow_up_questions': followups, 'analysis': analysis, 'latency_ms': latency_ms})}\n\n"
        except Exception as exc:
            db.rollback()
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/ai/conversations")
def list_conversations(
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List saved AI Studio conversations owned by or shared with current user."""
    ws_ids = [
        m.workspace_id
        for m in db.query(WorkspaceMember).filter(WorkspaceMember.user_id == current_user.id).all()
    ]
    q = db.query(AIConversation).filter(
        or_(
            AIConversation.owner_id == current_user.id,
            (AIConversation.workspace_id.in_(ws_ids) & (AIConversation.visibility == "workspace"))
            if ws_ids
            else False,
        )
    )
    total = q.count()
    items = q.order_by(AIConversation.updated_at.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "id": c.id,
                "title": c.title,
                "mode": c.mode,
                "language": c.language,
                "visibility": c.visibility,
                "message_count": len(c.messages),
                "updated_at": c.updated_at.isoformat(),
            }
            for c in items
        ],
    }


@router.get("/ai/conversations/{conv_id}")
def get_conversation(
    conv_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(AIConversation).filter(AIConversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if not ensure_resource_access(db, conv.owner_id, conv.workspace_id, conv.visibility, current_user):
        raise HTTPException(status_code=403, detail="Access denied to this conversation.")

    msgs = sorted(conv.messages, key=lambda m: m.created_at)
    serialized_msgs = []
    for m in msgs:
        try:
            meta = json.loads(m.metadata_json or "{}")
        except Exception:
            meta = {}
        serialized_msgs.append({
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "code_output": m.code_output,
            "compare_variant": m.compare_variant,
            "engine_mode": m.engine_mode,
            "model_used": m.model_used,
            "analysis": meta.get("analysis"),
            "follow_up_questions": meta.get("follow_up_questions", []),
            "code_validation": meta.get("code_validation"),
            "latency_ms": m.latency_ms,
            "created_at": m.created_at.isoformat(),
        })
    return {
        "id": conv.id,
        "title": conv.title,
        "mode": conv.mode,
        "language": conv.language,
        "messages": serialized_msgs,
    }


@router.delete("/ai/conversations/{conv_id}")
def delete_conversation(
    conv_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(AIConversation).filter(AIConversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the conversation owner can delete it.")
    db.delete(conv)
    db.commit()
    return {"status": "deleted"}


@router.get("/ai/templates")
def list_prompt_templates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List built-in system templates and current user's personal reusable prompt templates."""
    items = (
        db.query(PromptTemplate)
        .filter(or_(PromptTemplate.is_system.is_(True), PromptTemplate.owner_id == current_user.id))
        .order_by(PromptTemplate.is_system.desc(), PromptTemplate.created_at.desc())
        .all()
    )
    return [
        {
            "id": t.id,
            "title": t.title,
            "category": t.category,
            "mode": t.mode,
            "language": t.language,
            "prompt_text": t.prompt_text,
            "is_system": t.is_system,
        }
        for t in items
    ]


@router.post("/ai/templates", status_code=201)
def create_prompt_template(
    req: PromptTemplateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tmpl = PromptTemplate(
        id=str(uuid.uuid4()),
        owner_id=current_user.id,
        title=req.title.strip(),
        category=req.category.strip(),
        mode=req.mode,
        language=req.language,
        prompt_text=req.prompt_text.strip(),
        is_system=False,
    )
    db.add(tmpl)
    db.commit()
    return {
        "id": tmpl.id,
        "title": tmpl.title,
        "category": tmpl.category,
        "mode": tmpl.mode,
        "language": tmpl.language,
        "prompt_text": tmpl.prompt_text,
        "is_system": False,
    }


@router.delete("/ai/templates/{template_id}")
def delete_prompt_template(
    template_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tmpl = db.query(PromptTemplate).filter(PromptTemplate.id == template_id).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")
    if tmpl.is_system or tmpl.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot delete this template.")
    db.delete(tmpl)
    db.commit()
    return {"status": "deleted"}


@router.post("/sandbox/execute")
async def execute_sandbox_code(
    req: SandboxExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Execute user code inside an isolated subprocess sandbox (never in-process)."""
    runner = SubprocessSandboxRunner()
    res = await runner.execute_async(
        language=req.language,
        code=req.code,
        stdin_data=req.stdin_data or "",
        test_code=req.test_code,
    )
    current_user.executions_count += 1
    log_audit(
        db,
        current_user.id,
        "sandbox_execute",
        "sandbox",
        status_str="success" if res.get("ok") else "error",
        details={"language": req.language, "sandbox_mode": res.get("sandbox_mode")},
        duration_ms=int(res.get("duration_ms", 0)),
    )
    db.commit()
    return res


@router.post("/sandbox/analyze")
def analyze_code_static(
    req: CodeFormatRequest,
    _current_user: User = Depends(get_current_user),
):
    """Multi-language static AST/structural diagnostic check for Monaco editor error markers & quality score."""
    return analyze_code_any_language(req.code, req.language)


@router.post("/sandbox/format")
def format_code_endpoint(
    req: CodeFormatRequest,
    _current_user: User = Depends(get_current_user),
):
    """Format Python, JSON, or generic source code deterministically."""
    return format_code_deterministic(req.code, req.language)


@router.get("/revisions")
def list_code_revisions(
    project_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List saved code version snapshots scoped to current user."""
    q = db.query(CodeRevision).filter(CodeRevision.owner_id == current_user.id)
    if project_id:
        q = q.filter(CodeRevision.project_id == project_id)
    if conversation_id:
        q = q.filter(CodeRevision.conversation_id == conversation_id)
    rows = q.order_by(CodeRevision.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "language": r.language,
            "file_path": r.file_path,
            "code": r.code,
            "quality_score": r.quality_score,
            "complexity_summary": r.complexity_summary,
            "change_note": r.change_note,
            "project_id": r.project_id,
            "conversation_id": r.conversation_id,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/revisions", status_code=201)
def create_code_revision(
    req: CodeRevisionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Persist a code snapshot with automatic static quality & complexity telemetry."""
    analysis = analyze_code_any_language(req.code, req.language)
    rev = CodeRevision(
        id=str(uuid.uuid4()),
        owner_id=current_user.id,
        project_id=req.project_id,
        conversation_id=req.conversation_id,
        title=req.title.strip(),
        language=req.language.strip(),
        file_path=req.file_path.strip(),
        code=req.code,
        quality_score=analysis.get("quality_score"),
        complexity_summary=analysis.get("estimated_time_complexity") or "",
        change_note=req.change_note.strip(),
    )
    db.add(rev)
    log_audit(db, current_user.id, "code_revision_saved", "revision", rev.id, details={"language": req.language})
    db.commit()
    db.refresh(rev)
    return {
        "id": rev.id,
        "title": rev.title,
        "language": rev.language,
        "file_path": rev.file_path,
        "code": rev.code,
        "quality_score": rev.quality_score,
        "complexity_summary": rev.complexity_summary,
        "change_note": rev.change_note,
        "created_at": rev.created_at.isoformat(),
    }


@router.delete("/revisions/{rev_id}")
def delete_code_revision(
    rev_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rev = db.query(CodeRevision).filter(CodeRevision.id == rev_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Revision not found")
    if rev.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the owner can delete this revision.")
    db.delete(rev)
    db.commit()
    return {"status": "deleted"}


@router.post("/code/diff")
def diff_code_versions(
    req: CodeDiffRequest,
    _current_user: User = Depends(get_current_user),
):
    """Compute unified diff, structured line hunks, similarity ratio, and quality/complexity deltas."""
    base_lines = req.base_code.splitlines()
    target_lines = req.target_code.splitlines()

    unified = "\n".join(
        difflib.unified_diff(
            base_lines,
            target_lines,
            fromfile=req.base_label,
            tofile=req.target_label,
            lineterm="",
        )
    )
    matcher = difflib.SequenceMatcher(None, base_lines, target_lines)
    hunks: List[Dict[str, Any]] = []
    added = 0
    removed = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                hunks.append({"type": "equal", "old_line": i1 + offset + 1, "new_line": j1 + offset + 1, "text": base_lines[i1 + offset]})
        elif tag in ("delete", "replace"):
            for offset in range(i2 - i1):
                removed += 1
                hunks.append({"type": "delete", "old_line": i1 + offset + 1, "new_line": None, "text": base_lines[i1 + offset]})
            if tag == "replace":
                for offset in range(j2 - j1):
                    added += 1
                    hunks.append({"type": "insert", "old_line": None, "new_line": j1 + offset + 1, "text": target_lines[j1 + offset]})
        elif tag == "insert":
            for offset in range(j2 - j1):
                added += 1
                hunks.append({"type": "insert", "old_line": None, "new_line": j1 + offset + 1, "text": target_lines[j1 + offset]})

    base_analysis = analyze_code_any_language(req.base_code, req.language) if req.base_code.strip() else {}
    target_analysis = analyze_code_any_language(req.target_code, req.language) if req.target_code.strip() else {}
    base_q = base_analysis.get("quality_score")
    target_q = target_analysis.get("quality_score")

    return {
        "unified_diff": unified,
        "hunks": hunks,
        "lines_added": added,
        "lines_removed": removed,
        "similarity_pct": round(matcher.ratio() * 100.0, 1),
        "base_metrics": {
            "lines": len(base_lines),
            "quality_score": base_q,
            "cyclomatic_complexity": base_analysis.get("cyclomatic_complexity"),
            "estimated_complexity": base_analysis.get("estimated_time_complexity"),
        },
        "target_metrics": {
            "lines": len(target_lines),
            "quality_score": target_q,
            "cyclomatic_complexity": target_analysis.get("cyclomatic_complexity"),
            "estimated_complexity": target_analysis.get("estimated_time_complexity"),
        },
        "quality_delta": (target_q - base_q) if (base_q is not None and target_q is not None) else None,
    }
