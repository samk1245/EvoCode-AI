export interface AlgorithmCatalogItem {
  id: string;
  name: string;
  family: string;
  description: string;
  theoretical_complexity: {
    time_best: string;
    time_average: string;
    time_worst: string;
    space: string;
  };
  default_entrypoint: string;
  baseline_code: string;
}

export interface Candidate {
  id: string;
  generation: number;
  entrypoint: string;
  source_code: string;
  source_hash: string;
  is_verified: boolean;
  verification_pass_rate: number;
  verification_error?: string;
  median_duration_ms?: number;
  peak_memory_kb?: number;
  speedup_vs_baseline?: number;
  fitness_score: number;
  transformations: string[];
}

export interface OptimizationRun {
  id: string;
  title: string;
  algorithm_family: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  baseline_code: string;
  baseline_entrypoint: string;
  created_at: string;
  completed_at?: string;
  best_candidate_id?: string;
  best_speedup: number;
  error_message?: string;
  candidates: Candidate[];
}

export interface ScalingDataPoint {
  size: number;
  median_ms: number;
  mean_ms: number;
  p95_ms: number;
  p99_ms: number;
  peak_memory_kb: number;
}

export interface BenchmarkScalingResult {
  algorithm_family: string;
  entrypoint: string;
  data_points: ScalingDataPoint[];
  complexity: {
    best_fit: string;
    r_squared: number;
    models: Record<string, { c: number; r_squared: number }>;
  };
}
