import React from 'react';
import { 
  LayoutDashboard, 
  FlaskConical, 
  Dna, 
  LineChart, 
  Library, 
  BookOpen, 
  ShieldCheck, 
  Github,
  Sparkles,
  GitCompare
} from 'lucide-react';

interface SidebarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ currentTab, setCurrentTab }) => {
  const navItems = [
    { id: 'dashboard', label: 'Overview', icon: LayoutDashboard },
    { id: 'workflow3d', label: '3D Workflow Studio', icon: Sparkles },
    { id: 'lab', label: 'Algorithm Lab', icon: FlaskConical },
    { id: 'runs', label: 'Optimization Runs', icon: Dna },
    { id: 'compare', label: 'Candidate Diff Matrix', icon: GitCompare },
    { id: 'benchmarks', label: 'Benchmark Explorer', icon: LineChart },
    { id: 'library', label: 'Algorithm Library', icon: Library },
    { id: 'docs', label: 'Documentation', icon: BookOpen },
  ];

  return (
    <aside className="w-64 border-r border-slate-800 bg-slate-900/60 flex flex-col justify-between shrink-0 select-none">
      <div>
        {/* Brand */}
        <div className="h-16 flex items-center px-6 gap-3 border-b border-slate-800">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-cyan-500 to-emerald-400 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <Dna className="w-5 h-5 text-slate-950 font-bold" />
          </div>
          <div>
            <div className="font-bold tracking-tight text-white flex items-center gap-1.5 text-sm">
              EvoCode <span className="text-cyan-400 font-mono text-xs px-1.5 py-0.5 rounded bg-cyan-950/80 border border-cyan-800/60">AI</span>
            </div>
            <div className="text-[10px] text-slate-400 tracking-wider font-mono">AUTONOMOUS OPTIMIZER</div>
          </div>
        </div>

        {/* Navigation items */}
        <nav className="p-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = currentTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setCurrentTab(item.id)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 border border-transparent'
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? 'text-cyan-400' : 'text-slate-400'}`} />
                {item.label}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer Info */}
      <div className="p-4 border-t border-slate-800/80 space-y-3">
        <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800 text-[11px] space-y-1.5">
          <div className="flex items-center gap-1.5 text-emerald-400 font-medium">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>AST Sandbox Guard Active</span>
          </div>
          <p className="text-slate-400 text-[10px] leading-relaxed">
            Non-root execution with strict import checking and memory limits.
          </p>
        </div>

        <a
          href="https://github.com/samk1245/EvoCode-AI"
          target="_blank"
          rel="noreferrer"
          className="flex items-center justify-center gap-2 w-full py-2 px-3 rounded-lg bg-slate-800/60 hover:bg-slate-800 text-slate-300 hover:text-white text-xs border border-slate-700/60 transition-colors"
        >
          <Github className="w-3.5 h-3.5" />
          <span>GitHub Repository</span>
        </a>
      </div>
    </aside>
  );
};
