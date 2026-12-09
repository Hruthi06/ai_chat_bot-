import { Sigma } from 'lucide-react';
import CopyButton from './CopyButton';
import MathRenderer from './MathRenderer';

export default function FormulaCard({ formula }) {
  if (!formula) return null;
  const displayContent = formula.includes('$') ? formula : `$$${formula}$$`;

  return (
    <div className="rounded-xl border border-indigo-200/70 bg-indigo-50/50 p-3.5 dark:border-indigo-900/60 dark:bg-indigo-950/30">
      <div className="mb-1.5 flex items-center justify-between">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
          <Sigma className="h-3.5 w-3.5" />
          Key Formula
        </span>
        <CopyButton text={formula} label="Copy formula" />
      </div>
      <div className="text-sm text-slate-800 dark:text-slate-200">
        <MathRenderer content={displayContent} />
      </div>
    </div>
  );
}
