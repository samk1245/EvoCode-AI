import React from 'react';
import { AlgorithmCatalogItem } from '../types';
import { Library, CheckCircle, ArrowRight } from 'lucide-react';
import { TiltCard3D } from '../components/ui/InteractiveCard3D';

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
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Library className="w-5 h-5 text-cyan-400" />
          <span>Algorithm & Problem Library</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Standard verified problem specifications, reference implementations, and theoretical complexity bounds.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 perspective-stage">
        {catalog.map((item) => (
          <TiltCard3D key={item.id} className="p-5 flex flex-col justify-between gap-4">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-500 border border-cyan-500/30 uppercase">
                  {item.family}
                </span>
                <span className="text-[10px] font-mono text-emerald-500 flex items-center gap-1">
                  <CheckCircle className="w-3 h-3" /> Ground Truth Ready
                </span>
              </div>

              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">{item.name}</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">
                  {item.description}
                </p>
              </div>

              <div className="p-3 rounded-xl bg-slate-100/80 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 text-[11px] font-mono space-y-1">
                <div className="text-slate-500 uppercase text-[9px]">Asymptotic Bounds:</div>
                <div>Avg Time: <strong className="text-cyan-500">{item.theoretical_complexity.time_average}</strong></div>
                <div>Worst Time: <strong className="text-amber-500">{item.theoretical_complexity.time_worst}</strong></div>
                <div>Space: <strong className="text-indigo-400">{item.theoretical_complexity.space}</strong></div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => onSelectForLab(item.family)}
              className="w-full py-2.5 px-3 rounded-xl bg-slate-200/80 dark:bg-slate-800 hover:bg-cyan-500 hover:text-slate-950 text-slate-800 dark:text-slate-100 text-xs font-semibold flex items-center justify-center gap-2 transition-colors border border-slate-300 dark:border-slate-700"
            >
              <span>Optimize {item.family} in Lab</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </TiltCard3D>
        ))}
      </div>
    </div>
  );
};
