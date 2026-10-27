import React from 'react';
import { Cpu, Activity, Sparkles, Terminal } from 'lucide-react';

interface HeaderProps {
  backendOnline: boolean;
  activeRunCount: number;
}

export const Header: React.FC<HeaderProps> = ({ backendOnline, activeRunCount }) => {
  return (
    <header className="h-16 border-b border-slate-800 bg-slate-900/40 backdrop-blur px-6 flex items-center justify-between shrink-0">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 px-2.5 py-1 rounded-md bg-slate-800/80 border border-slate-700/80 text-xs font-mono text-slate-300">
          <Terminal className="w-3.5 h-3.5 text-cyan-400" />
          <span>v1.0.0-production</span>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <span className="inline-block w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse"></span>
          <span>Genetic & Rule-Based AST Engine Ready</span>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {/* Active Runs Badge */}
        {activeRunCount > 0 && (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-amber-500/10 border border-amber-500/30 text-amber-400 text-xs">
            <Activity className="w-3.5 h-3.5 animate-spin" />
            <span>{activeRunCount} Active Run{activeRunCount > 1 ? 's' : ''}</span>
          </div>
        )}

        {/* Backend Status Pill */}
        <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-slate-800/80 border border-slate-700 text-xs">
          <span
            className={`w-2 h-2 rounded-full ${
              backendOnline ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.6)]' : 'bg-rose-400'
            }`}
          />
          <span className="text-slate-300 font-medium font-mono text-[11px]">
            {backendOnline ? 'CORE ONLINE' : 'DISCONNECTED'}
          </span>
        </div>
      </div>
    </header>
  );
};
