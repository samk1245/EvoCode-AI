import { AlgorithmCatalogItem, BenchmarkScalingResult, OptimizationRun } from '../types';

const API_BASE = '/api/v1';

export async function fetchHealth(): Promise<{ status: string; version: string }> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error('Failed to fetch health');
  return res.json();
}

export async function fetchAlgorithms(): Promise<AlgorithmCatalogItem[]> {
  const res = await fetch(`${API_BASE}/algorithms`);
  if (!res.ok) throw new Error('Failed to fetch algorithms');
  return res.json();
}

export async function fetchRuns(): Promise<OptimizationRun[]> {
  const res = await fetch(`${API_BASE}/runs`);
  if (!res.ok) throw new Error('Failed to fetch runs');
  return res.json();
}

export async function fetchRun(id: string): Promise<OptimizationRun> {
  const res = await fetch(`${API_BASE}/runs/${id}`);
  if (!res.ok) throw new Error('Failed to fetch run');
  return res.json();
}

export async function createRun(payload: {
  title?: string;
  algorithm_family: string;
  baseline_code: string;
  baseline_entrypoint: string;
  population_size: number;
  max_generations: number;
  benchmark_size: number;
  timed_runs: number;
  random_seed: number;
}): Promise<OptimizationRun> {
  const res = await fetch(`${API_BASE}/runs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error('Failed to create run');
  return res.json();
}

export async function runScalingBenchmark(payload: {
  algorithm_family: string;
  source_code: string;
  entrypoint: string;
  sizes: number[];
}): Promise<BenchmarkScalingResult> {
  const res = await fetch(`${API_BASE}/benchmarks/scaling`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error('Failed to run scaling benchmark');
  return res.json();
}
