import React from 'react';
import { BookOpen, CheckCircle2, Cpu, Lock, ShieldCheck } from 'lucide-react';

export const Documentation: React.FC = () => {
  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-cyan-400" />
          <span>Architecture & Engineering Documentation</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Verification protocols, isolated subprocess sandbox security, multi-user isolation, and benchmarking methodology.
        </p>
      </div>

      <div className="space-y-4 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
        <div className="p-5 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            <span>1. Correctness Verification Protocol</span>
          </div>
          <p>
            EvoCode AI never ranks an algorithm based on speed alone. Every evolved candidate passes a property-based verification suite before benchmarking:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-500 dark:text-slate-400 pl-2">
            <li><strong>Monotonicity Invariant:</strong> Verifies sorted outputs satisfy non-decreasing order (a[i] ≤ a[i+1]).</li>
            <li><strong>Conservation of Elements:</strong> Checks multiset equality Counter(A) == Counter(A_sorted) to prove no items were dropped or mutated.</li>
            <li><strong>Differential Ground-Truth:</strong> Compares outputs across deterministic seeds against reference implementations.</li>
            <li><strong>Penalty Function:</strong> Invalid candidates receive a -1000 fitness penalty so broken code can never outrank valid code.</li>
          </ul>
        </div>

        <div className="p-5 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <ShieldCheck className="w-4 h-4 text-cyan-400" />
            <span>2. Isolated Subprocess & AST Security Sandbox</span>
          </div>
          <p>
            User-submitted code never runs directly inside the main web server process. Execution uses two defense layers:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-500 dark:text-slate-400 pl-2">
            <li><code className="text-cyan-400">ASTSecurityValidator</code> parses code before compilation and rejects forbidden modules (<code className="text-rose-400">os, sys, subprocess, socket, urllib, shutil</code>), calls (<code className="text-rose-400">eval, exec, open</code>), and dunder introspection.</li>
            <li><code className="text-cyan-400">SubprocessSandboxRunner</code> spawns an isolated <code className="text-cyan-400">python -I</code> child process with sanitized environment variables, stdout caps, and wall-clock timeout termination.</li>
          </ul>
        </div>

        <div className="p-5 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <Lock className="w-4 h-4 text-violet-400" />
            <span>3. Multi-User Isolation, RBAC & AI Engine Transparency</span>
          </div>
          <p>
            Accounts use Argon2 password hashing and signed JWT tokens. Projects, private snippets, AI Studio conversations, and private runs are strictly scoped to their owner or verified workspace collaborators. When no external <code className="text-cyan-400">AI_API_KEY</code> is configured on the server, analytical modes run via our local Python AST engine and generative modes transparently notify the user instead of faking AI outputs.
          </p>
        </div>

        <div className="p-5 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <Cpu className="w-4 h-4 text-indigo-400" />
            <span>4. High-Precision Benchmarking & Complexity Fitting</span>
          </div>
          <p>
            Runtimes are measured via <code className="text-cyan-400">time.perf_counter_ns</code> with warmup cycles, GC pauses, percentile aggregation (p50, p95, p99), and <code className="text-cyan-400">tracemalloc</code> heap tracking. Scaling runs fit empirical points to O(1), O(log N), O(N), O(N log N), and O(N²) models via least squares (R²).
          </p>
        </div>
      </div>
    </div>
  );
};
