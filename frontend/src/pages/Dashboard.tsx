import React from 'react';
import { OptimizationRun } from '../types';
import { ThreeWorkflow3D } from '../components/ThreeWorkflow3D';
import { 
  CheckCircle2, 
  Layers, 
  TrendingUp, 
  ArrowRight,
  ShieldAlert,
  Clock,
  Sparkles,
  GitCompare
} from 'lucide-react';

interface DashboardProps {
  runs: OptimizationRun[];
  onNavigate: (tab: string) => void;
  onSelectRun: (runId: string) => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ runs, onNavigate, onSelectRun }) => {
  const completedRuns = runs.filter(r => r.status === 'COMPLETED');
  const bestOverallSpeedup = completedRuns.reduce(
    (max, r) => (r.best_speedup > max ? r.best_speedup : max),
    1.0
  );
  const totalVerifiedCandidates = runs.reduce(
    (sum, r) => sum + r.candidates.filter(c => c.is_verified).length,
    0
  );

  return (
    <div className="space-y-6">
      {/* Hero Welcome banner */}
      <div className="relative overflow-hidden rounded-2xl border border-cyan-500/20 bg-gradient-to-r from-cyan-950/40 via-slate-900 to-slate-900 p-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 text-xs font-mono">
            <Sparkles className="w-3.5 h-3.5" />
            Autonomous Optimization Architecture
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            EvoCode AI Engine Studio
          </h1>
          <p className="text-sm text-slate-300 leading-relaxed">
            Discover verified, higher-performance algorithmic implementations through
            evolutionary AST mutation, property-based testing, and high-precision empirical benchmarking.
          </p>
          <div className="pt-2 flex flex-wrap items-center gap-3">
            <button
              onClick={() => onNavigate('lab')}
              className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-xs transition-colors flex items-center gap-2 shadow-lg shadow-cyan-500/20"
            >
              <span>Launch Algorithm Lab</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onNavigate('workflow3d')}
              className="px-4 py-2 rounded-lg bg-cyan-950/80 hover:bg-cyan-900 text-cyan-300 text-xs border border-cyan-800 transition-colors flex items-center gap-2 font-mono"
            >
              <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
              <span>Explore 3D Holographic Pipeline</span>
            </button>
            <button
              onClick={() => onNavigate('compare')}
              className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs border border-slate-700 transition-colors flex items-center gap-1.5"
            >
              <GitCompare className="w-3.5 h-3.5" />
              <span>Candidate Diff Matrix</span>
            </button>
            <button
              onClick={() => onNavigate('library')}
              className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs border border-slate-700 transition-colors"
            >
              Algorithm Catalog
            </button>
          </div>
        </div>
      </div>

      {/* 3D Holographic Pipeline Section */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-400" />
              <span>Interactive 3D Autonomous Optimization Pipeline</span>
            </h2>
            <p className="text-xs text-slate-400">
              WebGL-rendered 3D spatial flow. Click any node to inspect telemetry or drag to rotate camera.
            </p>
          </div>
          <button
            onClick={() => onNavigate('workflow3d')}
            className="text-xs text-cyan-400 hover:text-cyan-300 font-medium flex items-center gap-1 font-mono"
          >
            <span>Expanded 3D Studio</span>
            <ArrowRight className="w-3 h-3" />
          </button>
        </div>
        <ThreeWorkflow3D heightClass="h-[440px]" />
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Total Experiments</span>
            <Layers className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-white">{runs.length}</div>
          <div className="text-[11px] text-slate-500">Autonomous optimization runs</div>
        </div>

        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Verified Solutions</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-white">{totalVerifiedCandidates}</div>
          <div className="text-[11px] text-slate-500">Passing 100% property suites</div>
        </div>

        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Peak Speedup Measured</span>
            <TrendingUp className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-white">
            {bestOverallSpeedup.toFixed(2)}x
          </div>
          <div className="text-[11px] text-slate-500">Relative to baseline reference</div>
        </div>

        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Sandbox Isolation</span>
            <ShieldAlert className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-white">AST Guarded</div>
          <div className="text-[11px] text-slate-500">Zero unauthorized OS/Socket ops</div>
        </div>
      </div>

      {/* Recent Runs Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/40 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-white">Recent Optimization Runs</h2>
            <p className="text-xs text-slate-400">Continuous evolutionary search executions</p>
          </div>
          <button
            onClick={() => onNavigate('runs')}
            className="text-xs text-cyan-400 hover:text-cyan-300 font-medium flex items-center gap-1"
          >
            <span>View All Runs</span>
            <ArrowRight className="w-3 h-3" />
          </button>
        </div>

        {runs.length === 0 ? (
          <div className="p-8 text-center space-y-3">
            <Clock className="w-8 h-8 text-slate-600 mx-auto" />
            <p className="text-sm text-slate-400">No runs launched yet.</p>
            <button
              onClick={() => onNavigate('lab')}
              className="px-3 py-1.5 rounded-lg bg-cyan-500 text-slate-950 font-medium text-xs"
            >
              Launch First Optimization
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/60 text-slate-400 font-mono border-b border-slate-800">
                <tr>
                  <th className="px-5 py-3">RUN TITLE</th>
                  <th className="px-5 py-3">FAMILY</th>
                  <th className="px-5 py-3">STATUS</th>
                  <th className="px-5 py-3">CANDIDATES</th>
                  <th className="px-5 py-3">BEST SPEEDUP</th>
                  <th className="px-5 py-3 text-right">ACTION</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {runs.slice(0, 5).map((run) => (
                  <tr key={run.id} className="hover:bg-slate-800/30 transition-colors">
                    <td className="px-5 py-3.5 font-medium text-slate-200">
                      {run.title}
                    </td>
                    <td className="px-5 py-3.5 text-slate-400 capitalize">
                      {run.algorithm_family}
                    </td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`inline-flex px-2 py-0.5 rounded text-[11px] font-semibold ${
                          run.status === 'COMPLETED'
                            ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                            : run.status === 'RUNNING'
                            ? 'bg-amber-500/10 text-amber-400 border border-amber-500/30 animate-pulse'
                            : 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
                        }`}
                      >
                        {run.status}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-slate-400">
                      {run.candidates.length} generated
                    </td>
                    <td className="px-5 py-3.5 text-cyan-400 font-bold">
                      {run.best_speedup.toFixed(2)}x
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        onClick={() => {
                          onSelectRun(run.id);
                          onNavigate('runs');
                        }}
                        className="text-xs text-slate-400 hover:text-cyan-400 transition-colors"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
