import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  BookOpen,
  Bot,
  ChevronLeft,
  ChevronRight,
  Dna,
  FlaskConical,
  FolderGit2,
  GitCompare,
  LayoutDashboard,
  Library,
  LineChart,
  Settings,
  Shield,
  ShieldCheck,
  Sparkles,
  Users,
  Wrench,
  X,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';

interface SidebarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  collapsed: boolean;
  setCollapsed: (v: boolean) => void;
  mobileOpen: boolean;
  setMobileOpen: (v: boolean) => void;
}

interface NavGroup {
  label: string;
  items: Array<{ id: string; label: string; icon: React.FC<{ className?: string }> }>;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  setCurrentTab,
  collapsed,
  setCollapsed,
  mobileOpen,
  setMobileOpen,
}) => {
  const { user } = useAuth();
  const { reducedMotion } = useTheme();

  const groups: NavGroup[] = [
    {
      label: 'AI Workspace',
      items: [
        { id: 'dashboard', label: 'Overview', icon: LayoutDashboard },
        { id: 'studio', label: 'AI Code Studio', icon: Bot },
        { id: 'projects', label: 'AI Project Builder', icon: FolderGit2 },
        { id: 'devtools', label: 'DevTools Hub', icon: Wrench },
      ],
    },
    {
      label: 'Algorithm Lab',
      items: [
        { id: 'workflow3d', label: '3D Workflow', icon: Sparkles },
        { id: 'lab', label: 'Algorithm Lab', icon: FlaskConical },
        { id: 'runs', label: 'Optimization Runs', icon: Dna },
        { id: 'compare', label: 'Candidate Diff', icon: GitCompare },
        { id: 'benchmarks', label: 'Benchmarks', icon: LineChart },
        { id: 'library', label: 'Algorithm Library', icon: Library },
      ],
    },
    {
      label: 'Platform',
      items: [
        { id: 'workspaces', label: 'Team Workspaces', icon: Users },
        { id: 'docs', label: 'Documentation', icon: BookOpen },
        { id: 'settings', label: 'Settings', icon: Settings },
        ...(user?.role === 'admin' ? [{ id: 'admin', label: 'Admin Console', icon: Shield }] : []),
      ],
    },
  ];

  const handleSelect = (id: string) => {
    setCurrentTab(id);
    setMobileOpen(false);
  };

  const renderSidebarBody = (isMobile: boolean) => {
    const isCollapsed = !isMobile && collapsed;
    return (
      <div className="flex flex-col h-full justify-between select-none">
        <div>
          {/* Brand Header */}
          <div className="h-16 flex items-center justify-between px-4 border-b border-slate-200/80 dark:border-slate-800/80">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-emerald-800 via-emerald-600 to-emerald-400 flex items-center justify-center shadow-lg shadow-emerald-600/25 shrink-0">
                <Dna className="w-4 h-4 text-white" />
              </div>
              {!isCollapsed && (
                <div className="min-w-0">
                  <div className="font-heading font-bold tracking-tight text-slate-900 dark:text-white flex items-center gap-1.5 text-sm">
                    <span>EvoCode</span>
                    <span className="text-emerald-700 dark:text-emerald-300 font-mono text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/35">
                      v2.5
                    </span>
                  </div>
                  <div className="text-[10px] text-slate-500 dark:text-emerald-300/60 font-mono tracking-wider truncate">
                    AI DEV PLATFORM
                  </div>
                </div>
              )}
            </div>

            {isMobile ? (
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setCollapsed(!collapsed)}
                title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                className="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:text-cyan-500 hover:bg-slate-200/60 dark:hover:bg-slate-800/70 transition-colors"
              >
                {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
              </button>
            )}
          </div>

          {/* Navigation Groups */}
          <nav className="p-2.5 space-y-4 overflow-y-auto max-h-[calc(100vh-148px)]">
            {groups.map((group) => (
              <div key={group.label} className="space-y-1">
                {!isCollapsed && (
                  <div className="px-3 text-[10px] font-mono uppercase tracking-widest text-slate-400 dark:text-slate-500 pb-0.5">
                    {group.label}
                  </div>
                )}
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const isActive = currentTab === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => handleSelect(item.id)}
                      title={isCollapsed ? item.label : undefined}
                      className={`relative w-full flex items-center ${
                        isCollapsed ? 'justify-center px-2' : 'gap-2.5 px-3'
                      } py-2 rounded-xl text-xs font-medium transition-colors ${
                        isActive
                          ? 'text-emerald-800 dark:text-emerald-200 font-semibold'
                          : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-emerald-50 hover:bg-emerald-500/10'
                      }`}
                    >
                      {isActive && (
                        <motion.div
                          layoutId={reducedMotion ? undefined : isMobile ? 'mobile-nav-pill' : 'desktop-nav-pill'}
                          transition={{ type: 'spring', stiffness: 360, damping: 30 }}
                          className="absolute inset-0 rounded-xl bg-gradient-to-r from-emerald-500/18 to-emerald-700/10 border border-emerald-500/40"
                        />
                      )}
                      <Icon className={`relative z-10 w-4 h-4 shrink-0 ${isActive ? 'text-emerald-600 dark:text-emerald-400' : ''}`} />
                      {!isCollapsed && <span className="relative z-10 truncate">{item.label}</span>}
                    </button>
                  );
                })}
              </div>
            ))}
          </nav>
        </div>

        {/* Footer Guard Status */}
        <div className="p-3 border-t border-slate-200/80 dark:border-slate-800/80">
          <div
            className={`p-2.5 rounded-xl bg-slate-100/80 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 flex items-center ${
              isCollapsed ? 'justify-center' : 'gap-2'
            }`}
          >
            <ShieldCheck className="w-4 h-4 text-emerald-500 shrink-0" />
            {!isCollapsed && (
              <div className="min-w-0">
                <div className="text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
                  Subprocess Sandbox
                </div>
                <div className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  AST Guard + Isolated Execution
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  return (
    <>
      {/* Desktop Collapsible Sidebar */}
      <motion.aside
        animate={{ width: collapsed ? 72 : 248 }}
        transition={reducedMotion ? { duration: 0 } : { type: 'spring', stiffness: 300, damping: 32 }}
        className="hidden md:flex flex-col shrink-0 border-r border-slate-200/80 dark:border-slate-800/80 glass-panel z-20"
      >
        {renderSidebarBody(false)}
      </motion.aside>

      {/* Mobile Drawer Sidebar */}
      <AnimatePresence>
        {mobileOpen && (
          <div className="fixed inset-0 z-50 md:hidden flex">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm"
            />
            <motion.aside
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              transition={{ type: 'spring', stiffness: 320, damping: 32 }}
              className="relative w-64 max-w-[82vw] h-full glass-panel border-r border-slate-800 z-10"
            >
              {renderSidebarBody(true)}
            </motion.aside>
          </div>
        )}
      </AnimatePresence>
    </>
  );
};
