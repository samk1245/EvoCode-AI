import React, { useEffect, useRef, useState } from 'react';
import Editor, { DiffEditor, loader, OnMount } from '@monaco-editor/react';
import * as monaco from 'monaco-editor';
import editorWorker from 'monaco-editor/editor/editor.worker.js?worker';
import jsonWorker from 'monaco-editor/languages/features/json/json.worker.js?worker';
import tsWorker from 'monaco-editor/languages/features/typescript/ts.worker.js?worker';
import {
  Check,
  Copy,
  Download,
  Maximize2,
  Minimize2,
  Play,
  Sparkles,
  Wand2,
} from 'lucide-react';
import { useTheme } from '../contexts/ThemeContext';
import { formatCodeRemote } from '../services/api';

// Configure Monaco locally (zero external CDN requests)
if (typeof self !== 'undefined' && !self.MonacoEnvironment) {
  self.MonacoEnvironment = {
    getWorker(_workerId: string, label: string) {
      if (label === 'json') return new jsonWorker();
      if (label === 'typescript' || label === 'javascript') return new tsWorker();
      return new editorWorker();
    },
  };
}
loader.config({ monaco });

export interface EditorDiagnostic {
  line: number;
  message: string;
  severity?: 'error' | 'warning' | 'info';
}

interface CodeEditorProps {
  value: string;
  onChange?: (val: string) => void;
  language?: string;
  filename?: string;
  readOnly?: boolean;
  height?: string;
  diagnostics?: EditorDiagnostic[];
  onRun?: () => void;
  isRunning?: boolean;
  onSendToStudio?: () => void;
  showMinimap?: boolean;
  fontSize?: number;
}

export const CodeEditor: React.FC<CodeEditorProps> = ({
  value,
  onChange,
  language = 'python',
  filename = 'main.py',
  readOnly = false,
  height = '380px',
  diagnostics = [],
  onRun,
  isRunning = false,
  onSendToStudio,
  showMinimap = false,
  fontSize = 13,
}) => {
  const { theme } = useTheme();
  const [fullscreen, setFullscreen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [formatting, setFormatting] = useState(false);
  const editorRef = useRef<monaco.editor.IStandaloneCodeEditor | null>(null);
  const monacoRef = useRef<typeof monaco | null>(null);

  const getMonacoThemeName = (t: string) => {
    if (t === 'arctic-light') return 'evocode-arctic-light';
    if (t === 'forest-studio') return 'evocode-forest-studio';
    return 'evocode-midnight-graphite';
  };

  const defineEvoCodeThemes = (monacoInstance: typeof monaco) => {
    monacoInstance.editor.defineTheme('evocode-midnight-graphite', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '64748b', fontStyle: 'italic' },
        { token: 'keyword', foreground: '38bdf8', fontStyle: 'bold' },
        { token: 'string', foreground: '7dd3fc' },
        { token: 'number', foreground: 'fbbf24' },
        { token: 'type', foreground: '22d3ee' },
      ],
      colors: {
        'editor.background': '#0d131a',
        'editor.foreground': '#f1f5f9',
        'editorLineNumber.foreground': '#475569',
        'editorLineNumber.activeForeground': '#38bdf8',
        'editor.lineHighlightBackground': '#141e29',
        'editor.selectionBackground': '#0284c744',
        'editorCursor.foreground': '#38bdf8',
      },
    });

    monacoInstance.editor.defineTheme('evocode-forest-studio', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '6b8b7b', fontStyle: 'italic' },
        { token: 'keyword', foreground: '34d399', fontStyle: 'bold' },
        { token: 'string', foreground: '6ee7b7' },
        { token: 'number', foreground: 'fbbf24' },
        { token: 'type', foreground: '2dd4bf' },
      ],
      colors: {
        'editor.background': '#06100b',
        'editor.foreground': '#f2f5f3',
        'editorLineNumber.foreground': '#4b6b5c',
        'editorLineNumber.activeForeground': '#34d399',
        'editor.lineHighlightBackground': '#0d1f16',
        'editor.selectionBackground': '#05966944',
        'editorCursor.foreground': '#34d399',
      },
    });

    monacoInstance.editor.defineTheme('evocode-arctic-light', {
      base: 'vs',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '64748b', fontStyle: 'italic' },
        { token: 'keyword', foreground: '2563eb', fontStyle: 'bold' },
        { token: 'string', foreground: '0369a1' },
        { token: 'number', foreground: 'b45309' },
        { token: 'type', foreground: '0284c7' },
      ],
      colors: {
        'editor.background': '#ffffff',
        'editor.foreground': '#0f172a',
        'editorLineNumber.foreground': '#94a3b8',
        'editorLineNumber.activeForeground': '#2563eb',
        'editor.lineHighlightBackground': '#f1f5f9',
        'editor.selectionBackground': '#2563eb22',
        'editorCursor.foreground': '#2563eb',
      },
    });
  };

  const handleMount: OnMount = (editor, monacoInstance) => {
    editorRef.current = editor;
    monacoRef.current = monacoInstance;
    defineEvoCodeThemes(monacoInstance);
    monacoInstance.editor.setTheme(getMonacoThemeName(theme));
  };

  useEffect(() => {
    if (monacoRef.current) {
      monacoRef.current.editor.setTheme(getMonacoThemeName(theme));
    }
  }, [theme]);

  useEffect(() => {
    if (!monacoRef.current || !editorRef.current) return;
    const model = editorRef.current.getModel();
    if (!model) return;
    const markers: monaco.editor.IMarkerData[] = diagnostics.map((d) => ({
      startLineNumber: Math.max(1, d.line || 1),
      endLineNumber: Math.max(1, d.line || 1),
      startColumn: 1,
      endColumn: model.getLineMaxColumn(Math.min(model.getLineCount(), Math.max(1, d.line || 1))),
      message: d.message,
      severity:
        d.severity === 'error'
          ? monacoRef.current!.MarkerSeverity.Error
          : d.severity === 'warning'
          ? monacoRef.current!.MarkerSeverity.Warning
          : monacoRef.current!.MarkerSeverity.Info,
    }));
    monacoRef.current.editor.setModelMarkers(model, 'evocode-diagnostics', markers);
  }, [diagnostics, value]);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(value);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  };

  const handleDownload = () => {
    const blob = new Blob([value], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleFormat = async () => {
    if (!onChange || readOnly) return;
    setFormatting(true);
    try {
      const res = await formatCodeRemote({ language, code: value });
      if (res.ok && res.formatted) onChange(res.formatted);
    } catch {
      editorRef.current?.getAction('editor.action.formatDocument')?.run();
    } finally {
      setFormatting(false);
    }
  };

  const monacoLang =
    language === 'py'
      ? 'python'
      : language === 'ts' || language === 'tsx'
      ? 'typescript'
      : language === 'js' || language === 'jsx'
      ? 'javascript'
      : language;

  return (
    <div
      className={`${
        fullscreen
          ? 'fixed inset-4 z-50 shadow-2xl'
          : 'relative w-full'
      } rounded-xl theme-surface overflow-hidden flex flex-col`}
    >
      {/* Toolbar */}
      <div className="px-3.5 py-2 border-b border-slate-200/70 dark:border-slate-800/70 theme-subtle flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-2 font-mono">
          <span className="flex gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500/75" />
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500/75" />
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/85" />
          </span>
          <span className="text-slate-800 dark:text-emerald-50 font-medium ml-1">{filename}</span>
          <span className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25 text-[10px] uppercase">
            {monacoLang}
          </span>
          {diagnostics.length > 0 && (
            <span className="px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-600 dark:text-amber-300 border border-amber-500/30 text-[10px]">
              {diagnostics.length} diagnostic{diagnostics.length > 1 ? 's' : ''}
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          {onSendToStudio && (
            <button
              type="button"
              onClick={onSendToStudio}
              className="px-2 py-1 rounded-md bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30 text-[11px] font-medium flex items-center gap-1 transition-colors"
            >
              <Sparkles className="w-3 h-3" />
              <span className="hidden sm:inline">AI Studio</span>
            </button>
          )}
          {!readOnly && onChange && (
            <button
              type="button"
              onClick={handleFormat}
              disabled={formatting}
              title="Format code"
              className="px-2 py-1 rounded-md hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 text-[11px] flex items-center gap-1 transition-colors"
            >
              <Wand2 className="w-3 h-3" />
              <span className="hidden sm:inline">{formatting ? 'Formatting...' : 'Format'}</span>
            </button>
          )}
          <button
            type="button"
            onClick={handleCopy}
            title="Copy code"
            className="px-2 py-1 rounded-md hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 text-[11px] flex items-center gap-1 transition-colors"
          >
            {copied ? <Check className="w-3 h-3 text-emerald-500" /> : <Copy className="w-3 h-3" />}
            <span className="hidden sm:inline">{copied ? 'Copied' : 'Copy'}</span>
          </button>
          <button
            type="button"
            onClick={handleDownload}
            title="Download file"
            className="px-2 py-1 rounded-md hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 text-[11px] flex items-center gap-1 transition-colors"
          >
            <Download className="w-3 h-3" />
          </button>
          <button
            type="button"
            onClick={() => setFullscreen((f) => !f)}
            title={fullscreen ? 'Exit fullscreen' : 'Fullscreen editor'}
            className="px-2 py-1 rounded-md hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 text-[11px] flex items-center gap-1 transition-colors"
          >
            {fullscreen ? <Minimize2 className="w-3 h-3" /> : <Maximize2 className="w-3 h-3" />}
          </button>
          {onRun && (
            <button
              type="button"
              onClick={onRun}
              disabled={isRunning}
              className="px-2.5 py-1 rounded-md bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-semibold text-[11px] flex items-center gap-1 transition-colors shadow-sm"
            >
              <Play className="w-3 h-3 fill-slate-950" />
              <span>{isRunning ? 'Running...' : 'Run'}</span>
            </button>
          )}
        </div>
      </div>

      {/* Monaco Canvas */}
      <div style={{ height: fullscreen ? 'calc(100vh - 96px)' : height }}>
        <Editor
          value={value}
          language={monacoLang}
          theme={getMonacoThemeName(theme)}
          onMount={handleMount}
          onChange={(v) => onChange && onChange(v ?? '')}
          options={{
            readOnly,
            fontFamily: '"JetBrains Mono", monospace',
            fontSize,
            lineHeight: 21,
            minimap: { enabled: showMinimap },
            scrollBeyondLastLine: false,
            wordWrap: 'on',
            automaticLayout: true,
            padding: { top: 12, bottom: 12 },
            smoothScrolling: true,
            renderLineHighlight: 'line',
            bracketPairColorization: { enabled: true },
          }}
        />
      </div>
    </div>
  );
};

interface CodeDiffViewerProps {
  original: string;
  modified: string;
  language?: string;
  originalLabel?: string;
  modifiedLabel?: string;
  height?: string;
}

export const CodeDiffViewer: React.FC<CodeDiffViewerProps> = ({
  original,
  modified,
  language = 'python',
  originalLabel = 'Baseline',
  modifiedLabel = 'Modified',
  height = '420px',
}) => {
  const { isDark } = useTheme();
  const [inlineMode, setInlineMode] = useState(false);

  return (
    <div className="rounded-xl theme-surface overflow-hidden">
      <div className="px-3.5 py-2 border-b border-slate-200/70 dark:border-slate-800/70 theme-subtle flex flex-wrap items-center justify-between gap-2 text-xs font-mono">
        <div className="flex items-center gap-2">
          <span className="text-rose-500 dark:text-rose-400">{originalLabel}</span>
          <span className="text-slate-400">→</span>
          <span className="text-emerald-600 dark:text-emerald-400 font-semibold">{modifiedLabel}</span>
        </div>
        <button
          type="button"
          onClick={() => setInlineMode((v) => !v)}
          className="px-2 py-1 rounded-md theme-accent-pill text-[11px]"
        >
          {inlineMode ? 'Side-by-Side Diff' : 'Unified Inline Diff'}
        </button>
      </div>
      <div style={{ height }}>
        <DiffEditor
          original={original}
          modified={modified}
          language={language === 'py' ? 'python' : language}
          theme={isDark ? 'vs-dark' : 'vs'}
          options={{
            readOnly: true,
            renderSideBySide: !inlineMode,
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: 13,
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            automaticLayout: true,
          }}
        />
      </div>
    </div>
  );
};
