import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Eye,
  GraduationCap,
  HelpCircle,
  Lightbulb,
  RefreshCw,
  XCircle,
} from 'lucide-react';
import ErrorMessage from '../components/ErrorMessage';
import FinalAnswerCard from '../components/FinalAnswerCard';
import LoadingIndicator from '../components/LoadingIndicator';
import MathRenderer from '../components/MathRenderer';
import SolutionSteps from '../components/SolutionSteps';
import VerificationBadge from '../components/VerificationBadge';
import { checkPracticeAnswer, extractApiError, generatePractice } from '../services/api';

const TOPICS = [
  'Algebra',
  'Arithmetic',
  'Geometry',
  'Trigonometry',
  'Calculus',
  'Statistics & Probability',
  'Linear Algebra',
  'Logical Reasoning',
  'Analytical Reasoning',
  'Verbal Reasoning',
  'Numerical Reasoning',
  'Non-verbal Reasoning',
  'Quantitative Aptitude',
  'Critical Thinking',
  'Brain Teasers',
];

const DIFFICULTIES = [
  { id: 'beginner', label: 'Beginner' },
  { id: 'intermediate', label: 'Intermediate' },
  { id: 'advanced', label: 'Advanced' },
];

const QUESTION_TYPES = [
  { id: 'multiple_choice', label: 'Multiple Choice' },
  { id: 'short_answer', label: 'Short Answer / Numerical' },
  { id: 'sequence', label: 'Sequence' },
  { id: 'true_false', label: 'True or False' },
  { id: 'puzzle', label: 'Puzzle' },
  { id: 'analytical', label: 'Analytical Problem' },
];

const STATS_KEY = 'mathgenius_practice_stats_v1';

export default function PracticePage({ initialTopic = '' }) {
  const [topic, setTopic] = useState(initialTopic || 'Algebra');
  const [difficulty, setDifficulty] = useState('intermediate');
  const [questionType, setQuestionType] = useState('multiple_choice');

  const [questionData, setQuestionData] = useState(null);
  const [userAnswer, setUserAnswer] = useState('');
  const [checkResult, setCheckResult] = useState(null);
  const [showHint, setShowHint] = useState(false);
  const [revealed, setRevealed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState('');

  const [stats, setStats] = useState(() => {
    try {
      const saved = localStorage.getItem(STATS_KEY);
      return saved ? JSON.parse(saved) : { attempted: 0, correct: 0 };
    } catch {
      return { attempted: 0, correct: 0 };
    }
  });

  useEffect(() => {
    if (initialTopic) setTopic(initialTopic);
  }, [initialTopic]);

  useEffect(() => {
    try {
      localStorage.setItem(STATS_KEY, JSON.stringify(stats));
    } catch {
      // ignore storage errors
    }
  }, [stats]);

  const fetchQuestion = async () => {
    setLoading(true);
    setError('');
    setCheckResult(null);
    setUserAnswer('');
    setShowHint(false);
    setRevealed(false);
    try {
      const data = await generatePractice({ topic, difficulty, questionType });
      setQuestionData(data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleCheck = async () => {
    if (!questionData || !userAnswer.trim()) return;
    setChecking(true);
    setError('');
    try {
      const res = await checkPracticeAnswer({
        question: questionData.question,
        correctAnswer: questionData.correct_answer,
        userAnswer: userAnswer.trim(),
        topic: questionData.topic,
        questionType: questionData.question_type,
      });
      setCheckResult(res);
      setRevealed(true);
      setStats((prev) => ({
        attempted: prev.attempted + 1,
        correct: prev.correct + (res.is_correct ? 1 : 0),
      }));
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <GraduationCap className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            Practice Mode (Mathematics & Reasoning)
          </h1>
          <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">
            Attempt questions, unlock hints, verify answers, and study step-by-step explanations.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200">
          Attempted: <strong>{stats.attempted}</strong> · Correct:{' '}
          <strong className="text-emerald-600 dark:text-emerald-400">{stats.correct}</strong>
        </div>
      </div>

      {/* Controls */}
      <div className="grid grid-cols-1 gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-4 dark:border-slate-800 dark:bg-slate-900">
        <div>
          <label className="mb-1 block text-[11px] font-medium text-slate-500">Topic / Category</label>
          <select
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
          >
            {TOPICS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-[11px] font-medium text-slate-500">Difficulty</label>
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
          >
            {DIFFICULTIES.map((d) => (
              <option key={d.id} value={d.id}>
                {d.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-[11px] font-medium text-slate-500">Question Type</label>
          <select
            value={questionType}
            onChange={(e) => setQuestionType(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
          >
            {QUESTION_TYPES.map((qt) => (
              <option key={qt.id} value={qt.id}>
                {qt.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-end">
          <button
            type="button"
            disabled={loading}
            onClick={fetchQuestion}
            className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            {questionData ? 'New Question' : 'Generate Question'}
          </button>
        </div>
      </div>

      {loading && <LoadingIndicator label="Generating practice question..." />}
      {error && <ErrorMessage message={error} />}

      {!loading && !questionData && !error && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white/60 p-10 text-center dark:border-slate-800 dark:bg-slate-900/40">
          <HelpCircle className="mx-auto h-8 w-8 text-indigo-500" />
          <p className="mt-2 text-sm font-medium text-slate-700 dark:text-slate-200">
            Choose a topic, difficulty, and format above, then click <strong>Generate Question</strong>.
          </p>
        </div>
      )}

      {questionData && !loading && (
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                {questionData.topic}
              </span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium capitalize text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                {questionData.difficulty}
              </span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-500 dark:bg-slate-800 dark:text-slate-400">
                Source: {questionData.source === 'ai' ? 'Gemini AI' : 'SymPy Generator'}
              </span>
            </div>
            <VerificationBadge verification={questionData.verification} />
          </div>

          {questionData.ai_notice && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
              {questionData.ai_notice}
            </div>
          )}

          <div className="rounded-xl bg-slate-50 p-4 text-base text-slate-900 dark:bg-slate-950 dark:text-slate-100">
            <MathRenderer content={questionData.question} />
          </div>

          {/* Options or Text Input */}
          {questionData.options && questionData.options.length > 0 ? (
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {questionData.options.map((opt, idx) => {
                const selected = userAnswer === opt;
                return (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setUserAnswer(opt)}
                    className={`rounded-xl border p-3 text-left text-sm transition-colors cursor-pointer ${
                      selected
                        ? 'border-indigo-500 bg-indigo-50 font-medium text-indigo-900 dark:border-indigo-500 dark:bg-indigo-950/50 dark:text-indigo-100'
                        : 'border-slate-200 bg-white hover:border-indigo-300 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200'
                    }`}
                  >
                    <MathRenderer content={opt} />
                  </button>
                );
              })}
            </div>
          ) : (
            <input
              type="text"
              value={userAnswer}
              onChange={(e) => setUserAnswer(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleCheck();
              }}
              placeholder="Type your answer here (e.g. x = 5 or 42)..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-400 focus:bg-white focus:outline-none dark:border-slate-800 dark:bg-slate-950 dark:text-white"
            />
          )}

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={!userAnswer.trim() || checking}
              onClick={handleCheck}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
            >
              {checking ? 'Checking...' : 'Check Answer'}
            </button>

            {questionData.hint && (
              <button
                type="button"
                onClick={() => setShowHint((h) => !h)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 cursor-pointer"
              >
                <Lightbulb className="h-3.5 w-3.5 text-amber-500" />
                {showHint ? 'Hide Hint' : 'Show Hint'}
              </button>
            )}

            <button
              type="button"
              onClick={() => setRevealed((r) => !r)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 cursor-pointer"
            >
              <Eye className="h-3.5 w-3.5" />
              {revealed ? 'Hide Solution' : 'Reveal Answer & Explanation'}
            </button>
          </div>

          {showHint && questionData.hint && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-sm text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
              <MathRenderer content={questionData.hint} />
            </div>
          )}

          {checkResult && (
            <div
              className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-sm ${
                checkResult.is_correct
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200'
                  : 'border-rose-200 bg-rose-50 text-rose-900 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200'
              }`}
            >
              {checkResult.is_correct ? (
                <CheckCircle2 className="mt-0.5 h-4.5 w-4.5 shrink-0 text-emerald-600" />
              ) : (
                <XCircle className="mt-0.5 h-4.5 w-4.5 shrink-0 text-rose-600" />
              )}
              <div>
                <div className="font-semibold">{checkResult.verdict}</div>
                <p className="text-xs mt-0.5">{checkResult.feedback}</p>
              </div>
            </div>
          )}

          {revealed && (
            <div className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
              <FinalAnswerCard
                answer={questionData.correct_answer}
                verified={Boolean(questionData.verification?.verified)}
              />
              {questionData.explanation && (
                <div className="text-sm text-slate-700 dark:text-slate-200">
                  <MathRenderer content={questionData.explanation} />
                </div>
              )}
              <SolutionSteps steps={questionData.steps} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
