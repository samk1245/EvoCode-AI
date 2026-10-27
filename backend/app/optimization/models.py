"""Domain models for algorithm candidates and evolutionary optimization jobs."""
from dataclasses import dataclass, field
import hashlib
from typing import Any, Dict, List, Optional


@dataclass
class Candidate:
    id: str
    generation: int
    source_code: str
    entrypoint: str
    algorithm_family: str
    parent_ids: List[str] = field(default_factory=list)
    transformations_applied: List[str] = field(default_factory=list)

    # Verification status
    is_verified: bool = False
    verification_pass_rate: float = 0.0
    verification_error: Optional[str] = None

    # Benchmark metrics
    median_duration_ms: Optional[float] = None
    peak_memory_kb: Optional[float] = None
    speedup_vs_baseline: Optional[float] = None

    # Objective fitness
    fitness_score: float = 0.0

    @property
    def source_hash(self) -> str:
        return hashlib.sha256(self.source_code.encode("utf-8")).hexdigest()[:12]


@dataclass
class OptimizationConfig:
    algorithm_family: str
    population_size: int = 6
    max_generations: int = 4
    mutation_rate: float = 0.4
    crossover_rate: float = 0.3
    elite_count: int = 2
    random_seed: int = 42
    benchmark_size: int = 1000
    timed_runs: int = 5
    allow_llm: bool = False
    ai_api_key: Optional[str] = None


@dataclass
class GenerationReport:
    generation: int
    population_size: int
    verified_count: int
    best_candidate_id: str
    best_duration_ms: float
    best_speedup: float
    candidates: List[Candidate] = field(default_factory=list)
