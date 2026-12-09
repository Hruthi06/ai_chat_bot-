import { useState } from 'react';
import { ChevronDown, ChevronUp, ListOrdered } from 'lucide-react';
import CopyButton from './CopyButton';
import MathRenderer, { MathFormula } from './MathRenderer';

export default function SolutionSteps({ steps = [], defaultOpen = true }) {
  const [open, setOpen] = useState(defaultOpen);
  if (!steps || steps.length === 0) return null;

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-900/50">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white cursor-pointer"
      >
        <span className="inline-flex items-center gap-1.5">
          <ListOrdered className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
          Step-by-Step Solution ({steps.length})
        </span>
        {open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
      </button>

      {open && (
        <div className="divide-y divide-slate-200/80 border-t border-slate-200 dark:divide-slate-800 dark:border-slate-800">
          {steps.map((step, index) => (
            <div key={index} className="px-4 py-3 space-y-1.5">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-[11px] font-bold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                    {step.step_number || index + 1}
                  </span>
                  <h4 className="text-sm font-medium text-slate-900 dark:text-slate-100">
                    {step.title || `Step ${index + 1}`}
                  </h4>
                </div>
                {step.expression_latex && (
                  <CopyButton text={step.expression_latex} label="Copy equation" />
                )}
              </div>
              {step.explanation && (
                <div className="pl-7 text-sm text-slate-600 dark:text-slate-300">
                  <MathRenderer content={step.explanation} />
                </div>
              )}
              {step.expression_latex && (
                <div className="ml-7 overflow-x-auto rounded-lg bg-white px-3 py-2 text-slate-900 border border-slate-200/70 dark:bg-slate-950 dark:border-slate-800 dark:text-slate-100">
                  <MathFormula latex={step.expression_latex} displayMode />
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
