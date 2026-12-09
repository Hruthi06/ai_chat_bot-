import { Sparkles } from 'lucide-react';
import CopyButton from './CopyButton';
import MathRenderer from './MathRenderer';

export default function FinalAnswerCard({ answer, verified = false }) {
  if (!answer) return null;

  return (
    <div
      className={`rounded-xl border p-3.5 ${
        verified
          ? 'border-emerald-200 bg-emerald-50/70 dark:border-emerald-800/60 dark:bg-emerald-950/30'
          : 'border-indigo-200 bg-indigo-50/60 dark:border-indigo-800/60 dark:bg-indigo-950/30'
      }`}
    >
      <div className="mb-1 flex items-center justify-between gap-2">
        <span
          className={`inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider ${
            verified
              ? 'text-emerald-700 dark:text-emerald-300'
              : 'text-indigo-700 dark:text-indigo-300'
          }`}
        >
          <Sparkles className="h-3.5 w-3.5" />
          Final Answer
        </span>
        <CopyButton text={answer} label="Copy answer" />
      </div>
      <div className="text-base font-semibold text-slate-900 dark:text-white">
        <MathRenderer content={answer} />
      </div>
    </div>
  );
}
