import React from 'react';

interface MarkdownViewProps {
  content: string;
}

/** Safe structured markdown & code-block renderer (React elements only, no raw HTML injection). */
export const MarkdownView: React.FC<MarkdownViewProps> = ({ content }) => {
  const segments = content.split(/(```[a-zA-Z0-9_+-]*\n[\s\S]*?```)/g);

  const renderInline = (line: string) => {
    const parts = line.split(/(`[^`]+`|\*\*[^*]+\*\*)/g);
    return parts.map((part, idx) => {
      if (part.startsWith('`') && part.endsWith('`')) {
        return (
          <code
            key={idx}
            className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 font-mono text-[11px]"
          >
            {part.slice(1, -1)}
          </code>
        );
      }
      if (part.startsWith('**') && part.endsWith('**')) {
        return (
          <strong key={idx} className="font-semibold text-slate-900 dark:text-white">
            {part.slice(2, -2)}
          </strong>
        );
      }
      return <React.Fragment key={idx}>{part}</React.Fragment>;
    });
  };

  return (
    <div className="space-y-2.5 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
      {segments.map((seg, i) => {
        if (seg.startsWith('```')) {
          const match = seg.match(/^```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```$/);
          const lang = match?.[1] || 'code';
          const body = match?.[2] || seg;
          return (
            <div key={i} className="rounded-xl border border-slate-300/70 dark:border-slate-800 bg-slate-900 dark:bg-[#060913] overflow-hidden">
              <div className="px-3 py-1.5 border-b border-slate-800 text-[10px] font-mono uppercase text-slate-400">
                {lang}
              </div>
              <pre className="p-3 overflow-x-auto text-[11px] font-mono text-cyan-300 leading-relaxed">
                <code>{body}</code>
              </pre>
            </div>
          );
        }

        const lines = seg.split('\n');
        return (
          <div key={i} className="space-y-1.5">
            {lines.map((line, li) => {
              const trimmed = line.trim();
              if (!trimmed) return null;
              if (trimmed.startsWith('#### ')) {
                return (
                  <h4 key={li} className="text-xs font-bold text-slate-900 dark:text-white pt-2">
                    {renderInline(trimmed.slice(5))}
                  </h4>
                );
              }
              if (trimmed.startsWith('### ')) {
                return (
                  <h3 key={li} className="text-sm font-bold text-emerald-800 dark:text-emerald-300 pt-2">
                    {renderInline(trimmed.slice(4))}
                  </h3>
                );
              }
              if (trimmed.startsWith('## ')) {
                return (
                  <h2 key={li} className="text-base font-bold text-slate-900 dark:text-white pt-2">
                    {renderInline(trimmed.slice(3))}
                  </h2>
                );
              }
              if (trimmed.startsWith('> ')) {
                return (
                  <blockquote
                    key={li}
                    className="border-l-2 border-emerald-500/70 pl-3 py-1 bg-emerald-500/8 rounded-r-lg text-slate-700 dark:text-emerald-200/90"
                  >
                    {renderInline(trimmed.slice(2))}
                  </blockquote>
                );
              }
              if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
                return (
                  <div key={li} className="flex gap-2 pl-1">
                    <span className="text-emerald-500 font-bold">•</span>
                    <div>{renderInline(trimmed.slice(2))}</div>
                  </div>
                );
              }
              return <p key={li}>{renderInline(trimmed)}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
};
