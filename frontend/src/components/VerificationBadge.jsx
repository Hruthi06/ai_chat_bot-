import { CheckCircle2, Info } from 'lucide-react';

export default function VerificationBadge({ verification }) {
  if (!verification) return null;

  const isVerified = Boolean(verification.verified);
  const label = verification.status || (isVerified ? 'Verified computationally' : 'Verification unavailable');

  return (
    <span
      title={verification.details || label}
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium border ${
        isVerified
          ? 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-800/60 dark:bg-emerald-950/50 dark:text-emerald-300'
          : 'border-slate-200 bg-slate-100 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400'
      }`}
    >
      {isVerified ? (
        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
      ) : (
        <Info className="h-3.5 w-3.5 text-slate-400" />
      )}
      <span>{label}</span>
    </span>
  );
}
