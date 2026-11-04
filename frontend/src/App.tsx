import React, { useState, useEffect } from 'react';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { Dashboard } from './pages/Dashboard';
import { AlgorithmLab } from './pages/AlgorithmLab';
import { OptimizationRuns } from './pages/OptimizationRuns';
import { BenchmarkExplorer } from './pages/BenchmarkExplorer';
import { AlgorithmLibrary } from './pages/AlgorithmLibrary';
import { Documentation } from './pages/Documentation';
import { Workflow3DView } from './pages/Workflow3DView';
import { CandidateCompare } from './pages/CandidateCompare';
import { AlgorithmCatalogItem, OptimizationRun } from './types';
import { fetchAlgorithms, fetchHealth, fetchRuns } from './services/api';

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<string>('dashboard');
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [catalog, setCatalog] = useState<AlgorithmCatalogItem[]>([]);
  const [runs, setRuns] = useState<OptimizationRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);

  // Initial load
  useEffect(() => {
    const checkBackend = async () => {
      try {
        await fetchHealth();
        setBackendOnline(true);
      } catch {
        setBackendOnline(false);
      }
    };

    const loadData = async () => {
      try {
        const [cats, pastRuns] = await Promise.all([fetchAlgorithms(), fetchRuns()]);
        setCatalog(cats);
        setRuns(pastRuns);
        if (pastRuns.length > 0 && !selectedRunId) {
          setSelectedRunId(pastRuns[0].id);
        }
      } catch (err) {
        console.error('Failed to load initial data:', err);
      }
    };

    checkBackend();
    loadData();

    // Poll runs every 4 seconds to catch active background optimizations
    const interval = setInterval(async () => {
      try {
        const updatedRuns = await fetchRuns();
        setRuns(updatedRuns);
      } catch {
        // silent polling catch
      }
    }, 4000);

    return () => clearInterval(interval);
  }, [selectedRunId]);

  const activeRunsCount = runs.filter((r) => r.status === 'RUNNING').length;

  const handleRunCreated = (newRun: OptimizationRun) => {
    setRuns((prev) => [newRun, ...prev]);
    setSelectedRunId(newRun.id);
    setCurrentTab('runs');
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 font-sans">
      {/* Sidebar */}
      <Sidebar currentTab={currentTab} setCurrentTab={setCurrentTab} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header backendOnline={backendOnline} activeRunCount={activeRunsCount} />

        <main className="flex-1 overflow-y-auto p-6 bg-slate-950/50">
          {currentTab === 'dashboard' && (
            <Dashboard
              runs={runs}
              onNavigate={setCurrentTab}
              onSelectRun={setSelectedRunId}
            />
          )}

          {currentTab === 'workflow3d' && <Workflow3DView />}

          {currentTab === 'compare' && <CandidateCompare runs={runs} />}

          {currentTab === 'lab' && (
            <AlgorithmLab
              catalog={catalog}
              onRunCreated={handleRunCreated}
            />
          )}

          {currentTab === 'runs' && (
            <OptimizationRuns
              runs={runs}
              selectedRunId={selectedRunId}
              onSelectRun={setSelectedRunId}
            />
          )}

          {currentTab === 'benchmarks' && <BenchmarkExplorer />}

          {currentTab === 'library' && (
            <AlgorithmLibrary
              catalog={catalog}
              onSelectForLab={(_family) => {
                setCurrentTab('lab');
              }}
            />
          )}

          {currentTab === 'docs' && <Documentation />}
        </main>
      </div>
    </div>
  );
};

export default App;
