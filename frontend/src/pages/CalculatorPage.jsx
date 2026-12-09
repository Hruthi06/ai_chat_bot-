import { useState } from 'react';
import { Calculator as CalcIcon, Sigma } from 'lucide-react';
import Calculator from '../components/Calculator';
import ErrorMessage from '../components/ErrorMessage';
import FinalAnswerCard from '../components/FinalAnswerCard';
import SolutionSteps from '../components/SolutionSteps';
import VerificationBadge from '../components/VerificationBadge';
import { extractApiError, solveMath } from '../services/api';

const OPERATIONS = [
  { id: 'solve', label: 'Solve Equation / System', placeholder: 'e.g. 2x + 5 = 15 or x + y = 5; x - y = 1' },
  { id: 'simplify', label: 'Simplify Expression', placeholder: 'e.g. (x^2 - 1)/(x - 1)' },
  { id: 'factor', label: 'Factor Polynomial', placeholder: 'e.g. x^2 - 5x + 6' },
  { id: 'expand', label: 'Expand Expression', placeholder: 'e.g. (x + 2)^3' },
  { id: 'differentiate', label: 'Differentiate', placeholder: 'e.g. x^3 + sin(x)' },
  { id: 'integrate', label: 'Integrate', placeholder: 'e.g. x^2 * exp(x) or sin(x)' },
  { id: 'limit', label: 'Evaluate Limit', placeholder: 'e.g. sin(x)/x' },
  { id: 'matrix_det', label: 'Matrix Determinant', placeholder: 'e.g. [[1, 2], [3, 4]]' },
  { id: 'matrix_inv', label: 'Matrix Inverse', placeholder: 'e.g. [[1, 2], [3, 4]]' },
  { id: 'matrix_eigen', label: 'Matrix Eigenvalues', placeholder: 'e.g. [[2, 1], [1, 2]]' },
  { id: 'stats', label: 'Statistics (Mean/Median/SD)', placeholder: 'e.g. 10, 20, 30, 40' },
];

export default function CalculatorPage() {
  const [tab, setTab] = useState('calc'); // calc | symbolic
  const [operation, setOperation] = useState('solve');
  const [expr, setExpr] = useState('2x + 5 = 15');
  const [variable, setVariable] = useState('x');
  const [lowerLimit, setLowerLimit] = useState('');
  const [upperLimit, setUpperLimit] = useState('');
  const [point, setPoint] = useState('0');
  const [order, setOrder] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const activeOp = OPERATIONS.find((o) => o.id === operation) || OPERATIONS[0];

  const runSymbolic = async () => {
    if (!expr.trim()) {
      setError('Enter an expression or equation.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const data = await solveMath({
        expression: expr.trim(),
        operation,
        variable: variable.trim() || 'x',
        lower_limit: operation === 'integrate' && lowerLimit.trim() ? lowerLimit.trim() : null,
        upper_limit: operation === 'integrate' && upperLimit.trim() ? upperLimit.trim() : null,
        point: operation === 'limit' ? point.trim() || '0' : null,
        order: operation === 'differentiate' ? Number(order) || 1 : 1,
      });
      setResult(data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <CalcIcon className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            Scientific Calculator & Symbolic Engine
          </h1>
          <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">
            Exact arithmetic, trigonometry, calculus, equations, and matrices powered safely by SymPy.
          </p>
        </div>

        <div className="inline-flex rounded-xl bg-slate-100 p-1 dark:bg-slate-900">
          <button
            type="button"
            onClick={() => setTab('calc')}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium cursor-pointer ${
              tab === 'calc'
                ? 'bg-white text-indigo-700 shadow-xs dark:bg-slate-800 dark:text-indigo-300'
                : 'text-slate-600 dark:text-slate-400'
            }`}
          >
            Scientific Keypad
          </button>
          <button
            type="button"
            onClick={() => setTab('symbolic')}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium cursor-pointer ${
              tab === 'symbolic'
                ? 'bg-white text-indigo-700 shadow-xs dark:bg-slate-800 dark:text-indigo-300'
                : 'text-slate-600 dark:text-slate-400'
            }`}
          >
            Symbolic Solver & Matrices
          </button>
        </div>
      </div>

      {tab === 'calc' ? (
        <Calculator />
      ) : (
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-300">
                Operation
              </label>
              <select
                value={operation}
                onChange={(e) => {
                  setOperation(e.target.value);
                  setError('');
                }}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
              >
                {OPERATIONS.map((op) => (
                  <option key={op.id} value={op.id}>
                    {op.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-300">
                Expression / Equation / Matrix
              </label>
              <input
                type="text"
                value={expr}
                onChange={(e) => setExpr(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') runSymbolic();
                }}
                placeholder={activeOp.placeholder}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>

          {/* Operation-specific options */}
          <div className="flex flex-wrap items-end gap-3">
            {['solve', 'differentiate', 'integrate', 'limit'].includes(operation) && (
              <div>
                <label className="mb-1 block text-[11px] font-medium text-slate-500">
                  Variable
                </label>
                <input
                  type="text"
                  value={variable}
                  onChange={(e) => setVariable(e.target.value)}
                  className="w-20 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs dark:border-slate-800 dark:bg-slate-950 dark:text-white"
                />
              </div>
            )}

            {operation === 'differentiate' && (
              <div>
                <label className="mb-1 block text-[11px] font-medium text-slate-500">
                  Order
                </label>
                <input
                  type="number"
                  min={1}
                  max={6}
                  value={order}
                  onChange={(e) => setOrder(e.target.value)}
                  className="w-20 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs dark:border-slate-800 dark:bg-slate-950 dark:text-white"
                />
              </div>
            )}

            {operation === 'integrate' && (
              <>
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-500">
                    Lower limit (optional)
                  </label>
                  <input
                    type="text"
                    value={lowerLimit}
                    onChange={(e) => setLowerLimit(e.target.value)}
                    placeholder="e.g. 0"
                    className="w-28 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs dark:border-slate-800 dark:bg-slate-950 dark:text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-500">
                    Upper limit (optional)
                  </label>
                  <input
                    type="text"
                    value={upperLimit}
                    onChange={(e) => setUpperLimit(e.target.value)}
                    placeholder="e.g. pi"
                    className="w-28 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs dark:border-slate-800 dark:bg-slate-950 dark:text-white"
                  />
                </div>
              </>
            )}

            {operation === 'limit' && (
              <div>
                <label className="mb-1 block text-[11px] font-medium text-slate-500">
                  Approaches point
                </label>
                <input
                  type="text"
                  value={point}
                  onChange={(e) => setPoint(e.target.value)}
                  placeholder="0 or oo"
                  className="w-28 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs dark:border-slate-800 dark:bg-slate-950 dark:text-white"
                />
              </div>
            )}

            <button
              type="button"
              disabled={loading}
              onClick={runSymbolic}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
            >
              <Sigma className="h-3.5 w-3.5" />
              {loading ? 'Computing...' : 'Compute & Verify'}
            </button>
          </div>

          {error && <ErrorMessage message={error} />}

          {result && (
            <div className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                  {result.topic}
                </span>
                <VerificationBadge verification={result.verification} />
              </div>

              <FinalAnswerCard
                answer={result.latex ? `$${result.latex}$` : result.answer}
                verified={Boolean(result.verification?.verified)}
              />

              {result.numeric_approximation && (
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  Decimal approximation: <span className="font-mono font-medium">{result.numeric_approximation}</span>
                </div>
              )}

              <SolutionSteps steps={result.steps} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
