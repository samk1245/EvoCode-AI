"""Evolutionary optimization engine combining multi-objective Pareto ranking, verification, and benchmarking."""
import random
import time
import uuid
from typing import Callable, List, Optional
from backend.app.optimization.models import (
    Candidate,
    GenerationReport,
    OptimizationConfig,
)
from backend.app.optimization.templates import get_templates_for_family
from backend.app.optimization.transforms import CandidateTransformer
from backend.app.sandbox.executor import SandboxedExecutor
from backend.app.verification.sorting_verifier import (
    generate_sorting_test_suite,
    verify_sorting_invariants,
)
from backend.app.verification.graph_verifier import (
    generate_graph_test_suite,
    verify_dijkstra_invariants,
)
from backend.app.verification.scheduling_verifier import (
    generate_scheduling_test_suite,
    verify_interval_invariants,
)
from backend.app.verification.engine import VerificationEngine
from backend.app.benchmarking.runner import BenchmarkRunner


class EvolutionaryOptimizer:
    """Evolutionary engine orchestrating candidate generation, safety check, verification, and benchmarking."""

    def __init__(self, config: OptimizationConfig):
        self.config = config
        self.rng = random.Random(config.random_seed)
        self.transformer = CandidateTransformer(self.rng)
        self.sandbox = SandboxedExecutor()
        self.verifier = VerificationEngine()
        self.benchmarker = BenchmarkRunner(warmup_runs=2, timed_runs=config.timed_runs)

    def _get_verification_suite(self, family: str):
        fam = family.lower()
        if "sort" in fam:
            return generate_sorting_test_suite(self.config.random_seed), verify_sorting_invariants
        elif "graph" in fam:
            return generate_graph_test_suite(self.config.random_seed), verify_dijkstra_invariants
        elif "schedul" in fam:
            return generate_scheduling_test_suite(self.config.random_seed), verify_interval_invariants
        return generate_sorting_test_suite(self.config.random_seed), verify_sorting_invariants

    def _get_benchmark_generator(self, family: str, size: int) -> Callable[[], tuple]:
        fam = family.lower()
        if "sort" in fam:
            def gen():
                return ([self.rng.randint(-10000, 10000) for _ in range(size)],)
            return gen
        elif "graph" in fam:
            def gen():
                g = {i: [] for i in range(size)}
                for i in range(size):
                    for _ in range(min(4, size)):
                        v = self.rng.randint(0, size - 1)
                        if v != i:
                            g[i].append((v, round(self.rng.uniform(1.0, 20.0), 2)))
                return (g, 0)
            return gen
        else:
            from algorithms.python.scheduling import Interval
            def gen():
                invs = []
                for i in range(size):
                    s = self.rng.uniform(0, 1000)
                    invs.append(Interval(str(i), round(s, 2), round(s + self.rng.uniform(1, 50), 2)))
                return (invs,)
            return gen

    def evaluate_candidate(
        self,
        candidate: Candidate,
        baseline_median_ms: float,
    ) -> None:
        """Compile candidate in sandbox, verify correctness, and benchmark if valid."""
        # 1. Compile in sandbox
        try:
            fn = self.sandbox.compile_and_load(candidate.source_code, candidate.entrypoint)
        except Exception as e:
            candidate.is_verified = False
            candidate.verification_error = f"Compilation/Security error: {str(e)}"
            candidate.fitness_score = -2000.0
            return

        # 2. Verify correctness
        suite, validator = self._get_verification_suite(candidate.algorithm_family)
        v_res = self.verifier.run_suite(fn, suite, validator)
        candidate.is_verified = v_res.is_valid
        candidate.verification_pass_rate = v_res.pass_rate

        if not v_res.is_valid:
            candidate.verification_error = v_res.failure_reason
            candidate.fitness_score = -1000.0 + v_res.pass_rate
            return

        # 3. Benchmark if verified
        try:
            bench_gen = self._get_benchmark_generator(
                candidate.algorithm_family,
                self.config.benchmark_size,
            )
            summary = self.benchmarker.benchmark_callable(
                name=candidate.id,
                fn=fn,
                input_args_generator=bench_gen,
                input_size=self.config.benchmark_size,
            )
            candidate.median_duration_ms = summary.median_duration_ms
            candidate.peak_memory_kb = summary.peak_memory_kb

            if baseline_median_ms > 0 and candidate.median_duration_ms > 0:
                speedup = baseline_median_ms / candidate.median_duration_ms
            else:
                speedup = 1.0

            candidate.speedup_vs_baseline = round(speedup, 3)

            # Multi-objective fitness: higher speedup is better, lower memory is better
            memory_penalty = (candidate.peak_memory_kb or 0.0) * 0.001
            candidate.fitness_score = round(speedup * 100.0 - memory_penalty, 3)

        except Exception as e:
            candidate.verification_error = f"Benchmark execution error: {str(e)}"
            candidate.fitness_score = -500.0

    def run_optimization(
        self,
        baseline_code: str,
        baseline_entrypoint: str,
        on_progress: Optional[Callable[[GenerationReport], None]] = None,
    ) -> List[GenerationReport]:
        """Execute evolutionary optimization across generations."""
        reports: List[GenerationReport] = []

        # Step 0: Benchmark baseline
        baseline_cand = Candidate(
            id="baseline_0",
            generation=0,
            source_code=baseline_code,
            entrypoint=baseline_entrypoint,
            algorithm_family=self.config.algorithm_family,
        )
        self.evaluate_candidate(baseline_cand, baseline_median_ms=1.0)
        baseline_median_ms = baseline_cand.median_duration_ms or 1.0

        # Step 1: Initialize population (generation 0)
        templates = get_templates_for_family(self.config.algorithm_family)
        population: List[Candidate] = []

        for i, (tmpl_name, entry, code) in enumerate(templates[:self.config.population_size]):
            cand = Candidate(
                id=f"cand_0_{i}",
                generation=0,
                source_code=code,
                entrypoint=entry,
                algorithm_family=self.config.algorithm_family,
                transformations_applied=[f"Template: {tmpl_name}"],
            )
            self.evaluate_candidate(cand, baseline_median_ms)
            population.append(cand)

        # Pad with mutated baseline if population is small
        while len(population) < self.config.population_size:
            idx = len(population)
            cand = Candidate(
                id=f"cand_0_{idx}",
                generation=0,
                source_code=self.transformer.mutate(baseline_code),
                entrypoint=baseline_entrypoint,
                algorithm_family=self.config.algorithm_family,
                transformations_applied=["Baseline mutation"],
            )
            self.evaluate_candidate(cand, baseline_median_ms)
            population.append(cand)

        # Record gen 0 report
        gen0_report = self._build_report(0, population)
        reports.append(gen0_report)
        if on_progress:
            on_progress(gen0_report)

        # Evolutionary loop
        current_pop = population
        for gen in range(1, self.config.max_generations):
            # Sort by fitness descending
            current_pop.sort(key=lambda c: c.fitness_score, reverse=True)

            # Elitism: retain top candidates
            next_pop = current_pop[:self.config.elite_count]

            # Generate offspring
            while len(next_pop) < self.config.population_size:
                parent = self.rng.choice(current_pop[:max(2, self.config.elite_count + 1)])
                mutated_code = self.transformer.mutate(parent.source_code)

                child = Candidate(
                    id=f"cand_{gen}_{len(next_pop)}",
                    generation=gen,
                    source_code=mutated_code,
                    entrypoint=parent.entrypoint,
                    algorithm_family=self.config.algorithm_family,
                    parent_ids=[parent.id],
                    transformations_applied=parent.transformations_applied + ["AST parameter tuning"],
                )
                self.evaluate_candidate(child, baseline_median_ms)
                next_pop.append(child)

            current_pop = next_pop
            report = self._build_report(gen, current_pop)
            reports.append(report)
            if on_progress:
                on_progress(report)

        return reports

    def _build_report(self, gen: int, population: List[Candidate]) -> GenerationReport:
        verified = [c for c in population if c.is_verified]
        best = max(population, key=lambda c: c.fitness_score)
        return GenerationReport(
            generation=gen,
            population_size=len(population),
            verified_count=len(verified),
            best_candidate_id=best.id,
            best_duration_ms=best.median_duration_ms or 0.0,
            best_speedup=best.speedup_vs_baseline or 1.0,
            candidates=population,
        )
