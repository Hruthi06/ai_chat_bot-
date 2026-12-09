import { LineChart } from 'lucide-react';
import GraphViewer from '../components/GraphViewer';

export default function GraphPage({ initialExpression = '', theme = 'light' }) {
  return (
    <div className="mx-auto max-w-6xl space-y-5 p-4 sm:p-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <LineChart className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
          Interactive Mathematical Graphing
        </h1>
        <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">
          Plot polynomials, trigonometric, exponential, logarithmic, and rational functions with safe SymPy parsing.
        </p>
      </div>
      <GraphViewer initialExpression={initialExpression} theme={theme} />
    </div>
  );
}
