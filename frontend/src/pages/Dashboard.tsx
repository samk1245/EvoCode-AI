import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Code2,
  Cpu,
  Dna,
  FolderGit2,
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
import { fetchDashboardSummary } from '../services/api';
import { AIStatus, DashboardSummary, OptimizationRun } from '../types';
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
  const [loadingSummary, setLoadingSummary] = useState(false);

  useEffect(() => {
    if (!user) {
      setSummary(null);
      return;
    }
    let active = true;
    setLoadingSummary(true);
    fetchDashboardSummary()
      .then((res) => {
        if (active) setSummary(res);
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

  const maxActivity = Math.max(
    1,
    ...(summary?.activity_series?.map((d) => d.actions) || [1])
  );

  return (
    <div className="space-y-6">
      {/* Personalized Hero Welcome Banner */}
      <div className="relative overflow-hidden rounded-2xl glass-panel border border-cyan-500/25 p-6 shadow-glass dark:shadow-glass">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-24 -top-24 w-72 h-72 rounded-full bg-gradient-to-tr from-cyan-500/20 via-blue-500/15 to-violet-600/20 blur-3xl"
        />
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div className="max-w-2xl space-y-2.5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-600 dark:text-cyan-300 text-[11px] font-mono">
              <Sparkles className="w-3.5 h-3.5" />
              <span>
                {aiStatus?.live_llm_ready
                  ? `Live AI Engine Connected (${aiStatus.provider})`
                  : 'AST Engine + Evolutionary Optimizer Active'}
              </span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white tracking-tight">
              {user ? `Welcome back, ${user.full_name.split(' ')[0]}` : 'EvoCode AI Developer Studio'}
            </h1>

            <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
              Generate, review, security-audit, and debug code in AI Studio, scaffold complete multi-file
              projects, execute Python safely inside an isolated subprocess sandbox, or evolve faster
              algorithms with mathematical verification.
            </p>

            <div className="pt-1 flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => onNavigate('studio')}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:opacity-95 text-white font-semibold text-xs flex items-center gap-2 shadow-lg shadow-cyan-500/20 transition-all"
              >
                <Bot className="w-4 h-4" />
                <span>Open AI Code Studio</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate('projects')}
                className="px-3.5 py-2 rounded-xl bg-slate-200/70 dark:bg-slate-800/80 hover:border-cyan-500/40 text-slate-800 dark:text-slate-100 text-xs font-medium border border-slate-300/70 dark:border-slate-700 transition-colors flex items-center gap-1.5"
              >
                <FolderGit2 className="w-3.5 h-3.5 text-violet-500" />
                <span>AI Project Builder</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate('lab')}
                className="px-3.5 py-2 rounded-xl bg-slate-200/70 dark:bg-slate-800/80 hover:border-cyan-500/40 text-slate-800 dark:text-slate-100 text-xs font-medium border border-slate-300/70 dark:border-slate-700 transition-colors flex items-center gap-1.5"
              >
                <Dna className="w-3.5 h-3.5 text-cyan-500" />
                <span>Algorithm Lab</span>
              </button>
              {!user && (
                <button
                  type="button"
                  onClick={onOpenAuth}
                  className="px-3.5 py-2 rounded-xl bg-violet-500/15 hover:bg-violet-500/25 text-violet-700 dark:text-violet-300 border border-violet-500/35 text-xs font-semibold transition-colors"
                >
                  Sign In / Create Workspace
                </button>
              )}
            </div>
          </div>

          {/* Quick Tool Shortcuts */}
          <div className="grid grid-cols-2 gap-2.5 lg:w-72 shrink-0">
            {[
              { tab: 'studio', title: 'Security Scan', sub: 'AST + CWE audit', icon: ShieldCheck, color: 'text-emerald-400' },
              { tab: 'devtools', title: 'SQL & Regex', sub: 'Live test sandbox', icon: Terminal, color: 'text-cyan-400' },
              { tab: 'workflow3d', title: '3D Pipeline', sub: 'WebGL telemetry', icon: Sparkles, color: 'text-violet-400' },
              { tab: 'compare', title: 'Diff Matrix', sub: 'Baseline vs candidate', icon: GitCompare, color: 'text-amber-400' },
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
            <FolderGit2 className="w-4 h-4 text-violet-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white">
            {user ? summary?.stats.projects_total ?? user.projects_count : runs.length}
          </div>
          <div className="text-[11px] text-slate-500">
            {user ? `${summary?.stats.snippets_total ?? 0} saved snippets` : 'Seeded + personal runs'}
          </div>
        </TiltCard3D>

        <TiltCard3D className="p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>{user ? 'AI & Sandbox Runs' : 'Verified Candidates'}</span>
            <Zap className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white">
            {user ? (summary?.stats.ai_requests_count ?? 0) + (summary?.stats.executions_count ?? 0) : totalVerifiedCandidates}
          </div>
          <div className="text-[11px] text-slate-500">
            {user ? `${summary?.stats.ai_requests_count ?? 0} AI • ${summary?.stats.executions_count ?? 0} sandbox` : '100% invariant verified'}
          </div>
        </TiltCard3D>

        <TiltCard3D className="p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Peak Speedup Measured</span>
            <TrendingUp className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white">
            {bestOverallSpeedup.toFixed(2)}x
          </div>
          <div className="text-[11px] text-slate-500">Relative to reference baseline</div>
        </TiltCard3D>

        <TiltCard3D className="p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>{user ? 'Saved AI Sessions' : 'Execution Isolation'}</span>
            <Cpu className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white">
            {user ? summary?.stats.conversations_total ?? 0 : 'Isolated'}
          </div>
          <div className="text-[11px] text-slate-500">
            {user ? `${summary?.stats.workspaces_count ?? 0} team workspace(s)` : 'AST Guard + Subprocess'}
          </div>
        </TiltCard3D>
      </div>

      {/* Authenticated Personal Workspace Grid */}
      {user && summary ? (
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
                className="text-xs text-cyan-600 dark:text-cyan-400 hover:underline font-medium flex items-center gap-1"
              >
                <span>Open Builder</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>

            {summary.recent_projects.length === 0 ? (
              <div className="p-6 rounded-xl border border-dashed border-slate-300 dark:border-slate-800 text-center space-y-2">
                <FolderGit2 className="w-7 h-7 text-slate-400 mx-auto" />
                <p className="text-xs text-slate-500">No projects yet. Generate a FastAPI, React, or CLI starter in seconds.</p>
                <button
                  type="button"
                  onClick={() => onNavigate('projects')}
                  className="px-3 py-1.5 rounded-lg bg-cyan-500 text-slate-950 font-semibold text-xs"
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
                    className="p-3.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 hover:border-cyan-500/40 cursor-pointer transition-colors space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-slate-900 dark:text-white truncate">{p.name}</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-600 dark:text-cyan-300 uppercase">
                        {p.language}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-1">{p.description}</p>
                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] font-mono text-slate-500">
                        <span className="capitalize">{p.status}</span>
                        <span>{p.completion_pct}%</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-violet-500"
                          style={{ width: `${p.completion_pct}%` }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* 7-Day Coding Activity Spark Bars */}
            <div className="pt-2 border-t border-slate-200 dark:border-slate-800/80">
              <div className="flex items-center justify-between text-xs mb-2">
                <span className="font-semibold text-slate-800 dark:text-slate-200">7-Day Coding & Sandbox Activity</span>
                <span className="text-[10px] font-mono text-slate-500">Audit Events</span>
              </div>
              <div className="grid grid-cols-7 gap-2 items-end h-16">
                {summary.activity_series.map((pt) => {
                  const pct = Math.max(12, Math.round((pt.actions / maxActivity) * 100));
                  return (
                    <div key={pt.date} className="flex flex-col items-center gap-1 h-full justify-end">
                      <div
                        title={`${pt.date}: ${pt.actions} actions`}
                        className="w-full max-w-[32px] rounded-t-md bg-gradient-to-t from-cyan-500/70 to-violet-500/80 transition-all"
                        style={{ height: `${pt.actions === 0 ? 10 : pct}%` }}
                      />
                      <span className="text-[9px] font-mono text-slate-500">{pt.date.slice(5)}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Right Column: Recommendations + Recent Conversations & Snippets */}
          <div className="space-y-4">
            <div className="rounded-2xl glass-panel p-5 space-y-3">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cyan-400" />
                <span>Personalized Next Steps</span>
              </h2>
              <div className="space-y-2.5">
                {summary.recommendations.map((rec) => (
                  <div
                    key={rec.id}
                    className="p-3 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-1.5"
                  >
                    <div className="text-xs font-semibold text-slate-800 dark:text-slate-100">{rec.title}</div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">{rec.description}</p>
                    <button
                      type="button"
                      onClick={() => onNavigate(rec.action_tab)}
                      className="text-[11px] font-semibold text-cyan-600 dark:text-cyan-400 hover:underline inline-flex items-center gap-1"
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
                  <MessageSquare className="w-4 h-4 text-violet-400" />
                  <span>Recent AI & Snippets</span>
                </h2>
                <button
                  type="button"
                  onClick={() => onNavigate('studio')}
                  className="text-[11px] text-cyan-500 hover:underline"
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
                      className="w-full flex items-center justify-between p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/50 border border-slate-200 dark:border-slate-800 hover:border-cyan-500/40 text-left"
                    >
                      <span className="truncate font-medium text-slate-800 dark:text-slate-200">{c.title}</span>
                      <span className="text-[10px] font-mono text-cyan-500 ml-2 shrink-0">{c.mode}</span>
                    </button>
                  ))}
                  {summary.recent_snippets.slice(0, 2).map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => onNavigate('devtools')}
                      className="w-full flex items-center justify-between p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/50 border border-slate-200 dark:border-slate-800 hover:border-violet-500/40 text-left"
                    >
                      <span className="flex items-center gap-1.5 truncate text-slate-700 dark:text-slate-300">
                        <Code2 className="w-3.5 h-3.5 text-violet-400 shrink-0" />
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
      ) : (
        <div className="rounded-2xl glass-panel p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border border-violet-500/25">
          <div className="space-y-1">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Wrench className="w-4 h-4 text-violet-400" />
              <span>Sign in to unlock Private Projects, AI History, Snippets & DevTools</span>
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              All accounts have strict data isolation. Use instant Demo Login or create your own account in 5 seconds.
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenAuth}
            className="px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold shrink-0"
          >
            Sign In / Register
          </button>
        </div>
      )}

      {/* Recent Optimization Runs Table */}
      <div className="rounded-2xl glass-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-cyan-400" />
              <span>Autonomous Optimization Runs</span>
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Verified evolutionary search executions (public demos + your private/workspace runs)
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('runs')}
            className="text-xs text-cyan-600 dark:text-cyan-400 hover:underline font-medium flex items-center gap-1"
          >
            <span>Explore Runs</span>
            <ArrowRight className="w-3 h-3" />
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100/80 dark:bg-slate-950/60 text-slate-500 dark:text-slate-400 font-mono border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-5 py-3">RUN TITLE</th>
                <th className="px-5 py-3">FAMILY</th>
                <th className="px-5 py-3">STATUS</th>
                <th className="px-5 py-3">CANDIDATES</th>
                <th className="px-5 py-3">BEST SPEEDUP</th>
                <th className="px-5 py-3 text-right">ACTION</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/70 dark:divide-slate-800/60 font-mono">
              {runs.slice(0, 5).map((run) => (
                <tr key={run.id} className="hover:bg-slate-200/40 dark:hover:bg-slate-800/30 transition-colors">
                  <td className="px-5 py-3.5 font-medium text-slate-800 dark:text-slate-200">{run.title}</td>
                  <td className="px-5 py-3.5 text-slate-500 dark:text-slate-400 capitalize">{run.algorithm_family}</td>
                  <td className="px-5 py-3.5">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                        run.status === 'COMPLETED'
                          ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30'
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
                  <td className="px-5 py-3.5 text-cyan-600 dark:text-cyan-400 font-bold">{run.best_speedup.toFixed(2)}x</td>
                  <td className="px-5 py-3.5 text-right">
                    <button
                      type="button"
                      onClick={() => {
                        onSelectRun(run.id);
                        onNavigate('runs');
                      }}
                      className="text-xs text-cyan-600 dark:text-cyan-400 hover:underline"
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
