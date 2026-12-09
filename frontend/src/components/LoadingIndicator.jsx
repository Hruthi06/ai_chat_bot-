import { Loader2 } from 'lucide-react';

export default function LoadingIndicator({ label = 'Thinking & verifying mathematically...' }) {
  return (
    <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 shadow-xs dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 w-fit">
      <Loader2 className="h-4 w-4 animate-spin text-indigo-600 dark:text-indigo-400" />
      <span>{label}</span>
    </div>
  );
}
