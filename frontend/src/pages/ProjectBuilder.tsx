import React, { useEffect, useState } from 'react';
import {
  CheckSquare,
  Database,
  Download,
  FileCode2,
  FileText,
  FolderGit2,
  Network,
  Plus,
  Rocket,
  Save,
  Server,
  ShieldAlert,
  Sparkles,
  Square,
  Trash2,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  analyzeProject,
  deleteProject,
  downloadProjectZip,
  fetchProjects,
  fetchWorkspaces,
  generateProject,
  generateProjectDocs,
  updateProject,
} from '../services/api';
import { Project, ProjectAnalysisResult, WorkspaceSummary } from '../types';
import { CodeEditor } from '../components/CodeEditor';
import { MarkdownView } from '../components/ui/MarkdownView';

interface ProjectBuilderProps {
  onOpenAuth: () => void;
}

const LAYER_COLORS: Record<string, string> = {
  ui: '#34d399',
  api: '#10b981',
  core: '#059669',
  data: '#0d9488',
  tests: '#84cc16',
  config: '#64748b',
  docs: '#94a3b8',
};

export const ProjectBuilder: React.FC<ProjectBuilderProps> = ({ onOpenAuth }) => {
  const { user } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [workspaces, setWorkspaces] = useState<WorkspaceSummary[]>([]);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const [activeFileIndex, setActiveFileIndex] = useState<number>(0);
  const [inspectorTab, setInspectorTab] = useState<'files' | 'architecture' | 'analysis' | 'readme' | 'schema' | 'api' | 'progress'>('files');

  const [analysis, setAnalysis] = useState<ProjectAnalysisResult | null>(null);
  const [generatedDocs, setGeneratedDocs] = useState<string>('');
  const [analyzing, setAnalyzing] = useState(false);

  const [name, setName] = useState('Realtime Analytics Engine');
  const [description, setDescription] = useState(
    'Event ingestion REST API with background processing, SQL storage, and test suite.'
  );
  const [projectType, setProjectType] = useState('fullstack');
  const [language, setLanguage] = useState('python');
  const [framework, setFramework] = useState('fastapi');
  const [workspaceId, setWorkspaceId] = useState<string>('');
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = async () => {
    if (!user) return;
    try {
      const [pRes, wRes] = await Promise.all([fetchProjects(), fetchWorkspaces()]);
      setProjects(pRes.items);
      setWorkspaces(wRes.workspaces);
      if (pRes.items.length > 0 && !selectedProject) {
        setSelectedProject(pRes.items[0]);
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadAll();
  }, [user]);

  const handleRunProjectAnalysis = async (proj: Project, alsoDocs = false) => {
    setAnalyzing(true);
    try {
      const res = await analyzeProject(proj.id);
      setAnalysis(res);
      if (alsoDocs) {
        const docs = await generateProjectDocs(proj.id, false);
        setGeneratedDocs(docs.markdown);
      }
    } catch (err: any) {
      setNotice(err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      onOpenAuth();
      return;
    }
    setCreating(true);
    setNotice(null);
    try {
      const created = await generateProject({
        name,
        description,
        project_type: projectType,
        language,
        framework,
        workspace_id: workspaceId || null,
        include_docker: true,
        include_tests: true,
      });
      setProjects((prev) => [created, ...prev]);
      setSelectedProject(created);
      setAnalysis(null);
      setGeneratedDocs('');
      setActiveFileIndex(0);
      setNotice(`Generated project '${created.name}' with ${created.file_tree.length} files.`);
    } catch (err: any) {
      setNotice(`Error: ${err.message}`);
    } finally {
      setCreating(false);
    }
  };

  const handleToggleMilestone = async (idx: number) => {
    if (!selectedProject) return;
    const updatedMilestones = selectedProject.milestones.map((m, i) =>
      i === idx ? { ...m, done: !m.done } : m
    );
    try {
      const saved = await updateProject(selectedProject.id, { milestones: updatedMilestones });
      setSelectedProject(saved);
      setProjects((prev) => prev.map((p) => (p.id === saved.id ? saved : p)));
    } catch (err: any) {
      setNotice(err.message);
    }
  };

  const handleSaveFileEdits = async () => {
    if (!selectedProject) return;
    setSaving(true);
    try {
      const saved = await updateProject(selectedProject.id, {
        file_tree: selectedProject.file_tree,
      });
      setSelectedProject(saved);
      setNotice('Saved file changes to project storage.');
    } catch (err: any) {
      setNotice(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await deleteProject(id);
      const next = projects.filter((p) => p.id !== id);
      setProjects(next);
      if (selectedProject?.id === id) {
        setSelectedProject(next[0] || null);
        setAnalysis(null);
      }
    } catch (err: any) {
      setNotice(err.message);
    }
  };

  if (!user) {
    return (
      <div className="rounded-2xl glass-panel p-8 text-center space-y-3 max-w-xl mx-auto mt-8">
        <FolderGit2 className="w-10 h-10 text-emerald-500 mx-auto" />
        <h2 className="text-lg font-bold text-slate-900 dark:text-white">AI Project Builder</h2>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Sign in to scaffold full-stack projects, inspect multi-file architecture graphs, run security audits, and export ZIP starters.
        </p>
        <button
          type="button"
          onClick={onOpenAuth}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-700 to-emerald-500 text-white text-xs font-semibold"
        >
          Sign In to Continue
        </button>
      </div>
    );
  }

  const activeFile = selectedProject?.file_tree[activeFileIndex] || selectedProject?.file_tree[0];

  // Compute clean SVG node coordinates grouped by architectural layer
  const archNodes = analysis?.architecture_graph.nodes || [];
  const archEdges = analysis?.architecture_graph.edges || [];
  const layerOrder = ['ui', 'api', 'core', 'data', 'tests', 'config', 'docs'];
  const nodePositions: Record<string, { x: number; y: number }> = {};
  const colWidth = 175;
  const activeLayers = layerOrder.filter((l) => archNodes.some((n) => n.layer === l));
  activeLayers.forEach((layer, colIdx) => {
    const group = archNodes.filter((n) => n.layer === layer);
    group.forEach((n, rowIdx) => {
      nodePositions[n.id] = {
        x: 70 + colIdx * colWidth,
        y: 55 + rowIdx * 76,
      };
    });
  });
  const svgWidth = Math.max(540, activeLayers.length * colWidth + 60);
  const maxRows = Math.max(1, ...activeLayers.map((l) => archNodes.filter((n) => n.layer === l).length));
  const svgHeight = Math.max(240, maxRows * 76 + 50);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <FolderGit2 className="w-5 h-5 text-emerald-500" />
            <span>AI Project Architecture & Multi-File Builder</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Generate starter codebases, visualize module dependency graphs, run multi-file audits, and export documentation.
          </p>
        </div>
        {selectedProject && (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={analyzing}
              onClick={() => {
                setInspectorTab('architecture');
                handleRunProjectAnalysis(selectedProject, true);
              }}
              className="px-3.5 py-2 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/35 text-emerald-700 dark:text-emerald-300 font-semibold text-xs flex items-center gap-1.5"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>{analyzing ? 'Analyzing...' : 'Analyze Architecture'}</span>
            </button>
            <button
              type="button"
              onClick={() => downloadProjectZip(selectedProject.id, selectedProject.name)}
              className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-700 to-emerald-500 text-white font-semibold text-xs flex items-center gap-2 shadow-sm"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Export ZIP</span>
            </button>
          </div>
        )}
      </div>

      {notice && (
        <div className="px-4 py-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300 text-xs">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: Generator Form + Project List */}
        <div className="xl:col-span-4 space-y-5">
          <form onSubmit={handleGenerate} className="rounded-2xl glass-panel p-5 space-y-3.5">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Rocket className="w-4 h-4 text-emerald-500" />
              <span>Scaffold New Project</span>
            </div>

            <div className="space-y-1">
              <label className="text-[11px] text-slate-500">Project Name</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-emerald-50/60 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs"
              />
            </div>

            <div className="space-y-1">
              <label className="text-[11px] text-slate-500">Description</label>
              <textarea
                rows={2}
                required
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-emerald-50/60 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs resize-none"
              />
            </div>

            <div className="grid grid-cols-3 gap-2">
              <div className="space-y-1">
                <label className="text-[10px] text-slate-500">Type</label>
                <select
                  value={projectType}
                  onChange={(e) => setProjectType(e.target.value)}
                  className="w-full px-2 py-1.5 rounded-lg bg-emerald-50/60 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs"
                >
                  <option value="fullstack">Full-Stack</option>
                  <option value="backend">Backend API</option>
                  <option value="frontend">Frontend</option>
                  <option value="cli">CLI Tool</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-[10px] text-slate-500">Language</label>
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="w-full px-2 py-1.5 rounded-lg bg-emerald-50/60 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs"
                >
                  <option value="python">Python</option>
                  <option value="typescript">TypeScript</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-[10px] text-slate-500">Framework</label>
                <select
                  value={framework}
                  onChange={(e) => setFramework(e.target.value)}
                  className="w-full px-2 py-1.5 rounded-lg bg-emerald-50/60 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs"
                >
                  <option value="fastapi">FastAPI</option>
                  <option value="react">React + Vite</option>
                  <option value="cli">Typer / CLI</option>
                </select>
              </div>
            </div>

            {workspaces.length > 0 && (
              <div className="space-y-1">
                <label className="text-[10px] text-slate-500">Visibility Scope</label>
                <select
                  value={workspaceId}
                  onChange={(e) => setWorkspaceId(e.target.value)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-emerald-50/60 dark:bg-[#050d09] border border-emerald-500/20 dark:border-emerald-900/60 text-xs"
                >
                  <option value="">Private (Only Me)</option>
                  {workspaces.map((ws) => (
                    <option key={ws.id} value={ws.id}>Team: {ws.name}</option>
                  ))}
                </select>
              </div>
            )}

            <button
              type="submit"
              disabled={creating}
              className="w-full py-2.5 rounded-xl bg-gradient-to-r from-emerald-700 to-emerald-500 text-white font-semibold text-xs flex items-center justify-center gap-1.5"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>{creating ? 'Scaffolding...' : 'Generate Project Structure'}</span>
            </button>
          </form>

          {/* Saved Projects List */}
          <div className="rounded-2xl glass-panel p-4 space-y-2.5">
            <div className="text-xs font-bold text-slate-900 dark:text-white">
              Your Projects ({projects.length})
            </div>
            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {projects.map((p) => {
                const active = selectedProject?.id === p.id;
                return (
                  <div
                    key={p.id}
                    className={`p-3 rounded-xl border transition-all flex items-start justify-between gap-2 ${
                      active
                        ? 'bg-emerald-500/12 border-emerald-500/45'
                        : 'bg-emerald-50/50 dark:bg-[#050d09]/70 border-emerald-500/15 dark:border-emerald-900/50'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedProject(p);
                        setActiveFileIndex(0);
                        setAnalysis(null);
                        setGeneratedDocs('');
                      }}
                      className="text-left min-w-0 flex-1 space-y-1"
                    >
                      <div className="text-xs font-bold text-slate-900 dark:text-white truncate">{p.name}</div>
                      <div className="text-[10px] font-mono text-slate-500">
                        {p.language} • {p.framework} • {p.completion_pct}%
                      </div>
                    </button>
                    {p.owner_id === user.id && (
                      <button
                        type="button"
                        onClick={() => handleDelete(p.id)}
                        className="p-1 text-slate-400 hover:text-rose-400"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right: Multi-Tab Project Workspace */}
        <div className="xl:col-span-8">
          {selectedProject ? (
            <div className="rounded-2xl glass-panel p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-emerald-500/15 dark:border-emerald-900/50 pb-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900 dark:text-white">{selectedProject.name}</h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400">{selectedProject.description}</p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {selectedProject.tech_stack.map((t) => (
                    <span key={t} className="px-2 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-[10px] font-mono text-emerald-700 dark:text-emerald-300">
                      {t}
                    </span>
                  ))}
                </div>
              </div>

              {/* Sub-Tabs */}
              <div className="flex flex-wrap gap-2 text-xs">
                {[
                  { id: 'files', label: `Files (${selectedProject.file_tree.length})`, icon: FileCode2 },
                  { id: 'architecture', label: 'Architecture Map', icon: Network },
                  { id: 'analysis', label: 'Quality & Docs Audit', icon: ShieldAlert },
                  { id: 'readme', label: 'README.md', icon: FileText },
                  { id: 'schema', label: 'DB Schema', icon: Database },
                  { id: 'api', label: 'API Routes', icon: Server },
                  { id: 'progress', label: `Progress (${selectedProject.completion_pct}%)`, icon: CheckSquare },
                ].map((t) => {
                  const Icon = t.icon;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => {
                        setInspectorTab(t.id as any);
                        if ((t.id === 'architecture' || t.id === 'analysis') && !analysis && !analyzing) {
                          handleRunProjectAnalysis(selectedProject, true);
                        }
                      }}
                      className={`px-3 py-1.5 rounded-xl flex items-center gap-1.5 font-medium transition-colors ${
                        inspectorTab === t.id
                          ? 'bg-emerald-600 text-white font-semibold'
                          : 'bg-emerald-500/10 text-slate-700 dark:text-slate-300'
                      }`}
                    >
                      <Icon className="w-3.5 h-3.5" />
                      <span>{t.label}</span>
                    </button>
                  );
                })}
              </div>

              {inspectorTab === 'files' && activeFile && (
                <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                  <div className="md:col-span-4 space-y-1.5">
                    {selectedProject.file_tree.map((f, idx) => (
                      <button
                        key={f.path}
                        type="button"
                        onClick={() => setActiveFileIndex(idx)}
                        className={`w-full text-left px-3 py-2 rounded-xl text-xs font-mono truncate border transition-colors ${
                          idx === activeFileIndex
                            ? 'bg-emerald-500/15 border-emerald-500/45 text-emerald-700 dark:text-emerald-300 font-semibold'
                            : 'bg-emerald-50/50 dark:bg-[#050d09]/60 border-emerald-500/15 dark:border-emerald-900/50 text-slate-600 dark:text-slate-300'
                        }`}
                      >
                        {f.path}
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={handleSaveFileEdits}
                      disabled={saving}
                      className="w-full mt-2 py-2 rounded-xl bg-emerald-600/15 border border-emerald-500/40 text-emerald-700 dark:text-emerald-300 text-xs font-semibold flex items-center justify-center gap-1.5"
                    >
                      <Save className="w-3.5 h-3.5" />
                      <span>{saving ? 'Saving...' : 'Save Project Edits'}</span>
                    </button>
                  </div>
                  <div className="md:col-span-8">
                    <CodeEditor
                      value={activeFile.content}
                      language={activeFile.language}
                      filename={activeFile.path}
                      height="380px"
                      onChange={(newVal) => {
                        const nextFiles = selectedProject.file_tree.map((item, idx) =>
                          idx === activeFileIndex ? { ...item, content: newVal } : item
                        );
                        setSelectedProject({ ...selectedProject, file_tree: nextFiles });
                      }}
                    />
                  </div>
                </div>
              )}

              {inspectorTab === 'architecture' && (
                <div className="space-y-4">
                  {analyzing ? (
                    <div className="h-60 rounded-xl bg-emerald-500/5 flex items-center justify-center text-xs font-mono text-emerald-500">
                      Building cross-file dependency graph...
                    </div>
                  ) : analysis ? (
                    <>
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <span className="font-semibold text-slate-800 dark:text-white">
                          Interactive Module Dependency Graph ({archNodes.length} modules, {archEdges.length} links)
                        </span>
                        <div className="flex flex-wrap gap-2 text-[10px] font-mono">
                          {activeLayers.map((l) => (
                            <span key={l} className="inline-flex items-center gap-1 text-slate-500">
                              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: LAYER_COLORS[l] || '#10b981' }} />
                              {l}
                            </span>
                          ))}
                        </div>
                      </div>
                      <div className="overflow-x-auto rounded-xl bg-[#040b08] border border-emerald-900/60 p-3">
                        <svg width={svgWidth} height={svgHeight} className="mx-auto">
                          <defs>
                            <marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
                              <polygon points="0 0, 8 3, 0 6" fill="#34d399" />
                            </marker>
                          </defs>
                          {archEdges.map((e, i) => {
                            const src = nodePositions[e.source];
                            const dst = nodePositions[e.target];
                            if (!src || !dst) return null;
                            return (
                              <line
                                key={i}
                                x1={src.x + 62}
                                y1={src.y}
                                x2={dst.x - 62}
                                y2={dst.y}
                                stroke="#34d399"
                                strokeOpacity={0.55}
                                strokeWidth={1.6}
                                markerEnd="url(#arrow)"
                              />
                            );
                          })}
                          {archNodes.map((n) => {
                            const pos = nodePositions[n.id];
                            if (!pos) return null;
                            const fill = LAYER_COLORS[n.layer] || '#10b981';
                            return (
                              <g key={n.id} transform={`translate(${pos.x}, ${pos.y})`}>
                                <rect
                                  x={-62}
                                  y={-22}
                                  width={124}
                                  height={44}
                                  rx={10}
                                  fill="#081610"
                                  stroke={fill}
                                  strokeWidth={1.5}
                                />
                                <text
                                  textAnchor="middle"
                                  y={-3}
                                  fill="#ecfdf5"
                                  fontSize={10}
                                  fontFamily="JetBrains Mono, monospace"
                                >
                                  {n.label.slice(0, 15)}
                                </text>
                                <text
                                  textAnchor="middle"
                                  y={12}
                                  fill={fill}
                                  fontSize={9}
                                  fontFamily="JetBrains Mono, monospace"
                                >
                                  {n.layer} • {n.quality_score !== null ? `${n.quality_score}/100` : `${n.lines}L`}
                                </text>
                              </g>
                            );
                          })}
                        </svg>
                      </div>
                    </>
                  ) : null}
                </div>
              )}

              {inspectorTab === 'analysis' && (
                <div className="space-y-4">
                  {analyzing ? (
                    <div className="h-52 flex items-center justify-center text-xs font-mono text-emerald-500">
                      Scanning all project files...
                    </div>
                  ) : analysis ? (
                    <>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono text-xs">
                        <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20">
                          <div className="text-[10px] text-slate-500">PROJECT HEALTH</div>
                          <div className="text-lg font-bold text-emerald-600 dark:text-emerald-400">
                            {analysis.summary.overall_quality_score}/100
                          </div>
                        </div>
                        <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20">
                          <div className="text-[10px] text-slate-500">TOTAL LINES</div>
                          <div className="text-lg font-bold">{analysis.summary.total_lines}</div>
                        </div>
                        <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20">
                          <div className="text-[10px] text-slate-500">LINT / BUGS</div>
                          <div className="text-lg font-bold text-amber-500">{analysis.summary.total_issues}</div>
                        </div>
                        <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-[#050d09] border border-emerald-500/20">
                          <div className="text-[10px] text-slate-500">SECURITY</div>
                          <div className="text-lg font-bold text-rose-500">{analysis.summary.total_security_findings}</div>
                        </div>
                      </div>

                      <div className="overflow-x-auto rounded-xl border border-emerald-500/20">
                        <table className="w-full text-left text-xs font-mono">
                          <thead className="bg-emerald-50/70 dark:bg-[#050d09] text-slate-500">
                            <tr>
                              <th className="px-3 py-2">FILE</th>
                              <th className="px-3 py-2">LAYER</th>
                              <th className="px-3 py-2">QUALITY</th>
                              <th className="px-3 py-2">COMPLEXITY</th>
                              <th className="px-3 py-2">ISSUES</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-emerald-500/10">
                            {analysis.files.map((f) => (
                              <tr key={f.path}>
                                <td className="px-3 py-2 font-semibold">{f.path}</td>
                                <td className="px-3 py-2 text-emerald-500">{f.layer}</td>
                                <td className="px-3 py-2">{f.quality_score !== null ? `${f.quality_score}/100` : '—'}</td>
                                <td className="px-3 py-2">{f.cyclomatic_complexity}</td>
                                <td className="px-3 py-2">{f.issues_count + f.security_count}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>

                      {generatedDocs && (
                        <div className="space-y-2 pt-2">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-slate-900 dark:text-white">
                              Generated Project Architecture Documentation
                            </span>
                            <button
                              type="button"
                              onClick={async () => {
                                const res = await generateProjectDocs(selectedProject.id, true);
                                setSelectedProject({ ...selectedProject, readme_md: res.markdown });
                                setNotice('Updated project README.md with generated architecture documentation!');
                              }}
                              className="px-3 py-1 rounded-lg bg-emerald-600 text-white text-[11px] font-semibold"
                            >
                              Apply to README.md
                            </button>
                          </div>
                          <div className="p-4 rounded-xl bg-emerald-50/50 dark:bg-[#050d09] border border-emerald-500/20 max-h-72 overflow-y-auto">
                            <MarkdownView content={generatedDocs} />
                          </div>
                        </div>
                      )}
                    </>
                  ) : null}
                </div>
              )}

              {inspectorTab === 'readme' && (
                <div className="p-4 rounded-xl bg-emerald-50/50 dark:bg-[#050d09] border border-emerald-500/20">
                  <MarkdownView content={selectedProject.readme_md} />
                </div>
              )}

              {inspectorTab === 'schema' && (
                <CodeEditor
                  value={selectedProject.schema_sql || '-- No SQL schema defined'}
                  language="sql"
                  filename="db/schema.sql"
                  readOnly
                  height="320px"
                />
              )}

              {inspectorTab === 'api' && (
                <div className="space-y-2">
                  {selectedProject.api_spec.length === 0 ? (
                    <p className="text-xs text-slate-500">No REST endpoints defined for this project type.</p>
                  ) : (
                    selectedProject.api_spec.map((ep, idx) => (
                      <div
                        key={idx}
                        className="p-3 rounded-xl bg-emerald-50/50 dark:bg-[#050d09] border border-emerald-500/20 flex items-center gap-3 text-xs font-mono"
                      >
                        <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 font-bold">{ep.method}</span>
                        <span className="text-slate-900 dark:text-white font-semibold">{ep.path}</span>
                        <span className="text-slate-500 font-sans ml-auto">{ep.summary}</span>
                      </div>
                    ))
                  )}
                </div>
              )}

              {inspectorTab === 'progress' && (
                <div className="space-y-2.5">
                  {selectedProject.milestones.map((m, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => handleToggleMilestone(idx)}
                      className="w-full p-3 rounded-xl bg-emerald-50/50 dark:bg-[#050d09] border border-emerald-500/20 flex items-center gap-3 text-left"
                    >
                      {m.done ? (
                        <CheckSquare className="w-4 h-4 text-emerald-500 shrink-0" />
                      ) : (
                        <Square className="w-4 h-4 text-slate-400 shrink-0" />
                      )}
                      <span className={`text-xs ${m.done ? 'line-through text-slate-500' : 'text-slate-800 dark:text-slate-100 font-medium'}`}>
                        {m.title}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="h-80 rounded-2xl glass-panel flex flex-col items-center justify-center text-xs text-slate-500">
              Generate or select a project to inspect files, architecture graph, and multi-file quality audits.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
