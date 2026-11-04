import React from 'react';
import { BookOpen, ShieldCheck, Cpu, CheckCircle2 } from 'lucide-react';

export const Documentation: React.FC = () => {
  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-cyan-400" />
          Architecture & Engineering Documentation
        </h1>
        <p className="text-xs text-slate-400">
          Core concepts, verification protocols, sandbox security model, and benchmarking methodology.
        </p>
      </div>

      <div className="space-y-6 text-xs text-slate-300 leading-relaxed">
        {/* Verification Architecture */}
        <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            <span>1. Correctness Verification Protocol</span>
          </div>
          <p>
            EvoCode AI never ranks an algorithm based on speed alone. Every candidate solution is first subjected to
            a comprehensive verification suite before it is allowed into the benchmarking pipeline:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-400 pl-2">
            <li><strong>Monotonicity Invariant:</strong> Checks that sorted outputs satisfy non-decreasing order: a[i] &le; a[i+1].</li>
            <li><strong>Conservation of Elements:</strong> Computes the exact frequency multiset: Counter(A) == Counter(A_sorted) to prove no elements were dropped, added, or modified.</li>
            <li><strong>Differential Ground-Truth:</strong> Validates candidates across identical pseudo-random seeds against trusted reference implementations.</li>
            <li><strong>Penalty Function:</strong> Invalid candidates receive an immediate $-1000$ fitness penalty, guaranteeing incorrect code can never outrank correct code.</li>
          </ul>
        </div>

        {/* Sandbox Security */}
        <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <ShieldCheck className="w-4 h-4 text-cyan-400" />
            <span>2. AST Security Sandbox Model</span>
          </div>
          <p>
            Generated code is untrusted. Before bytecode compilation, the Python source is parsed into an Abstract Syntax Tree (AST)
            and walked by <code className="text-cyan-400">ASTSecurityValidator</code>:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-400 pl-2">
            <li>Forbidden modules (<code className="text-rose-400">os, sys, subprocess, socket, urllib, shutil, pty</code>) are blocked.</li>
            <li>Forbidden calls (<code className="text-rose-400">eval, exec, __import__, open, globals, locals</code>) are rejected.</li>
            <li>Dunder attribute inspection (<code className="text-rose-400">__class__, __subclasses__, __bases__</code>) is prevented.</li>
            <li>Execution runs within an explicit whitelist of safe built-ins with strict timeout enforcement.</li>
          </ul>
        </div>

        {/* Benchmarking Methodology */}
        <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <Cpu className="w-4 h-4 text-indigo-400" />
            <span>3. High-Precision Benchmarking & Complexity Fitting</span>
          </div>
          <p>
            Runtimes are captured using nanosecond hardware performance counters (<code className="text-cyan-400">time.perf_counter_ns</code>).
            Each benchmark features warmup iterations, GC control, and percentiles ($p_{50}, p_{95}, p_{99}$).
            Peak memory is tracked with <code className="text-cyan-400">tracemalloc</code>. Empirical scaling points are fitted via least squares to theoretical curves:
            $O(1), O(\log N), O(N), O(N \log N), O(N^2)$ to calculate determination coefficients ($R^2$).
          </p>
        </div>
      </div>
    </div>
  );
};
