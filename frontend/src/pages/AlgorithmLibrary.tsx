import React from 'react';
import { AlgorithmCatalogItem } from '../types';
import { Library, Code, CheckCircle, ArrowRight } from 'lucide-react';

interface AlgorithmLibraryProps {
  catalog: AlgorithmCatalogItem[];
  onSelectForLab: (family: string) => void;
}

export const AlgorithmLibrary: React.FC<AlgorithmLibraryProps> = ({
  catalog,
  onSelectForLab,
}) => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <Library className="w-5 h-5 text-cyan-400" />
          Algorithm & Problem Library
        </h1>
        <p className="text-xs text-slate-400">
          Standard verified problem specifications, reference implementations, and theoretical complexity bounds.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {catalog.map((item) => (
          <div
            key={item.id}
            className="rounded-xl border border-slate-800 bg-slate-900/40 p-5 space-y-4 flex flex-col justify-between hover:border-slate-700 transition-colors"
          >
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-950/80 text-cyan-400 border border-cyan-800/60 uppercase">
                  {item.family}
                </span>
                <span className="text-[10px] font-mono text-emerald-400 flex items-center gap-1">
                  <CheckCircle className="w-3 h-3" /> Ground Truth Ready
                </span>
              </div>

              <div>
                <h3 className="text-base font-bold text-white">{item.name}</h3>
                <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                  {item.description}
                </p>
              </div>

              <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-[11px] font-mono space-y-1">
                <div className="text-slate-500 uppercase text-[9px]">Asymptotic Bounds:</div>
                <div className="text-slate-300">Avg Time: <strong className="text-cyan-400">{item.theoretical_complexity.time_average}</strong></div>
                <div className="text-slate-300">Worst Time: <strong className="text-amber-400">{item.theoretical_complexity.time_worst}</strong></div>
                <div className="text-slate-300">Space: <strong className="text-indigo-400">{item.theoretical_complexity.space}</strong></div>
              </div>
            </div>

            <button
              onClick={() => onSelectForLab(item.family)}
              className="w-full py-2 px-3 rounded-lg bg-slate-800 hover:bg-cyan-500 hover:text-slate-950 text-slate-200 text-xs font-semibold flex items-center justify-center gap-2 transition-colors border border-slate-700 hover:border-cyan-400"
            >
              <span>Optimize in Lab</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
