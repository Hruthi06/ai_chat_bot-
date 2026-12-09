import { AlertCircle, RotateCcw, Settings } from 'lucide-react';

export default function ErrorMessage({ message, onRetry, onOpenSettings }) {
  if (!message) return null;
  const isConfigMsg = message.toLowerCase().includes('gemini api key') || message.toLowerCase().includes('configuration');

  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50/80 p-3.5 text-sm text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />
        <div className="flex-1 space-y-2">
          <p>{message}</p>
          <div className="flex flex-wrap gap-2">
            {onRetry && (
              <button
                type="button"
                onClick={onRetry}
                className="inline-flex items-center gap-1.5 rounded-lg bg-white px-2.5 py-1 text-xs font-medium text-rose-700 border border-rose-200 hover:bg-rose-50 dark:bg-rose-900/40 dark:text-rose-200 dark:border-rose-800 cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Retry
              </button>
            )}
            {isConfigMsg && onOpenSettings && (
              <button
                type="button"
                onClick={onOpenSettings}
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-700 cursor-pointer"
              >
                <Settings className="h-3.5 w-3.5" />
                View Setup Status
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
