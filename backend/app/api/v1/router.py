"""API v1 router assembling all endpoint modules."""
from fastapi import APIRouter
from backend.app.api.v1.endpoints import algorithms, benchmarks, health, pipeline, reports, runs

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(algorithms.router, tags=["Algorithms"])
api_router.include_router(runs.router, tags=["Optimization Runs"])
api_router.include_router(benchmarks.router, tags=["Benchmarking"])
api_router.include_router(reports.router, tags=["Reports"])
api_router.include_router(pipeline.router, tags=["3D Pipeline & Workflow"])
