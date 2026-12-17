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
  owner_id?: string | null;
  workspace_id?: string | null;
  visibility?: string;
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

export type ThemeId = 'midnight-graphite' | 'arctic-light' | 'forest-studio';

export interface UserPreferences {
  theme: ThemeId | 'dark' | 'light';
  editorTheme: string;
  fontSize: number;
  explanationMode: 'beginner' | 'expert';
  defaultLanguage: string;
  reducedMotion: boolean;
  showMinimap: boolean;
}

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: 'admin' | 'developer' | 'viewer';
  is_active: boolean;
  avatar_color: string;
  bio: string;
  preferences: UserPreferences;
  ai_requests_count: number;
  executions_count: number;
  projects_count: number;
  tokens_estimated: number;
  created_at: string;
  last_login_at?: string | null;
}

export interface DashboardSummary {
  stats: {
    projects_total: number;
    conversations_total: number;
    snippets_total: number;
    revisions_total?: number;
    avg_quality_score?: number | null;
    ai_requests_count: number;
    executions_count: number;
    tokens_estimated: number;
    workspaces_count: number;
    ai_provider: string;
    ai_model: string;
    ai_connected: boolean;
  };
  recent_projects: Array<{
    id: string;
    name: string;
    description: string;
    language: string;
    framework: string;
    status: string;
    completion_pct: number;
    visibility: string;
    updated_at: string;
  }>;
  recent_conversations: Array<{
    id: string;
    title: string;
    mode: string;
    language: string;
    updated_at: string;
    message_count: number;
  }>;
  recent_snippets: Array<{
    id: string;
    title: string;
    language: string;
    is_favorite: boolean;
    updated_at: string;
  }>;
  activity_series: Array<{ date: string; actions: number }>;
  language_breakdown?: Array<{ language: string; count: number }>;
  mode_breakdown?: Array<{ mode: string; count: number }>;
  recommendations: Array<{
    id: string;
    title: string;
    description: string;
    action_tab: string;
    cta: string;
  }>;
  accessible_runs_count: number;
}

export interface ProductivityAnalytics {
  timeline_14d: Array<{
    date: string;
    ai_calls: number;
    sandbox_runs: number;
    other: number;
    total: number;
  }>;
  quality_trend: Array<{
    title: string;
    score: number;
    language: string;
    created_at: string;
  }>;
  totals: {
    ai_requests: number;
    sandbox_executions: number;
    tokens_estimated: number;
    saved_revisions: number;
  };
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: 'run' | 'security' | 'workspace' | 'system';
  is_read: boolean;
  link_tab: string;
  created_at: string;
}

export interface AIStatus {
  provider: string;
  model: string;
  base_url: string;
  live_llm_ready: boolean;
  capabilities: Record<string, boolean>;
  notice: string;
}

export interface OptimizationSuggestion {
  id: string;
  line: number;
  category: string;
  impact: 'high' | 'medium' | 'low';
  title: string;
  complexity_before: string;
  complexity_after: string;
  explanation: string;
  suggestion: string;
}

export interface ASTAnalysisResult {
  syntax_valid: boolean;
  syntax_error?: { line: number; offset: number; message: string } | null;
  language?: string;
  quality_score: number | null;
  quality_grade?: string | null;
  quality_breakdown?: {
    correctness_safety: number;
    maintainability: number;
    performance_efficiency: number;
    security: number;
    documentation: number;
  } | null;
  cyclomatic_complexity?: number;
  max_nesting_depth?: number;
  estimated_time_complexity?: string;
  metrics?: {
    total_lines: number;
    code_lines: number;
    comment_lines: number;
    comment_ratio: number;
    maintainability_index?: number;
  };
  issues: Array<{ line: number; severity: string; rule: string; message: string }>;
  security_findings: Array<{ line: number; severity: string; cwe: string; title: string; remediation: string }>;
  optimization_suggestions?: OptimizationSuggestion[];
  optimized_preview?: string;
}

export interface AIStudioResult {
  conversation_id: string;
  message_id: string;
  engine_mode: string;
  provider_configured: boolean;
  model_used: string;
  content: string;
  code_output: string;
  code_validation?: { checked: boolean; syntax_valid: boolean; error: string | null };
  compare_variant: string;
  analysis?: ASTAnalysisResult | null;
  follow_up_questions?: string[];
  latency_ms: number;
}

export interface CodeRevision {
  id: string;
  title: string;
  language: string;
  file_path: string;
  code: string;
  quality_score: number | null;
  complexity_summary: string;
  change_note: string;
  project_id?: string | null;
  conversation_id?: string | null;
  created_at: string;
}

export interface CodeDiffResult {
  unified_diff: string;
  hunks: Array<{
    type: 'equal' | 'insert' | 'delete';
    old_line: number | null;
    new_line: number | null;
    text: string;
  }>;
  lines_added: number;
  lines_removed: number;
  similarity_pct: number;
  base_metrics: {
    lines: number;
    quality_score: number | null;
    cyclomatic_complexity: number | null;
    estimated_complexity: string | null;
  };
  target_metrics: {
    lines: number;
    quality_score: number | null;
    cyclomatic_complexity: number | null;
    estimated_complexity: string | null;
  };
  quality_delta: number | null;
}

export interface ProjectAnalysisResult {
  project_name: string;
  summary: {
    files_count: number;
    total_lines: number;
    overall_quality_score: number;
    total_issues: number;
    total_security_findings: number;
    layers: Record<string, number>;
  };
  files: Array<{
    path: string;
    language: string;
    layer: string;
    lines: number;
    quality_score: number | null;
    quality_grade: string | null;
    cyclomatic_complexity: number;
    estimated_time_complexity: string;
    functions: string[];
    classes: string[];
    imports: string[];
    issues_count: number;
    security_count: number;
  }>;
  hotspots: Array<{
    path: string;
    layer: string;
    quality_score: number | null;
    issues_count: number;
    security_count: number;
    cyclomatic_complexity: number;
  }>;
  issues: Array<{ file: string; line: number; severity: string; rule: string; message: string }>;
  security_findings: Array<{ file: string; line: number; severity: string; cwe: string; title: string; remediation: string }>;
  architecture_graph: {
    nodes: Array<{
      id: string;
      label: string;
      layer: string;
      language: string;
      lines: number;
      quality_score: number | null;
      issues_count: number;
    }>;
    edges: Array<{ source: string; target: string; type: string }>;
  };
}

export interface AIConversationSummary {
  id: string;
  title: string;
  mode: string;
  language: string;
  visibility: string;
  message_count: number;
  updated_at: string;
}

export interface PromptTemplate {
  id: string;
  title: string;
  category: string;
  mode: string;
  language: string;
  prompt_text: string;
  is_system: boolean;
}

export interface SandboxResult {
  ok: boolean;
  supported: boolean;
  sandbox_mode: string;
  stdout: string;
  stderr: string;
  duration_ms: number;
  error?: {
    type: string;
    message: string;
    line?: number | null;
    offset?: number | null;
    traceback?: string;
  } | null;
}

export interface ProjectFile {
  path: string;
  language: string;
  content: string;
}

export interface Project {
  id: string;
  owner_id: string;
  workspace_id?: string | null;
  name: string;
  description: string;
  language: string;
  framework: string;
  tech_stack: string[];
  status: 'planning' | 'scaffolding' | 'active' | 'completed';
  completion_pct: number;
  visibility: 'private' | 'workspace';
  file_tree: ProjectFile[];
  readme_md: string;
  schema_sql: string;
  api_spec: Array<{ method: string; path: string; summary: string }>;
  milestones: Array<{ title: string; done: boolean }>;
  created_at: string;
  updated_at: string;
}

export interface CodeSnippet {
  id: string;
  owner_id: string;
  workspace_id?: string | null;
  title: string;
  description: string;
  language: string;
  code: string;
  tags: string[];
  is_favorite: boolean;
  visibility: 'private' | 'workspace';
  created_at: string;
  updated_at: string;
}

export interface WorkspaceSummary {
  id: string;
  name: string;
  slug: string;
  description: string;
  my_role: 'owner' | 'editor' | 'viewer';
  member_count: number;
  created_at: string;
}

export interface WorkspaceDetail {
  id: string;
  name: string;
  slug: string;
  description: string;
  my_role: 'owner' | 'editor' | 'viewer';
  members: Array<{
    user_id: string;
    username: string;
    full_name: string;
    email: string;
    role: string;
    avatar_color: string;
    joined_at: string;
  }>;
  invites: Array<{
    id: string;
    email: string;
    role: string;
    status: string;
    created_at: string;
  }>;
  shared_projects: Array<{
    id: string;
    name: string;
    language: string;
    framework: string;
    status: string;
    completion_pct: number;
    owner_id: string;
  }>;
  shared_conversations: Array<{
    id: string;
    title: string;
    mode: string;
    language: string;
    updated_at: string;
  }>;
  shared_runs: Array<{
    id: string;
    title: string;
    algorithm_family: string;
    status: string;
    best_speedup: number;
  }>;
  activities: Array<{
    id: string;
    actor: string;
    action: string;
    detail: string;
    created_at: string;
  }>;
}
