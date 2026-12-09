import {
  AlertTriangle,
  Bot,
  Info,
  Lightbulb,
  RotateCcw,
  Sparkles,
  User,
} from 'lucide-react';
import CopyButton from './CopyButton';
import ErrorMessage from './ErrorMessage';
import FinalAnswerCard from './FinalAnswerCard';
import FormulaCard from './FormulaCard';
import MathRenderer from './MathRenderer';
import SolutionSteps from './SolutionSteps';
import VerificationBadge from './VerificationBadge';

export function UserMessage({ message }) {
  return (
    <div className="flex justify-end gap-3">
      <div className="max-w-[85%] sm:max-w-[75%] space-y-2 rounded-2xl rounded-tr-sm bg-indigo-600 px-4 py-3 text-sm text-white shadow-xs">
        {message.imageUrl && (
          <img
            src={message.imageUrl}
            alt="Uploaded question"
            className="max-h-56 rounded-xl border border-indigo-400/40 object-contain bg-white/10"
          />
        )}
        {message.content && <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>}
      </div>
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
        <User className="h-4 w-4" />
      </div>
    </div>
  );
}

export function AIMessage({
  message,
  onFollowUpClick,
  onRetry,
  onOpenSettings,
}) {
  if (message.error) {
    return (
      <div className="flex items-start gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
          <Bot className="h-4 w-4" />
        </div>
        <div className="flex-1 max-w-3xl">
          <ErrorMessage
            message={message.error}
            onRetry={onRetry ? () => onRetry(message) : undefined}
            onOpenSettings={onOpenSettings}
          />
        </div>
      </div>
    );
  }

  const data = message.data || {};
  const verified = Boolean(data.verification?.verified);
  const latexAnswer = data.math_computed?.latex || '';

  return (
    <div className="flex items-start gap-3">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-white shadow-xs">
        <Bot className="h-4 w-4" />
      </div>

      <div className="min-w-0 flex-1 max-w-3xl space-y-3 rounded-2xl rounded-tl-sm border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        {/* Header badges & actions */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            {data.category && (
              <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                {data.category}
              </span>
            )}
            {data.topic && data.topic !== data.category && (
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                {data.topic}
              </span>
            )}
            <VerificationBadge verification={data.verification} />
          </div>

          <div className="flex items-center gap-1">
            {data.answer && <CopyButton text={data.answer} label="Copy answer" />}
            {latexAnswer && <CopyButton text={latexAnswer} label="Copy LaTeX" />}
            {onRetry && (
              <button
                type="button"
                onClick={() => onRetry(message)}
                title="Retry response"
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-slate-500 hover:bg-slate-100 hover:text-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-200 cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>Retry</span>
              </button>
            )}
          </div>
        </div>

        {/* AI configuration / fallback notice */}
        {data.ai_notice && (
          <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>{data.ai_notice}</span>
          </div>
        )}

        {/* Handwriting / image uncertainty notice */}
        {data.is_uncertain && (
          <div className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
            <div>
              <strong className="font-semibold">Interpretation Uncertain: </strong>
              {data.uncertainty_note || 'Parts of the image were unclear. Please verify the extracted question below and correct if needed.'}
            </div>
          </div>
        )}

        {/* Extracted image question */}
        {data.extracted_question && (
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-950">
            <div className="mb-1 font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Extracted Question
            </div>
            <div className="text-sm text-slate-800 dark:text-slate-200">
              <MathRenderer content={data.extracted_question} />
            </div>
            {Array.isArray(data.detected_options) && data.detected_options.length > 0 && (
              <ul className="mt-2 space-y-1 text-slate-600 dark:text-slate-300">
                {data.detected_options.map((opt, idx) => (
                  <li key={idx}>• {opt}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {/* Main explanation */}
        {data.explanation && (
          <div className="text-sm text-slate-700 dark:text-slate-200">
            <MathRenderer content={data.explanation} />
          </div>
        )}

        {/* Formula card */}
        <FormulaCard formula={data.formula} />

        {/* Step-by-step solution */}
        <SolutionSteps steps={data.steps} />

        {/* Final Answer */}
        <FinalAnswerCard answer={data.answer} verified={verified} />

        {/* Learning tip & practice prompt (Learning mode) */}
        {(data.learning_tip || data.practice_prompt) && (
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            {data.learning_tip && (
              <div className="rounded-xl border border-sky-200/70 bg-sky-50/50 p-3 text-xs text-sky-900 dark:border-sky-900/50 dark:bg-sky-950/30 dark:text-sky-200">
                <div className="mb-1 flex items-center gap-1.5 font-semibold">
                  <Lightbulb className="h-3.5 w-3.5 text-sky-600 dark:text-sky-400" />
                  Learning Tip
                </div>
                <MathRenderer content={data.learning_tip} />
              </div>
            )}
            {data.practice_prompt && (
              <button
                type="button"
                onClick={() => onFollowUpClick?.(data.practice_prompt)}
                className="rounded-xl border border-indigo-200/70 bg-indigo-50/40 p-3 text-left text-xs text-indigo-900 transition-colors hover:bg-indigo-50 dark:border-indigo-900/50 dark:bg-indigo-950/20 dark:text-indigo-200 dark:hover:bg-indigo-950/40 cursor-pointer"
              >
                <div className="mb-1 flex items-center gap-1.5 font-semibold">
                  <Sparkles className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                  Try Similar Problem →
                </div>
                <MathRenderer content={data.practice_prompt} />
              </button>
            )}
          </div>
        )}

        {/* Follow-up suggestions */}
        {Array.isArray(data.follow_up_suggestions) && data.follow_up_suggestions.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-1">
            {data.follow_up_suggestions.map((suggestion, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => onFollowUpClick?.(suggestion)}
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-700 transition-colors hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:border-indigo-700 dark:hover:text-indigo-300 cursor-pointer"
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function ChatMessage(props) {
  const { message } = props;
  if (message.role === 'user') {
    return <UserMessage message={message} />;
  }
  return <AIMessage {...props} />;
}
