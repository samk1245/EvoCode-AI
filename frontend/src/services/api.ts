import {
  AIConversationSummary,
  AIStatus,
  AIStudioResult,
  AlgorithmCatalogItem,
  ASTAnalysisResult,
  BenchmarkScalingResult,
  CodeDiffResult,
  CodeRevision,
  CodeSnippet,
  DashboardSummary,
  NotificationItem,
  OptimizationRun,
  ProductivityAnalytics,
  Project,
  ProjectAnalysisResult,
  PromptTemplate,
  SandboxResult,
  User,
  WorkspaceDetail,
  WorkspaceSummary,
} from '../types';

const API_BASE = '/api/v1';
const TOKEN_KEY = 'evocode_access_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = typeof errBody.detail === 'string' ? errBody.detail : JSON.stringify(errBody.detail);
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json();
}

// --- Health & Core Algorithm Lab ---
export const fetchHealth = () =>
  apiFetch<{ status: string; version: string; ai_provider: string; ai_model: string; live_llm_ready: boolean }>('/health');

export const fetchAlgorithms = () => apiFetch<AlgorithmCatalogItem[]>('/algorithms');
export const fetchRuns = () => apiFetch<OptimizationRun[]>('/runs');
export const fetchRun = (id: string) => apiFetch<OptimizationRun>(`/runs/${id}`);

export const createRun = (payload: {
  title?: string;
  algorithm_family: string;
  baseline_code: string;
  baseline_entrypoint: string;
  population_size: number;
  max_generations: number;
  benchmark_size: number;
  timed_runs: number;
  random_seed: number;
  workspace_id?: string | null;
}) => apiFetch<OptimizationRun>('/runs', { method: 'POST', body: JSON.stringify(payload) });

export const runScalingBenchmark = (payload: {
  algorithm_family: string;
  source_code: string;
  entrypoint: string;
  sizes: number[];
}) => apiFetch<BenchmarkScalingResult>('/benchmarks/scaling', { method: 'POST', body: JSON.stringify(payload) });

// --- Auth & User Dashboard ---
export const registerAccount = (payload: {
  email: string;
  username: string;
  full_name: string;
  password: string;
}) => apiFetch<{ access_token: string; user: User }>('/auth/register', { method: 'POST', body: JSON.stringify(payload) });

export const loginAccount = (payload: { email_or_username: string; password: string }) =>
  apiFetch<{ access_token: string; user: User }>('/auth/login', { method: 'POST', body: JSON.stringify(payload) });

export const fetchMe = () =>
  apiFetch<{ user: User; unread_notifications: number; pending_invites: number }>('/auth/me');

export const updateMyProfile = (payload: Omit<Partial<User>, 'preferences'> & { preferences?: Partial<User['preferences']> }) =>
  apiFetch<User>('/auth/me', { method: 'PATCH', body: JSON.stringify(payload) });

export const requestPasswordReset = (email: string) =>
  apiFetch<{ status: string; message: string; reset_token?: string }>('/auth/password-reset/request', {
    method: 'POST',
    body: JSON.stringify({ email }),
  });

export const confirmPasswordReset = (payload: {
  email: string;
  reset_token: string;
  new_password: string;
}) =>
  apiFetch<{ status: string; message: string }>('/auth/password-reset/confirm', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const changePassword = (payload: { current_password: string; new_password: string }) =>
  apiFetch<{ status: string; message: string }>('/auth/change-password', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const deleteMyAccount = (password: string) =>
  apiFetch<{ status: string; message: string }>('/auth/me', {
    method: 'DELETE',
    body: JSON.stringify({ password }),
  });

export const fetchDashboardSummary = () => apiFetch<DashboardSummary>('/dashboard/summary');
export const fetchProductivityAnalytics = () => apiFetch<ProductivityAnalytics>('/analytics/productivity');

export const fetchNotifications = () => apiFetch<NotificationItem[]>('/notifications');
export const markNotificationRead = (id: string) => apiFetch('/notifications/' + id + '/read', { method: 'POST' });
export const markAllNotificationsRead = () => apiFetch('/notifications/read-all', { method: 'POST' });

// --- AI Code Studio & Sandbox ---
export const fetchAIStatus = () => apiFetch<AIStatus>('/ai/status');

export const runAIStudio = (payload: {
  mode: string;
  prompt: string;
  code: string;
  language: string;
  target_language?: string;
  explanation_level?: 'beginner' | 'expert';
  conversation_id?: string | null;
  project_id?: string | null;
  workspace_id?: string | null;
  compare_mode?: boolean;
  error_trace?: string;
}) => apiFetch<AIStudioResult>('/ai/studio', { method: 'POST', body: JSON.stringify(payload) });

export async function streamAIStudio(
  payload: Record<string, unknown>,
  onEvent: (evt: {
    type: string;
    text?: string;
    engine_mode?: string;
    model?: string;
    provider_configured?: boolean;
    conversation_id?: string;
    message_id?: string;
    code_output?: string;
    code_validation?: { checked: boolean; syntax_valid: boolean; error: string | null };
    follow_up_questions?: string[];
    analysis?: ASTAnalysisResult | null;
    latency_ms?: number;
    message?: string;
  }) => void
) {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/ai/studio/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok || !res.body) throw new Error(`Streaming failed (${res.status})`);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          onEvent(JSON.parse(line.slice(6)));
        } catch {
          // ignore malformed event frame
        }
      }
    }
  }
}

export const fetchConversations = () => apiFetch<{ total: number; items: AIConversationSummary[] }>('/ai/conversations');
export const fetchConversationDetail = (id: string) =>
  apiFetch<{ id: string; title: string; mode: string; language: string; messages: Array<Record<string, any>> }>(`/ai/conversations/${id}`);
export const deleteConversation = (id: string) => apiFetch(`/ai/conversations/${id}`, { method: 'DELETE' });

export const fetchPromptTemplates = () => apiFetch<PromptTemplate[]>('/ai/templates');
export const createPromptTemplate = (payload: Omit<PromptTemplate, 'id' | 'is_system'>) =>
  apiFetch<PromptTemplate>('/ai/templates', { method: 'POST', body: JSON.stringify(payload) });
export const deletePromptTemplate = (id: string) => apiFetch(`/ai/templates/${id}`, { method: 'DELETE' });

export const executeInSandbox = (payload: {
  language: string;
  code: string;
  stdin_data?: string;
  test_code?: string;
}) => apiFetch<SandboxResult>('/sandbox/execute', { method: 'POST', body: JSON.stringify(payload) });

export const analyzeCodeStatic = (payload: { language: string; code: string }) =>
  apiFetch<ASTAnalysisResult>('/sandbox/analyze', { method: 'POST', body: JSON.stringify(payload) });

export const formatCodeRemote = (payload: { language: string; code: string }) =>
  apiFetch<{ ok: boolean; formatted: string; error: string | null }>('/sandbox/format', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const fetchRevisions = (projectId?: string, conversationId?: string) => {
  const params = new URLSearchParams();
  if (projectId) params.set('project_id', projectId);
  if (conversationId) params.set('conversation_id', conversationId);
  return apiFetch<CodeRevision[]>(`/revisions?${params.toString()}`);
};
export const createRevision = (payload: {
  title: string;
  language: string;
  file_path: string;
  code: string;
  change_note?: string;
  project_id?: string | null;
  conversation_id?: string | null;
}) => apiFetch<CodeRevision>('/revisions', { method: 'POST', body: JSON.stringify(payload) });
export const deleteRevision = (id: string) => apiFetch(`/revisions/${id}`, { method: 'DELETE' });
export const diffCodeVersions = (payload: {
  base_code: string;
  target_code: string;
  base_label?: string;
  target_label?: string;
  language?: string;
}) => apiFetch<CodeDiffResult>('/code/diff', { method: 'POST', body: JSON.stringify(payload) });

// --- Projects & Snippets ---
export const fetchProjects = () => apiFetch<{ total: number; items: Project[] }>('/projects');
export const analyzeProject = (projectId: string) =>
  apiFetch<ProjectAnalysisResult>(`/projects/${projectId}/analyze`, { method: 'POST' });
export const generateProjectDocs = (projectId: string, applyToReadme: boolean = false) =>
  apiFetch<{ markdown: string; applied_to_readme: boolean; summary: ProjectAnalysisResult['summary'] }>(
    `/projects/${projectId}/docs?apply_to_readme=${applyToReadme}`,
    { method: 'POST' }
  );
export const generateProject = (payload: {
  name: string;
  description: string;
  project_type: string;
  language: string;
  framework: string;
  workspace_id?: string | null;
  include_docker?: boolean;
  include_tests?: boolean;
}) => apiFetch<Project>('/projects/generate', { method: 'POST', body: JSON.stringify(payload) });
export const updateProject = (id: string, payload: Record<string, unknown>) =>
  apiFetch<Project>(`/projects/${id}`, { method: 'PATCH', body: JSON.stringify(payload) });
export const deleteProject = (id: string) => apiFetch(`/projects/${id}`, { method: 'DELETE' });

export async function downloadProjectZip(projectId: string, filename: string) {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/projects/${projectId}/export`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error('Failed to export project ZIP');
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${filename.toLowerCase().replace(/\s+/g, '_')}.zip`;
  a.click();
  URL.revokeObjectURL(url);
}

export const fetchSnippets = (q?: string, language?: string) => {
  const params = new URLSearchParams();
  if (q) params.set('q_text', q);
  if (language) params.set('language', language);
  return apiFetch<{ total: number; items: CodeSnippet[] }>(`/snippets?${params.toString()}`);
};
export const createSnippet = (payload: {
  title: string;
  description: string;
  language: string;
  code: string;
  tags: string[];
  workspace_id?: string | null;
}) => apiFetch<CodeSnippet>('/snippets', { method: 'POST', body: JSON.stringify(payload) });
export const updateSnippet = (id: string, payload: Partial<CodeSnippet>) =>
  apiFetch<CodeSnippet>(`/snippets/${id}`, { method: 'PATCH', body: JSON.stringify(payload) });
export const deleteSnippet = (id: string) => apiFetch(`/snippets/${id}`, { method: 'DELETE' });

// --- Workspaces ---
export const fetchWorkspaces = () =>
  apiFetch<{ workspaces: WorkspaceSummary[]; pending_invites: Array<Record<string, any>> }>('/workspaces');
export const createWorkspace = (payload: { name: string; description: string }) =>
  apiFetch<WorkspaceSummary>('/workspaces', { method: 'POST', body: JSON.stringify(payload) });
export const fetchWorkspaceDetail = (id: string) => apiFetch<WorkspaceDetail>(`/workspaces/${id}`);
export const inviteWorkspaceMember = (id: string, payload: { email: string; role: string }) =>
  apiFetch(`/workspaces/${id}/invite`, { method: 'POST', body: JSON.stringify(payload) });
export const respondWorkspaceInvite = (inviteId: string, accept: boolean) =>
  apiFetch(`/workspaces/invites/${inviteId}/respond?accept=${accept}`, { method: 'POST' });

// --- DevTools ---
export const analyzeGitHubRepo = (repo_url_or_slug: string) =>
  apiFetch<Record<string, any>>('/devtools/github/analyze', {
    method: 'POST',
    body: JSON.stringify({ repo_url_or_slug }),
  });

export const runSqlAssistant = (payload: { sql: string; schema_sql?: string; execute_in_memory?: boolean }) =>
  apiFetch<Record<string, any>>('/devtools/sql', { method: 'POST', body: JSON.stringify(payload) });

export const fetchRegexLibrary = () => apiFetch<Array<{ name: string; pattern: string; flags: string }>>('/devtools/regex/library');
export const testRegexTool = (payload: { pattern: string; test_text: string; flags: string; replacement?: string }) =>
  apiFetch<Record<string, any>>('/devtools/regex', { method: 'POST', body: JSON.stringify(payload) });

export const runJsonTool = (payload: { raw_json: string; sort_keys?: boolean; indent?: number; generate_types?: boolean }) =>
  apiFetch<Record<string, any>>('/devtools/json', { method: 'POST', body: JSON.stringify(payload) });

export const generateReadmeTool = (payload: {
  project_name: string;
  description: string;
  tech_stack: string[];
  features: string[];
  install_cmd?: string;
  run_cmd?: string;
}) => apiFetch<{ markdown: string }>('/devtools/readme', { method: 'POST', body: JSON.stringify(payload) });

export const generateApiDocsTool = (payload: { source_code: string; title: string; base_url: string }) =>
  apiFetch<{ endpoints: Array<Record<string, string>>; markdown: string; openapi: Record<string, any> }>('/devtools/apidocs', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const runGitAssistant = (payload: { goal: string; branch: string }) =>
  apiFetch<{ goal: string; suggestions: Array<Record<string, string>> }>('/devtools/git', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const fetchDsaModules = () => apiFetch<Array<Record<string, any>>>('/devtools/dsa');
export const fetchInterviewChallenges = () => apiFetch<Array<Record<string, any>>>('/devtools/interview/challenges');
export const evaluateInterviewSolution = (payload: { challenge_id: string; code: string }) =>
  apiFetch<Record<string, any>>('/devtools/interview/evaluate', { method: 'POST', body: JSON.stringify(payload) });
export const generateRoadmapTool = (payload: { track: string; experience_level: string; hours_per_week: number }) =>
  apiFetch<Record<string, any>>('/devtools/roadmap', { method: 'POST', body: JSON.stringify(payload) });

// --- Admin ---
export const fetchAdminOverview = () => apiFetch<Record<string, any>>('/admin/overview');
export const fetchAdminUsers = () => apiFetch<{ total: number; items: User[] }>('/admin/users');
export const updateAdminUser = (userId: string, payload: { role?: string; is_active?: boolean }) =>
  apiFetch<User>(`/admin/users/${userId}`, { method: 'PATCH', body: JSON.stringify(payload) });
export const fetchAdminAuditLogs = () => apiFetch<{ total: number; items: Array<Record<string, any>> }>('/admin/audit-logs');
