import React, { useEffect, useState } from 'react';
import { OptimizationRun } from '../types';
import { CheckCircle2, GitCompare, TrendingUp } from 'lucide-react';
import { CodeEditor } from '../components/CodeEditor';

interface CandidateCompareProps {
  runs: OptimizationRun[];
}

export const CandidateCompare: React.FC<CandidateCompareProps> = ({ runs }) => {
  const [selectedRunId, setSelectedRunId] = useState<string>(runs[0]?.id || '');
  const activeRun = runs.find((r) => r.id === selectedRunId) || runs[0];

  const [selectedCandidateId, setSelectedCandidateId] = useState<string>(
    activeRun?.candidates[0]?.id || ''
  );

  useEffect(() => {
    if (!selectedRunId && runs.length > 0) {
      setSelectedRunId(runs[0].id);
      if (runs[0].candidates.length > 0) {
        setSelectedCandidateId(runs[0].candidates[0].id);
      }
    }
  }, [runs, selectedRunId]);

  const activeCandidate =
    activeRun?.candidates.find((c) => c.id === selectedCandidateId) || activeRun?.candidates[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <GitCompare className="w-5 h-5 text-cyan-400" />
          <span>Algorithmic Diff & Candidate Matrix</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Side-by-side differential inspection of baseline implementations versus evolved candidates.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-4 rounded-2xl glass-panel space-y-2">
          <label className="text-xs text-slate-500 font-medium">Select Experiment Run</label>
          <select
            value={activeRun?.id || ''}
            onChange={(e) => {
              setSelectedRunId(e.target.value);
              const r = runs.find((x) => x.id === e.target.value);
              setSelectedCandidateId(r?.candidates[0]?.id || '');
            }}
            className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
          >
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title} ({r.algorithm_family})
              </option>
            ))}
          </select>
        </div>

        <div className="p-4 rounded-2xl glass-panel space-y-2">
          <label className="text-xs text-slate-500 font-medium">Select Evolved Candidate</label>
          <select
            value={activeCandidate?.id || ''}
            onChange={(e) => setSelectedCandidateId(e.target.value)}
            className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
          >
            {activeRun?.candidates.map((cand) => (
              <option key={cand.id} value={cand.id}>
                {cand.id} (Gen {cand.generation} — Speedup: {cand.speedup_vs_baseline?.toFixed(2) || '1.00'}x)
              </option>
            ))}
          </select>
        </div>
      </div>

      {activeCandidate && (
        <div className="p-5 rounded-2xl glass-panel border border-cyan-500/30 grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-500 uppercase">Throughput Multiplier</div>
            <div className="text-2xl font-bold font-mono text-cyan-400 flex items-center gap-1.5">
              <span>{activeCandidate.speedup_vs_baseline?.toFixed(2) || '1.00'}x</span>
              <TrendingUp className="w-4 h-4 text-emerald-400" />
            </div>
          </div>

          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-500 uppercase">Latency Duration</div>
            <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white">
              {activeCandidate.median_duration_ms?.toFixed(3) || '—'} ms
            </div>
          </div>

          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-500 uppercase">Heap Memory</div>
            <div className="text-2xl font-bold font-mono text-emerald-400">
              {activeCandidate.peak_memory_kb?.toFixed(1) || '—'} KB
            </div>
          </div>

          <div className="space-y-1">
            <div className="text-[10px] font-mono text-slate-500 uppercase">Verification Audit</div>
            <div className="text-lg font-bold font-mono text-emerald-400 flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" />
              <span>{activeCandidate.verification_pass_rate}% Passed</span>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <CodeEditor
          value={activeRun?.baseline_code || '# No baseline loaded'}
          readOnly
          language="python"
          filename={`baseline_${activeRun?.baseline_entrypoint || 'sort'}.py`}
          height="400px"
        />

        <div className="space-y-2">
          <CodeEditor
            value={activeCandidate?.source_code || '# No candidate selected'}
            readOnly
            language="python"
            filename={`evolved_gen${activeCandidate?.generation ?? 0}.py`}
            height="400px"
          />
          {activeCandidate?.transformations && activeCandidate.transformations.length > 0 && (
            <div className="px-3 py-2 rounded-xl glass-panel text-[10px] font-mono text-slate-500 flex items-center gap-2 overflow-x-auto">
              <span className="uppercase">AST Applied:</span>
              {activeCandidate.transformations.map((t, i) => (
                <span key={i} className="px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 whitespace-nowrap">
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
