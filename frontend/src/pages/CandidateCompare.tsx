import React, { useEffect, useState } from 'react';
import { CodeDiffResult, CodeRevision, OptimizationRun } from '../types';
import { CheckCircle2, GitCompare, History, TrendingUp } from 'lucide-react';
import { CodeDiffViewer } from '../components/CodeEditor';
import { useAuth } from '../contexts/AuthContext';
import { diffCodeVersions, fetchRevisions } from '../services/api';

interface CandidateCompareProps {
  runs: OptimizationRun[];
}

export const CandidateCompare: React.FC<CandidateCompareProps> = ({ runs }) => {
  const { user } = useAuth();
  const [compareSource, setCompareSource] = useState<'candidates' | 'revisions'>('candidates');

  const [selectedRunId, setSelectedRunId] = useState<string>(runs[0]?.id || '');
  const activeRun = runs.find((r) => r.id === selectedRunId) || runs[0];
  const [selectedCandidateId, setSelectedCandidateId] = useState<string>(
    activeRun?.candidates[0]?.id || ''
  );

  const [revisions, setRevisions] = useState<CodeRevision[]>([]);
  const [baseRevId, setBaseRevId] = useState<string>('');
  const [targetRevId, setTargetRevId] = useState<string>('');
  const [revDiff, setRevDiff] = useState<CodeDiffResult | null>(null);

  useEffect(() => {
    if (!selectedRunId && runs.length > 0) {
      setSelectedRunId(runs[0].id);
      if (runs[0].candidates.length > 0) {
        setSelectedCandidateId(runs[0].candidates[0].id);
      }
    }
  }, [runs, selectedRunId]);

  useEffect(() => {
    if (!user) return;
    fetchRevisions()
      .then((list) => {
        setRevisions(list);
        if (list.length >= 2) {
          setBaseRevId(list[1].id);
          setTargetRevId(list[0].id);
        } else if (list.length === 1) {
          setBaseRevId(list[0].id);
          setTargetRevId(list[0].id);
        }
      })
      .catch(() => {});
  }, [user]);

  const baseRev = revisions.find((r) => r.id === baseRevId);
  const targetRev = revisions.find((r) => r.id === targetRevId);

  useEffect(() => {
    if (compareSource === 'revisions' && user && baseRev && targetRev) {
      diffCodeVersions({
        base_code: baseRev.code,
        target_code: targetRev.code,
        base_label: baseRev.title,
        target_label: targetRev.title,
        language: targetRev.language,
      })
        .then(setRevDiff)
        .catch(() => setRevDiff(null));
    }
  }, [compareSource, user, baseRev?.id, targetRev?.id]);

  const activeCandidate =
    activeRun?.candidates.find((c) => c.id === selectedCandidateId) || activeRun?.candidates[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <GitCompare className="w-5 h-5 text-emerald-500" />
            <span>Code History & Candidate Diff Matrix</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Interactive side-by-side and unified diff inspection across evolved candidates and saved version snapshots.
          </p>
        </div>

        <div className="inline-flex rounded-xl glass-panel p-1 text-xs font-medium">
          <button
            type="button"
            onClick={() => setCompareSource('candidates')}
            className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition-colors ${
              compareSource === 'candidates'
                ? 'bg-emerald-600 text-white'
                : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            <GitCompare className="w-3.5 h-3.5" />
            <span>Evolved Candidates</span>
          </button>
          <button
            type="button"
            onClick={() => setCompareSource('revisions')}
            className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition-colors ${
              compareSource === 'revisions'
                ? 'bg-emerald-600 text-white'
                : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            <History className="w-3.5 h-3.5" />
            <span>Version History ({revisions.length})</span>
          </button>
        </div>
      </div>

      {compareSource === 'candidates' ? (
        <>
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
                className="w-full px-3 py-2 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs font-mono"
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
                className="w-full px-3 py-2 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs font-mono"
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
            <div className="p-5 rounded-2xl glass-panel border border-emerald-500/30 grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="space-y-1">
                <div className="text-[10px] font-mono text-slate-500 uppercase">Throughput Multiplier</div>
                <div className="text-2xl font-bold font-mono text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                  <span>{activeCandidate.speedup_vs_baseline?.toFixed(2) || '1.00'}x</span>
                  <TrendingUp className="w-4 h-4 text-emerald-500" />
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
                <div className="text-2xl font-bold font-mono text-emerald-500">
                  {activeCandidate.peak_memory_kb?.toFixed(1) || '—'} KB
                </div>
              </div>

              <div className="space-y-1">
                <div className="text-[10px] font-mono text-slate-500 uppercase">Verification Audit</div>
                <div className="text-lg font-bold font-mono text-emerald-500 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>{activeCandidate.verification_pass_rate}% Passed</span>
                </div>
              </div>
            </div>
          )}

          <CodeDiffViewer
            original={activeRun?.baseline_code || '# No baseline loaded'}
            modified={activeCandidate?.source_code || '# No candidate selected'}
            language="python"
            originalLabel={`baseline_${activeRun?.baseline_entrypoint || 'sort'}.py`}
            modifiedLabel={`evolved_gen${activeCandidate?.generation ?? 0}.py`}
            height="440px"
          />

          {activeCandidate?.transformations && activeCandidate.transformations.length > 0 && (
            <div className="px-3.5 py-2.5 rounded-xl glass-panel text-[10px] font-mono text-slate-500 flex items-center gap-2 overflow-x-auto">
              <span className="uppercase">AST Applied:</span>
              {activeCandidate.transformations.map((t, i) => (
                <span key={i} className="px-2 py-0.5 rounded bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25 whitespace-nowrap">
                  {t}
                </span>
              ))}
            </div>
          )}
        </>
      ) : !user ? (
        <div className="rounded-2xl glass-panel p-8 text-center text-xs text-slate-500">
          Sign in to compare your saved Code Studio and Project version snapshots.
        </div>
      ) : revisions.length === 0 ? (
        <div className="rounded-2xl glass-panel p-8 text-center text-xs text-slate-500 space-y-2">
          <History className="w-8 h-8 text-emerald-500/60 mx-auto" />
          <p>No saved code revisions yet. Open AI Code Studio and click <strong>Save Snapshot</strong> to track versions.</p>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-2xl glass-panel space-y-2">
              <label className="text-xs text-slate-500 font-medium">Base Version (Older)</label>
              <select
                value={baseRevId}
                onChange={(e) => setBaseRevId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs font-mono"
              >
                {revisions.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title} ({r.language} • Score: {r.quality_score ?? '—'})
                  </option>
                ))}
              </select>
            </div>
            <div className="p-4 rounded-2xl glass-panel space-y-2">
              <label className="text-xs text-slate-500 font-medium">Target Version (Newer)</label>
              <select
                value={targetRevId}
                onChange={(e) => setTargetRevId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs font-mono"
              >
                {revisions.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title} ({r.language} • Score: {r.quality_score ?? '—'})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {revDiff && (
            <div className="p-4 rounded-2xl glass-panel grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
              <div>
                <div className="text-[10px] text-slate-500">LINE DELTA</div>
                <div className="text-sm font-bold">
                  <span className="text-emerald-500">+{revDiff.lines_added}</span> /{' '}
                  <span className="text-rose-400">-{revDiff.lines_removed}</span>
                </div>
              </div>
              <div>
                <div className="text-[10px] text-slate-500">SIMILARITY</div>
                <div className="text-sm font-bold text-slate-900 dark:text-white">{revDiff.similarity_pct}%</div>
              </div>
              <div>
                <div className="text-[10px] text-slate-500">QUALITY DELTA</div>
                <div
                  className={`text-sm font-bold ${
                    (revDiff.quality_delta || 0) >= 0 ? 'text-emerald-500' : 'text-rose-400'
                  }`}
                >
                  {revDiff.quality_delta !== null
                    ? `${revDiff.quality_delta >= 0 ? '+' : ''}${revDiff.quality_delta} pts`
                    : '—'}
                </div>
              </div>
              <div>
                <div className="text-[10px] text-slate-500">COMPLEXITY</div>
                <div className="text-xs text-emerald-600 dark:text-emerald-300 truncate">
                  {revDiff.target_metrics.estimated_complexity || '—'}
                </div>
              </div>
            </div>
          )}

          {baseRev && targetRev && (
            <CodeDiffViewer
              original={baseRev.code}
              modified={targetRev.code}
              language={targetRev.language}
              originalLabel={baseRev.title}
              modifiedLabel={targetRev.title}
              height="420px"
            />
          )}
        </div>
      )}
    </div>
  );
};
