import { useMemo } from 'react';
import katex from 'katex';

function renderLatexToHtml(latex, displayMode = false) {
  try {
    return katex.renderToString(latex.trim(), {
      displayMode,
      throwOnError: false,
      strict: false,
      trust: false,
    });
  } catch {
    return null;
  }
}

function tokenizeMathAndText(input) {
  if (!input || typeof input !== 'string') return [{ type: 'text', content: '' }];

  // Match $$...$$, \[...\], \(...\), or $...$
  const pattern = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$(?!\s)(?:\\\$|[^$\n])+?(?<!\s)\$)/g;
  const parts = [];
  let lastIndex = 0;
  let match;

  while ((match = pattern.exec(input)) !== null) {
    if (match.index > lastIndex) {
      parts.push({ type: 'text', content: input.slice(lastIndex, match.index) });
    }
    const token = match[0];
    if (token.startsWith('$$') && token.endsWith('$$')) {
      parts.push({ type: 'block', content: token.slice(2, -2) });
    } else if (token.startsWith('\\[') && token.endsWith('\\]')) {
      parts.push({ type: 'block', content: token.slice(2, -2) });
    } else if (token.startsWith('\\(') && token.endsWith('\\)')) {
      parts.push({ type: 'inline', content: token.slice(2, -2) });
    } else if (token.startsWith('$') && token.endsWith('$')) {
      parts.push({ type: 'inline', content: token.slice(1, -1) });
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < input.length) {
    parts.push({ type: 'text', content: input.slice(lastIndex) });
  }
  return parts;
}

function formatPlainTextParagraphs(text) {
  // Light inline markdown formatting (**bold**, `code`) without raw HTML injection
  const segments = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return segments.map((seg, i) => {
    if (seg.startsWith('**') && seg.endsWith('**')) {
      return (
        <strong key={i} className="font-semibold text-slate-900 dark:text-slate-100">
          {seg.slice(2, -2)}
        </strong>
      );
    }
    if (seg.startsWith('`') && seg.endsWith('`')) {
      return (
        <code
          key={i}
          className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[0.88em] text-indigo-700 dark:bg-slate-800 dark:text-indigo-300"
        >
          {seg.slice(1, -1)}
        </code>
      );
    }
    return <span key={i}>{seg}</span>;
  });
}

export function MathFormula({ latex, displayMode = false, className = '' }) {
  const html = useMemo(() => {
    if (!latex) return null;
    const cleaned = latex.replace(/^\$\$|\$\$$/g, '').replace(/^\$|\$$/g, '');
    return renderLatexToHtml(cleaned, displayMode);
  }, [latex, displayMode]);

  if (!latex) return null;
  if (!html) {
    return <code className={`font-mono text-sm ${className}`}>{latex}</code>;
  }

  return (
    <span
      className={className}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}

export default function MathRenderer({ content, className = '' }) {
  const tokens = useMemo(() => tokenizeMathAndText(content), [content]);

  return (
    <div className={`space-y-2 leading-relaxed ${className}`}>
      {tokens.map((tok, idx) => {
        if (tok.type === 'block') {
          const html = renderLatexToHtml(tok.content, true);
          if (!html) {
            return (
              <pre key={idx} className="overflow-x-auto rounded-lg bg-slate-100 p-2 font-mono text-sm dark:bg-slate-800">
                {tok.content}
              </pre>
            );
          }
          return (
            <div
              key={idx}
              className="my-2 overflow-x-auto rounded-xl bg-slate-50 px-3 py-2 dark:bg-slate-900/70"
              dangerouslySetInnerHTML={{ __html: html }}
            />
          );
        }

        if (tok.type === 'inline') {
          const html = renderLatexToHtml(tok.content, false);
          if (!html) {
            return (
              <code key={idx} className="font-mono text-sm">
                {tok.content}
              </code>
            );
          }
          return (
            <span
              key={idx}
              className="inline-block align-middle"
              dangerouslySetInnerHTML={{ __html: html }}
            />
          );
        }

        // Preserve line breaks cleanly
        const lines = tok.content.split('\n');
        return (
          <span key={idx}>
            {lines.map((line, lineIdx) => (
              <span key={lineIdx}>
                {formatPlainTextParagraphs(line)}
                {lineIdx < lines.length - 1 && <br />}
              </span>
            ))}
          </span>
        );
      })}
    </div>
  );
}
