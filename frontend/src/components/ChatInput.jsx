import { useRef, useState } from 'react';
import { Eraser, SendHorizontal } from 'lucide-react';
import ImagePreview from './ImagePreview';
import ImageUpload from './ImageUpload';

export default function ChatInput({
  onSend,
  isLoading = false,
}) {
  const [text, setText] = useState('');
  const [imageData, setImageData] = useState(null);
  const [localError, setLocalError] = useState('');
  const textareaRef = useRef(null);

  const handleTextChange = (e) => {
    setText(e.target.value);
    if (localError) setLocalError('');
    const el = textareaRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = `${Math.min(el.scrollHeight, 180)}px`;
    }
  };

  const clearInput = () => {
    setText('');
    setLocalError('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const removeImage = () => {
    if (imageData?.previewUrl) {
      URL.revokeObjectURL(imageData.previewUrl);
    }
    setImageData(null);
  };

  const handleSubmit = () => {
    if (isLoading) return;
    const trimmed = text.trim();
    if (!trimmed && !imageData) {
      setLocalError('Please enter a question or attach an image.');
      return;
    }

    onSend?.({
      text: trimmed,
      image: imageData,
    });

    setText('');
    setLocalError('');
    setImageData(null);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="border-t border-slate-200 bg-white/90 px-3 py-3 backdrop-blur-sm sm:px-6 dark:border-slate-800 dark:bg-slate-950/90">
      <div className="mx-auto max-w-3xl space-y-2">
        {localError && (
          <div className="text-xs font-medium text-rose-600 dark:text-rose-400">
            {localError}
          </div>
        )}

        {imageData && (
          <div>
            <ImagePreview
              previewUrl={imageData.previewUrl}
              fileName={imageData.fileName}
              onRemove={removeImage}
            />
          </div>
        )}

        <div className="flex items-end gap-2 rounded-2xl border border-slate-200 bg-slate-50/70 p-2 shadow-xs focus-within:border-indigo-400 focus-within:bg-white focus-within:ring-2 focus-within:ring-indigo-500/15 dark:border-slate-800 dark:bg-slate-900 dark:focus-within:border-indigo-600 dark:focus-within:bg-slate-900">
          <ImageUpload
            disabled={isLoading}
            onSelectImage={(img) => {
              if (imageData?.previewUrl) URL.revokeObjectURL(imageData.previewUrl);
              setImageData(img);
              setLocalError('');
            }}
            onError={(msg) => setLocalError(msg)}
          />

          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={handleTextChange}
            onKeyDown={handleKeyDown}
            disabled={isLoading}
            placeholder={
              imageData
                ? 'Add optional instructions about this image (or press Enter to solve)...'
                : 'Ask a math question or say hello... (Enter to send, Shift+Enter for newline)'
            }
            className="max-h-[180px] min-h-[38px] flex-1 resize-none bg-transparent py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none dark:text-slate-100 dark:placeholder:text-slate-500"
          />

          {text && (
            <button
              type="button"
              onClick={clearInput}
              disabled={isLoading}
              title="Clear input"
              aria-label="Clear input"
              className="rounded-xl p-2 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200 cursor-pointer"
            >
              <Eraser className="h-4 w-4" />
            </button>
          )}

          <button
            type="button"
            onClick={handleSubmit}
            disabled={isLoading || (!text.trim() && !imageData)}
            title="Send message"
            aria-label="Send message"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-xs transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300 dark:disabled:bg-slate-700 cursor-pointer"
          >
            <SendHorizontal className="h-4.5 w-4.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
