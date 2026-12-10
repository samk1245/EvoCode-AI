import React, { useEffect, useState } from 'react';
import { AlgorithmCatalogItem, OptimizationRun } from '../types';
import { createRun } from '../services/api';
import {
  Clock,
  Dna,
  FlaskConical,
  Gauge,
  Layers,
  Play,
  Settings2,
  Sparkles,
} from 'lucide-react';
import { CodeEditor } from '../components/CodeEditor';

interface AlgorithmLabProps {
  catalog: AlgorithmCatalogItem[];
  initialFamily?: string;
  onRunCreated: (run: OptimizationRun) => void;
}

export const AlgorithmLab: React.FC<AlgorithmLabProps> = ({
  catalog,
  initialFamily = 'sorting',
  onRunCreated,
}) => {
  const [selectedFamily, setSelectedFamily] = useState<string>(initialFamily);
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

  useEffect(() => {
    setSelectedFamily(initialFamily);
    const match = catalog.find((a) => a.family === initialFamily);
    if (match) {
      setSourceCode(match.baseline_code);
      setRunTitle(`${match.name} Optimization Run`);
    }
  }, [initialFamily, catalog]);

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
      setStatusMsg(`Run created: ${run.id}. Processing in background!`);
      onRunCreated(run);
    } catch (err: any) {
      setStatusMsg(`Error creating run: ${err.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <FlaskConical className="w-5 h-5 text-cyan-400" />
            <span>Algorithm Discovery & Optimization Lab</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Define baseline code, configure evolutionary hyperparameters, and run verified candidate search.
          </p>
        </div>

        <button
          type="button"
          onClick={handleLaunch}
          disabled={isSubmitting}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:opacity-95 disabled:opacity-50 text-white font-semibold text-xs flex items-center gap-2 shadow-lg shadow-cyan-500/20 self-start sm:self-auto"
        >
          <Play className="w-4 h-4 fill-white" />
          <span>{isSubmitting ? 'Dispatching...' : 'Launch Optimization Run'}</span>
        </button>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-600 dark:text-cyan-300 text-xs font-mono">
          {statusMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <div className="p-5 rounded-2xl glass-panel space-y-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <Settings2 className="w-4 h-4 text-cyan-400" />
              <span>Experiment Configuration</span>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs text-slate-500 dark:text-slate-400">Run Title</label>
              <input
                type="text"
                value={runTitle}
                onChange={(e) => setRunTitle(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs text-slate-500 dark:text-slate-400">Algorithm Family</label>
              <select
                value={selectedFamily}
                onChange={(e) => handleFamilyChange(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs capitalize font-mono"
              >
                {catalog.map((item) => (
                  <option key={item.family} value={item.family}>
                    {item.name} ({item.family})
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-2">
              <div className="space-y-1">
                <label className="text-[11px] text-slate-500 flex items-center gap-1">
                  <Dna className="w-3 h-3 text-cyan-400" />
                  <span>Pop Size</span>
                </label>
                <input
                  type="number"
                  min={2}
                  max={20}
                  value={populationSize}
                  onChange={(e) => setPopulationSize(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] text-slate-500 flex items-center gap-1">
                  <Layers className="w-3 h-3 text-emerald-400" />
                  <span>Generations</span>
                </label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  value={maxGenerations}
                  onChange={(e) => setMaxGenerations(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] text-slate-500 flex items-center gap-1">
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
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] text-slate-500 flex items-center gap-1">
                  <Clock className="w-3 h-3 text-indigo-400" />
                  <span>Timed Runs</span>
                </label>
                <input
                  type="number"
                  min={2}
                  max={20}
                  value={timedRuns}
                  onChange={(e) => setTimedRuns(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
                />
              </div>
            </div>

            {currentAlgorithm && (
              <div className="p-3 rounded-xl bg-slate-100/70 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 text-[11px] space-y-1.5">
                <div className="font-semibold text-slate-700 dark:text-slate-300">Theoretical Big-O</div>
                <div className="grid grid-cols-2 gap-1 text-[10px] font-mono text-slate-500">
                  <div>Avg: <span className="text-cyan-400">{currentAlgorithm.theoretical_complexity.time_average}</span></div>
                  <div>Worst: <span className="text-amber-400">{currentAlgorithm.theoretical_complexity.time_worst}</span></div>
                  <div>Best: <span className="text-emerald-400">{currentAlgorithm.theoretical_complexity.time_best}</span></div>
                  <div>Space: <span className="text-indigo-400">{currentAlgorithm.theoretical_complexity.space}</span></div>
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-2">
          <CodeEditor
            value={sourceCode}
            onChange={setSourceCode}
            language="python"
            filename="baseline_implementation.py"
            height="460px"
          />
          <div className="px-2 flex items-center justify-between text-[11px] text-slate-500 font-mono">
            <span className="flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
              <span>Entrypoint: <strong className="text-slate-800 dark:text-slate-200">{currentAlgorithm?.default_entrypoint || 'sort'}</strong></span>
            </span>
            <span>Lines: {sourceCode.split('\n').length}</span>
          </div>
        </div>
      </div>
    </div>
  );
};
