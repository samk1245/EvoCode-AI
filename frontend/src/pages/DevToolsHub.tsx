import React, { useEffect, useState } from 'react';
import {
  BookMarked,
  Braces,
  CheckCircle2,
  Code2,
  Database,
  FileText,
  GitBranch,
  Github,
  GraduationCap,
  Map,
  Plus,
  Regex,
  Search,
  Star,
  Terminal,
  Trash2,
  Wrench,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  analyzeGitHubRepo,
  createSnippet,
  deleteSnippet,
  evaluateInterviewSolution,
  fetchDsaModules,
  fetchInterviewChallenges,
  fetchRegexLibrary,
  fetchSnippets,
  generateApiDocsTool,
  generateReadmeTool,
  generateRoadmapTool,
  runGitAssistant,
  runJsonTool,
  runSqlAssistant,
  testRegexTool,
  updateSnippet,
} from '../services/api';
import { CodeSnippet } from '../types';
import { CodeEditor } from '../components/CodeEditor';
import { ExpandableCardDeck } from '../components/ui/InteractiveCard3D';
import { MarkdownView } from '../components/ui/MarkdownView';

interface DevToolsHubProps {
  onOpenAuth: () => void;
  onSendToStudio: (code: string) => void;
}

interface ToolDef {
  id: string;
  title: string;
  subtitle: string;
  badge: string;
  icon: React.FC<{ className?: string }>;
}

const TOOLS: ToolDef[] = [
  { id: 'github', title: 'GitHub & README', subtitle: 'Analyze public repos & generate READMEs', badge: 'REST API', icon: Github },
  { id: 'sql', title: 'SQL Query Assistant', subtitle: 'In-memory SQLite execution & EXPLAIN', badge: 'Live SQL', icon: Database },
  { id: 'regex', title: 'Regex Lab & Tester', subtitle: 'Capture groups, library & ReDoS guard', badge: 'Engine', icon: Regex },
  { id: 'json', title: 'JSON & Type Inference', subtitle: 'Format, validate, TS & Pydantic models', badge: 'Parser', icon: Braces },
  { id: 'apidocs', title: 'API Doc Generator', subtitle: 'Extract FastAPI/Express routes to OpenAPI', badge: 'AST/Regex', icon: FileText },
  { id: 'git', title: 'Git Command Helper', subtitle: 'Goal-to-command workflow with risk tags', badge: 'Safe CLI', icon: GitBranch },
  { id: 'interview', title: 'DSA, Interview & Roadmaps', subtitle: 'Sandboxed coding tests & learning tracks', badge: 'Sandbox', icon: GraduationCap },
  { id: 'snippets', title: 'Code Snippet Vault', subtitle: 'Private searchable snippets & analytics', badge: 'Library', icon: BookMarked },
];

export const DevToolsHub: React.FC<DevToolsHubProps> = ({ onOpenAuth, onSendToStudio }) => {
  const { user } = useAuth();
  const [activeToolId, setActiveToolId] = useState<string | null>('sql');

  // GitHub & README state
  const [repoInput, setRepoInput] = useState('fastapi/fastapi');
  const [ghResult, setGhResult] = useState<Record<string, any> | null>(null);
  const [ghError, setGhError] = useState<string | null>(null);
  const [ghLoading, setGhLoading] = useState(false);
  const [readmeName, setReadmeName] = useState('EvoCode Worker');
  const [readmeDesc, setReadmeDesc] = useState('Fast, sandboxed algorithmic execution microservice.');
  const [readmeOut, setReadmeOut] = useState('');

  // SQL state
  const [schemaSql, setSchemaSql] = useState(
    "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, tier TEXT);\nINSERT INTO users VALUES (1, 'Ada', 'pro'), (2, 'Linus', 'core');"
  );
  const [sqlQuery, setSqlQuery] = useState('SELECT id, name, tier FROM users WHERE tier = \'pro\' LIMIT 20;');
  const [sqlRes, setSqlRes] = useState<Record<string, any> | null>(null);

  // Regex state
  const [rxPattern, setRxPattern] = useState('\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}\\b');
  const [rxFlags, setRxFlags] = useState('i');
  const [rxText, setRxText] = useState('Contact team@evocode.ai or support@example.org for access.');
  const [rxLib, setRxLib] = useState<Array<{ name: string; pattern: string; flags: string }>>([]);
  const [rxRes, setRxRes] = useState<Record<string, any> | null>(null);

  // JSON state
  const [rawJson, setRawJson] = useState('{"service":"evocode","version":2,"features":["ast","sandbox","monaco"],"active":true}');
  const [jsonRes, setJsonRes] = useState<Record<string, any> | null>(null);

  // API Docs state
  const [apiSrc, setApiSrc] = useState(
    "@router.get('/items')\ndef list_items(limit: int = 20):\n    return []\n\n@router.post('/items')\ndef create_item(name: str):\n    return {'name': name}"
  );
  const [apiDocsRes, setApiDocsRes] = useState<Record<string, any> | null>(null);

  // Git state
  const [gitGoal, setGitGoal] = useState('undo last commit safely');
  const [gitRes, setGitRes] = useState<Array<Record<string, string>>>([]);

  // DSA / Interview / Roadmap state
  const [dsaList, setDsaList] = useState<Array<Record<string, any>>>([]);
  const [challenges, setChallenges] = useState<Array<Record<string, any>>>([]);
  const [selectedChallengeId, setSelectedChallengeId] = useState<string>('');
  const [challengeCode, setChallengeCode] = useState<string>('');
  const [challengeEval, setChallengeEval] = useState<Record<string, any> | null>(null);
  const [roadmapTrack, setRoadmapTrack] = useState('backend');
  const [roadmapLevel, setRoadmapLevel] = useState('intermediate');
  const [roadmapRes, setRoadmapRes] = useState<Record<string, any> | null>(null);

  // Snippets state
  const [snippets, setSnippets] = useState<CodeSnippet[]>([]);
  const [snipSearch, setSnipSearch] = useState('');
  const [newSnipTitle, setNewSnipTitle] = useState('');
  const [newSnipLang, setNewSnipLang] = useState('python');
  const [newSnipCode, setNewSnipCode] = useState('def memoize(fn):\n    cache = {}\n    return lambda x: cache.setdefault(x, fn(x))\n');

  useEffect(() => {
    if (!user) return;
    fetchRegexLibrary().then(setRxLib).catch(() => {});
    fetchDsaModules().then(setDsaList).catch(() => {});
    fetchInterviewChallenges()
      .then((list) => {
        setChallenges(list);
        if (list.length > 0) {
          setSelectedChallengeId(list[0].id);
          setChallengeCode(list[0].starter_code);
        }
      })
      .catch(() => {});
    fetchSnippets().then((res) => setSnippets(res.items)).catch(() => {});
  }, [user]);

  if (!user) {
    return (
      <div className="rounded-2xl glass-panel p-8 text-center space-y-3 max-w-xl mx-auto mt-8">
        <Wrench className="w-10 h-10 text-cyan-400 mx-auto" />
        <h2 className="text-lg font-bold text-slate-900 dark:text-white">Developer Productivity Hub</h2>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Sign in to access GitHub Repo Analyzer, SQLite Sandbox, Regex Tester, JSON Schema Inference, API Docs, Interview Evaluator, Roadmaps, and your private Snippet Vault.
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

  const renderExpandedTool = (tool: ToolDef) => {
    switch (tool.id) {
      case 'github':
        return (
          <div className="space-y-5">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">GitHub Repository Analyzer</h3>
                <div className="flex gap-2">
                  <input
                    value={repoInput}
                    onChange={(e) => setRepoInput(e.target.value)}
                    placeholder="owner/repo or https://github.com/..."
                    className="flex-1 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
                  />
                  <button
                    type="button"
                    disabled={ghLoading}
                    onClick={async () => {
                      setGhLoading(true);
                      setGhError(null);
                      try {
                        setGhResult(await analyzeGitHubRepo(repoInput));
                      } catch (err: any) {
                        setGhError(err.message);
                      } finally {
                        setGhLoading(false);
                      }
                    }}
                    className="px-4 py-2 rounded-xl bg-cyan-500 text-slate-950 font-semibold text-xs"
                  >
                    {ghLoading ? 'Fetching...' : 'Analyze'}
                  </button>
                </div>
                {ghError && (
                  <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-400 text-xs">
                    {ghError}
                  </div>
                )}
                {ghResult && (
                  <div className="p-4 rounded-xl bg-emerald-50/60 dark:bg-[#050d09]/80 border border-emerald-500/20 space-y-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900 dark:text-white">{ghResult.full_name}</span>
                      <span className="font-mono text-emerald-500 font-bold">Health: {ghResult.health_score}%</span>
                    </div>
                    <p className="text-slate-500">{ghResult.description}</p>
                    <div className="flex flex-wrap gap-2 font-mono text-[11px]">
                      <span>Stars: {ghResult.stars}</span>
                      <span>• Forks: {ghResult.forks}</span>
                      <span>• Open Issues: {ghResult.open_issues}</span>
                      <span>• License: {ghResult.license}</span>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {ghResult.languages?.map((l: any) => (
                        <span key={l.language} className="px-2 py-0.5 rounded bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 text-[10px] font-mono">
                          {l.language} {l.pct}%
                        </span>
                      ))}
                    </div>
                    {ghResult.checks && (
                      <div className="grid grid-cols-3 gap-1.5 pt-1 text-[10px] font-mono">
                        {Object.entries(ghResult.checks).map(([k, ok]) => (
                          <div
                            key={k}
                            className={`px-2 py-1 rounded border ${
                              ok
                                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-600 dark:text-emerald-300'
                                : 'bg-rose-500/10 border-rose-500/30 text-rose-400'
                            }`}
                          >
                            {ok ? '✓' : '✕'} {k.replace('has_', '')}
                          </div>
                        ))}
                      </div>
                    )}
                    {ghResult.recent_commits?.length > 0 && (
                      <div className="space-y-1 pt-1 border-t border-emerald-500/15">
                        <div className="text-[10px] font-mono uppercase text-slate-400">Recent Commits</div>
                        {ghResult.recent_commits.slice(0, 4).map((c: any) => (
                          <div key={c.sha} className="text-[11px] font-mono truncate text-slate-600 dark:text-slate-300">
                            <span className="text-emerald-500">{c.sha}</span> {c.message}
                          </div>
                        ))}
                      </div>
                    )}
                    {ghResult.contributors?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {ghResult.contributors.map((ct: any) => (
                          <span key={ct.login} className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-[10px] font-mono text-emerald-700 dark:text-emerald-300">
                            @{ct.login} ({ct.contributions})
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">README.md Generator</h3>
                <input
                  value={readmeName}
                  onChange={(e) => setReadmeName(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
                />
                <textarea
                  rows={2}
                  value={readmeDesc}
                  onChange={(e) => setReadmeDesc(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs resize-none"
                />
                <button
                  type="button"
                  onClick={async () => {
                    const res = await generateReadmeTool({
                      project_name: readmeName,
                      description: readmeDesc,
                      tech_stack: ['Python 3.12', 'FastAPI', 'React'],
                      features: ['AST Sandbox', 'Automated Pytest'],
                    });
                    setReadmeOut(res.markdown);
                  }}
                  className="px-4 py-2 rounded-xl bg-violet-600 text-white font-semibold text-xs"
                >
                  Generate README.md
                </button>
                {readmeOut && <MarkdownView content={readmeOut} />}
              </div>
            </div>
          </div>
        );

      case 'sql':
        return (
          <div className="space-y-4">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-200">In-Memory Schema & Seed DDL</label>
                <CodeEditor value={schemaSql} onChange={setSchemaSql} language="sql" filename="schema.sql" height="170px" />
              </div>
              <div className="space-y-2">
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-200">SQL Query</label>
                <CodeEditor
                  value={sqlQuery}
                  onChange={setSqlQuery}
                  language="sql"
                  filename="query.sql"
                  height="170px"
                  onRun={async () => setSqlRes(await runSqlAssistant({ sql: sqlQuery, schema_sql: schemaSql, execute_in_memory: true }))}
                />
              </div>
            </div>
            {sqlRes && (
              <div className="p-4 rounded-xl bg-slate-100/80 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 space-y-3 text-xs">
                {sqlRes.error ? (
                  <div className="text-rose-400 font-mono">{sqlRes.error}</div>
                ) : (
                  <>
                    <div className="flex items-center justify-between">
                      <span className="text-emerald-400 font-semibold">Executed cleanly ({sqlRes.row_count} rows)</span>
                      <span className="font-mono text-[10px] text-slate-500">
                        Plan: {sqlRes.query_plan?.map((p: any) => p.detail).join(' → ') || 'Direct'}
                      </span>
                    </div>
                    {sqlRes.warnings?.map((w: string, i: number) => (
                      <div key={i} className="text-amber-400 text-[11px]">• {w}</div>
                    ))}
                    {sqlRes.columns?.length > 0 && (
                      <div className="overflow-x-auto">
                        <table className="w-full text-left font-mono text-[11px]">
                          <thead>
                            <tr className="border-b border-slate-700 text-cyan-400">
                              {sqlRes.columns.map((c: string) => <th key={c} className="py-1.5 pr-4">{c}</th>)}
                            </tr>
                          </thead>
                          <tbody>
                            {sqlRes.rows.map((r: any[], idx: number) => (
                              <tr key={idx} className="border-b border-slate-800/50">
                                {r.map((val, vi) => <td key={vi} className="py-1.5 pr-4">{String(val)}</td>)}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </>
                )}
              </div>
            )}
          </div>
        );

      case 'regex':
        return (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-1.5">
              {rxLib.map((item) => (
                <button
                  key={item.name}
                  type="button"
                  onClick={() => { setRxPattern(item.pattern); setRxFlags(item.flags); }}
                  className="px-2.5 py-1 rounded-lg bg-slate-200/70 dark:bg-slate-800 text-[11px] font-mono hover:border-cyan-500/40 border border-transparent"
                >
                  {item.name}
                </button>
              ))}
            </div>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                value={rxPattern}
                onChange={(e) => setRxPattern(e.target.value)}
                className="flex-1 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono text-cyan-500"
              />
              <input
                value={rxFlags}
                onChange={(e) => setRxFlags(e.target.value)}
                placeholder="flags (ims)"
                className="w-24 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
              />
              <button
                type="button"
                onClick={async () => setRxRes(await testRegexTool({ pattern: rxPattern, test_text: rxText, flags: rxFlags }))}
                className="px-4 py-2 rounded-xl bg-cyan-500 text-slate-950 font-semibold text-xs"
              >
                Test Regex
              </button>
            </div>
            <textarea
              rows={3}
              value={rxText}
              onChange={(e) => setRxText(e.target.value)}
              className="w-full p-3 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
            />
            {rxRes && (
              <div className="p-3.5 rounded-xl bg-slate-100/80 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 text-xs space-y-2">
                {rxRes.redos_warning && <div className="text-amber-400 font-semibold">{rxRes.redos_warning}</div>}
                {rxRes.error ? (
                  <div className="text-rose-400 font-mono">{rxRes.error}</div>
                ) : (
                  <div>
                    <div className="font-semibold text-emerald-400 mb-1.5">{rxRes.match_count} match(es)</div>
                    <div className="flex flex-wrap gap-2">
                      {rxRes.matches?.map((m: any, idx: number) => (
                        <span key={idx} className="px-2 py-1 rounded bg-cyan-500/15 border border-cyan-500/30 font-mono text-[11px]">
                          "{m.match}" [{m.start}:{m.end}]
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        );

      case 'json':
        return (
          <div className="space-y-4">
            <CodeEditor
              value={rawJson}
              onChange={setRawJson}
              language="json"
              filename="payload.json"
              height="200px"
              onRun={async () => setJsonRes(await runJsonTool({ raw_json: rawJson, generate_types: true }))}
            />
            {jsonRes && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {jsonRes.error ? (
                  <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-mono">
                    {jsonRes.error}
                  </div>
                ) : (
                  <>
                    <CodeEditor value={jsonRes.typescript || ''} readOnly language="typescript" filename="types.ts" height="190px" />
                    <CodeEditor value={jsonRes.pydantic || ''} readOnly language="python" filename="schema.py" height="190px" />
                  </>
                )}
              </div>
            )}
          </div>
        );

      case 'apidocs':
        return (
          <div className="space-y-4">
            <CodeEditor
              value={apiSrc}
              onChange={setApiSrc}
              language="python"
              filename="routes.py"
              height="180px"
              onRun={async () => setApiDocsRes(await generateApiDocsTool({ source_code: apiSrc, title: 'Service API', base_url: '/api/v1' }))}
            />
            {apiDocsRes && <MarkdownView content={apiDocsRes.markdown} />}
          </div>
        );

      case 'git':
        return (
          <div className="space-y-4">
            <div className="flex gap-2">
              <input
                value={gitGoal}
                onChange={(e) => setGitGoal(e.target.value)}
                placeholder="Describe what you want to do in Git (e.g. undo commit, rebase, stash, bisect)..."
                className="flex-1 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
              />
              <button
                type="button"
                onClick={async () => setGitRes((await runGitAssistant({ goal: gitGoal, branch: 'main' })).suggestions)}
                className="px-4 py-2 rounded-xl bg-cyan-500 text-slate-950 font-semibold text-xs"
              >
                Suggest Commands
              </button>
            </div>
            <div className="space-y-2.5">
              {gitRes.map((g, i) => (
                <div key={i} className="p-3.5 rounded-xl bg-slate-100/80 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-slate-900 dark:text-white">{g.title}</span>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono uppercase ${g.risk === 'safe' ? 'bg-emerald-500/15 text-emerald-400' : g.risk === 'destructive' ? 'bg-rose-500/15 text-rose-400' : 'bg-amber-500/15 text-amber-400'}`}>
                      {g.risk}
                    </span>
                  </div>
                  <div className="p-2 rounded-lg bg-slate-900 text-cyan-300 font-mono text-xs flex items-center gap-2">
                    <Terminal className="w-3.5 h-3.5 shrink-0" />
                    <code>{g.command}</code>
                  </div>
                  <p className="text-[11px] text-slate-500">{g.explanation}</p>
                </div>
              ))}
            </div>
          </div>
        );

      case 'interview':
        return (
          <div className="space-y-5">
            {/* Interview Sandbox Challenge */}
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Technical Interview Coding Challenge</h3>
                <select
                  value={selectedChallengeId}
                  onChange={(e) => {
                    const ch = challenges.find((c) => c.id === e.target.value);
                    setSelectedChallengeId(e.target.value);
                    if (ch) { setChallengeCode(ch.starter_code); setChallengeEval(null); }
                  }}
                  className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
                >
                  {challenges.map((c) => (
                    <option key={c.id} value={c.id}>{c.title} ({c.difficulty})</option>
                  ))}
                </select>
              </div>
              {challenges.find((c) => c.id === selectedChallengeId) && (
                <p className="text-xs text-slate-500 dark:text-slate-300">
                  {challenges.find((c) => c.id === selectedChallengeId)!.prompt}
                </p>
              )}
              <CodeEditor
                value={challengeCode}
                onChange={setChallengeCode}
                language="python"
                filename="solution.py"
                height="200px"
                onRun={async () => setChallengeEval(await evaluateInterviewSolution({ challenge_id: selectedChallengeId, code: challengeCode }))}
              />
              {challengeEval && (
                <div className={`p-3 rounded-xl border text-xs font-mono ${challengeEval.passed ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' : 'bg-rose-500/10 border-rose-500/30 text-rose-400'}`}>
                  {challengeEval.passed ? `All test assertions PASSED in ${challengeEval.duration_ms}ms!` : challengeEval.error?.message || 'Tests failed'}
                  {challengeEval.stdout && <pre className="mt-1 text-[11px]">{challengeEval.stdout}</pre>}
                </div>
              )}
            </div>

            {/* DSA Reference + Roadmap */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 pt-2 border-t border-slate-200 dark:border-slate-800">
              <div className="space-y-2.5">
                <h4 className="text-xs font-bold text-slate-800 dark:text-white">DSA Quick Reference</h4>
                {dsaList.map((d) => (
                  <div key={d.id} className="p-3 rounded-xl bg-slate-100/70 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold">{d.title}</span>
                      <span className="font-mono text-[10px] text-cyan-400">{d.complexity?.time}</span>
                    </div>
                    <p className="text-[11px] text-slate-500">{d.summary}</p>
                    <button
                      type="button"
                      onClick={() => onSendToStudio(d.code)}
                      className="text-[11px] text-cyan-500 hover:underline"
                    >
                      Open in AI Studio
                    </button>
                  </div>
                ))}
              </div>

              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-slate-800 dark:text-white flex items-center gap-1.5">
                    <Map className="w-3.5 h-3.5 text-violet-400" />
                    <span>Programming Roadmap Generator</span>
                  </h4>
                  <button
                    type="button"
                    onClick={async () => setRoadmapRes(await generateRoadmapTool({ track: roadmapTrack, experience_level: roadmapLevel, hours_per_week: 10 }))}
                    className="px-3 py-1 rounded-lg bg-violet-600 text-white text-[11px] font-semibold"
                  >
                    Build Plan
                  </button>
                </div>
                <div className="flex gap-2">
                  <select value={roadmapTrack} onChange={(e) => setRoadmapTrack(e.target.value)} className="flex-1 px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs">
                    <option value="backend">Backend Systems</option>
                    <option value="algorithms">Algorithms & Perf</option>
                    <option value="frontend">Modern Frontend</option>
                    <option value="ai_ml">AI Engineering</option>
                  </select>
                  <select value={roadmapLevel} onChange={(e) => setRoadmapLevel(e.target.value)} className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs">
                    <option value="beginner">Beginner</option>
                    <option value="intermediate">Intermediate</option>
                    <option value="advanced">Advanced</option>
                  </select>
                </div>
                {roadmapRes?.phases?.map((ph: any) => (
                  <div key={ph.phase} className="p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 text-xs space-y-1">
                    <div className="flex justify-between font-semibold">
                      <span>{ph.phase}. {ph.title}</span>
                      <span className="font-mono text-cyan-400 text-[10px]">{ph.weeks}</span>
                    </div>
                    <div className="text-[11px] text-slate-500">{ph.topics.join(' • ')}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        );

      case 'snippets':
      default:
        return (
          <div className="space-y-4">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-2.5">
                <div className="text-xs font-bold text-slate-900 dark:text-white">Save New Private Snippet</div>
                <div className="flex gap-2">
                  <input
                    value={newSnipTitle}
                    onChange={(e) => setNewSnipTitle(e.target.value)}
                    placeholder="Snippet title..."
                    className="flex-1 px-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 text-xs"
                  />
                  <select
                    value={newSnipLang}
                    onChange={(e) => setNewSnipLang(e.target.value)}
                    className="px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 text-xs font-mono"
                  >
                    <option value="python">python</option>
                    <option value="typescript">typescript</option>
                    <option value="sql">sql</option>
                  </select>
                </div>
                <CodeEditor value={newSnipCode} onChange={setNewSnipCode} language={newSnipLang} filename="snippet.py" height="140px" />
                <button
                  type="button"
                  onClick={async () => {
                    if (!newSnipTitle.trim()) return;
                    const created = await createSnippet({
                      title: newSnipTitle,
                      description: '',
                      language: newSnipLang,
                      code: newSnipCode,
                      tags: [newSnipLang],
                    });
                    setSnippets((prev) => [created, ...prev]);
                    setNewSnipTitle('');
                  }}
                  className="px-3.5 py-1.5 rounded-lg bg-cyan-500 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Save Snippet</span>
                </button>
              </div>

              <div className="space-y-2.5">
                <div className="flex items-center gap-2">
                  <div className="relative flex-1">
                    <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2" />
                    <input
                      value={snipSearch}
                      onChange={(e) => setSnipSearch(e.target.value)}
                      placeholder="Filter snippets..."
                      className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
                    />
                  </div>
                </div>
                <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                  {snippets
                    .filter((s) => s.title.toLowerCase().includes(snipSearch.toLowerCase()))
                    .map((s) => (
                      <div key={s.id} className="p-3 rounded-xl bg-slate-100/70 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 space-y-1.5">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                            <Code2 className="w-3.5 h-3.5 text-cyan-400" />
                            {s.title}
                          </span>
                          <div className="flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={async () => {
                                const upd = await updateSnippet(s.id, { is_favorite: !s.is_favorite });
                                setSnippets((prev) => prev.map((x) => (x.id === upd.id ? upd : x)));
                              }}
                            >
                              <Star className={`w-3.5 h-3.5 ${s.is_favorite ? 'fill-amber-400 text-amber-400' : 'text-slate-400'}`} />
                            </button>
                            <button
                              type="button"
                              onClick={() => onSendToStudio(s.code)}
                              title="Open in AI Studio"
                              className="text-cyan-400 text-[11px] hover:underline"
                            >
                              Studio
                            </button>
                            <button
                              type="button"
                              onClick={async () => {
                                await deleteSnippet(s.id);
                                setSnippets((prev) => prev.filter((x) => x.id !== s.id));
                              }}
                              className="text-slate-400 hover:text-rose-400"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>
                        <pre className="text-[11px] font-mono text-slate-500 dark:text-cyan-300/90 overflow-x-auto max-h-20">
                          <code>{s.code}</code>
                        </pre>
                      </div>
                    ))}
                </div>
              </div>
            </div>
          </div>
        );
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Wrench className="w-5 h-5 text-cyan-400" />
          <span>Developer Productivity Hub</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Select any interactive 3D tool card to open its dedicated workspace.
        </p>
      </div>

      <ExpandableCardDeck
        items={TOOLS}
        selectedId={activeToolId}
        onSelect={setActiveToolId}
        gridColsClass="grid-cols-1 sm:grid-cols-2 lg:grid-cols-4"
        renderCard={(tool, isSelected, isCompact) => {
          const Icon = tool.icon;
          return (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Icon className={`w-4 h-4 ${isSelected ? 'text-cyan-400' : 'text-slate-400'}`} />
                <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-200/70 dark:bg-slate-800 text-slate-500 dark:text-slate-300">
                  {tool.badge}
                </span>
              </div>
              <div className="text-xs font-bold text-slate-900 dark:text-white">{tool.title}</div>
              {!isCompact && <p className="text-[11px] text-slate-500 dark:text-slate-400">{tool.subtitle}</p>}
            </div>
          );
        }}
        renderExpanded={(tool) => (
          <div className="space-y-4">
            <div className="flex items-center gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
              <tool.icon className="w-5 h-5 text-cyan-400" />
              <div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white">{tool.title}</h2>
                <p className="text-xs text-slate-500">{tool.subtitle}</p>
              </div>
              <span className="ml-auto text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
                <CheckCircle2 className="w-3 h-3 inline mr-1" />
                Active
              </span>
            </div>
            {renderExpandedTool(tool)}
          </div>
        )}
      />
    </div>
  );
};
