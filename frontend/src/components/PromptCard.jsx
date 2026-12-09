import { ArrowUpRight } from 'lucide-react';

export default function PromptCard({ icon: Icon, title, prompt, accent = 'indigo', onClick }) {
  const accentClasses =
    accent === 'emerald'
      ? 'bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400'
      : 'bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400';

  return (
    <button
      type="button"
      onClick={() => onClick?.(prompt)}
      className="group flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-xs transition-all hover:border-indigo-300 hover:shadow-md dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-700 cursor-pointer"
    >
      <div className="mb-3 flex items-center justify-between">
        <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${accentClasses}`}>
          <Icon className="h-4.5 w-4.5" />
        </div>
        <ArrowUpRight className="h-4 w-4 text-slate-300 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-indigo-500 dark:text-slate-600" />
      </div>
      <div>
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
          {title}
        </div>
        <div className="mt-1 text-sm font-medium text-slate-800 dark:text-slate-100">
          “{prompt}”
        </div>
      </div>
    </button>
  );
}
