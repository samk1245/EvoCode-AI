import React, { useEffect, useState } from 'react';
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  Code2,
  Cpu,
  Dna,
  FolderGit2,
  Gauge,
  GitCompare,
  Layers,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  Terminal,
  TrendingUp,
  Wrench,
  Zap,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { fetchDashboardSummary, fetchProductivityAnalytics } from '../services/api';
import { AIStatus, DashboardSummary, OptimizationRun, ProductivityAnalytics } from '../types';
import { TiltCard3D } from '../components/ui/InteractiveCard3D';
import { DashboardSkeleton } from '../components/ui/Skeleton';

interface DashboardProps {
  runs: OptimizationRun[];
  aiStatus: AIStatus | null;
  onNavigate: (tab: string) => void;
  onSelectRun: (runId: string) => void;
  onOpenAuth: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({
  runs,
  aiStatus,
  onNavigate,
  onSelectRun,
  onOpenAuth,
}) => {
  const { user } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [analytics, setAnalytics] = useState<ProductivityAnalytics | null>(null);
  const [hoveredDay, setHoveredDay] = useState<number | null>(null);
  const [loadingSummary, setLoadingSummary] = useState(false);

  useEffect(() => {
    if (!user) {
      setSummary(null);
      setAnalytics(null);
      return;
    }
    let active = true;
    setLoadingSummary(true);
    Promise.all([fetchDashboardSummary(), fetchProductivityAnalytics()])
      .then(([sumRes, prodRes]) => {
        if (!active) return;
        setSummary(sumRes);
        setAnalytics(prodRes);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoadingSummary(false);
      });
    return () => {
      active = false;
    };
  }, [user]);

  const completedRuns = runs.filter((r) => r.status === 'COMPLETED');
  const bestOverallSpeedup = completedRuns.reduce(
    (max, r) => (r.best_speedup > max ? r.best_speedup : max),
    1.0
  );
  const totalVerifiedCandidates = runs.reduce(
    (sum, r) => sum + r.candidates.filter((c) => c.is_verified).length,
    0
  );

  if (user && loadingSummary && !summary) {
    return <DashboardSkeleton />;
  }

  const timeline = analytics?.timeline_14d || [];
  const maxDailyTotal = Math.max(1, ...timeline.map((d) => d.total));
  const avgScore = summary?.stats.avg_quality_score ?? null;
  const gaugePct = avgScore !== null ? avgScore : 0;
  const gaugeRadius = 38;
  const gaugeCircumference = 2 * Math.PI * gaugeRadius;
  const gaugeOffset = gaugeCircumference - (gaugePct / 100) * gaugeCircumference;

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <div className="relative overflow-hidden rounded-2xl glass-panel border border-emerald-500/25 p-5 sm:p-6 shadow-glass">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-24 -top-24 w-80 h-80 rounded-full bg-gradient-to-tr from-emerald-800/30 via-emerald-500/20 to-teal-400/15 blur-3xl"
        />
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div className="max-w-2xl space-y-2.5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/12 border border-emerald-500/35 text-emerald-700 dark:text-emerald-300 text-[11px] font-mono">
              <Sparkles className="w-3.5 h-3.5" />
              <span>
                {aiStatus?.live_llm_ready
                  ? `Live AI Engine Connected (${aiStatus.provider})`
                  : 'Multi-Language AST Engine + Evolutionary Optimizer'}
              </span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white tracking-tight">
              {user ? `Welcome back, ${user.full_name.split(' ')[0]}` : 'EvoCode AI Developer Platform'}
            </h1>

            <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
              Analyze multi-file architectures, detect bugs and CWE vulnerabilities across Python, TypeScript,
              Go, Rust & C++, compare code revisions, execute safely in isolated subprocesses, and evolve verified algorithms.
            </p>

            <div className="pt-1 flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => onNavigate('studio')}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-700 via-emerald-600 to-emerald-500 hover:opacity-95 text-white font-semibold text-xs flex items-center gap-2 shadow-lg shadow-emerald-600/25 transition-all"
              >
                <Bot className="w-4 h-4" />
                <span>Open AI Code Studio</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate('projects')}
                className="px-3.5 py-2 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/15 text-emerald-800 dark:text-emerald-200 text-xs font-medium border border-emerald-500/30 transition-colors flex items-center gap-1.5"
              >
                <FolderGit2 className="w-3.5 h-3.5 text-emerald-500" />
                <span>AI Project Builder</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate('lab')}
                className="px-3.5 py-2 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/15 text-emerald-800 dark:text-emerald-200 text-xs font-medium border border-emerald-500/30 transition-colors flex items-center gap-1.5"
              >
                <Dna className="w-3.5 h-3.5 text-emerald-500" />
                <span>Algorithm Lab</span>
              </button>
              {!user && (
                <button
                  type="button"
                  onClick={onOpenAuth}
                  className="px-3.5 py-2 rounded-xl bg-emerald-800 text-emerald-100 hover:bg-emerald-700 border border-emerald-600/40 text-xs font-semibold transition-colors"
                >
                  Sign In / Demo Workspace
                </button>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5 lg:w-72 shrink-0">
            {[
              { tab: 'studio', title: 'Review & Audit', sub: 'Multi-lang CWE + AST', icon: ShieldCheck, color: 'text-emerald-500' },
              { tab: 'devtools', title: 'DevTools Hub', sub: 'GitHub, SQL & Regex', icon: Terminal, color: 'text-emerald-400' },
              { tab: 'workflow3d', title: '3D Pipeline', sub: 'WebGL telemetry', icon: Sparkles, color: 'text-teal-400' },
              { tab: 'compare', title: 'Diff Matrix', sub: 'Versions & candidates', icon: GitCompare, color: 'text-emerald-600 dark:text-emerald-300' },
            ].map((sc) => {
              const Icon = sc.icon;
              return (
                <TiltCard3D key={sc.title} onClick={() => onNavigate(sc.tab)} className="p-3">
                  <Icon className={`w-4 h-4 ${sc.color} mb-1.5`} />
                  <div className="text-xs font-semibold text-slate-900 dark:text-white">{sc.title}</div>
                  <div className="text-[10px] text-slate-500 dark:text-slate-400">{sc.sub}</div>
                </TiltCard3D>
              );
            })}
          </div>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 perspective-stage">
        <TiltCard3D className="p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>{user ? 'Your Projects' : 'Optimization Runs'}</span>
            <FolderGit2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold font-mono tabular-nums text-slate-900 dark:text-white">
            {user ? summary?.stats.projects_total ?? user.projects_count : runs.length}
          </div>
          <div className="text-[11px] text-slate-500">
            {user ? `${summary?.stats.snippets_total ?? 0} saved snippets • ${summary?.stats.revisions_total ?? 0} revisions` : 'Seeded + personal runs'}
          </div>
        </TiltCard3D>

        <TiltCard3D className="p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>{user ? 'AI & Sandbox Telemetry' : 'Verified Candidates'}</span>
            <Zap className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold font-mono tabular-nums text-slate-900 dark:text-white">
            {user ? (summary?.stats.ai_requests_count ?? 0) + (summary?.stats.executions_count ?? 0) : totalVerifiedCandidates}
          </div>
          <div className="text-[11px] text-slate-500">
            {user ? `${summary?.stats.ai_requests_count ?? 0} AI • ${summary?.stats.executions_count ?? 0} sandbox` : '100% invariant verified'}
          </div>
        </TiltCard3D>

        <TiltCard3D className="p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Peak Speedup Measured</span>
            <TrendingUp className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold font-mono tabular-nums text-emerald-600 dark:text-emerald-400">
            {bestOverallSpeedup.toFixed(2)}x
          </div>
          <div className="text-[11px] text-slate-500">Verified against baseline</div>
        </TiltCard3D>

        <TiltCard3D className="p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>{user ? 'Saved AI Sessions' : 'Execution Isolation'}</span>
            <Cpu className="w-4 h-4 text-teal-500" />
          </div>
          <div className="text-2xl font-bold font-mono tabular-nums text-slate-900 dark:text-white">
            {user ? summary?.stats.conversations_total ?? 0 : 'Isolated'}
          </div>
          <div className="text-[11px] text-slate-500">
            {user ? `${summary?.stats.workspaces_count ?? 0} team workspace(s)` : 'AST Guard + Subprocess'}
          </div>
        </TiltCard3D>
      </div>

      {/* Productivity Analytics & Personal Workspace Grid */}
      {user && summary ? (
        <div className="space-y-6">
          {/* Analytics Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* 14-Day Telemetry Chart */}
            <div className="lg:col-span-6 rounded-2xl glass-panel p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                    <Activity className="w-4 h-4 text-emerald-500" />
                    <span>14-Day Engineering Activity</span>
                  </h2>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">
                    AI Studio requests vs isolated sandbox executions
                  </p>
                </div>
                <div className="flex items-center gap-3 text-[10px] font-mono">
                  <span className="flex items-center gap-1 text-emerald-600 dark:text-emerald-300">
                    <span className="w-2 h-2 rounded-full bg-emerald-400" /> AI Calls
                  </span>
                  <span className="flex items-center gap-1 text-emerald-800 dark:text-emerald-600">
                    <span className="w-2 h-2 rounded-full bg-emerald-700" /> Sandbox
                  </span>
                </div>
              </div>

              <div className="relative h-36 flex items-end gap-1.5 pt-4">
                {timeline.map((pt, idx) => {
                  const aiH = Math.round((pt.ai_calls / maxDailyTotal) * 100);
                  const sbH = Math.round((pt.sandbox_runs / maxDailyTotal) * 100);
                  const otherH = Math.round((pt.other / maxDailyTotal) * 100);
                  const isHovered = hoveredDay === idx;
                  return (
                    <div
                      key={pt.date}
                      onMouseEnter={() => setHoveredDay(idx)}
                      onMouseLeave={() => setHoveredDay(null)}
                      className="flex-1 h-full flex flex-col items-center justify-end gap-1 relative group cursor-pointer"
                    >
                      {isHovered && (
                        <div className="absolute -top-9 z-20 px-2 py-1 rounded-lg bg-[#050d09] border border-emerald-500/40 text-[10px] font-mono text-emerald-200 whitespace-nowrap shadow-lg">
                          {pt.date.slice(5)}: {pt.ai_calls} AI • {pt.sandbox_runs} run • {pt.other} ops
                        </div>
                      )}
                      <div className="w-full max-w-[20px] flex flex-col-reverse gap-0.5 items-stretch h-24 justify-start">
                        {pt.total === 0 ? (
                          <div className="h-1.5 rounded-full bg-emerald-500/15" />
                        ) : (
                          <>
                            {pt.ai_calls > 0 && (
                              <div
                                className="rounded-sm bg-emerald-400 transition-all"
                                style={{ height: `${Math.max(8, aiH)}%` }}
                              />
                            )}
                            {pt.sandbox_runs > 0 && (
                              <div
                                className="rounded-sm bg-emerald-700 transition-all"
                                style={{ height: `${Math.max(8, sbH)}%` }}
                              />
                            )}
                            {pt.other > 0 && (
                              <div
                                className="rounded-sm bg-teal-500/70 transition-all"
                                style={{ height: `${Math.max(6, otherH)}%` }}
                              />
                            )}
                          </>
                        )}
                      </div>
                      <span className="text-[9px] font-mono text-slate-400">
                        {idx % 2 === 0 ? pt.date.slice(8) : ''}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Code Quality Radial Gauge */}
            <div className="lg:col-span-3 rounded-2xl glass-panel p-5 flex flex-col justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Gauge className="w-4 h-4 text-emerald-500" />
                  <span>Code Quality Index</span>
                </h2>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  Average across saved snapshots
                </p>
              </div>

              <div className="flex items-center justify-center py-2">
                <div className="relative w-28 h-28 flex items-center justify-center">
                  <svg className="w-28 h-28 -rotate-90" viewBox="0 0 96 96">
                    <circle
                      cx="48"
                      cy="48"
                      r={gaugeRadius}
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="8"
                      className="text-emerald-500/15"
                    />
                    <circle
                      cx="48"
                      cy="48"
                      r={gaugeRadius}
                      fill="none"
                      stroke="url(#evoGreenGrad)"
                      strokeWidth="8"
                      strokeLinecap="round"
                      strokeDasharray={gaugeCircumference}
                      strokeDashoffset={gaugeOffset}
                    />
                    <defs>
                      <linearGradient id="evoGreenGrad" x1="0" y1="0" x2="1" y2="1">
                        <stop offset="0%" stopColor="#047857" />
                        <stop offset="100%" stopColor="#6ee7b7" />
                      </linearGradient>
                    </defs>
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <span className="text-xl font-bold font-mono tabular-nums text-slate-900 dark:text-white">
                      {avgScore !== null ? avgScore : '—'}
                    </span>
                    <span className="text-[10px] font-mono text-emerald-600 dark:text-emerald-400">
                      {avgScore !== null ? '/ 100' : 'No Snapshots'}
                    </span>
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={() => onNavigate('studio')}
                className="w-full py-1.5 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25 text-[11px] font-medium transition-colors"
              >
                Save & Score Snapshot in Studio
              </button>
            </div>

            {/* Language & Studio Mode Distribution */}
            <div className="lg:col-span-3 rounded-2xl glass-panel p-5 space-y-3">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Stack & AI Usage</h2>
              <div className="space-y-2">
                <div className="text-[10px] font-mono uppercase text-slate-400">Languages</div>
                {(summary.language_breakdown || []).length === 0 ? (
                  <p className="text-[11px] text-slate-500">Create projects or snippets to track languages.</p>
                ) : (
                  (summary.language_breakdown || []).slice(0, 4).map((l) => {
                    const maxL = Math.max(1, ...(summary.language_breakdown || []).map((x) => x.count));
                    return (
                      <div key={l.language} className="space-y-1 text-[11px] font-mono">
                        <div className="flex justify-between">
                          <span className="capitalize text-slate-700 dark:text-slate-200">{l.language}</span>
                          <span className="text-emerald-600 dark:text-emerald-400">{l.count}</span>
                        </div>
                        <div className="h-1.5 rounded-full bg-emerald-500/15 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-emerald-700 to-emerald-400"
                            style={{ width: `${Math.round((l.count / maxL) * 100)}%` }}
                          />
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              {(summary.mode_breakdown || []).length > 0 && (
                <div className="pt-2 border-t border-emerald-500/15 space-y-1.5">
                  <div className="text-[10px] font-mono uppercase text-slate-400">Top Studio Modes</div>
                  <div className="flex flex-wrap gap-1.5">
                    {(summary.mode_breakdown || []).slice(0, 5).map((m) => (
                      <span
                        key={m.mode}
                        className="px-2 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/25 text-[10px] font-mono text-emerald-700 dark:text-emerald-300"
                      >
                        {m.mode} ({m.count})
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Recent Projects + Progress */}
            <div className="lg:col-span-2 rounded-2xl glass-panel p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-bold text-slate-900 dark:text-white">Recent Projects & Completion</h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400">User-isolated scaffolds and active builds</p>
                </div>
                <button
                  type="button"
                  onClick={() => onNavigate('projects')}
                  className="text-xs text-emerald-600 dark:text-emerald-400 hover:underline font-medium flex items-center gap-1"
                >
                  <span>Open Builder</span>
                  <ArrowRight className="w-3 h-3" />
                </button>
              </div>

              {summary.recent_projects.length === 0 ? (
                <div className="p-6 rounded-xl border border-dashed border-emerald-500/30 text-center space-y-2">
                  <FolderGit2 className="w-7 h-7 text-emerald-500/60 mx-auto" />
                  <p className="text-xs text-slate-500">No projects yet. Generate a FastAPI, React, or CLI starter in seconds.</p>
                  <button
                    type="button"
                    onClick={() => onNavigate('projects')}
                    className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-semibold text-xs"
                  >
                    Create First Project
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {summary.recent_projects.map((p) => (
                    <div
                      key={p.id}
                      onClick={() => onNavigate('projects')}
                      className="p-3.5 rounded-xl bg-emerald-50/60 dark:bg-[#050d09]/70 border border-emerald-500/15 dark:border-emerald-900/60 hover:border-emerald-500/45 cursor-pointer transition-colors space-y-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-bold text-slate-900 dark:text-white truncate">{p.name}</span>
                        <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 uppercase">
                          {p.language}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-1">{p.description}</p>
                      <div className="space-y-1">
                        <div className="flex justify-between text-[10px] font-mono text-slate-500">
                          <span className="capitalize">{p.status}</span>
                          <span>{p.completion_pct}%</span>
                        </div>
                        <div className="h-1.5 rounded-full bg-emerald-950/15 dark:bg-emerald-950/80 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-emerald-700 to-emerald-400"
                            style={{ width: `${p.completion_pct}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Right Column: Recommendations + Recent Conversations & Snippets */}
            <div className="space-y-4">
              <div className="rounded-2xl glass-panel p-5 space-y-3">
                <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-emerald-500" />
                  <span>Personalized Next Steps</span>
                </h2>
                <div className="space-y-2.5">
                  {summary.recommendations.map((rec) => (
                    <div
                      key={rec.id}
                      className="p-3 rounded-xl bg-emerald-50/60 dark:bg-[#050d09]/70 border border-emerald-500/15 dark:border-emerald-900/60 space-y-1.5"
                    >
                      <div className="text-xs font-semibold text-slate-800 dark:text-slate-100">{rec.title}</div>
                      <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">{rec.description}</p>
                      <button
                        type="button"
                        onClick={() => onNavigate(rec.action_tab)}
                        className="text-[11px] font-semibold text-emerald-600 dark:text-emerald-400 hover:underline inline-flex items-center gap-1"
                      >
                        <span>{rec.cta}</span>
                        <ArrowRight className="w-3 h-3" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl glass-panel p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                    <MessageSquare className="w-4 h-4 text-emerald-500" />
                    <span>Recent AI & Snippets</span>
                  </h2>
                  <button
                    type="button"
                    onClick={() => onNavigate('studio')}
                    className="text-[11px] text-emerald-600 dark:text-emerald-400 hover:underline"
                  >
                    Studio
                  </button>
                </div>
                {summary.recent_conversations.length === 0 && summary.recent_snippets.length === 0 ? (
                  <p className="text-xs text-slate-500">No saved conversations or snippets yet.</p>
                ) : (
                  <div className="space-y-2 text-xs">
                    {summary.recent_conversations.slice(0, 3).map((c) => (
                      <button
                        key={c.id}
                        type="button"
                        onClick={() => onNavigate('studio')}
                        className="w-full flex items-center justify-between p-2.5 rounded-xl bg-emerald-50/60 dark:bg-[#050d09]/70 border border-emerald-500/15 dark:border-emerald-900/60 hover:border-emerald-500/45 text-left"
                      >
                        <span className="truncate font-medium text-slate-800 dark:text-slate-200">{c.title}</span>
                        <span className="text-[10px] font-mono text-emerald-600 dark:text-emerald-400 ml-2 shrink-0">{c.mode}</span>
                      </button>
                    ))}
                    {summary.recent_snippets.slice(0, 2).map((s) => (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => onNavigate('devtools')}
                        className="w-full flex items-center justify-between p-2.5 rounded-xl bg-emerald-50/60 dark:bg-[#050d09]/70 border border-emerald-500/15 dark:border-emerald-900/60 hover:border-emerald-500/45 text-left"
                      >
                        <span className="flex items-center gap-1.5 truncate text-slate-700 dark:text-slate-300">
                          <Code2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                          <span className="truncate">{s.title}</span>
                        </span>
                        <span className="text-[10px] font-mono text-slate-500 ml-2 shrink-0">{s.language}</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-2xl glass-panel p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border border-emerald-500/30">
          <div className="space-y-1">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Wrench className="w-4 h-4 text-emerald-500" />
              <span>Sign in to unlock Private Projects, Analytics Charts, Version History & DevTools</span>
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              All accounts have strict data isolation. Use instant Demo Login or create your own account in 5 seconds.
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenAuth}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-700 to-emerald-500 text-white text-xs font-semibold shrink-0"
          >
            Sign In / Register
          </button>
        </div>
      )}

      {/* Recent Optimization Runs Table */}
      <div className="rounded-2xl glass-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-emerald-500/15 dark:border-emerald-900/50 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-emerald-500" />
              <span>Autonomous Optimization Runs</span>
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Verified evolutionary search executions (public demos + your private/workspace runs)
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('runs')}
            className="text-xs text-emerald-600 dark:text-emerald-400 hover:underline font-medium flex items-center gap-1"
          >
            <span>Explore Runs</span>
            <ArrowRight className="w-3 h-3" />
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-emerald-50/70 dark:bg-[#050d09]/80 text-slate-500 dark:text-slate-400 font-mono border-b border-emerald-500/15 dark:border-emerald-900/50">
              <tr>
                <th className="px-5 py-3">RUN TITLE</th>
                <th className="px-5 py-3">FAMILY</th>
                <th className="px-5 py-3">STATUS</th>
                <th className="px-5 py-3">CANDIDATES</th>
                <th className="px-5 py-3">BEST SPEEDUP</th>
                <th className="px-5 py-3 text-right">ACTION</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-emerald-500/10 dark:divide-emerald-950/60 font-mono">
              {runs.slice(0, 5).map((run) => (
                <tr key={run.id} className="hover:bg-emerald-500/5 transition-colors">
                  <td className="px-5 py-3.5 font-medium text-slate-800 dark:text-slate-200">{run.title}</td>
                  <td className="px-5 py-3.5 text-slate-500 dark:text-slate-400 capitalize">{run.algorithm_family}</td>
                  <td className="px-5 py-3.5">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                        run.status === 'COMPLETED'
                          ? 'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border border-emerald-500/35'
                          : run.status === 'RUNNING'
                          ? 'bg-amber-500/10 text-amber-500 border border-amber-500/30 animate-pulse'
                          : 'bg-rose-500/10 text-rose-500 border border-rose-500/30'
                      }`}
                    >
                      {run.status === 'COMPLETED' && <CheckCircle2 className="w-3 h-3" />}
                      {run.status}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-slate-500 dark:text-slate-400">{run.candidates.length}</td>
                  <td className="px-5 py-3.5 text-emerald-600 dark:text-emerald-400 font-bold">{run.best_speedup.toFixed(2)}x</td>
                  <td className="px-5 py-3.5 text-right">
                    <button
                      type="button"
                      onClick={() => {
                        onSelectRun(run.id);
                        onNavigate('runs');
                      }}
                      className="text-xs text-emerald-600 dark:text-emerald-400 hover:underline"
                    >
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
