"""Endpoints for generating exportable experiment reports and verification audits."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from backend.app.core.security import ensure_resource_access, get_optional_user
from backend.app.db.session import get_db
from backend.app.models.optimization_run import OptimizationRun
from backend.app.models.platform import User

router = APIRouter()


@router.get("/reports/{run_id}/export")
def export_run_report(
    run_id: str,
    format: str = "markdown",
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Export comprehensive optimization audit report in Markdown or JSON."""
    user = current_user if isinstance(current_user, User) else None
    run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if not ensure_resource_access(db, run.owner_id, run.workspace_id, run.visibility, user):
        raise HTTPException(status_code=403, detail="Access denied to this optimization report.")

    if format.lower() == "json":
        import json
        data = {
            "id": run.id,
            "title": run.title,
            "family": run.algorithm_family,
            "status": run.status,
            "best_speedup": run.best_speedup,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "candidates_count": len(run.candidates),
            "verified_count": sum(1 for c in run.candidates if c.is_verified),
        }
        return Response(content=json.dumps(data, indent=2), media_type="application/json")

    # Generate Markdown Report
    verified_candidates = [c for c in run.candidates if c.is_verified]
    best_candidate = max(run.candidates, key=lambda c: c.fitness_score) if run.candidates else None

    md_lines = [
        f"# EvoCode AI Optimization Audit Report",
        f"**Run ID:** `{run.id}`  ",
        f"**Title:** {run.title}  ",
        f"**Algorithm Family:** {run.algorithm_family}  ",
        f"**Status:** {run.status}  ",
        f"**Created At:** {run.created_at}  ",
        f"**Completed At:** {run.completed_at}  \n",
        f"## Executive Summary",
        f"- **Total Candidates Evaluated:** {len(run.candidates)}",
        f"- **Verified Correct Candidates:** {len(verified_candidates)}",
        f"- **Best Achieved Speedup:** {run.best_speedup}x\n",
        f"## Best Candidate Implementation",
    ]

    if best_candidate:
        md_lines.extend([
            f"- **Candidate ID:** `{best_candidate.id}`",
            f"- **Generation:** {best_candidate.generation}",
            f"- **Execution Time (Median):** {best_candidate.median_duration_ms} ms",
            f"- **Peak Memory:** {best_candidate.peak_memory_kb} KB",
            f"- **Verification Pass Rate:** {best_candidate.verification_pass_rate}%",
            f"\n```python",
            best_candidate.source_code.strip(),
            "```\n",
        ])

    md_lines.extend([
        "## Correctness & Benchmark Methodology",
        "- **Correctness Verification:** Property-based differential testing against reference implementations.",
        "- **Benchmarking:** Isolated executions with warmup rounds, high-resolution timing, and garbage collection pauses.",
        "- **Security Enforcement:** AST static inspection preventing unauthorized system calls, imports, and subprocesses.",
        "\n*Generated automatically by EvoCode AI Platform.*",
    ])

    report_content = "\n".join(md_lines)
    return Response(
        content=report_content,
        media_type="text/markdown",
        headers={"Content-Disposition": f"attachment; filename=evocode_audit_{run.id[:8]}.md"},
    )
