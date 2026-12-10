import React, { useEffect, useState } from 'react';
import { Candidate, OptimizationRun } from '../types';
import { CheckCircle2, Dna, Download, XCircle } from 'lucide-react';
import { CodeEditor } from '../components/CodeEditor';

interface OptimizationRunsProps {
  runs: OptimizationRun[];
  selectedRunId: string | null;
  onSelectRun: (id: string) => void;
  onSendToStudio: (code: string) => void;
}

export const OptimizationRuns: React.FC<OptimizationRunsProps> = ({
  runs,
  selectedRunId,
  onSelectRun,
  onSendToStudio,
}) => {
  const currentRun = runs.find((r) => r.id === selectedRunId) || runs[0];
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(
    currentRun?.candidates[0] || null
  );

  useEffect(() => {
    if (currentRun && currentRun.candidates.length > 0) {
      const stillExists = currentRun.candidates.find((c) => c.id === selectedCandidate?.id);
      if (!stillExists) {
        setSelectedCandidate(currentRun.candidates[0]);
      }
    } else {
      setSelectedCandidate(null);
    }
  }, [currentRun, selectedCandidate?.id]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Dna className="w-5 h-5 text-cyan-400" />
          <span>Optimization Runs & Candidate Explorer</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Inspect generated algorithmic candidates, verification audit certificates, and speedups.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <div className="p-4 rounded-2xl glass-panel space-y-2">
            <label className="text-xs text-slate-500">Select Optimization Run</label>
            <select
              value={currentRun?.id || ''}
              onChange={(e) => {
                onSelectRun(e.target.value);
                const r = runs.find((x) => x.id === e.target.value);
                setSelectedCandidate(r?.candidates[0] || null);
              }}
              className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
            >
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title} ({r.algorithm_family} — {r.status})
                </option>
              ))}
            </select>

            {currentRun && (
              <div className="pt-2 flex items-center justify-between text-[11px] font-mono text-slate-500">
                <span>Best Speedup: <strong className="text-cyan-400">{currentRun.best_speedup.toFixed(2)}x</strong></span>
                <a
                  href={`/api/v1/reports/${currentRun.id}/export?format=markdown`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-cyan-500 hover:underline"
                >
                  <Download className="w-3 h-3" />
                  <span>Audit (.md)</span>
                </a>
              </div>
            )}
          </div>

          <div className="p-4 rounded-2xl glass-panel space-y-3">
            <div className="text-xs font-semibold flex items-center justify-between">
              <span>Candidates ({currentRun?.candidates.length || 0})</span>
              <span className="text-[10px] font-mono text-slate-500">Pareto Fitness</span>
            </div>

            <div className="space-y-2 max-h-[440px] overflow-y-auto pr-1">
              {currentRun?.candidates.map((cand) => {
                const isSelected = selectedCandidate?.id === cand.id;
                return (
                  <button
                    key={cand.id}
                    type="button"
                    onClick={() => setSelectedCandidate(cand)}
                    className={`w-full text-left p-3 rounded-xl border text-xs transition-all ${
                      isSelected
                        ? 'bg-cyan-500/10 border-cyan-500/45 shadow-sm'
                        : 'bg-slate-100/70 dark:bg-slate-950/60 border-slate-200 dark:border-slate-800'
                    }`}
                  >
                    <div className="flex items-center justify-between font-mono">
                      <span className="font-semibold truncate max-w-[130px]">{cand.id}</span>
                      {cand.is_verified ? (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                          <CheckCircle2 className="w-3 h-3" /> Verified
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] bg-rose-500/10 text-rose-400 border border-rose-500/30">
                          <XCircle className="w-3 h-3" /> Failed
                        </span>
                      )}
                    </div>

                    <div className="mt-2 grid grid-cols-2 gap-2 text-[10px] font-mono text-slate-500">
                      <div>Gen: <span>{cand.generation}</span></div>
                      <div>Speedup: <span className="text-cyan-400 font-bold">{cand.speedup_vs_baseline?.toFixed(2) || '1.00'}x</span></div>
                      <div>Latency: <span>{cand.median_duration_ms?.toFixed(2) || '—'} ms</span></div>
                      <div>Mem: <span>{cand.peak_memory_kb?.toFixed(1) || '—'} KB</span></div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          {selectedCandidate ? (
            <div className="space-y-3">
              <div className="p-4 rounded-2xl glass-panel flex flex-wrap items-center justify-between gap-2 text-xs font-mono">
                <div>
                  <span className="font-bold text-slate-900 dark:text-white">{selectedCandidate.id}</span>
                  <div className="text-[10px] text-slate-500">
                    SHA256: {selectedCandidate.source_hash} • Gen {selectedCandidate.generation}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-1 rounded-lg bg-cyan-500/10 text-cyan-400 font-semibold">
                    Fitness: {selectedCandidate.fitness_score.toFixed(1)}
                  </span>
                </div>
              </div>

              <CodeEditor
                value={selectedCandidate.source_code}
                readOnly
                language="python"
                filename={`${selectedCandidate.entrypoint}_gen${selectedCandidate.generation}.py`}
                height="430px"
                onSendToStudio={() => onSendToStudio(selectedCandidate.source_code)}
              />

              <div className="px-4 py-2.5 rounded-xl glass-panel flex flex-wrap items-center justify-between gap-3 text-xs font-mono text-slate-500">
                <div className="flex flex-wrap gap-4">
                  <span>Pass Rate: <strong className="text-emerald-400">{selectedCandidate.verification_pass_rate}%</strong></span>
                  <span>Median: <strong>{selectedCandidate.median_duration_ms?.toFixed(3)} ms</strong></span>
                  <span>Peak Mem: <strong>{selectedCandidate.peak_memory_kb?.toFixed(1)} KB</strong></span>
                </div>
                {selectedCandidate.verification_error && (
                  <span className="text-rose-400 truncate max-w-sm">{selectedCandidate.verification_error}</span>
                )}
              </div>
            </div>
          ) : (
            <div className="h-[400px] flex items-center justify-center rounded-2xl glass-panel text-slate-500 text-xs">
              Select a candidate from the left panel to inspect source and verification telemetry.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
