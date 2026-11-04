import React, { useState } from 'react';
import { BenchmarkScalingResult } from '../types';
import { runScalingBenchmark } from '../services/api';
import { 
  LineChart, 
  Play, 
  Sparkles, 
  Activity
} from 'lucide-react';

export const BenchmarkExplorer: React.FC = () => {
  const [family, setFamily] = useState<string>('sorting');
  const [sourceCode, setSourceCode] = useState<string>(`def sort(arr):
    # Optimized 3-way partition QuickSort
    if len(arr) <= 1:
        return list(arr)
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return sort(left) + middle + sort(right)
`);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [result, setResult] = useState<BenchmarkScalingResult | null>(null);

  const handleRun = async () => {
    setIsRunning(true);
    try {
      const res = await runScalingBenchmark({
        algorithm_family: family,
        entrypoint: 'sort',
        source_code: sourceCode,
        sizes: [100, 500, 1000, 2500, 5000],
      });
      setResult(res);
    } catch (err: any) {
      alert(`Benchmark failed: ${err.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <LineChart className="w-5 h-5 text-cyan-400" />
            Empirical Benchmark Explorer & Complexity Fitting
          </h1>
          <p className="text-xs text-slate-400">
            Study runtime scalability $O(N)$, latency percentiles (p50/p95/p99), and memory allocation.
          </p>
        </div>

        <button
          onClick={handleRun}
          disabled={isRunning}
          className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 font-bold text-xs flex items-center gap-2 shadow-lg shadow-cyan-500/20 transition-all cursor-pointer"
        >
          <Play className="w-4 h-4 fill-slate-950" />
          <span>{isRunning ? 'Benchmarking Workloads...' : 'Run Scaling Suite'}</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Code Input */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-white">Target Algorithm Implementation</span>
            <select
              value={family}
              onChange={(e) => setFamily(e.target.value)}
              className="px-2 py-1 rounded bg-slate-950 border border-slate-800 text-[11px] font-mono text-cyan-300 focus:outline-none"
            >
              <option value="sorting">Sorting</option>
              <option value="graphs">Graphs (SSSP)</option>
              <option value="scheduling">Scheduling</option>
            </select>
          </div>
          <textarea
            value={sourceCode}
            onChange={(e) => setSourceCode(e.target.value)}
            spellCheck={false}
            className="w-full h-80 p-3 rounded-lg bg-slate-950 border border-slate-800 text-cyan-300 font-mono text-xs focus:outline-none focus:border-cyan-500 resize-none"
          />
          <div className="text-[11px] text-slate-400">
            Sizes tested: <code className="text-slate-200">100, 500, 1000, 2500, 5000</code> elements
          </div>
        </div>

        {/* Results Visualizer */}
        <div className="lg:col-span-2 space-y-4">
          {result ? (
            <div className="space-y-4">
              {/* Theoretical Fit Banner */}
              <div className="p-4 rounded-xl border border-cyan-500/30 bg-cyan-950/20 flex items-center justify-between">
                <div>
                  <div className="text-xs text-cyan-400 font-mono flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" />
                    Empirical Complexity Fit
                  </div>
                  <div className="text-xl font-bold font-mono text-white mt-1">
                    {result.complexity.best_fit}
                  </div>
                  <div className="text-xs text-slate-400">
                    Determination Coefficient (R²): <strong className="text-emerald-400 font-mono">{result.complexity.r_squared}</strong>
                  </div>
                </div>

                <div className="text-right space-y-1">
                  <div className="text-xs font-mono text-slate-400">Tested Models:</div>
                  <div className="flex gap-2">
                    {Object.entries(result.complexity.models).map(([model, data]) => (
                      <span
                        key={model}
                        className={`px-2 py-0.5 rounded text-[10px] font-mono border ${
                          model === result.complexity.best_fit
                            ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/50'
                            : 'bg-slate-900 text-slate-400 border-slate-800'
                        }`}
                      >
                        {model} (R² {data.r_squared})
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Data points table */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/40 overflow-hidden">
                <div className="px-5 py-3 border-b border-slate-800 text-xs font-bold text-white">
                  Latency & Memory Profiling Measurements
                </div>
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="px-4 py-2.5">INPUT SIZE (N)</th>
                      <th className="px-4 py-2.5">MEDIAN (MS)</th>
                      <th className="px-4 py-2.5">MEAN (MS)</th>
                      <th className="px-4 py-2.5">P95 (MS)</th>
                      <th className="px-4 py-2.5">P99 (MS)</th>
                      <th className="px-4 py-2.5">PEAK MEM (KB)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {result.data_points.map((pt) => (
                      <tr key={pt.size} className="hover:bg-slate-800/20">
                        <td className="px-4 py-2.5 text-slate-200 font-bold">{pt.size}</td>
                        <td className="px-4 py-2.5 text-cyan-400">{pt.median_ms.toFixed(3)}</td>
                        <td className="px-4 py-2.5 text-slate-300">{pt.mean_ms.toFixed(3)}</td>
                        <td className="px-4 py-2.5 text-slate-300">{pt.p95_ms.toFixed(3)}</td>
                        <td className="px-4 py-2.5 text-slate-300">{pt.p99_ms.toFixed(3)}</td>
                        <td className="px-4 py-2.5 text-emerald-400">{pt.peak_memory_kb.toFixed(1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="h-80 flex flex-col items-center justify-center border border-slate-800 rounded-xl bg-slate-900/30 text-slate-500 text-xs space-y-2">
              <Activity className="w-8 h-8 text-slate-600 animate-pulse" />
              <span>Click "Run Scaling Suite" to benchmark across input scales and calculate asymptotic complexity.</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
