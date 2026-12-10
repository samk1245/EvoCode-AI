import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRightLeft,
  BookmarkPlus,
  Bot,
  Bug,
  CheckCircle2,
  Code2,
  Copy,
  FileText,
  FlaskConical,
  History,
  Info,
  Layers,
  Play,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  SplitSquareHorizontal,
  Trash2,
  Wand2,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  analyzeCodeStatic,
  createPromptTemplate,
  createSnippet,
  deleteConversation,
  executeInSandbox,
  fetchConversationDetail,
  fetchConversations,
  fetchPromptTemplates,
  runAIStudio,
  streamAIStudio,
} from '../services/api';
import {
  AIConversationSummary,
  AIStatus,
  AIStudioResult,
  ASTAnalysisResult,
  PromptTemplate,
  SandboxResult,
} from '../types';
import { CodeEditor, EditorDiagnostic } from '../components/CodeEditor';
import { ExpandableCardDeck } from '../components/ui/InteractiveCard3D';
import { MarkdownView } from '../components/ui/MarkdownView';

interface AICodeStudioProps {
  aiStatus: AIStatus | null;
  initialCode?: string;
  onOpenAuth: () => void;
}

interface StudioCapability {
  id: string;
  title: string;
  tagline: string;
  badge: string;
  icon: React.FC<{ className?: string }>;
  defaultPrompt: string;
}

const CAPABILITIES: StudioCapability[] = [
  {
    id: 'review',
    title: 'Code Review & Score',
    tagline: 'AST complexity, lint findings & 0–100 score',
    badge: 'AST Ready',
    icon: CheckCircle2,
    defaultPrompt: 'Perform a comprehensive code review and compute quality metrics.',
  },
  {
    id: 'security',
    title: 'Security Audit',
    tagline: 'Detect CWE vulnerabilities, injections & secrets',
    badge: 'AST Ready',
    icon: ShieldAlert,
    defaultPrompt: 'Audit this code for security vulnerabilities and suggest remediations.',
  },
  {
    id: 'explain',
    title: 'Code Explainer',
    tagline: 'Beginner or expert structural walkthrough',
    badge: 'AST + AI',
    icon: Info,
    defaultPrompt: 'Explain how this implementation works, its edge cases, and complexity.',
  },
  {
    id: 'debug',
    title: 'Debugger & Diagnostics',
    tagline: 'Locate syntax, runtime & traceback issues',
    badge: 'Sandbox + AI',
    icon: Bug,
    defaultPrompt: 'Diagnose bugs in this implementation and explain how to fix them.',
  },
  {
    id: 'tests',
    title: 'Unit Test Generator',
    tagline: 'Generate runnable pytest suites & run in sandbox',
    badge: 'AST Ready',
    icon: FlaskConical,
    defaultPrompt: 'Generate comprehensive unit tests covering edge cases.',
  },
  {
    id: 'docs',
    title: 'Docs & Docstrings',
    tagline: 'Extract module documentation & Google docstrings',
    badge: 'AST Ready',
    icon: FileText,
    defaultPrompt: 'Generate clean technical documentation and function docstrings.',
  },
  {
    id: 'generate',
    title: 'AI Code Generator',
    tagline: 'Natural language to production code (Live LLM)',
    badge: 'LLM Stream',
    icon: Sparkles,
    defaultPrompt: 'Write a clean, well-typed rate limiter class with sliding window tracking.',
  },
  {
    id: 'optimize',
    title: 'Performance Optimizer',
    tagline: 'Reduce time/space complexity & allocations',
    badge: 'LLM / Lab',
    icon: Wand2,
    defaultPrompt: 'Optimize this implementation for better asymptotic complexity and lower memory.',
  },
  {
    id: 'convert',
    title: 'Language Converter',
    tagline: 'Translate Python, TypeScript, Go, Rust & C++',
    badge: 'LLM',
    icon: ArrowRightLeft,
    defaultPrompt: 'Convert this code cleanly into the target language while preserving edge cases.',
  },
];

const SAMPLE_PYTHON = `def find_duplicates(items):
    seen = []
    dupes = []
    for item in items:
        if item in seen and item not in dupes:
            dupes.append(item)
        else:
            seen.append(item)
    return dupes

print(find_duplicates([1, 2, 3, 2, 4, 1, 5]))
`;

export const AICodeStudio: React.FC<AICodeStudioProps> = ({ aiStatus, initialCode, onOpenAuth }) => {
  const { user } = useAuth();
  const [selectedMode, setSelectedMode] = useState<string>('review');
  const [deckExpandedId, setDeckExpandedId] = useState<string | null>(null);

  const [language, setLanguage] = useState<string>('python');
  const [targetLanguage, setTargetLanguage] = useState<string>('typescript');
  const [explanationLevel, setExplanationLevel] = useState<'beginner' | 'expert'>('expert');
  const [prompt, setPrompt] = useState<string>(CAPABILITIES[0].defaultPrompt);
  const [code, setCode] = useState<string>(initialCode || SAMPLE_PYTHON);
  const [errorTrace, setErrorTrace] = useState<string>('');
  const [compareMode, setCompareMode] = useState<boolean>(false);
  const [useStreaming, setUseStreaming] = useState<boolean>(true);

  const [conversations, setConversations] = useState<AIConversationSummary[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [templates, setTemplates] = useState<PromptTemplate[]>([]);
  const [showSidebarDrawer, setShowSidebarDrawer] = useState<'history' | 'templates' | null>(null);

  const [isRunningAI, setIsRunningAI] = useState(false);
  const [aiResult, setAiResult] = useState<AIStudioResult | null>(null);
  const [streamingText, setStreamingText] = useState<string>('');
  const [aiError, setAiError] = useState<string | null>(null);

  const [isExecuting, setIsExecuting] = useState(false);
  const [sandboxRes, setSandboxRes] = useState<SandboxResult | null>(null);
  const [staticDiag, setStaticDiag] = useState<ASTAnalysisResult | null>(null);
  const [splitRatio, setSplitRatio] = useState<number>(54);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (initialCode) setCode(initialCode);
  }, [initialCode]);

  const loadWorkspaceLists = async () => {
    if (!user) return;
    try {
      const [convs, tmpls] = await Promise.all([fetchConversations(), fetchPromptTemplates()]);
      setConversations(convs.items);
      setTemplates(tmpls);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadWorkspaceLists();
  }, [user]);

  // Debounced live AST diagnostics for Monaco error markers
  useEffect(() => {
    if (!user || !code.trim() || !['python', 'json'].includes(language)) {
      setStaticDiag(null);
      return;
    }
    const timer = setTimeout(() => {
      analyzeCodeStatic({ language, code })
        .then((res) => setStaticDiag(res))
        .catch(() => {});
    }, 550);
    return () => clearTimeout(timer);
  }, [code, language, user]);

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 2600);
  };

  const editorDiagnostics: EditorDiagnostic[] = [
    ...(staticDiag?.issues || []).map((i) => ({
      line: i.line,
      message: `[${i.rule}] ${i.message}`,
      severity: (i.severity === 'error' ? 'error' : i.severity === 'warning' ? 'warning' : 'info') as
        | 'error'
        | 'warning'
        | 'info',
    })),
    ...(staticDiag?.security_findings || []).map((s) => ({
      line: s.line,
      message: `${s.cwe}: ${s.title}`,
      severity: 'error' as const,
    })),
    ...(sandboxRes?.error?.line
      ? [{ line: sandboxRes.error.line, message: `${sandboxRes.error.type}: ${sandboxRes.error.message}`, severity: 'error' as const }]
      : []),
  ];

  const handleSelectMode = (modeId: string) => {
    setSelectedMode(modeId);
    const cap = CAPABILITIES.find((c) => c.id === modeId);
    if (cap) setPrompt(cap.defaultPrompt);
  };

  const handleRunAI = async () => {
    if (!user) {
      onOpenAuth();
      return;
    }
    setAiError(null);
    setIsRunningAI(true);
    setStreamingText('');

    try {
      if (useStreaming && aiStatus?.live_llm_ready && !compareMode) {
        let acc = '';
        await streamAIStudio(
          {
            mode: selectedMode,
            prompt,
            code,
            language,
            target_language: targetLanguage,
            explanation_level: explanationLevel,
            error_trace: errorTrace,
          },
          (evt) => {
            if (evt.type === 'delta' && evt.text) {
              acc += evt.text;
              setStreamingText(acc);
            } else if (evt.type === 'error') {
              setAiError(evt.message || 'Streaming error');
            }
          }
        );
        // Also persist turn cleanly
        const saved = await runAIStudio({
          mode: selectedMode,
          prompt,
          code,
          language,
          target_language: targetLanguage,
          explanation_level: explanationLevel,
          conversation_id: activeConvId,
          compare_mode: false,
          error_trace: errorTrace,
        });
        setAiResult(saved);
        setActiveConvId(saved.conversation_id);
      } else {
        const res = await runAIStudio({
          mode: selectedMode,
          prompt,
          code,
          language,
          target_language: targetLanguage,
          explanation_level: explanationLevel,
          conversation_id: activeConvId,
          compare_mode: compareMode,
          error_trace: errorTrace,
        });
        setAiResult(res);
        setActiveConvId(res.conversation_id);
      }
      await loadWorkspaceLists();
    } catch (err: any) {
      setAiError(err.message || 'AI request failed');
    } finally {
      setIsRunningAI(false);
    }
  };

  const handleRunSandbox = async () => {
    if (!user) {
      onOpenAuth();
      return;
    }
    setIsExecuting(true);
    try {
      const res = await executeInSandbox({ language, code });
      setSandboxRes(res);
    } catch (err: any) {
      setSandboxRes({
        ok: false,
        supported: false,
        sandbox_mode: 'error',
        stdout: '',
        stderr: '',
        duration_ms: 0,
        error: { type: 'NetworkError', message: err.message },
      });
    } finally {
      setIsExecuting(false);
    }
  };

  const handleSaveSnippet = async (snippetCode: string, titlePrefix: string) => {
    if (!user) {
      onOpenAuth();
      return;
    }
    try {
      await createSnippet({
        title: `${titlePrefix} (${language})`,
        description: prompt.slice(0, 140),
        language,
        code: snippetCode,
        tags: [selectedMode, language],
      });
      notify('Saved to your private Snippet Vault!');
    } catch (err: any) {
      setAiError(err.message);
    }
  };

  const handleSaveTemplate = async () => {
    if (!user) {
      onOpenAuth();
      return;
    }
    try {
      await createPromptTemplate({
        title: `${selectedMode.toUpperCase()} — ${prompt.slice(0, 32)}`,
        category: selectedMode,
        mode: selectedMode,
        language,
        prompt_text: prompt,
      });
      await loadWorkspaceLists();
      notify('Prompt saved as reusable template!');
    } catch (err: any) {
      setAiError(err.message);
    }
  };

  const handleLoadConversation = async (id: string) => {
    try {
      const detail = await fetchConversationDetail(id);
      setActiveConvId(detail.id);
      setSelectedMode(detail.mode);
      setLanguage(detail.language);
      const lastUser = [...detail.messages].reverse().find((m) => m.role === 'user');
      const lastAssistant = [...detail.messages].reverse().find((m) => m.role === 'assistant');
      if (lastUser) {
        setPrompt(lastUser.content);
        if (lastUser.code_output) setCode(lastUser.code_output);
      }
      if (lastAssistant) {
        setAiResult({
          conversation_id: detail.id,
          message_id: lastAssistant.id,
          engine_mode: lastAssistant.engine_mode,
          provider_configured: String(lastAssistant.engine_mode).startsWith('llm:'),
          model_used: lastAssistant.model_used,
          content: lastAssistant.content,
          code_output: lastAssistant.code_output || '',
          compare_variant: lastAssistant.compare_variant || '',
          latency_ms: lastAssistant.latency_ms || 0,
        });
      }
      setShowSidebarDrawer(null);
    } catch (err: any) {
      setAiError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Bot className="w-5 h-5 text-cyan-500" />
            <span>AI Code Studio & Smart Prompt Workspace</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Interactive code intelligence, AST review & security audit, sandboxed execution, and prompt history.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowSidebarDrawer((p) => (p === 'history' ? null : 'history'))}
            className={`px-3 py-1.5 rounded-xl text-xs font-medium border flex items-center gap-1.5 transition-colors ${
              showSidebarDrawer === 'history'
                ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-400'
                : 'glass-panel text-slate-600 dark:text-slate-300'
            }`}
          >
            <History className="w-3.5 h-3.5" />
            <span>History ({conversations.length})</span>
          </button>
          <button
            type="button"
            onClick={() => setShowSidebarDrawer((p) => (p === 'templates' ? null : 'templates'))}
            className={`px-3 py-1.5 rounded-xl text-xs font-medium border flex items-center gap-1.5 transition-colors ${
              showSidebarDrawer === 'templates'
                ? 'bg-violet-500/15 border-violet-500/40 text-violet-400'
                : 'glass-panel text-slate-600 dark:text-slate-300'
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            <span>Templates ({templates.length})</span>
          </button>
        </div>
      </div>

      {toast && (
        <div className="px-4 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-500 dark:text-emerald-300 text-xs font-medium">
          {toast}
        </div>
      )}

      {/* Honest AI Status Banner */}
      {aiStatus && (
        <div
          className={`px-4 py-2.5 rounded-xl border text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2 ${
            aiStatus.live_llm_ready
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
              : 'bg-amber-500/10 border-amber-500/30 text-amber-800 dark:text-amber-200'
          }`}
        >
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 shrink-0" />
            <span>{aiStatus.notice}</span>
          </div>
          <span className="font-mono text-[10px] uppercase px-2 py-0.5 rounded bg-slate-950/20 dark:bg-slate-950/60 shrink-0">
            {aiStatus.live_llm_ready ? `${aiStatus.provider} • ${aiStatus.model}` : 'AST Static Engine Active'}
          </span>
        </div>
      )}

      {/* Interactive 3D Expandable Studio Capability Selector */}
      <ExpandableCardDeck
        items={CAPABILITIES}
        selectedId={deckExpandedId}
        onSelect={(id) => {
          setDeckExpandedId(id);
          if (id) handleSelectMode(id);
        }}
        gridColsClass="grid-cols-2 sm:grid-cols-3 lg:grid-cols-5"
        renderCard={(cap, isSelected, isCompact) => {
          const Icon = cap.icon;
          const active = selectedMode === cap.id || isSelected;
          return (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <Icon className={`w-4 h-4 ${active ? 'text-cyan-400' : 'text-slate-400'}`} />
                <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-200/70 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  {cap.badge}
                </span>
              </div>
              <div className="text-xs font-bold text-slate-900 dark:text-white">{cap.title}</div>
              {!isCompact && (
                <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-snug">{cap.tagline}</p>
              )}
            </div>
          );
        }}
        renderExpanded={(cap, close) => (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-[10px] font-mono uppercase text-cyan-400">Active Studio Capability</div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white">{cap.title}</h2>
              </div>
              <button
                type="button"
                onClick={() => {
                  handleSelectMode(cap.id);
                  close();
                }}
                className="px-3 py-1.5 rounded-xl bg-cyan-500 text-slate-950 font-semibold text-xs"
              >
                Use {cap.title} Below
              </button>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300">{cap.tagline}</p>
            <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 text-xs font-mono text-cyan-600 dark:text-cyan-300">
              Default Prompt: {cap.defaultPrompt}
            </div>
          </div>
        )}
      />

      {/* History / Templates Collapsible Drawer */}
      {showSidebarDrawer && (
        <div className="rounded-2xl glass-panel p-4 space-y-3 border border-cyan-500/25">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-800 dark:text-slate-200">
              {showSidebarDrawer === 'history' ? 'Prompt & Conversation History' : 'Reusable Prompt Templates'}
            </h3>
            <button
              type="button"
              onClick={() => setShowSidebarDrawer(null)}
              className="text-xs text-slate-400 hover:text-white"
            >
              Close
            </button>
          </div>
          {showSidebarDrawer === 'history' ? (
            conversations.length === 0 ? (
              <p className="text-xs text-slate-500">No saved conversations yet. Run any Studio prompt to save it here.</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                {conversations.map((c) => (
                  <div
                    key={c.id}
                    className="p-3 rounded-xl bg-slate-100/80 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-2"
                  >
                    <button
                      type="button"
                      onClick={() => handleLoadConversation(c.id)}
                      className="text-left min-w-0 flex-1"
                    >
                      <div className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">{c.title}</div>
                      <div className="text-[10px] font-mono text-slate-500">
                        {c.mode} • {c.language} • {c.message_count} msgs
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={async () => {
                        await deleteConversation(c.id);
                        loadWorkspaceLists();
                      }}
                      className="p-1 text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
              {templates.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => {
                    setSelectedMode(t.mode);
                    setLanguage(t.language);
                    setPrompt(t.prompt_text);
                    setShowSidebarDrawer(null);
                  }}
                  className="p-3 rounded-xl bg-slate-100/80 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 hover:border-violet-500/40 text-left space-y-1"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-800 dark:text-slate-100">{t.title}</span>
                    <span className="text-[10px] font-mono text-violet-400">{t.mode}</span>
                  </div>
                  <p className="text-[11px] text-slate-500 line-clamp-2">{t.prompt_text}</p>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Prompt Controls Bar */}
      <div className="rounded-2xl glass-panel p-4 space-y-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-slate-500 dark:text-slate-400 font-medium">Mode:</span>
            <select
              value={selectedMode}
              onChange={(e) => handleSelectMode(e.target.value)}
              className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono text-cyan-600 dark:text-cyan-300"
            >
              {CAPABILITIES.map((c) => (
                <option key={c.id} value={c.id}>{c.title}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-slate-500 dark:text-slate-400 font-medium">Language:</span>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
            >
              <option value="python">Python</option>
              <option value="typescript">TypeScript</option>
              <option value="javascript">JavaScript</option>
              <option value="sql">SQL</option>
              <option value="json">JSON</option>
              <option value="cpp">C++</option>
              <option value="rust">Rust</option>
              <option value="go">Go</option>
            </select>
          </div>

          {selectedMode === 'convert' && (
            <div className="flex items-center gap-1.5 text-xs">
              <span className="text-slate-500">To:</span>
              <select
                value={targetLanguage}
                onChange={(e) => setTargetLanguage(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
              >
                <option value="typescript">TypeScript</option>
                <option value="python">Python</option>
                <option value="go">Go</option>
                <option value="rust">Rust</option>
                <option value="cpp">C++</option>
              </select>
            </div>
          )}

          {selectedMode === 'explain' && (
            <div className="flex items-center rounded-lg bg-slate-200/70 dark:bg-slate-900 p-0.5 text-[11px] font-mono">
              {(['beginner', 'expert'] as const).map((lvl) => (
                <button
                  key={lvl}
                  type="button"
                  onClick={() => setExplanationLevel(lvl)}
                  className={`px-2.5 py-1 rounded-md capitalize ${
                    explanationLevel === lvl
                      ? 'bg-cyan-500 text-slate-950 font-bold'
                      : 'text-slate-500'
                  }`}
                >
                  {lvl}
                </button>
              ))}
            </div>
          )}

          <label className="flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-300 cursor-pointer ml-auto">
            <input
              type="checkbox"
              checked={compareMode}
              onChange={(e) => setCompareMode(e.target.checked)}
              className="rounded accent-cyan-500"
            />
            <SplitSquareHorizontal className="w-3.5 h-3.5 text-violet-400" />
            <span>Compare 2 Solutions</span>
          </label>

          {aiStatus?.live_llm_ready && (
            <label className="flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={useStreaming}
                onChange={(e) => setUseStreaming(e.target.checked)}
                className="rounded accent-cyan-500"
              />
              <span>SSE Stream</span>
            </label>
          )}
        </div>

        <div className="flex flex-col sm:flex-row gap-2.5">
          <textarea
            rows={2}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe what to generate, debug, refactor, audit, or explain..."
            className="flex-1 px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-950/80 border border-slate-300 dark:border-slate-800 text-xs text-slate-900 dark:text-slate-100 focus:outline-none focus:border-cyan-500 resize-none"
          />
          <div className="flex sm:flex-col gap-2 shrink-0">
            <button
              type="button"
              onClick={handleRunAI}
              disabled={isRunningAI}
              className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 via-blue-500 to-violet-600 hover:opacity-95 disabled:opacity-50 text-white font-semibold text-xs flex items-center justify-center gap-2 shadow-lg shadow-cyan-500/20"
            >
              {isRunningAI ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
              <span>{isRunningAI ? 'Analyzing...' : 'Run Studio'}</span>
            </button>
            <button
              type="button"
              onClick={handleSaveTemplate}
              className="px-3 py-1.5 rounded-xl bg-slate-200/70 dark:bg-slate-800 hover:border-cyan-500/40 border border-slate-300 dark:border-slate-700 text-xs text-slate-700 dark:text-slate-200 flex items-center justify-center gap-1.5"
            >
              <BookmarkPlus className="w-3.5 h-3.5" />
              <span>Save Prompt</span>
            </button>
          </div>
        </div>

        {selectedMode === 'debug' && (
          <input
            type="text"
            value={errorTrace}
            onChange={(e) => setErrorTrace(e.target.value)}
            placeholder="Optional: Paste stack trace or observed runtime error..."
            className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950/70 border border-slate-300 dark:border-slate-800 text-xs font-mono text-rose-500 dark:text-rose-300 focus:outline-none focus:border-rose-500"
          />
        )}
      </div>

      {/* Resizable Split Code Editor + AI/Sandbox Output Workspace */}
      <div className="flex flex-col lg:flex-row gap-4 items-stretch">
        {/* Left: Monaco Editor */}
        <div style={{ flexBasis: `${splitRatio}%` }} className="min-w-0 flex-1 space-y-3">
          <CodeEditor
            value={code}
            onChange={setCode}
            language={language}
            filename={`workspace.${language === 'python' ? 'py' : language === 'typescript' ? 'ts' : language}`}
            height="420px"
            diagnostics={editorDiagnostics}
            onRun={handleRunSandbox}
            isRunning={isExecuting}
            showMinimap={user?.preferences?.showMinimap}
            fontSize={user?.preferences?.fontSize || 13}
          />

          {/* Quick Live AST Score Strip */}
          {staticDiag && (
            <div className="px-4 py-2.5 rounded-xl glass-panel flex flex-wrap items-center justify-between gap-2 text-xs font-mono">
              <div className="flex items-center gap-3">
                <span>
                  Quality:{' '}
                  <strong
                    className={
                      (staticDiag.quality_score || 0) >= 80
                        ? 'text-emerald-400'
                        : (staticDiag.quality_score || 0) >= 55
                        ? 'text-amber-400'
                        : 'text-rose-400'
                    }
                  >
                    {staticDiag.quality_score ?? '—'}/100
                  </strong>
                </span>
                {staticDiag.estimated_time_complexity && (
                  <span className="text-slate-500 dark:text-slate-400">
                    Complexity: <strong className="text-cyan-400">{staticDiag.estimated_time_complexity}</strong>
                  </span>
                )}
              </div>
              <button
                type="button"
                onClick={() => handleSaveSnippet(code, 'Studio Code')}
                className="text-cyan-600 dark:text-cyan-400 hover:underline flex items-center gap-1"
              >
                <Code2 className="w-3.5 h-3.5" />
                <span>Save to Snippets</span>
              </button>
            </div>
          )}
        </div>

        {/* Resizable Split Range Control (Desktop) */}
        <div className="hidden lg:flex flex-col items-center justify-center px-0.5">
          <input
            type="range"
            aria-label="Resize editor and output split"
            min={35}
            max={70}
            value={splitRatio}
            onChange={(e) => setSplitRatio(Number(e.target.value))}
            className="w-20 -rotate-90 accent-cyan-500 cursor-ew-resize"
          />
        </div>

        {/* Right: AI Response + Sandbox Output */}
        <div style={{ flexBasis: `${100 - splitRatio}%` }} className="min-w-0 flex-1 space-y-4">
          {/* Sandbox Execution Output */}
          {sandboxRes && (
            <div className="rounded-2xl glass-panel border border-slate-300/70 dark:border-slate-800 overflow-hidden">
              <div className="px-4 py-2.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs font-mono">
                <span className="flex items-center gap-2 font-semibold text-slate-800 dark:text-white">
                  <Play className="w-3.5 h-3.5 text-emerald-400" />
                  <span>Sandbox Console ({sandboxRes.sandbox_mode})</span>
                </span>
                <span className={sandboxRes.ok ? 'text-emerald-400' : 'text-rose-400'}>
                  {sandboxRes.ok ? `OK • ${sandboxRes.duration_ms}ms` : sandboxRes.error?.type || 'FAILED'}
                </span>
              </div>
              <div className="p-3.5 bg-slate-900 dark:bg-[#050814] font-mono text-xs space-y-2 max-h-48 overflow-y-auto">
                {sandboxRes.stdout && <pre className="text-emerald-300 whitespace-pre-wrap">{sandboxRes.stdout}</pre>}
                {sandboxRes.stderr && <pre className="text-amber-300 whitespace-pre-wrap">{sandboxRes.stderr}</pre>}
                {sandboxRes.error && (
                  <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 space-y-1">
                    <div className="font-bold">
                      {sandboxRes.error.type}
                      {sandboxRes.error.line ? ` (Line ${sandboxRes.error.line})` : ''}: {sandboxRes.error.message}
                    </div>
                    {sandboxRes.error.traceback && (
                      <pre className="text-[10px] text-rose-200/80 whitespace-pre-wrap">{sandboxRes.error.traceback}</pre>
                    )}
                  </div>
                )}
                {!sandboxRes.stdout && !sandboxRes.stderr && !sandboxRes.error && (
                  <span className="text-slate-500">Execution finished with empty output.</span>
                )}
              </div>
            </div>
          )}

          {/* AI / AST Studio Output */}
          <div className="rounded-2xl glass-panel p-4 space-y-3 min-h-[290px]">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2.5">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-900 dark:text-white">
                <Sparkles className="w-4 h-4 text-cyan-400" />
                <span>Studio Output</span>
                {aiResult && (
                  <span className="px-2 py-0.5 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-[10px] font-mono text-cyan-500">
                    {aiResult.engine_mode} • {aiResult.latency_ms}ms
                  </span>
                )}
              </div>
              {aiResult && (
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={handleRunAI}
                    className="px-2 py-1 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-800 text-[11px] text-slate-500 dark:text-slate-300 flex items-center gap-1"
                  >
                    <RefreshCw className="w-3 h-3" />
                    <span>Regenerate</span>
                  </button>
                  {aiResult.code_output && (
                    <>
                      <button
                        type="button"
                        onClick={() => setCode(aiResult.code_output)}
                        className="px-2 py-1 rounded-lg bg-cyan-500/15 text-cyan-600 dark:text-cyan-300 text-[11px] font-medium"
                      >
                        Apply to Editor
                      </button>
                      <button
                        type="button"
                        onClick={() => handleSaveSnippet(aiResult.code_output, `${selectedMode} output`)}
                        className="p-1 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-400"
                        title="Save generated code"
                      >
                        <Copy className="w-3.5 h-3.5" />
                      </button>
                    </>
                  )}
                </div>
              )}
            </div>

            {aiError && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{aiError}</span>
              </div>
            )}

            {streamingText ? (
              <MarkdownView content={streamingText} />
            ) : aiResult ? (
              <div className="space-y-4 max-h-[420px] overflow-y-auto pr-1">
                <MarkdownView content={aiResult.content} />

                {aiResult.code_output && (
                  <div className="space-y-1.5">
                    <div className="text-[10px] font-mono uppercase text-cyan-400">Generated / Extracted Code</div>
                    <pre className="p-3 rounded-xl bg-slate-900 dark:bg-[#050814] border border-slate-800 text-xs font-mono text-cyan-300 overflow-x-auto">
                      <code>{aiResult.code_output}</code>
                    </pre>
                  </div>
                )}

                {aiResult.compare_variant && (
                  <div className="p-3.5 rounded-xl border border-violet-500/30 bg-violet-500/5 space-y-2">
                    <div className="text-[11px] font-mono uppercase text-violet-400 font-bold">
                      Alternative Comparison Solution
                    </div>
                    <MarkdownView content={aiResult.compare_variant} />
                  </div>
                )}
              </div>
            ) : (
              <div className="h-52 flex flex-col items-center justify-center text-center text-xs text-slate-500 space-y-2">
                <Bot className="w-8 h-8 text-slate-400 opacity-60" />
                <p>Select a Studio capability, customize your prompt or code, and click <strong>Run Studio</strong>.</p>
                <p className="text-[11px] font-mono text-slate-400">
                  Tip: Click <strong>Run</strong> in the editor toolbar to execute Python in an isolated subprocess sandbox.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
