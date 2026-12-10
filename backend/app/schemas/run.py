"""Pydantic schemas for requests and responses."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class RunCreateRequest(BaseModel):
    title: Optional[str] = "Algorithm Optimization Run"
    algorithm_family: str = Field(..., json_schema_extra={"example": "sorting"})
    baseline_code: str = Field(..., description="Python source code of baseline")
    baseline_entrypoint: str = Field("sort", description="Entrypoint function name")
    population_size: int = Field(4, ge=2, le=20)
    max_generations: int = Field(3, ge=1, le=10)
    benchmark_size: int = Field(1000, ge=10, le=50000)
    timed_runs: int = Field(5, ge=2, le=20)
    random_seed: int = Field(42)
    workspace_id: Optional[str] = None
    visibility: str = Field("private", pattern=r"^(private|workspace|public_demo)$")


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    generation: int
    entrypoint: str
    source_code: str
    source_hash: str
    is_verified: bool
    verification_pass_rate: float
    verification_error: Optional[str] = None
    median_duration_ms: Optional[float] = None
    peak_memory_kb: Optional[float] = None
    speedup_vs_baseline: Optional[float] = None
    fitness_score: float
    transformations: List[str] = []


class OptimizationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    algorithm_family: str
    status: str
    baseline_code: str
    baseline_entrypoint: str
    owner_id: Optional[str] = None
    workspace_id: Optional[str] = None
    visibility: str = "public_demo"
    created_at: datetime
    completed_at: Optional[datetime] = None
    best_candidate_id: Optional[str] = None
    best_speedup: float
    error_message: Optional[str] = None
    candidates: List[CandidateResponse] = []


class BenchmarkRequest(BaseModel):
    algorithm_family: str
    source_code: str
    entrypoint: str
    sizes: List[int] = [100, 500, 1000, 2500]


class ComplexityFitResponse(BaseModel):
    best_fit: str
    r_squared: float
    models: Dict[str, Any]


class BenchmarkScalingResponse(BaseModel):
    algorithm_family: str
    entrypoint: str
    data_points: List[Dict[str, Any]]
    complexity: ComplexityFitResponse
