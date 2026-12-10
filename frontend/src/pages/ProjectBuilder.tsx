import React, { useEffect, useState } from 'react';
import {
  CheckSquare,
  Database,
  Download,
  FileCode2,
  FileText,
  FolderGit2,
  Plus,
  Rocket,
  Save,
  Server,
  Square,
  Trash2,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  deleteProject,
  downloadProjectZip,
  fetchProjects,
  fetchWorkspaces,
  generateProject,
  updateProject,
} from '../services/api';
import { Project, WorkspaceSummary } from '../types';
import { CodeEditor } from '../components/CodeEditor';
import { MarkdownView } from '../components/ui/MarkdownView';

interface ProjectBuilderProps {
  onOpenAuth: () => void;
}

export const ProjectBuilder: React.FC<ProjectBuilderProps> = ({ onOpenAuth }) => {
  const { user } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [workspaces, setWorkspaces] = useState<WorkspaceSummary[]>([]);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const [activeFileIndex, setActiveFileIndex] = useState<number>(0);
  const [inspectorTab, setInspectorTab] = useState<'files' | 'readme' | 'schema' | 'api' | 'progress'>('files');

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
      if (selectedProject?.id === id) setSelectedProject(next[0] || null);
    } catch (err: any) {
      setNotice(err.message);
    }
  };

  if (!user) {
    return (
      <div className="rounded-2xl glass-panel p-8 text-center space-y-3 max-w-xl mx-auto mt-8">
        <FolderGit2 className="w-10 h-10 text-cyan-400 mx-auto" />
        <h2 className="text-lg font-bold text-slate-900 dark:text-white">AI Project Builder</h2>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Sign in to scaffold private or team-shared full-stack projects, SQL schemas, OpenAPI specs, and downloadable ZIP starters.
        </p>
        <button
          type="button"
          onClick={onOpenAuth}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-violet-600 text-white text-xs font-semibold"
        >
          Sign In to Continue
        </button>
      </div>
    );
  }

  const activeFile = selectedProject?.file_tree[activeFileIndex] || selectedProject?.file_tree[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <FolderGit2 className="w-5 h-5 text-violet-400" />
            <span>AI Project Architecture Builder</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Generate starter codebases, API endpoints, SQL schemas, READMEs, and track project milestones.
          </p>
        </div>
        {selectedProject && (
          <button
            type="button"
            onClick={() => downloadProjectZip(selectedProject.id, selectedProject.name)}
            className="px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-xs flex items-center gap-2 shadow-sm self-start sm:self-auto"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export ZIP Archive</span>
          </button>
        )}
      </div>

      {notice && (
        <div className="px-4 py-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-600 dark:text-cyan-300 text-xs">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: Generator Form + Project List */}
        <div className="xl:col-span-4 space-y-5">
          <form onSubmit={handleGenerate} className="rounded-2xl glass-panel p-5 space-y-3.5">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Rocket className="w-4 h-4 text-cyan-400" />
              <span>Scaffold New Project</span>
            </div>

            <div className="space-y-1">
              <label className="text-[11px] text-slate-500">Project Name</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
              />
            </div>

            <div className="space-y-1">
              <label className="text-[11px] text-slate-500">Description</label>
              <textarea
                rows={2}
                required
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs resize-none"
              />
            </div>

            <div className="grid grid-cols-3 gap-2">
              <div className="space-y-1">
                <label className="text-[10px] text-slate-500">Type</label>
                <select
                  value={projectType}
                  onChange={(e) => setProjectType(e.target.value)}
                  className="w-full px-2 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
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
                  className="w-full px-2 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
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
                  className="w-full px-2 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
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
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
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
              className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-violet-600 text-white font-semibold text-xs flex items-center justify-center gap-1.5"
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
                        ? 'bg-cyan-500/10 border-cyan-500/45'
                        : 'bg-slate-100/70 dark:bg-slate-950/60 border-slate-200 dark:border-slate-800'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => { setSelectedProject(p); setActiveFileIndex(0); }}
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
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900 dark:text-white">{selectedProject.name}</h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400">{selectedProject.description}</p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {selectedProject.tech_stack.map((t) => (
                    <span key={t} className="px-2 py-0.5 rounded-full bg-violet-500/10 border border-violet-500/30 text-[10px] font-mono text-violet-400">
                      {t}
                    </span>
                  ))}
                </div>
              </div>

              {/* Sub-Tabs */}
              <div className="flex flex-wrap gap-2 text-xs">
                {[
                  { id: 'files', label: `Files (${selectedProject.file_tree.length})`, icon: FileCode2 },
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
                      onClick={() => setInspectorTab(t.id as any)}
                      className={`px-3 py-1.5 rounded-xl flex items-center gap-1.5 font-medium transition-colors ${
                        inspectorTab === t.id
                          ? 'bg-cyan-500 text-slate-950 font-semibold'
                          : 'bg-slate-200/70 dark:bg-slate-900 text-slate-600 dark:text-slate-300'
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
                            ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-400 font-semibold'
                            : 'bg-slate-100/70 dark:bg-slate-950/60 border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300'
                        }`}
                      >
                        {f.path}
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={handleSaveFileEdits}
                      disabled={saving}
                      className="w-full mt-2 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-500 text-xs font-semibold flex items-center justify-center gap-1.5"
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

              {inspectorTab === 'readme' && (
                <div className="p-4 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800">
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
                        className="p-3 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 flex items-center gap-3 text-xs font-mono"
                      >
                        <span className="px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-400 font-bold">{ep.method}</span>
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
                      className="w-full p-3 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 flex items-center gap-3 text-left"
                    >
                      {m.done ? (
                        <CheckSquare className="w-4 h-4 text-emerald-400 shrink-0" />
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
              Generate or select a project to inspect files, schema, and API architecture.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
