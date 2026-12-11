import React, { useState } from 'react';
import { ThreeWorkflow3D } from '../components/ThreeWorkflow3D';
import { 
  Play, 
  CheckCircle2, 
  Terminal, 
  Sparkles, 
  ArrowRight
} from 'lucide-react';

interface SimulationStep {
  stepNumber: number;
  stageName: string;
  action: string;
  log: string;
  status: 'passed' | 'active' | 'pending';
}

const SIMULATION_STEPS: SimulationStep[] = [
  {
    stepNumber: 1,
    stageName: 'AST Parse & Tokenization',
    action: 'Parsing Python baseline source code into Abstract Syntax Tree nodes',
    log: 'ast.parse(source) -> 142 AST nodes, entrypoint "sort" identified.',
    status: 'passed',
  },
  {
    stepNumber: 2,
    stageName: 'AST Security Sandbox Audit',
    action: 'Scanning AST for blacklisted modules, system calls, and dunder attributes',
    log: 'ASTSecurityValidator: 0 violations. Blocked modules [os, sys, socket] clear. Builtins whitelisted.',
    status: 'passed',
  },
  {
    stepNumber: 3,
    stageName: 'Genetic Mutation & AST Recombination',
    action: 'Generating Generation 1 population: Dual-Pivot, Introsort, and Galloping TimSort variants',
    log: 'Synthesizing 6 candidates. Applied transformations: Dual-pivot partitioning, cutoff threshold 32.',
    status: 'passed',
  },
  {
    stepNumber: 4,
    stageName: 'Differential Invariant Verification',
    action: 'Running monotonicity & multiset conservation tests against randomized differential suites',
    log: 'Candidate 1_0: Monotonicity PASS, Multiset Counter PASS, Differential 13/13 test cases (100%).',
    status: 'passed',
  },
  {
    stepNumber: 5,
    stageName: 'Nanosecond Empirical Benchmarking',
    action: 'Executing warmup runs and timed repetitions with gc.disable() and tracemalloc profiling',
    log: 'Benchmark N=1,000: Median 0.421ms vs Baseline 4.630ms. Speedup: 11.00x. Peak heap: 42.1 KB.',
    status: 'passed',
  },
  {
    stepNumber: 6,
    stageName: 'Pareto Frontier Ranking',
    action: 'Optimizing multi-objective trade-offs between execution speed, memory footprint, and stability',
    log: 'Pareto Fitness: 1,098.4. Dual-Pivot candidate selected as Generation 1 elite leader.',
    status: 'active',
  },
];

export const Workflow3DView: React.FC = () => {
  const [currentStepIndex, setCurrentStepIndex] = useState<number>(3);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);

  const handleNextStep = () => {
    setCurrentStepIndex((prev) => (prev + 1) % SIMULATION_STEPS.length);
  };

  const handleAutoRun = () => {
    setIsSimulating(true);
    let step = 0;
    const interval = setInterval(() => {
      setCurrentStepIndex(step);
      step++;
      if (step >= SIMULATION_STEPS.length) {
        clearInterval(interval);
        setIsSimulating(false);
      }
    }, 1500);
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-emerald-500" />
            <span>Autonomous 3D Workflow Architecture</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Interactive real-time 3D spatial simulation of the EvoCode AI optimization & verification pipeline.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleAutoRun}
            disabled={isSimulating}
            className="px-3.5 py-2 rounded-lg bg-gradient-to-r from-emerald-700 to-emerald-500 hover:opacity-95 text-white font-bold text-xs flex items-center gap-2 shadow-lg shadow-emerald-600/20 transition-all cursor-pointer disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5 fill-white" />
            <span>{isSimulating ? 'Simulating Pipeline...' : 'Auto-Step Simulation'}</span>
          </button>
          <button
            type="button"
            onClick={handleNextStep}
            className="px-3 py-2 rounded-lg glass-panel hover:border-emerald-500/40 text-slate-700 dark:text-slate-200 text-xs transition-colors flex items-center gap-1.5"
          >
            <span>Next Stage</span>
            <ArrowRight className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Hero 3D Viewport */}
      <ThreeWorkflow3D heightClass="h-[440px] sm:h-[520px]" />

      {/* Interactive Step-by-Step Pipeline Walkthrough */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Step List */}
        <div className="space-y-2">
          <div className="text-xs font-semibold text-slate-900 dark:text-white flex items-center justify-between px-1">
            <span>Pipeline Progression Stages</span>
            <span className="text-[10px] font-mono text-emerald-600 dark:text-emerald-400">Real-Time Sync</span>
          </div>

          <div className="space-y-2">
            {SIMULATION_STEPS.map((step, idx) => {
              const isSelected = currentStepIndex === idx;
              return (
                <button
                  key={step.stepNumber}
                  type="button"
                  onClick={() => setCurrentStepIndex(idx)}
                  className={`w-full p-3 rounded-xl border text-left transition-all font-mono text-xs ${
                    isSelected
                      ? 'bg-emerald-500/15 border-emerald-500/60 shadow-md'
                      : 'glass-panel hover:border-emerald-500/30 text-slate-600 dark:text-slate-400'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className={`font-semibold ${isSelected ? 'text-slate-900 dark:text-white' : 'text-slate-700 dark:text-slate-300'}`}>
                      {step.stageName}
                    </span>
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded ${
                        isSelected
                          ? 'bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 border border-emerald-500/40'
                          : 'bg-slate-200 dark:bg-slate-800 text-slate-500 dark:text-slate-400'
                      }`}
                    >
                      Stage 0{step.stepNumber}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1 font-sans line-clamp-1">
                    {step.action}
                  </p>
                </button>
              );
            })}
          </div>
        </div>

        {/* Live Stage Terminal & Telemetry Details */}
        <div className="lg:col-span-2 space-y-4">
          <div className="rounded-xl glass-panel p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-emerald-500/15 dark:border-slate-800 pb-3">
              <div className="flex items-center gap-2 text-xs font-mono text-emerald-700 dark:text-emerald-400">
                <Terminal className="w-4 h-4" />
                <span>ACTIVE STAGE: {SIMULATION_STEPS[currentStepIndex].stageName}</span>
              </div>
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30 text-[10px] font-mono">
                TELEMETRY ACTIVE
              </span>
            </div>

            <div className="space-y-1">
              <div className="text-slate-500 uppercase font-mono text-[10px]">Action Detail</div>
              <p className="text-sm text-slate-800 dark:text-slate-200">
                {SIMULATION_STEPS[currentStepIndex].action}
              </p>
            </div>

            {/* Terminal Log Box */}
            <div className="rounded-lg bg-[#050d09] p-4 border border-emerald-900/60 font-mono text-xs text-emerald-300 leading-relaxed shadow-inner">
              <div className="text-slate-500 text-[10px] mb-1">$ evocode --pipeline-stage {currentStepIndex + 1} --verbose</div>
              <div>{SIMULATION_STEPS[currentStepIndex].log}</div>
              <div className="mt-2 text-emerald-400 flex items-center gap-1.5 text-[11px]">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Verification & Invariant Constraints Satisfied (0 runtime violations)</span>
              </div>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 text-xs font-mono">
              <div className="p-3 rounded-lg bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60">
                <div className="text-slate-500 text-[10px]">AST Security</div>
                <div className="text-emerald-700 dark:text-emerald-400 font-bold mt-0.5">Sandboxed (Safe)</div>
              </div>
              <div className="p-3 rounded-lg bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60">
                <div className="text-slate-500 text-[10px]">Differential Suites</div>
                <div className="text-emerald-600 dark:text-emerald-300 font-bold mt-0.5">100% Passing</div>
              </div>
              <div className="p-3 rounded-lg bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60">
                <div className="text-slate-500 text-[10px]">Measured Speedup</div>
                <div className="text-amber-600 dark:text-amber-400 font-bold mt-0.5">11.0x Gain</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
