import { useState } from 'react';
import { Delete, History, RotateCcw, Trash2 } from 'lucide-react';
import { calculateExpression, extractApiError } from '../services/api';
import CopyButton from './CopyButton';
import ErrorMessage from './ErrorMessage';
import { MathFormula } from './MathRenderer';
import VerificationBadge from './VerificationBadge';

const KEYPAD_ROWS = [
  [
    { label: 'sin', insert: 'sin(' },
    { label: 'cos', insert: 'cos(' },
    { label: 'tan', insert: 'tan(' },
    { label: 'log₁₀', insert: 'log(' },
    { label: 'ln', insert: 'ln(' },
  ],
  [
    { label: 'asin', insert: 'asin(' },
    { label: 'acos', insert: 'acos(' },
    { label: 'atan', insert: 'atan(' },
    { label: '√', insert: 'sqrt(' },
    { label: 'xⁿ', insert: '^' },
  ],
  [
    { label: '(', insert: '(' },
    { label: ')', insert: ')' },
    { label: 'π', insert: 'pi' },
    { label: 'e', insert: 'e' },
    { label: '%', insert: '%' },
  ],
  [
    { label: '7', insert: '7', num: true },
    { label: '8', insert: '8', num: true },
    { label: '9', insert: '9', num: true },
    { label: '÷', insert: '/' },
    { label: 'n!', insert: '!' },
  ],
  [
    { label: '4', insert: '4', num: true },
    { label: '5', insert: '5', num: true },
    { label: '6', insert: '6', num: true },
    { label: '×', insert: '*' },
    { label: '|x|', insert: 'abs(' },
  ],
  [
    { label: '1', insert: '1', num: true },
    { label: '2', insert: '2', num: true },
    { label: '3', insert: '3', num: true },
    { label: '−', insert: '-' },
    { label: 'ANS', action: 'ans' },
  ],
  [
    { label: '0', insert: '0', num: true },
    { label: '.', insert: '.', num: true },
    { label: 'C', action: 'clear' },
    { label: '+', insert: '+' },
    { label: '=', action: 'eval', primary: true },
  ],
];

export default function Calculator() {
  const [expression, setExpression] = useState('');
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [lastAns, setLastAns] = useState('');

  const evaluate = async (exprToRun = expression) => {
    const cleaned = exprToRun.trim();
    if (!cleaned) {
      setError('Enter an expression to calculate.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const data = await calculateExpression(cleaned);
      setResult(data);
      setLastAns(data.decimal_result || data.exact_result);
      setHistory((prev) => [{ ...data, timestamp: new Date().toLocaleTimeString() }, ...prev.slice(0, 24)]);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (btn) => {
    setError('');
    if (btn.action === 'clear') {
      setExpression('');
      setResult(null);
      return;
    }
    if (btn.action === 'eval') {
      evaluate();
      return;
    }
    if (btn.action === 'ans') {
      if (lastAns) setExpression((prev) => prev + lastAns);
      return;
    }
    setExpression((prev) => prev + btn.insert);
  };

  const handleBackspace = () => {
    setExpression((prev) => prev.slice(0, -1));
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Main calculator panel */}
      <div className="lg:col-span-7 space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        {/* Display & input */}
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Expression (SymPy Safe Engine)
            </span>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={handleBackspace}
                title="Backspace"
                aria-label="Backspace"
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200 dark:hover:bg-slate-800 cursor-pointer"
              >
                <Delete className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => {
                  setExpression('');
                  setResult(null);
                  setError('');
                }}
                title="Clear all"
                aria-label="Clear calculator"
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200 dark:hover:bg-slate-800 cursor-pointer"
              >
                <RotateCcw className="h-4 w-4" />
              </button>
            </div>
          </div>

          <input
            type="text"
            value={expression}
            onChange={(e) => {
              setExpression(e.target.value);
              if (error) setError('');
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') evaluate();
            }}
            placeholder="e.g. (12 + 8) * sin(pi/6) or 25% of 800"
            className="w-full bg-transparent font-mono text-lg text-slate-900 placeholder:text-slate-400 focus:outline-none dark:text-white"
          />

          {result && (
            <div className="mt-4 border-t border-slate-200 pt-3 dark:border-slate-800 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <VerificationBadge verification={result.verification} />
                <CopyButton text={result.decimal_result || result.exact_result} label="Copy result" />
              </div>
              <div className="flex flex-wrap items-baseline justify-between gap-3">
                <div className="text-xl font-bold text-indigo-700 dark:text-indigo-300 overflow-x-auto">
                  {result.latex ? <MathFormula latex={result.latex} /> : result.exact_result}
                </div>
                {result.decimal_result && result.decimal_result !== result.exact_result && (
                  <div className="font-mono text-sm text-slate-600 dark:text-slate-300">
                    ≈ {result.decimal_result}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {error && <ErrorMessage message={error} />}

        {/* Keypad */}
        <div className="space-y-2">
          {KEYPAD_ROWS.map((row, rIdx) => (
            <div key={rIdx} className="grid grid-cols-5 gap-2">
              {row.map((btn) => (
                <button
                  key={btn.label}
                  type="button"
                  disabled={loading}
                  onClick={() => handleKeyPress(btn)}
                  className={`rounded-xl py-2.5 text-sm font-medium transition-colors cursor-pointer ${
                    btn.primary
                      ? 'bg-indigo-600 text-white hover:bg-indigo-700 shadow-xs'
                      : btn.action === 'clear'
                      ? 'bg-rose-50 text-rose-700 hover:bg-rose-100 dark:bg-rose-950/50 dark:text-rose-300 dark:hover:bg-rose-950'
                      : btn.num
                      ? 'bg-slate-100 text-slate-900 hover:bg-slate-200 dark:bg-slate-800 dark:text-white dark:hover:bg-slate-700'
                      : 'bg-indigo-50/70 text-indigo-700 hover:bg-indigo-100 dark:bg-indigo-950/40 dark:text-indigo-300 dark:hover:bg-indigo-950/70'
                  }`}
                >
                  {btn.label}
                </button>
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* History panel */}
      <div className="lg:col-span-5 flex flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <History className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            Calculation History
          </div>
          {history.length > 0 && (
            <button
              type="button"
              onClick={() => setHistory([])}
              className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-rose-600 cursor-pointer"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear
            </button>
          )}
        </div>

        {history.length === 0 ? (
          <div className="flex flex-1 items-center justify-center rounded-xl border border-dashed border-slate-200 p-8 text-center text-xs text-slate-400 dark:border-slate-800">
            Calculations you run will appear here so you can inspect or reuse them.
          </div>
        ) : (
          <div className="space-y-2 max-h-[420px] overflow-y-auto pr-1">
            {history.map((item, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => {
                  setExpression(item.expression);
                  setResult(item);
                }}
                className="w-full rounded-xl border border-slate-200 bg-slate-50/60 p-3 text-left transition-colors hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-800 dark:bg-slate-950/60 dark:hover:border-indigo-700 cursor-pointer"
              >
                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span className="font-mono truncate">{item.expression}</span>
                  <span>{item.timestamp}</span>
                </div>
                <div className="mt-1 flex items-baseline justify-between gap-2">
                  <span className="font-semibold text-sm text-indigo-700 dark:text-indigo-300">
                    = {item.exact_result}
                  </span>
                  {item.decimal_result && item.decimal_result !== item.exact_result && (
                    <span className="font-mono text-xs text-slate-500">≈ {item.decimal_result}</span>
                  )}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
