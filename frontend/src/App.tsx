import React, { Suspense, lazy, useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { AuthModal } from './components/AuthModal';
import { DashboardSkeleton } from './components/ui/Skeleton';
import { Dashboard } from './pages/Dashboard';
import { AIStatus, AlgorithmCatalogItem, OptimizationRun } from './types';
import { fetchAIStatus, fetchAlgorithms, fetchHealth, fetchRuns } from './services/api';
import { useAuth } from './contexts/AuthContext';
import { useTheme } from './contexts/ThemeContext';

const AICodeStudio = lazy(() => import('./pages/AICodeStudio').then((m) => ({ default: m.AICodeStudio })));
const ProjectBuilder = lazy(() => import('./pages/ProjectBuilder').then((m) => ({ default: m.ProjectBuilder })));
const DevToolsHub = lazy(() => import('./pages/DevToolsHub').then((m) => ({ default: m.DevToolsHub })));
const WorkspacesPage = lazy(() => import('./pages/WorkspacesPage').then((m) => ({ default: m.WorkspacesPage })));
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage })));
const AdminConsole = lazy(() => import('./pages/AdminConsole').then((m) => ({ default: m.AdminConsole })));
const Workflow3DView = lazy(() => import('./pages/Workflow3DView').then((m) => ({ default: m.Workflow3DView })));
const AlgorithmLab = lazy(() => import('./pages/AlgorithmLab').then((m) => ({ default: m.AlgorithmLab })));
const OptimizationRuns = lazy(() => import('./pages/OptimizationRuns').then((m) => ({ default: m.OptimizationRuns })));
const CandidateCompare = lazy(() => import('./pages/CandidateCompare').then((m) => ({ default: m.CandidateCompare })));
const BenchmarkExplorer = lazy(() => import('./pages/BenchmarkExplorer').then((m) => ({ default: m.BenchmarkExplorer })));
const AlgorithmLibrary = lazy(() => import('./pages/AlgorithmLibrary').then((m) => ({ default: m.AlgorithmLibrary })));
const Documentation = lazy(() => import('./pages/Documentation').then((m) => ({ default: m.Documentation })));

export const App: React.FC = () => {
  const { user } = useAuth();
  const { reducedMotion } = useTheme();

  const [currentTab, setCurrentTab] = useState<string>('dashboard');
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(false);
  const [mobileNavOpen, setMobileNavOpen] = useState<boolean>(false);
  const [authModalOpen, setAuthModalOpen] = useState<boolean>(false);

  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [aiStatus, setAiStatus] = useState<AIStatus | null>(null);
  const [catalog, setCatalog] = useState<AlgorithmCatalogItem[]>([]);
  const [runs, setRuns] = useState<OptimizationRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [labFamily, setLabFamily] = useState<string>('sorting');
  const [studioDraftCode, setStudioDraftCode] = useState<string | undefined>(undefined);

  useEffect(() => {
    let active = true;

    const loadInitial = async () => {
      try {
        await fetchHealth();
        if (active) setBackendOnline(true);
      } catch {
        if (active) setBackendOnline(false);
      }
      try {
        const [cats, pastRuns, ai] = await Promise.all([
          fetchAlgorithms(),
          fetchRuns(),
          fetchAIStatus(),
        ]);
        if (!active) return;
        setCatalog(cats);
        setRuns(pastRuns);
        setAiStatus(ai);
        setSelectedRunId((prev) => prev || pastRuns[0]?.id || null);
      } catch {
        // ignore transient startup errors
      }
    };

    loadInitial();

    const interval = setInterval(async () => {
      try {
        const updated = await fetchRuns();
        if (active) setRuns(updated);
      } catch {
        // silent poll
      }
    }, 4500);

    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [user?.id]);

  const activeRunsCount = runs.filter((r) => r.status === 'RUNNING').length;

  const handleRunCreated = (newRun: OptimizationRun) => {
    setRuns((prev) => [newRun, ...prev]);
    setSelectedRunId(newRun.id);
    setCurrentTab('runs');
  };

  const openInStudio = (code: string) => {
    setStudioDraftCode(code);
    setCurrentTab('studio');
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden evocode-ambient-bg font-sans">
      <Sidebar
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        collapsed={sidebarCollapsed}
        setCollapsed={setSidebarCollapsed}
        mobileOpen={mobileNavOpen}
        setMobileOpen={setMobileNavOpen}
      />

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header
          backendOnline={backendOnline}
          aiStatus={aiStatus}
          activeRunCount={activeRunsCount}
          onNavigate={setCurrentTab}
          onOpenMobileNav={() => setMobileNavOpen(true)}
          onOpenAuth={() => setAuthModalOpen(true)}
        />

        <main className="flex-1 overflow-y-auto p-4 sm:p-6">
          <div className="max-w-7xl mx-auto">
            <Suspense fallback={<DashboardSkeleton />}>
              <AnimatePresence mode="wait">
                <motion.div
                  key={currentTab}
                  initial={reducedMotion ? undefined : { opacity: 0, y: 6 }}
                  animate={reducedMotion ? undefined : { opacity: 1, y: 0 }}
                  exit={reducedMotion ? undefined : { opacity: 0, y: -4 }}
                  transition={{ duration: 0.18 }}
                >
                  {currentTab === 'dashboard' && (
                    <Dashboard
                      runs={runs}
                      aiStatus={aiStatus}
                      onNavigate={setCurrentTab}
                      onSelectRun={setSelectedRunId}
                      onOpenAuth={() => setAuthModalOpen(true)}
                    />
                  )}
                  {currentTab === 'studio' && (
                    <AICodeStudio
                      aiStatus={aiStatus}
                      initialCode={studioDraftCode}
                      onOpenAuth={() => setAuthModalOpen(true)}
                    />
                  )}
                  {currentTab === 'projects' && (
                    <ProjectBuilder onOpenAuth={() => setAuthModalOpen(true)} />
                  )}
                  {currentTab === 'devtools' && (
                    <DevToolsHub
                      onOpenAuth={() => setAuthModalOpen(true)}
                      onSendToStudio={openInStudio}
                    />
                  )}
                  {currentTab === 'workspaces' && (
                    <WorkspacesPage
                      onOpenAuth={() => setAuthModalOpen(true)}
                      onNavigate={setCurrentTab}
                    />
                  )}
                  {currentTab === 'settings' && (
                    <SettingsPage onOpenAuth={() => setAuthModalOpen(true)} />
                  )}
                  {currentTab === 'admin' && <AdminConsole />}
                  {currentTab === 'workflow3d' && <Workflow3DView />}
                  {currentTab === 'compare' && <CandidateCompare runs={runs} />}
                  {currentTab === 'lab' && (
                    <AlgorithmLab
                      catalog={catalog}
                      initialFamily={labFamily}
                      onRunCreated={handleRunCreated}
                    />
                  )}
                  {currentTab === 'runs' && (
                    <OptimizationRuns
                      runs={runs}
                      selectedRunId={selectedRunId}
                      onSelectRun={setSelectedRunId}
                      onSendToStudio={openInStudio}
                    />
                  )}
                  {currentTab === 'benchmarks' && <BenchmarkExplorer />}
                  {currentTab === 'library' && (
                    <AlgorithmLibrary
                      catalog={catalog}
                      onSelectForLab={(family) => {
                        setLabFamily(family);
                        setCurrentTab('lab');
                      }}
                    />
                  )}
                  {currentTab === 'docs' && <Documentation />}
                </motion.div>
              </AnimatePresence>
            </Suspense>
          </div>
        </main>
      </div>

      <AuthModal open={authModalOpen} onClose={() => setAuthModalOpen(false)} />
    </div>
  );
};

export default App;
