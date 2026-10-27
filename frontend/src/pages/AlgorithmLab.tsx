import React, { useState } from 'react';
import { AlgorithmCatalogItem, OptimizationRun } from '../types';
import { createRun } from '../services/api';
import { 
  Play, 
  Settings2, 
  CheckCircle2, 
  XCircle, 
  Dna, 
  Code2, 
  Clock, 
  Gauge, 
  Layers,
  Sparkles
} from 'lucide-react';

interface AlgorithmLabProps {
  catalog: AlgorithmCatalogItem[];
  onRunCreated: (run: OptimizationRun) => void;
}

export const AlgorithmLab: React.FC<AlgorithmLabProps> = ({ catalog, onRunCreated }) => {
  const [selectedFamily, setSelectedFamily] = useState<string>('sorting');
  const [runTitle, setRunTitle] = useState<string>('Adaptive Quicksort Evolutionary Search');
  const [populationSize, setPopulationSize] = useState<number>(4);
  const [maxGenerations, setMaxGenerations] = useState<number>(3);
  const [benchmarkSize, setBenchmarkSize] = useState<number>(1000);
  const [timedRuns, setTimedRuns] = useState<number>(5);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const currentAlgorithm = catalog.find((a) => a.family === selectedFamily) || catalog[0];
  const [sourceCode, setSourceCode] = useState<string>(
    currentAlgorithm ? currentAlgorithm.baseline_code : ''
  );

  const handleFamilyChange = (fam: string) => {
    setSelectedFamily(fam);
    const item = catalog.find((a) => a.family === fam);
    if (item) {
      setSourceCode(item.baseline_code);
      setRunTitle(`${item.name} Optimization Run`);
    }
  };

  const handleLaunch = async () => {
    setIsSubmitting(true);
    setStatusMsg('Submitting run to background orchestrator...');
    try {
      const run = await createRun({
        title: runTitle,
        algorithm_family: selectedFamily,
        baseline_code: sourceCode,
        baseline_entrypoint: currentAlgorithm ? currentAlgorithm.default_entrypoint : 'sort',
        population_size: populationSize,
        max_generations: maxGenerations,
        benchmark_size: benchmarkSize,
        timed_runs: timedRuns,
        random_seed: 42,
      });
      setStatusMsg(`Run created successfully: ${run.id}. Processing in background!`);
      onRunCreated(run);
    } catch (err: any) {
      setStatusMsg(`Error creating run: ${err.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <FlaskConicalIcon className="w-5 h-5 text-cyan-400" />
            Algorithm Discovery & Optimization Lab
          </h1>
          <p className="text-xs text-slate-400">
            Define baseline code, set evolutionary hyper-parameters, and execute candidate discovery.
          </p>
        </div>

        <button
          onClick={handleLaunch}
          disabled={isSubmitting}
          className="px-5 py-2.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 font-bold text-xs flex items-center gap-2 shadow-lg shadow-cyan-500/20 transition-all cursor-pointer"
        >
          <Play className="w-4 h-4 fill-slate-950" />
          <span>{isSubmitting ? 'Dispatching...' : 'Launch Optimization Run'}</span>
        </button>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-lg bg-cyan-950/40 border border-cyan-800 text-cyan-300 text-xs font-mono">
          {statusMsg}
        </div>
      )}

      {/* Grid Layout: Config and Code Editor */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Configuration Controls */}
        <div className="space-y-4">
          <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/50 space-y-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-white">
              <Settings2 className="w-4 h-4 text-cyan-400" />
              <span>Experiment Configuration</span>
            </div>

            {/* Run Title */}
            <div className="space-y-1.5">
              <label className="text-xs text-slate-400">Run Title</label>
              <input
                type="text"
                value={runTitle}
                onChange={(e) => setRunTitle(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
              />
            </div>

            {/* Family Selector */}
            <div className="space-y-1.5">
              <label className="text-xs text-slate-400">Algorithm Family</label>
              <select
                value={selectedFamily}
                onChange={(e) => handleFamilyChange(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-cyan-500 capitalize font-mono"
              >
                {catalog.map((item) => (
                  <option key={item.family} value={item.family}>
                    {item.name} ({item.family})
                  </option>
                ))}
              </select>
            </div>

            {/* Hyperparameters */}
            <div className="grid grid-cols-2 gap-3 pt-2">
              <div className="space-y-1">
                <label className="text-[11px] text-slate-400 flex items-center gap-1">
                  <Dna className="w-3 h-3 text-cyan-400" />
                  <span>Pop Size</span>
                </label>
                <input
                  type="number"
                  min={2}
                  max={20}
                  value={populationSize}
                  onChange={(e) => setPopulationSize(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-200"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] text-slate-400 flex items-center gap-1">
                  <Layers className="w-3 h-3 text-emerald-400" />
                  <span>Generations</span>
                </label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  value={maxGenerations}
                  onChange={(e) => setMaxGenerations(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-200"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] text-slate-400 flex items-center gap-1">
                  <Gauge className="w-3 h-3 text-amber-400" />
                  <span>Benchmark N</span>
                </label>
                <input
                  type="number"
                  step={500}
                  min={100}
                  max={20000}
                  value={benchmarkSize}
                  onChange={(e) => setBenchmarkSize(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-200"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] text-slate-400 flex items-center gap-1">
                  <Clock className="w-3 h-3 text-indigo-400" />
                  <span>Timed Runs</span>
                </label>
                <input
                  type="number"
                  min={2}
                  max={20}
                  value={timedRuns}
                  onChange={(e) => setTimedRuns(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-200"
                />
              </div>
            </div>

            {/* Complexity Specs */}
            {currentAlgorithm && (
              <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-[11px] space-y-1.5">
                <div className="font-semibold text-slate-300">Theoretical Big-O</div>
                <div className="grid grid-cols-2 gap-1 text-[10px] font-mono text-slate-400">
                  <div>Average: <span className="text-cyan-400">{currentAlgorithm.theoretical_complexity.time_average}</span></div>
                  <div>Worst: <span className="text-amber-400">{currentAlgorithm.theoretical_complexity.time_worst}</span></div>
                  <div>Best: <span className="text-emerald-400">{currentAlgorithm.theoretical_complexity.time_best}</span></div>
                  <div>Space: <span className="text-indigo-400">{currentAlgorithm.theoretical_complexity.space}</span></div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Code Editor */}
        <div className="lg:col-span-2 space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden flex flex-col h-[520px]">
            <div className="px-4 py-3 border-b border-slate-800 bg-slate-950/70 flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-mono text-slate-300">
                <Code2 className="w-4 h-4 text-cyan-400" />
                <span>baseline_implementation.py</span>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                Python 3.12+ Sandboxed
              </span>
            </div>

            <textarea
              value={sourceCode}
              onChange={(e) => setSourceCode(e.target.value)}
              spellCheck={false}
              className="flex-1 w-full p-4 bg-slate-950/90 text-cyan-300 font-mono text-xs leading-relaxed focus:outline-none resize-none selection:bg-cyan-500/30"
            />

            <div className="px-4 py-2 border-t border-slate-800 bg-slate-950/80 flex items-center justify-between text-[11px] text-slate-400">
              <span className="flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
                <span>Entrypoint: <code className="text-slate-200">{currentAlgorithm ? currentAlgorithm.default_entrypoint : 'sort'}</code></span>
              </span>
              <span>Lines: {sourceCode.split('\n').length}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

function FlaskConicalIcon(props: any) {
  return (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10 2v7.527a2 2 0 0 1-.211.896L4.72 20.55a1 1 0 0 0 .9 1.45h12.76a1 1 0 0 0 .9-1.45l-5.069-10.127A2 2 0 0 1 14 9.527V2"/>
      <path d="M8.5 2h7"/>
      <path d="M7 16h10"/>
    </svg>
  );
}
