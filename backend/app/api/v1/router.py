"""API v1 router assembling all endpoint modules."""
from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    admin,
    algorithms,
    auth,
    benchmarks,
    devtools,
    health,
    pipeline,
    projects,
    reports,
    runs,
    studio,
    workspaces,
)

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, tags=["Authentication & Dashboard"])
api_router.include_router(workspaces.router, tags=["Team Workspaces"])
api_router.include_router(studio.router, tags=["AI Code Studio & Sandbox"])
api_router.include_router(projects.router, tags=["AI Project Builder & Snippets"])
api_router.include_router(devtools.router, tags=["Developer Productivity Tools"])
api_router.include_router(admin.router, tags=["Admin & Observability"])
api_router.include_router(algorithms.router, tags=["Algorithms"])
api_router.include_router(runs.router, tags=["Optimization Runs"])
api_router.include_router(benchmarks.router, tags=["Benchmarking"])
api_router.include_router(reports.router, tags=["Reports"])
api_router.include_router(pipeline.router, tags=["3D Pipeline & Workflow"])
