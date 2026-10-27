import React, { useState } from 'react';
import { Candidate, OptimizationRun } from '../types';
import { 
  CheckCircle2, 
  XCircle, 
  Dna, 
  FileText, 
  Zap, 
  Layers, 
  Sparkles,
  Download,
  Code
} from 'lucide-react';

interface OptimizationRunsProps {
  runs: OptimizationRun[];
  selectedRunId: string | null;
  onSelectRun: (id: string) => void;
}

export const OptimizationRuns: React.FC<OptimizationRunsProps> = ({
  runs,
  selectedRunId,
  onSelectRun,
}) => {
  const currentRun = runs.find((r) => r.id === selectedRunId) || runs[0];
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(
    currentRun?.candidates[0] || null
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <Dna className="w-5 h-5 text-cyan-400" />
          Optimization Runs & Candidate Explorer
        </h1>
        <p className="text-xs text-slate-400">
          Inspect generated algorithmic candidates, verification audit certificates, and speedups.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Runs & Candidates List */}
        <div className="space-y-4">
          {/* Run Selection Dropdown */}
          <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-2">
            <label className="text-xs text-slate-400">Select Optimization Run</label>
            <select
              value={currentRun?.id || ''}
              onChange={(e) => {
                onSelectRun(e.target.value);
                const r = runs.find((x) => x.id === e.target.value);
                if (r && r.candidates.length > 0) {
                  setSelectedCandidate(r.candidates[0]);
                }
              }}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
            >
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title} ({r.algorithm_family} — {r.status})
                </option>
              ))}
            </select>

            {currentRun && (
              <div className="pt-2 flex items-center justify-between text-[11px] font-mono text-slate-400">
                <span>Best Speedup: <strong className="text-cyan-400">{currentRun.best_speedup.toFixed(2)}x</strong></span>
                <a
                  href={`/api/v1/reports/${currentRun.id}/export?format=markdown`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-cyan-400 hover:underline"
                >
                  <Download className="w-3 h-3" />
                  <span>Audit (.md)</span>
                </a>
              </div>
            )}
          </div>

          {/* Candidates in this Run */}
          <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-3">
            <div className="text-xs font-semibold text-white flex items-center justify-between">
              <span>Candidates ({currentRun?.candidates.length || 0})</span>
              <span className="text-[10px] font-mono text-slate-400">Ranked by Pareto Fitness</span>
            </div>

            <div className="space-y-2 max-h-[460px] overflow-y-auto pr-1">
              {currentRun?.candidates.map((cand) => {
                const isSelected = selectedCandidate?.id === cand.id;
                return (
                  <button
                    key={cand.id}
                    onClick={() => setSelectedCandidate(cand)}
                    className={`w-full text-left p-3 rounded-lg border text-xs transition-all ${
                      isSelected
                        ? 'bg-cyan-500/10 border-cyan-500/40 shadow-sm'
                        : 'bg-slate-950/60 border-slate-800/80 hover:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex items-center justify-between font-mono">
                      <span className="font-semibold text-slate-200 truncate max-w-[130px]">
                        {cand.id}
                      </span>
                      <div className="flex items-center gap-1.5">
                        {cand.is_verified ? (
                          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-mono bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                            <CheckCircle2 className="w-3 h-3" /> Verified
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-mono bg-rose-500/10 text-rose-400 border border-rose-500/30">
                            <XCircle className="w-3 h-3" /> Failed
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="mt-2 grid grid-cols-2 gap-2 text-[10px] font-mono text-slate-400">
                      <div>Gen: <span className="text-slate-300">{cand.generation}</span></div>
                      <div>Speedup: <span className="text-cyan-400 font-bold">{cand.speedup_vs_baseline?.toFixed(2) || '1.00'}x</span></div>
                      <div>Latency: <span className="text-slate-300">{cand.median_duration_ms?.toFixed(2) || '—'} ms</span></div>
                      <div>Memory: <span className="text-slate-300">{cand.peak_memory_kb?.toFixed(1) || '—'} KB</span></div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right: Candidate Source Code & Verification Details */}
        <div className="lg:col-span-2 space-y-4">
          {selectedCandidate ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden flex flex-col h-[580px]">
              {/* Header Bar */}
              <div className="px-5 py-3 border-b border-slate-800 bg-slate-950/80 flex items-center justify-between">
                <div>
                  <div className="text-xs font-mono font-bold text-slate-200 flex items-center gap-2">
                    <Code className="w-4 h-4 text-cyan-400" />
                    <span>Candidate: {selectedCandidate.id}</span>
                  </div>
                  <div className="text-[10px] font-mono text-slate-400">
                    SHA256: {selectedCandidate.source_hash} • Generation {selectedCandidate.generation}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-1 rounded bg-slate-800 text-cyan-400 text-xs font-mono font-semibold">
                    Fitness: {selectedCandidate.fitness_score.toFixed(1)}
                  </span>
                </div>
              </div>

              {/* Transformations badge bar */}
              {selectedCandidate.transformations && selectedCandidate.transformations.length > 0 && (
                <div className="px-5 py-2 bg-slate-950/60 border-b border-slate-800/80 flex items-center gap-2 overflow-x-auto text-[11px]">
                  <span className="text-slate-500 text-[10px] uppercase font-mono">Transforms:</span>
                  {selectedCandidate.transformations.map((t, idx) => (
                    <span
                      key={idx}
                      className="px-2 py-0.5 rounded bg-cyan-950/60 text-cyan-300 border border-cyan-800/40 text-[10px] font-mono whitespace-nowrap"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              )}

              {/* Source code viewer */}
              <pre className="flex-1 p-4 bg-slate-950/90 text-cyan-300 font-mono text-xs overflow-auto leading-relaxed selection:bg-cyan-500/30">
                <code>{selectedCandidate.source_code}</code>
              </pre>

              {/* Footer Audit Bar */}
              <div className="px-5 py-3 border-t border-slate-800 bg-slate-950/90 flex items-center justify-between text-xs">
                <div className="flex items-center gap-4 text-slate-400 font-mono text-[11px]">
                  <span>Pass Rate: <strong className="text-white">{selectedCandidate.verification_pass_rate}%</strong></span>
                  <span>Median Time: <strong className="text-white">{selectedCandidate.median_duration_ms?.toFixed(3)} ms</strong></span>
                  <span>Peak Mem: <strong className="text-white">{selectedCandidate.peak_memory_kb?.toFixed(1)} KB</strong></span>
                </div>

                {selectedCandidate.verification_error && (
                  <div className="text-rose-400 text-xs font-mono truncate max-w-sm">
                    {selectedCandidate.verification_error}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="h-[400px] flex items-center justify-center border border-slate-800 rounded-xl bg-slate-900/30 text-slate-500 text-xs">
              Select a candidate from the left panel to inspect source and verification telemetry.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
