import React, { useState } from 'react';
import { OptimizationRun } from '../types';
import { 
  GitCompare, 
  TrendingUp, 
  CheckCircle2, 
  FileCode2, 
  Sparkles
} from 'lucide-react';

interface CandidateCompareProps {
  runs: OptimizationRun[];
}

export const CandidateCompare: React.FC<CandidateCompareProps> = ({ runs }) => {
  const [selectedRunId, setSelectedRunId] = useState<string>(runs[0]?.id || '');
  const activeRun = runs.find((r) => r.id === selectedRunId) || runs[0];

  const [selectedCandidateId, setSelectedCandidateId] = useState<string>(
    activeRun?.candidates[0]?.id || ''
  );

  const activeCandidate = activeRun?.candidates.find(
    (c) => c.id === selectedCandidateId
  ) || activeRun?.candidates[0];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <GitCompare className="w-5 h-5 text-cyan-400" />
          Algorithmic Diff & Candidate Matrix
        </h1>
        <p className="text-xs text-slate-400">
          Side-by-side differential inspection of baseline implementations versus optimized candidate variations.
        </p>
      </div>

      {/* Selectors Bar */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-2">
          <label className="text-xs text-slate-400 font-medium">Select Experiment Run</label>
          <select
            value={activeRun?.id || ''}
            onChange={(e) => {
              setSelectedRunId(e.target.value);
              const r = runs.find((x) => x.id === e.target.value);
              if (r && r.candidates.length > 0) {
                setSelectedCandidateId(r.candidates[0].id);
              }
            }}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
          >
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title} ({r.algorithm_family})
              </option>
            ))}
          </select>
        </div>

        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-2">
          <label className="text-xs text-slate-400 font-medium">Select Evolved Candidate to Compare</label>
          <select
            value={activeCandidate?.id || ''}
            onChange={(e) => setSelectedCandidateId(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
          >
            {activeRun?.candidates.map((cand) => (
              <option key={cand.id} value={cand.id}>
                {cand.id} (Gen {cand.generation} — Speedup: {cand.speedup_vs_baseline?.toFixed(2) || '1.00'}x)
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Performance Delta Banner */}
      {activeCandidate && (
        <div className="p-5 rounded-2xl border border-cyan-500/30 bg-gradient-to-r from-slate-900 via-cyan-950/20 to-slate-900 grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-400 uppercase">Throughput Multiplier</div>
            <div className="text-2xl font-bold font-mono text-cyan-400 flex items-center gap-1.5">
              <span>{activeCandidate.speedup_vs_baseline?.toFixed(2) || '1.00'}x</span>
              <TrendingUp className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-[11px] text-slate-400">Relative to reference baseline</div>
          </div>

          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-400 uppercase">Latency Duration</div>
            <div className="text-2xl font-bold font-mono text-white">
              {activeCandidate.median_duration_ms?.toFixed(3) || '—'} ms
            </div>
            <div className="text-[11px] text-slate-400">Median execution time (p50)</div>
          </div>

          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-400 uppercase">Heap Memory</div>
            <div className="text-2xl font-bold font-mono text-emerald-400">
              {activeCandidate.peak_memory_kb?.toFixed(1) || '—'} KB
            </div>
            <div className="text-[11px] text-slate-400">Peak traced footprint</div>
          </div>

          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-400 uppercase">Verification Audit</div>
            <div className="text-lg font-bold font-mono text-emerald-400 flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" />
              <span>{activeCandidate.verification_pass_rate}% Passed</span>
            </div>
            <div className="text-[11px] text-slate-400">Zero invariant breaches</div>
          </div>
        </div>
      )}

      {/* Side-by-side Code Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Baseline Code */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden flex flex-col h-[460px]">
          <div className="px-4 py-3 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-mono text-slate-300">
              <FileCode2 className="w-4 h-4 text-slate-400" />
              <span>Baseline Implementation ({activeRun?.baseline_entrypoint || 'sort'})</span>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">
              Original Reference
            </span>
          </div>

          <pre className="flex-1 p-4 bg-slate-950/90 text-slate-300 font-mono text-xs overflow-auto leading-relaxed">
            <code>{activeRun?.baseline_code || '# No baseline loaded'}</code>
          </pre>
        </div>

        {/* Evolved Candidate Code */}
        <div className="rounded-xl border border-cyan-500/30 bg-slate-900/60 overflow-hidden flex flex-col h-[460px]">
          <div className="px-4 py-3 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-mono text-cyan-300">
              <Sparkles className="w-4 h-4 text-cyan-400" />
              <span>Evolved Candidate ({activeCandidate?.id || 'cand_0'})</span>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800/60 font-semibold">
              Generation {activeCandidate?.generation ?? 0}
            </span>
          </div>

          <pre className="flex-1 p-4 bg-slate-950/90 text-cyan-300 font-mono text-xs overflow-auto leading-relaxed">
            <code>{activeCandidate?.source_code || '# No candidate selected'}</code>
          </pre>

          {activeCandidate?.transformations && activeCandidate.transformations.length > 0 && (
            <div className="px-4 py-2 bg-slate-950/90 border-t border-slate-800 text-[10px] font-mono text-slate-400 flex items-center gap-2 overflow-x-auto">
              <span className="text-slate-500 uppercase">AST Applied:</span>
              {activeCandidate.transformations.map((t, i) => (
                <span key={i} className="px-2 py-0.5 rounded bg-slate-800 text-cyan-300">
                  {t}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
