import { X } from 'lucide-react';

export default function ImagePreview({ previewUrl, fileName, onRemove }) {
  if (!previewUrl) return null;

  return (
    <div className="relative inline-flex items-center gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-2 pr-8 dark:border-slate-700 dark:bg-slate-800/80">
      <img
        src={previewUrl}
        alt={fileName || 'Uploaded math question'}
        className="h-14 w-14 rounded-lg object-cover border border-slate-200 dark:border-slate-700"
      />
      <div className="min-w-0 max-w-[180px]">
        <p className="truncate text-xs font-medium text-slate-700 dark:text-slate-200">
          {fileName || 'Image attached'}
        </p>
        <p className="text-[11px] text-slate-500 dark:text-slate-400">Ready for vision analysis</p>
      </div>
      <button
        type="button"
        onClick={onRemove}
        title="Remove image"
        aria-label="Remove uploaded image"
        className="absolute right-1.5 top-1.5 rounded-full p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700 dark:hover:bg-slate-700 dark:hover:text-slate-200 cursor-pointer"
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}
