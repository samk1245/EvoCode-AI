import React, { useState } from 'react';
import { BenchmarkScalingResult } from '../types';
import { runScalingBenchmark } from '../services/api';
import { Activity, LineChart, Play, Sparkles } from 'lucide-react';
import { CodeEditor } from '../components/CodeEditor';

const SAMPLES: Record<string, { entrypoint: string; sizes: number[]; code: string }> = {
  sorting: {
    entrypoint: 'sort',
    sizes: [100, 500, 1000, 2500, 5000],
    code: `def sort(arr):
    # Optimized 3-way partition QuickSort
    if len(arr) <= 1:
        return list(arr)
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return sort(left) + middle + sort(right)
`,
  },
  graphs: {
    entrypoint: 'dijkstra',
    sizes: [50, 150, 300, 600],
    code: `def dijkstra(graph, start, target=None):
    import heapq, math
    distances = {u: math.inf for u in graph}
    predecessors = {u: None for u in graph}
    if start not in graph:
        return distances, predecessors
    distances[start] = 0.0
    pq = [(0.0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > distances[u]:
            continue
        for v, w in graph.get(u, []):
            alt = d + w
            if alt < distances.get(v, math.inf):
                distances[v] = alt
                predecessors[v] = u
                heapq.heappush(pq, (alt, v))
    return distances, predecessors
`,
  },
  scheduling: {
    entrypoint: 'greedy_interval_scheduling',
    sizes: [100, 500, 1000, 2500],
    code: `def greedy_interval_scheduling(intervals):
    if not intervals:
        return []
    sorted_intervals = sorted(intervals, key=lambda x: (x.end, x.start))
    selected = [sorted_intervals[0]]
    for item in sorted_intervals[1:]:
        if item.start >= selected[-1].end:
            selected.append(item)
    return selected
`,
  },
};

export const BenchmarkExplorer: React.FC = () => {
  const [family, setFamily] = useState<string>('sorting');
  const [entrypoint, setEntrypoint] = useState<string>(SAMPLES.sorting.entrypoint);
  const [sourceCode, setSourceCode] = useState<string>(SAMPLES.sorting.code);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BenchmarkScalingResult | null>(null);

  const handleFamilyChange = (fam: string) => {
    setFamily(fam);
    const sample = SAMPLES[fam] || SAMPLES.sorting;
    setEntrypoint(sample.entrypoint);
    setSourceCode(sample.code);
    setResult(null);
    setError(null);
  };

  const handleRun = async () => {
    setIsRunning(true);
    setError(null);
    try {
      const sample = SAMPLES[family] || SAMPLES.sorting;
      const res = await runScalingBenchmark({
        algorithm_family: family,
        entrypoint,
        source_code: sourceCode,
        sizes: sample.sizes,
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Benchmark failed');
    } finally {
      setIsRunning(false);
    }
  };

  const maxMedian = Math.max(0.001, ...(result?.data_points.map((d) => d.median_ms) || [1]));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <LineChart className="w-5 h-5 text-cyan-400" />
            <span>Empirical Benchmark Explorer & Complexity Fitting</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Measure runtime scalability O(N), latency percentiles (p50/p95/p99), and heap allocation.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRun}
          disabled={isRunning}
          className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-700 to-emerald-500 disabled:opacity-50 text-white font-semibold text-xs flex items-center gap-2 shadow-lg shadow-emerald-600/20 self-start sm:self-auto"
        >
          <Play className="w-4 h-4 fill-white" />
          <span>{isRunning ? 'Benchmarking Workloads...' : 'Run Scaling Suite'}</span>
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-mono">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="rounded-2xl glass-panel p-4 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-900 dark:text-white">Target Implementation</span>
            <select
              value={family}
              onChange={(e) => handleFamilyChange(e.target.value)}
              className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-[11px] font-mono text-cyan-500"
            >
              <option value="sorting">Sorting</option>
              <option value="graphs">Graphs (SSSP)</option>
              <option value="scheduling">Scheduling</option>
            </select>
          </div>
          <div className="flex items-center gap-2 text-[11px] font-mono">
            <span className="text-slate-500">Entrypoint:</span>
            <input
              value={entrypoint}
              onChange={(e) => setEntrypoint(e.target.value)}
              className="flex-1 px-2 py-1 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
            />
          </div>
          <CodeEditor
            value={sourceCode}
            onChange={setSourceCode}
            language="python"
            filename={`${entrypoint}.py`}
            height="300px"
          />
          <div className="text-[11px] text-slate-500 font-mono">
            Sizes tested: {(SAMPLES[family] || SAMPLES.sorting).sizes.join(', ')}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          {result ? (
            <div className="space-y-4">
              <div className="p-4 rounded-2xl glass-panel border border-cyan-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <div className="text-xs text-cyan-500 font-mono flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>Empirical Complexity Fit</span>
                  </div>
                  <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                    {result.complexity.best_fit}
                  </div>
                  <div className="text-xs text-slate-500">
                    R² Determination: <strong className="text-emerald-400 font-mono">{result.complexity.r_squared}</strong>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {Object.entries(result.complexity.models).map(([model, data]) => (
                    <span
                      key={model}
                      className={`px-2 py-0.5 rounded-lg text-[10px] font-mono border ${
                        model === result.complexity.best_fit
                          ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40'
                          : 'bg-slate-100 dark:bg-slate-900 text-slate-500 border-slate-300 dark:border-slate-800'
                      }`}
                    >
                      {model} ({data.r_squared})
                    </span>
                  ))}
                </div>
              </div>

              {/* Scaling SVG Line Curve + Bars */}
              <div className="p-4 rounded-2xl glass-panel space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-900 dark:text-white">Empirical Runtime Scaling Curve</span>
                  <span className="text-[10px] font-mono text-emerald-500">N vs Median (ms)</span>
                </div>
                {result.data_points.length >= 2 && (
                  <div className="w-full overflow-x-auto">
                    <svg viewBox="0 0 460 150" className="w-full h-36 bg-emerald-50/40 dark:bg-[#050d09] rounded-xl border border-emerald-500/15">
                      {(() => {
                        const pts = result.data_points;
                        const maxN = Math.max(...pts.map((p) => p.size));
                        const minN = Math.min(...pts.map((p) => p.size));
                        const coords = pts.map((p) => {
                          const x = 36 + ((p.size - minN) / Math.max(1, maxN - minN)) * 390;
                          const y = 122 - (p.median_ms / maxMedian) * 96;
                          return { x, y, ...p };
                        });
                        const poly = coords.map((c) => `${c.x},${c.y}`).join(' ');
                        const area = `36,122 ${poly} ${coords[coords.length - 1].x},122`;
                        return (
                          <>
                            <polygon points={area} fill="url(#benchFill)" opacity={0.28} />
                            <polyline points={poly} fill="none" stroke="#10b981" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
                            {coords.map((c) => (
                              <g key={c.size}>
                                <circle cx={c.x} cy={c.y} r={4} fill="#34d399" stroke="#047857" strokeWidth="1.5" />
                                <text x={c.x} y={139} textAnchor="middle" fill="#64748b" fontSize={9} fontFamily="JetBrains Mono, monospace">
                                  {c.size}
                                </text>
                              </g>
                            ))}
                            <defs>
                              <linearGradient id="benchFill" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="0%" stopColor="#34d399" />
                                <stop offset="100%" stopColor="#047857" stopOpacity="0" />
                              </linearGradient>
                            </defs>
                          </>
                        );
                      })()}
                    </svg>
                  </div>
                )}
                <div className="space-y-2">
                  {result.data_points.map((pt) => (
                    <div key={pt.size} className="flex items-center gap-3 text-xs font-mono">
                      <span className="w-16 text-slate-500">N={pt.size}</span>
                      <div className="flex-1 h-2.5 rounded-full bg-emerald-500/15 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-emerald-700 to-emerald-400"
                          style={{ width: `${Math.max(4, Math.round((pt.median_ms / maxMedian) * 100))}%` }}
                        />
                      </div>
                      <span className="w-20 text-right text-emerald-600 dark:text-emerald-400">{pt.median_ms.toFixed(3)} ms</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl glass-panel overflow-hidden">
                <div className="px-5 py-3 border-b border-slate-200 dark:border-slate-800 text-xs font-bold">
                  Latency & Memory Profiling Measurements
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs font-mono">
                    <thead className="bg-slate-100 dark:bg-slate-950 text-slate-500 border-b border-slate-200 dark:border-slate-800">
                      <tr>
                        <th className="px-4 py-2.5">N</th>
                        <th className="px-4 py-2.5">MEDIAN (MS)</th>
                        <th className="px-4 py-2.5">MEAN (MS)</th>
                        <th className="px-4 py-2.5">P95 (MS)</th>
                        <th className="px-4 py-2.5">P99 (MS)</th>
                        <th className="px-4 py-2.5">PEAK MEM (KB)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200/70 dark:divide-slate-800/60">
                      {result.data_points.map((pt) => (
                        <tr key={pt.size}>
                          <td className="px-4 py-2.5 font-bold">{pt.size}</td>
                          <td className="px-4 py-2.5 text-cyan-400">{pt.median_ms.toFixed(3)}</td>
                          <td className="px-4 py-2.5">{pt.mean_ms.toFixed(3)}</td>
                          <td className="px-4 py-2.5">{pt.p95_ms.toFixed(3)}</td>
                          <td className="px-4 py-2.5">{pt.p99_ms.toFixed(3)}</td>
                          <td className="px-4 py-2.5 text-emerald-400">{pt.peak_memory_kb.toFixed(1)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          ) : (
            <div className="h-96 flex flex-col items-center justify-center rounded-2xl glass-panel text-slate-500 text-xs space-y-2">
              <Activity className="w-8 h-8 text-slate-400 animate-pulse" />
              <span>Click "Run Scaling Suite" to benchmark across input scales and calculate Big-O fit.</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
