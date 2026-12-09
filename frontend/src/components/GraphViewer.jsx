import { useEffect, useRef, useState } from 'react';
import Plotly from 'plotly.js-dist-min';
import { LineChart, Plus, RotateCcw, Trash2 } from 'lucide-react';
import { extractApiError, generateGraph } from '../services/api';
import ErrorMessage from './ErrorMessage';

const COLORS = ['#4F46E5', '#10B981', '#F59E0B', '#EC4899', '#06B6D4', '#8B5CF6'];

const PRESETS = [
  { label: 'y = x²', exprs: ['y = x^2'] },
  { label: 'sin(x) & cos(x)', exprs: ['sin(x)', 'cos(x)'] },
  { label: '1/x (Asymptote)', exprs: ['1/x'] },
  { label: 'exp(-x²)', exprs: ['exp(-x^2)'] },
  { label: 'x³ - 3x', exprs: ['x^3 - 3*x', '3*x^2 - 3'] },
];

export default function GraphViewer({ initialExpression = '', theme = 'light' }) {
  const [equations, setEquations] = useState(() =>
    initialExpression ? [initialExpression] : ['y = x^2']
  );
  const [xMin, setXMin] = useState('-10');
  const [xMax, setXMax] = useState('10');
  const [traces, setTraces] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [traceErrors, setTraceErrors] = useState([]);
  const plotRef = useRef(null);

  const runPlot = async (eqsToPlot = equations, minVal = xMin, maxVal = xMax) => {
    const validInputs = eqsToPlot.map((e) => e.trim()).filter(Boolean);
    if (validInputs.length === 0) {
      setError('Please enter at least one equation to plot.');
      return;
    }
    const minN = Number(minVal);
    const maxN = Number(maxVal);
    if (!Number.isFinite(minN) || !Number.isFinite(maxN) || maxN <= minN) {
      setError('Domain max (xₘₐₓ) must be greater than domain min (xₘᵢₙ).');
      return;
    }

    setLoading(true);
    setError('');
    setTraceErrors([]);
    try {
      const data = await generateGraph({
        expressions: validInputs,
        xMin: minN,
        xMax: maxN,
        numPoints: 450,
      });
      const validTraces = data.traces.filter((t) => t.valid);
      const invalidTraces = data.traces.filter((t) => !t.valid);
      setTraces(validTraces);
      setTraceErrors(invalidTraces.map((t) => t.error || `Unable to plot ${t.expression}`));
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialExpression) {
      setEquations([initialExpression]);
      runPlot([initialExpression], xMin, xMax);
    } else {
      runPlot(['y = x^2'], '-10', '10');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialExpression]);

  useEffect(() => {
    const el = plotRef.current;
    if (!el) return;

    const isDark = theme === 'dark';
    const plotlyTraces = traces.map((t, idx) => ({
      x: t.x,
      y: t.y,
      type: 'scatter',
      mode: 'lines',
      name: t.label,
      connectgaps: false,
      line: {
        color: COLORS[idx % COLORS.length],
        width: 2.5,
      },
      hovertemplate: `${t.label}<br>x = %{x:.4f}<br>y = %{y:.4f}<extra></extra>`,
    }));

    const layout = {
      autosize: true,
      paper_bgcolor: 'transparent',
      plot_bgcolor: isDark ? '#0f172a' : '#ffffff',
      font: {
        color: isDark ? '#e2e8f0' : '#334155',
        family: 'Inter, system-ui, sans-serif',
      },
      margin: { l: 50, r: 24, t: 24, b: 44 },
      xaxis: {
        title: 'x',
        gridcolor: isDark ? '#1e293b' : '#e2e8f0',
        zerolinecolor: isDark ? '#475569' : '#94a3b8',
        zerolinewidth: 1.5,
      },
      yaxis: {
        title: 'y',
        gridcolor: isDark ? '#1e293b' : '#e2e8f0',
        zerolinecolor: isDark ? '#475569' : '#94a3b8',
        zerolinewidth: 1.5,
      },
      legend: {
        orientation: 'h',
        y: -0.18,
      },
      hovermode: 'closest',
    };

    Plotly.react(el, plotlyTraces, layout, {
      responsive: true,
      displaylogo: false,
      modeBarButtonsToRemove: ['lasso2d', 'select2d'],
    });
  }, [traces, theme]);

  const handleClear = () => {
    setEquations(['']);
    setTraces([]);
    setTraceErrors([]);
    setError('');
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Controls panel */}
      <div className="lg:col-span-4 space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2">
            <LineChart className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            Functions
          </h2>
          {equations.length < 6 && (
            <button
              type="button"
              onClick={() => setEquations((prev) => [...prev, ''])}
              className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100 dark:bg-indigo-950/60 dark:text-indigo-300 cursor-pointer"
            >
              <Plus className="h-3.5 w-3.5" />
              Add curve
            </button>
          )}
        </div>

        <div className="space-y-2">
          {equations.map((eq, idx) => (
            <div key={idx} className="flex items-center gap-2">
              <span
                className="h-3 w-3 shrink-0 rounded-full"
                style={{ backgroundColor: COLORS[idx % COLORS.length] }}
              />
              <input
                type="text"
                value={eq}
                onChange={(e) => {
                  const val = e.target.value;
                  setEquations((prev) => prev.map((item, i) => (i === idx ? val : item)));
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') runPlot();
                }}
                placeholder="e.g. y = x^2 or sin(x)"
                className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 focus:border-indigo-400 focus:bg-white focus:outline-none dark:border-slate-800 dark:bg-slate-950 dark:text-white"
              />
              {equations.length > 1 && (
                <button
                  type="button"
                  onClick={() => setEquations((prev) => prev.filter((_, i) => i !== idx))}
                  aria-label="Remove curve"
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950 cursor-pointer"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
            </div>
          ))}
        </div>

        {/* Domain */}
        <div className="grid grid-cols-2 gap-3 pt-1">
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-500 dark:text-slate-400">
              Domain xₘᵢₙ
            </label>
            <input
              type="number"
              value={xMin}
              onChange={(e) => setXMin(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-900 focus:border-indigo-400 focus:outline-none dark:border-slate-800 dark:bg-slate-950 dark:text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-500 dark:text-slate-400">
              Domain xₘₐₓ
            </label>
            <input
              type="number"
              value={xMax}
              onChange={(e) => setXMax(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-900 focus:border-indigo-400 focus:outline-none dark:border-slate-800 dark:bg-slate-950 dark:text-white"
            />
          </div>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            disabled={loading}
            onClick={() => runPlot()}
            className="flex-1 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-xs hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
          >
            {loading ? 'Plotting...' : 'Plot Graph'}
          </button>
          <button
            type="button"
            onClick={handleClear}
            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800 cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Clear
          </button>
        </div>

        {error && <ErrorMessage message={error} />}
        {traceErrors.map((msg, i) => (
          <ErrorMessage key={i} message={msg} />
        ))}

        {/* Presets */}
        <div className="border-t border-slate-200 pt-3 dark:border-slate-800">
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Quick Examples
          </div>
          <div className="flex flex-wrap gap-1.5">
            {PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                onClick={() => {
                  setEquations(p.exprs);
                  runPlot(p.exprs, xMin, xMax);
                }}
                className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-700 hover:border-indigo-300 hover:bg-indigo-50 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300 cursor-pointer"
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Plotly canvas */}
      <div className="lg:col-span-8 flex flex-col rounded-2xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900 min-h-[440px]">
        <div className="mb-2 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <span>Interactive Plot (drag to pan, scroll/box to zoom, hover for coordinates)</span>
        </div>
        <div ref={plotRef} className="w-full flex-1 min-h-[390px]" />
      </div>
    </div>
  );
}
