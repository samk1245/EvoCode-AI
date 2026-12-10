"""AI Code Studio, Prompt Workspace, Conversations, Templates, and Subprocess Sandbox endpoints."""
import json
import uuid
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
    PromptTemplate,
    User,
    WorkspaceMember,
)
from backend.app.sandbox.subprocess_runner import SubprocessSandboxRunner
from backend.app.schemas.platform import (
    AIStudioRequest,
    CodeFormatRequest,
    PromptTemplateCreate,
    SandboxExecuteRequest,
)
from backend.app.services.ai_service import (
    _build_system_and_user_prompts,
    execute_studio_request,
    get_ai_engine_status,
    stream_live_llm,
)
from backend.app.services.static_analyzer import analyze_python_ast, format_code_deterministic

router = APIRouter()


@router.get("/ai/status")
def ai_status():
    """Return honest AI provider availability and supported capabilities."""
    return get_ai_engine_status()


@router.post("/ai/studio")
async def run_ai_studio(
    req: AIStudioRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Execute an AI Code Studio task and persist conversation history scoped to current user."""
    if req.workspace_id:
        member = get_workspace_membership(db, req.workspace_id, current_user.id)
        if not member or ROLE_WEIGHT.get(member.role, 0) < ROLE_WEIGHT["editor"]:
            raise HTTPException(status_code=403, detail="Insufficient workspace permissions.")

    conv = None
    if req.conversation_id:
        conv = db.query(AIConversation).filter(AIConversation.id == req.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        if not ensure_resource_access(
            db, conv.owner_id, conv.workspace_id, conv.visibility, current_user, require_write=True
        ):
            raise HTTPException(status_code=403, detail="Access denied to this conversation.")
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
        metadata_json=json.dumps({"analysis": result.get("analysis")}),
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
):
    """Stream AI Studio responses via Server-Sent Events (SSE) when live LLM is configured."""
    provider, api_key, model, _ = settings.resolve_ai_credentials()
    live_ready = provider == "ollama" or (provider != "deterministic" and bool(api_key))

    async def event_generator():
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
            )
            yield f"data: {json.dumps({'type': 'meta', 'engine_mode': fallback['engine_mode'], 'model': fallback['model_used'], 'provider_configured': False})}\n\n"
            yield f"data: {json.dumps({'type': 'delta', 'text': fallback['content']})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'code_output': fallback.get('code_output', ''), 'analysis': fallback.get('analysis')})}\n\n"
            return

        sys_p, user_p = _build_system_and_user_prompts(
            req.mode, req.prompt, req.code, req.language, req.target_language, req.explanation_level, req.error_trace
        )
        yield f"data: {json.dumps({'type': 'meta', 'engine_mode': f'llm:{provider}', 'model': model, 'provider_configured': True})}\n\n"
        try:
            async for chunk in stream_live_llm(sys_p, user_p):
                yield f"data: {json.dumps({'type': 'delta', 'text': chunk})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as exc:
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
    return {
        "id": conv.id,
        "title": conv.title,
        "mode": conv.mode,
        "language": conv.language,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "code_output": m.code_output,
                "compare_variant": m.compare_variant,
                "engine_mode": m.engine_mode,
                "model_used": m.model_used,
                "latency_ms": m.latency_ms,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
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
    """Static AST diagnostic check for Monaco editor error markers & quality score."""
    if req.language.lower() in ("python", "py"):
        return analyze_python_ast(req.code)
    if req.language.lower() == "json":
        fmt = format_code_deterministic(req.code, "json")
        return {
            "syntax_valid": fmt["ok"],
            "syntax_error": {"line": 1, "offset": 1, "message": fmt["error"]} if not fmt["ok"] else None,
            "issues": [] if fmt["ok"] else [{"line": 1, "severity": "error", "rule": "json-syntax", "message": fmt["error"]}],
            "security_findings": [],
            "quality_score": 100 if fmt["ok"] else 20,
        }
    return {
        "syntax_valid": True,
        "syntax_error": None,
        "issues": [],
        "security_findings": [],
        "quality_score": None,
        "note": f"Deep AST lint markers currently support Python and JSON (active: {req.language}).",
    }


@router.post("/sandbox/format")
def format_code_endpoint(
    req: CodeFormatRequest,
    _current_user: User = Depends(get_current_user),
):
    """Format Python, JSON, or generic source code deterministically."""
    return format_code_deterministic(req.code, req.language)
