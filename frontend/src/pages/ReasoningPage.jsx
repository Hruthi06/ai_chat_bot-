import { useState } from 'react';
import {
  Binary,
  BookOpen,
  Brain,
  CheckCircle2,
  Eye,
  HelpCircle,
  Hash,
  Lightbulb,
  Percent,
  Plus,
  Puzzle,
  Scale,
  Sparkles,
  Table2,
  Trash2,
  XCircle,
} from 'lucide-react';
import ErrorMessage from '../components/ErrorMessage';
import FinalAnswerCard from '../components/FinalAnswerCard';
import ImagePreview from '../components/ImagePreview';
import ImageUpload from '../components/ImageUpload';
import LoadingIndicator from '../components/LoadingIndicator';
import MathRenderer from '../components/MathRenderer';
import SolutionSteps from '../components/SolutionSteps';
import VerificationBadge from '../components/VerificationBadge';
import {
  analyzeSequence,
  analyzeTruthTable,
  extractApiError,
  generatePractice,
  getReasoningHint,
  solveReasoning,
  uploadImageQuestion,
} from '../services/api';

const CATEGORIES = [
  {
    id: 'Logical Reasoning',
    icon: Binary,
    desc: 'Deduction, syllogisms, truth tables, conditionals',
    sample: 'If it rains, the ground is wet. The ground is not wet. Can we conclude it did not rain?',
  },
  {
    id: 'Analytical Reasoning',
    icon: Table2,
    desc: 'Seating, ordering, ranking, scheduling constraints',
    sample: 'A is taller than B. B is taller than C. D is shorter than C. Who is the tallest?',
  },
  {
    id: 'Verbal Reasoning',
    icon: BookOpen,
    desc: 'Analogies, coding-decoding, odd-one-out, letter series',
    sample: 'If CAT is coded as DBU, how is DOG coded in the same pattern?',
  },
  {
    id: 'Numerical Reasoning',
    icon: Hash,
    desc: 'Number series, missing terms, mixed sequences',
    sample: 'Find the next number in the series: 2, 6, 12, 20, 30, ?',
  },
  {
    id: 'Quantitative Aptitude',
    icon: Percent,
    desc: 'Time & work, speed-distance, profit/loss, ratios',
    sample: 'A train travels 180 km in 3 hours. What is its speed in m/s?',
  },
  {
    id: 'Brain Teasers',
    icon: Puzzle,
    desc: 'Riddles, river crossing, truth-tellers, clock & coin puzzles',
    sample: 'A clock shows 3:15. What is the acute angle between the hour and minute hands?',
  },
  {
    id: 'Critical Thinking',
    icon: Scale,
    desc: 'Assumptions, fallacies, argument strength, inference',
    sample: 'All high-performing teams communicate daily. Team X communicates daily. Therefore Team X is high-performing. Identify any logical flaw.',
  },
  {
    id: 'Visual Reasoning',
    icon: Eye,
    desc: 'Upload diagrams, shapes, rotations, figure sequences',
    sample: 'Describe or upload a visual pattern/figure sequence to analyze rotation, reflection, or symmetry.',
  },
];

export default function ReasoningPage({
  learningMode = 'learning',
  onOpenPracticeWithTopic,
  onOpenSettings,
}) {
  const [activeTab, setActiveTab] = useState('solver'); // solver | truth_table | sequence
  const [selectedCategory, setSelectedCategory] = useState('Logical Reasoning');
  const [difficulty, setDifficulty] = useState('intermediate');
  const [question, setQuestion] = useState('');
  const [showOptions, setShowOptions] = useState(false);
  const [options, setOptions] = useState(['', '', '', '']);
  const [imageData, setImageData] = useState(null);

  const [hint, setHint] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [hintLoading, setHintLoading] = useState(false);
  const [error, setError] = useState('');

  // Truth Table Lab state
  const [ttExpr, setTtExpr] = useState('P -> Q');
  const [ttCompare, setTtCompare] = useState('~Q -> ~P');
  const [ttPremises, setTtPremises] = useState('');
  const [ttConclusion, setTtConclusion] = useState('');
  const [ttResult, setTtResult] = useState(null);
  const [ttLoading, setTtLoading] = useState(false);
  const [ttError, setTtError] = useState('');

  // Sequence Analyzer state
  const [seqInput, setSeqInput] = useState('2, 6, 12, 20, 30');
  const [seqResult, setSeqResult] = useState(null);
  const [seqLoading, setSeqLoading] = useState(false);
  const [seqError, setSeqError] = useState('');

  const handleSolve = async () => {
    if (!question.trim() && !imageData?.file) {
      setError('Enter a reasoning question or upload an image first.');
      return;
    }
    setLoading(true);
    setError('');
    setResult(null);
    try {
      if (imageData?.file) {
        const imgRes = await uploadImageQuestion({
          file: imageData.file,
          note: question,
          domainHint: `logic_reasoning (${selectedCategory})`,
        });
        setResult({
          question: imgRes.extracted_question,
          category: imgRes.category || selectedCategory,
          relevant_information: imgRes.detected_options || [],
          rules_or_conditions: [],
          steps: imgRes.steps || [],
          option_analysis: [],
          answer: imgRes.answer,
          explanation: imgRes.explanation,
          verification: imgRes.verification,
          ai_notice: imgRes.uncertainty_note || imgRes.ai_notice,
        });
      } else {
        const activeOpts = showOptions ? options.map((o) => o.trim()).filter(Boolean) : [];
        const data = await solveReasoning({
          question: question.trim(),
          category: selectedCategory,
          options: activeOpts,
          difficulty,
          learningMode,
        });
        setResult(data);
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleGetHint = async () => {
    if (!question.trim()) {
      setError('Enter a question first to get a hint.');
      return;
    }
    setHintLoading(true);
    setError('');
    try {
      const activeOpts = showOptions ? options.map((o) => o.trim()).filter(Boolean) : [];
      const data = await getReasoningHint({
        question: question.trim(),
        category: selectedCategory,
        options: activeOpts,
      });
      setHint(data.hint);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setHintLoading(false);
    }
  };

  const handleGenerateSimilar = async () => {
    setLoading(true);
    setError('');
    setHint('');
    setResult(null);
    try {
      const q = await generatePractice({
        topic: selectedCategory,
        difficulty,
        questionType: showOptions ? 'multiple_choice' : 'analytical',
      });
      setQuestion(q.question);
      if (q.options && q.options.length > 0) {
        setShowOptions(true);
        setOptions(q.options);
      }
      if (q.hint) setHint(q.hint);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const runTruthTable = async () => {
    if (!ttExpr.trim()) {
      setTtError('Enter a propositional logic formula.');
      return;
    }
    setTtLoading(true);
    setTtError('');
    try {
      const premises = ttPremises
        .split('\n')
        .map((p) => p.trim())
        .filter(Boolean);
      const data = await analyzeTruthTable({
        expression: ttExpr.trim(),
        compareExpression: ttCompare.trim(),
        premises,
        conclusion: ttConclusion.trim(),
      });
      setTtResult(data);
    } catch (err) {
      setTtError(extractApiError(err));
    } finally {
      setTtLoading(false);
    }
  };

  const runSequence = async () => {
    if (!seqInput.trim()) {
      setSeqError('Enter at least 3 comma-separated numbers.');
      return;
    }
    setSeqLoading(true);
    setSeqError('');
    try {
      const data = await analyzeSequence(seqInput.trim());
      setSeqResult(data);
    } catch (err) {
      setSeqError(extractApiError(err));
    } finally {
      setSeqLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
      {/* Header + Sub-tabs */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Brain className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            Logic & Reasoning Studio
          </h1>
          <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">
            Systematic deduction, puzzle solving, multiple-choice analysis, truth tables, and sequence verification.
          </p>
        </div>

        <div className="inline-flex rounded-xl bg-slate-100 p-1 dark:bg-slate-900">
          {[
            { id: 'solver', label: 'Reasoning Solver' },
            { id: 'truth_table', label: 'Truth Table Lab' },
            { id: 'sequence', label: 'Number Series' },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors cursor-pointer ${
                activeTab === tab.id
                  ? 'bg-white text-indigo-700 shadow-xs dark:bg-slate-800 dark:text-indigo-300'
                  : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {activeTab === 'solver' && (
        <>
          {/* 8 Category Cards */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {CATEGORIES.map((cat) => {
              const Icon = cat.icon;
              const selected = selectedCategory === cat.id;
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => {
                    setSelectedCategory(cat.id);
                    if (!question.trim()) setQuestion(cat.sample);
                  }}
                  className={`rounded-2xl border p-3.5 text-left transition-all cursor-pointer ${
                    selected
                      ? 'border-indigo-500 bg-indigo-50/70 ring-2 ring-indigo-500/15 dark:border-indigo-500 dark:bg-indigo-950/40'
                      : 'border-slate-200 bg-white hover:border-indigo-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-700'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <div
                      className={`flex h-8 w-8 items-center justify-center rounded-lg ${
                        selected
                          ? 'bg-indigo-600 text-white'
                          : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                    </div>
                    <span className="text-xs font-semibold text-slate-900 dark:text-white">
                      {cat.id}
                    </span>
                  </div>
                  <p className="mt-2 text-[11px] leading-snug text-slate-500 dark:text-slate-400">
                    {cat.desc}
                  </p>
                </button>
              );
            })}
          </div>

          {/* Question Builder */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                  {selectedCategory}
                </span>
                <select
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value)}
                  aria-label="Difficulty"
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => setShowOptions((s) => !s)}
                  className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 cursor-pointer"
                >
                  {showOptions ? 'Hide MCQ Options' : '+ Add MCQ Options'}
                </button>
                <button
                  type="button"
                  onClick={() => onOpenPracticeWithTopic?.(selectedCategory)}
                  className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200 cursor-pointer"
                >
                  Open in Practice Mode →
                </button>
              </div>
            </div>

            <textarea
              rows={4}
              value={question}
              onChange={(e) => {
                setQuestion(e.target.value);
                if (error) setError('');
              }}
              placeholder="Paste a logical puzzle, syllogism, seating arrangement, aptitude question, or critical reasoning passage..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none dark:border-slate-800 dark:bg-slate-950 dark:text-white"
            />

            {showOptions && (
              <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 dark:border-slate-800 dark:bg-slate-950/60">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                    Multiple-Choice Options (Analyzed & Eliminated Individually)
                  </span>
                  {options.length < 6 && (
                    <button
                      type="button"
                      onClick={() => setOptions((prev) => [...prev, ''])}
                      className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700 cursor-pointer"
                    >
                      <Plus className="h-3.5 w-3.5" /> Add Option
                    </button>
                  )}
                </div>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {options.map((opt, idx) => (
                    <div key={idx} className="flex items-center gap-2">
                      <span className="w-6 text-xs font-bold text-slate-500">
                        {String.fromCharCode(65 + idx)}.
                      </span>
                      <input
                        type="text"
                        value={opt}
                        onChange={(e) => {
                          const v = e.target.value;
                          setOptions((prev) => prev.map((item, i) => (i === idx ? v : item)));
                        }}
                        placeholder={`Option ${String.fromCharCode(65 + idx)}`}
                        className="flex-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                      />
                      {options.length > 2 && (
                        <button
                          type="button"
                          onClick={() => setOptions((prev) => prev.filter((_, i) => i !== idx))}
                          className="p-1 text-slate-400 hover:text-rose-500 cursor-pointer"
                          aria-label="Remove option"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <ImageUpload
                  label="Upload Question Image"
                  onSelectImage={(img) => {
                    if (imageData?.previewUrl) URL.revokeObjectURL(imageData.previewUrl);
                    setImageData(img);
                  }}
                  onError={(m) => setError(m)}
                />
                {imageData && (
                  <ImagePreview
                    previewUrl={imageData.previewUrl}
                    fileName={imageData.fileName}
                    onRemove={() => {
                      URL.revokeObjectURL(imageData.previewUrl);
                      setImageData(null);
                    }}
                  />
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={hintLoading || loading}
                  onClick={handleGetHint}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 cursor-pointer"
                >
                  <Lightbulb className="h-3.5 w-3.5 text-amber-500" />
                  {hintLoading ? 'Getting Hint...' : 'Hint'}
                </button>

                <button
                  type="button"
                  disabled={loading}
                  onClick={handleGenerateSimilar}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 cursor-pointer"
                >
                  <Sparkles className="h-3.5 w-3.5 text-indigo-500" />
                  Generate Question
                </button>

                <button
                  type="button"
                  disabled={loading}
                  onClick={handleSolve}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-xs hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
                >
                  Solve & Explain
                </button>
              </div>
            </div>
          </div>

          {loading && <LoadingIndicator label="Analyzing constraints & verifying logic..." />}
          {error && <ErrorMessage message={error} onOpenSettings={onOpenSettings} />}

          {hint && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-sm text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200">
              <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider">
                <Lightbulb className="h-4 w-4 text-amber-600" />
                Hint
              </div>
              <MathRenderer content={hint} />
            </div>
          )}

          {result && (
            <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-indigo-50 px-3 py-0.5 text-xs font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                  {result.category}
                </span>
                <VerificationBadge verification={result.verification} />
              </div>

              {result.ai_notice && (
                <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200">
                  {result.ai_notice}
                </div>
              )}

              {(result.relevant_information?.length > 0 || result.rules_or_conditions?.length > 0) && (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {result.relevant_information?.length > 0 && (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
                      <div className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Relevant Information
                      </div>
                      <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-300">
                        {result.relevant_information.map((item, i) => (
                          <li key={i}>• {item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {result.rules_or_conditions?.length > 0 && (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
                      <div className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Rules & Conditions
                      </div>
                      <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-300">
                        {result.rules_or_conditions.map((item, i) => (
                          <li key={i}>• {item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {result.explanation && (
                <div className="text-sm text-slate-700 dark:text-slate-200">
                  <MathRenderer content={result.explanation} />
                </div>
              )}

              <SolutionSteps steps={result.steps} />

              {result.option_analysis?.length > 0 && (
                <div className="space-y-2">
                  <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Option-by-Option Analysis
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {result.option_analysis.map((oa, idx) => (
                      <div
                        key={idx}
                        className={`rounded-xl border p-3 text-xs ${
                          oa.status === 'correct'
                            ? 'border-emerald-200 bg-emerald-50/70 dark:border-emerald-800/60 dark:bg-emerald-950/30'
                            : oa.status === 'incorrect'
                            ? 'border-rose-200 bg-rose-50/50 dark:border-rose-900/50 dark:bg-rose-950/20'
                            : 'border-slate-200 bg-slate-50 dark:border-slate-800 dark:bg-slate-950'
                        }`}
                      >
                        <div className="mb-1 flex items-center gap-1.5 font-semibold">
                          {oa.status === 'correct' ? (
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                          ) : oa.status === 'incorrect' ? (
                            <XCircle className="h-3.5 w-3.5 text-rose-600" />
                          ) : (
                            <HelpCircle className="h-3.5 w-3.5 text-slate-500" />
                          )}
                          <span>{oa.option}</span>
                        </div>
                        <p className="text-slate-600 dark:text-slate-300">{oa.reason}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <FinalAnswerCard
                answer={result.answer}
                verified={Boolean(result.verification?.verified)}
              />
            </div>
          )}
        </>
      )}

      {activeTab === 'truth_table' && (
        <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Propositional Logic & Truth Table Analyzer
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Supports `&` (AND), `|` (OR), `~` (NOT), `^` (XOR), `{'->'}` (IMPLIES), `{'<->'}` (IFF). Powered deterministically by SymPy.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-300">
                Primary Formula
              </label>
              <input
                type="text"
                value={ttExpr}
                onChange={(e) => setTtExpr(e.target.value)}
                placeholder="e.g. P -> Q or (P & Q) -> P"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-300">
                Compare Equivalence With (Optional)
              </label>
              <input
                type="text"
                value={ttCompare}
                onChange={(e) => setTtCompare(e.target.value)}
                placeholder="e.g. ~Q -> ~P"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-300">
                Premises (One per line, optional entailment check)
              </label>
              <textarea
                rows={2}
                value={ttPremises}
                onChange={(e) => setTtPremises(e.target.value)}
                placeholder={'P\nP -> Q'}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-300">
                Conclusion (Optional entailment check)
              </label>
              <input
                type="text"
                value={ttConclusion}
                onChange={(e) => setTtConclusion(e.target.value)}
                placeholder="e.g. Q"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>

          <button
            type="button"
            disabled={ttLoading}
            onClick={runTruthTable}
            className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
          >
            {ttLoading ? 'Evaluating...' : 'Generate Truth Table & Verify'}
          </button>

          {ttError && <ErrorMessage message={ttError} />}

          {ttResult && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                  {ttResult.classification}
                </span>
                {ttResult.equivalent_to_comparison !== null && (
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      ttResult.equivalent_to_comparison
                        ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                        : 'bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300'
                    }`}
                  >
                    {ttResult.equivalent_to_comparison ? 'Logically Equivalent' : 'Not Equivalent'}
                  </span>
                )}
                {ttResult.entailment_valid !== null && (
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      ttResult.entailment_valid
                        ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                        : 'bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300'
                    }`}
                  >
                    {ttResult.entailment_valid ? 'Valid Deductive Entailment' : 'Invalid Argument (Counterexample Exists)'}
                  </span>
                )}
                <VerificationBadge verification={ttResult.verification} />
              </div>

              {ttResult.contrapositive && (
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 text-xs">
                  <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                    <div className="font-semibold text-slate-500">Contrapositive</div>
                    <div className="mt-1 font-mono">{ttResult.contrapositive}</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                    <div className="font-semibold text-slate-500">Converse</div>
                    <div className="mt-1 font-mono">{ttResult.converse}</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                    <div className="font-semibold text-slate-500">Inverse</div>
                    <div className="mt-1 font-mono">{ttResult.inverse}</div>
                  </div>
                </div>
              )}

              <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                    <tr>
                      {ttResult.headers.map((h, i) => (
                        <th key={i} className="px-3 py-2 font-mono font-semibold">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                    {ttResult.rows.map((row, rIdx) => (
                      <tr key={rIdx} className="bg-white dark:bg-slate-900">
                        {row.map((cell, cIdx) => (
                          <td
                            key={cIdx}
                            className={`px-3 py-1.5 font-mono font-medium ${
                              cell
                                ? 'text-emerald-600 dark:text-emerald-400'
                                : 'text-rose-500 dark:text-rose-400'
                            }`}
                          >
                            {cell ? 'T' : 'F'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'sequence' && (
        <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Number Series & Pattern Analyzer
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Validates candidate rules against every term and warns when multiple mathematical continuations fit.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              value={seqInput}
              onChange={(e) => setSeqInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') runSequence();
              }}
              placeholder="e.g. 2, 6, 12, 20, 30"
              className="flex-1 min-w-[220px] rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-white"
            />
            <button
              type="button"
              disabled={seqLoading}
              onClick={runSequence}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
            >
              {seqLoading ? 'Analyzing...' : 'Analyze Sequence'}
            </button>
          </div>

          {seqError && <ErrorMessage message={seqError} />}

          {seqResult && (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <VerificationBadge verification={seqResult.verification} />
                {seqResult.is_ambiguous && (
                  <span className="rounded-full bg-amber-50 px-3 py-0.5 text-xs font-medium text-amber-800 border border-amber-200 dark:bg-amber-950/40 dark:text-amber-200 dark:border-amber-800">
                    Ambiguous: multiple rules predict different continuations
                  </span>
                )}
              </div>

              {seqResult.candidates.length === 0 ? (
                <p className="text-sm text-slate-500">
                  No standard closed-form sequence rule matched all terms. Try the Reasoning Solver with AI for complex/alternating riddles.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {seqResult.candidates.map((cand, i) => (
                    <div
                      key={i}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                          {cand.rule_name}
                        </h3>
                        <span className="rounded-lg bg-emerald-50 px-2.5 py-1 font-mono text-xs font-semibold text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300">
                          Next: {cand.next_terms.join(', ')}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                        {cand.rule_description}
                      </p>
                      {cand.formula && (
                        <div className="mt-1.5 font-mono text-xs text-indigo-600 dark:text-indigo-400">
                          Formula: {cand.formula}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
