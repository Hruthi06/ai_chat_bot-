import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Database,
  RefreshCw,
  Server,
  Settings,
  ShieldCheck,
  Trash2,
  XCircle,
} from 'lucide-react';
import ThemeSwitcher from '../components/ThemeSwitcher';
import { extractApiError, getHealth } from '../services/api';

export default function SettingsPage({
  theme,
  onToggleTheme,
  learningMode,
  onChangeLearningMode,
  domainMode,
  onChangeDomainMode,
  onClearHistory,
}) {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [cleared, setCleared] = useState(false);

  const loadHealth = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await getHealth();
      setHealth(data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHealth();
  }, []);

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-4 sm:p-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Settings className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
          Settings & System Status
        </h1>
        <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">
          Configure appearance, tutoring mode, and inspect backend AI & SymPy readiness.
        </p>
      </div>

      {/* Preferences */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-5 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Preferences</h2>

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-sm font-medium text-slate-800 dark:text-slate-200">Theme</div>
            <div className="text-xs text-slate-500 dark:text-slate-400">
              Light theme is default; switch to dark theme anytime.
            </div>
          </div>
          <ThemeSwitcher theme={theme} onToggle={onToggleTheme} />
        </div>

        <div className="border-t border-slate-200 pt-4 flex flex-wrap items-center justify-between gap-4 dark:border-slate-800">
          <div>
            <div className="text-sm font-medium text-slate-800 dark:text-slate-200">
              Explanation Mode
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400">
              Learning Mode gives full step-by-step tutoring; Quick Answer gives concise answers.
            </div>
          </div>
          <div className="inline-flex rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
            {[
              { id: 'learning', label: 'Learning Mode' },
              { id: 'quick', label: 'Quick Answer' },
            ].map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => onChangeLearningMode?.(m.id)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium cursor-pointer ${
                  learningMode === m.id
                    ? 'bg-white text-indigo-700 shadow-xs dark:bg-slate-900 dark:text-indigo-300'
                    : 'text-slate-600 dark:text-slate-400'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        <div className="border-t border-slate-200 pt-4 flex flex-wrap items-center justify-between gap-4 dark:border-slate-800">
          <div>
            <div className="text-sm font-medium text-slate-800 dark:text-slate-200">
              Chat Domain Mode
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400">
              Choose whether the assistant focuses on Mathematics, Logic & Reasoning, or Mixed Problem Solving.
            </div>
          </div>
          <select
            value={domainMode}
            onChange={(e) => onChangeDomainMode?.(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          >
            <option value="mathematics">Mathematics</option>
            <option value="logic_reasoning">Logic & Reasoning</option>
            <option value="mixed">Mixed Problem Solving</option>
          </select>
        </div>
      </div>

      {/* Backend & AI Status */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2">
            <Server className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            Backend & AI Configuration Status
          </h2>
          <button
            type="button"
            onClick={loadHealth}
            className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 cursor-pointer"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>

        {error ? (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-200">
            {error}
          </div>
        ) : health ? (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
              <div className="text-slate-400">Backend API & Math Engine</div>
              <div className="mt-1 flex items-center gap-1.5 font-semibold text-emerald-700 dark:text-emerald-400">
                <CheckCircle2 className="h-4 w-4" />
                Connected · {health.math_engine} Ready
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
              <div className="text-slate-400">AI Provider ({health.ai_provider})</div>
              <div className="mt-1 flex items-center gap-1.5 font-semibold">
                {health.ai_configured ? (
                  <span className="inline-flex items-center gap-1.5 text-emerald-700 dark:text-emerald-400">
                    <CheckCircle2 className="h-4 w-4" />
                    Configured ({health.ai_model})
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 text-amber-700 dark:text-amber-400">
                    <XCircle className="h-4 w-4" />
                    GEMINI_API_KEY not set in backend/.env
                  </span>
                )}
              </div>
            </div>
          </div>
        ) : null}

        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs text-slate-600 space-y-1.5 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
          <div className="font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            Security & API Key Configuration
          </div>
          <p>
            API keys are never stored or exposed in the browser. To enable Gemini AI explanations,
            image understanding, and AI-authored practice questions, copy{' '}
            <code className="font-mono">backend/.env.example</code> to{' '}
            <code className="font-mono">backend/.env</code> and set{' '}
            <code className="font-mono">GEMINI_API_KEY</code>, then restart the FastAPI backend.
          </p>
          <p className="text-slate-500 dark:text-slate-400">
            Non-AI features — Scientific Calculator, Symbolic Solver, Graphing, Truth Table Lab,
            Number Series Analyzer, and SymPy Practice Drills — continue to function without an API key.
          </p>
        </div>
      </div>

      {/* Local Chat History */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2">
              <Database className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              Local Chat Storage
            </h2>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Conversations are currently stored locally in browser storage (<code className="font-mono">localStorage</code>).
              Clearing browser data removes saved chats; no server database is required for v1.
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              onClearHistory?.();
              setCleared(true);
              setTimeout(() => setCleared(false), 2500);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700 hover:bg-rose-100 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300 cursor-pointer"
          >
            <Trash2 className="h-3.5 w-3.5" />
            {cleared ? 'History Cleared' : 'Clear Chat History'}
          </button>
        </div>
      </div>
    </div>
  );
}
