import { useRef } from 'react';
import { ImagePlus } from 'lucide-react';

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_SIZE_BYTES = 5 * 1024 * 1024;

export default function ImageUpload({ onSelectImage, onError, disabled = false, label = '' }) {
  const inputRef = useRef(null);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    if (!ALLOWED_TYPES.includes(file.type)) {
      onError?.('Unsupported image format. Please select a JPEG, PNG, or WebP file.');
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      onError?.('Image size exceeds the 5 MB limit. Please upload a smaller image.');
      return;
    }

    const previewUrl = URL.createObjectURL(file);
    onSelectImage?.({ file, previewUrl, fileName: file.name });
  };

  return (
    <>
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={handleFileChange}
        className="hidden"
        disabled={disabled}
      />
      <button
        type="button"
        disabled={disabled}
        onClick={() => inputRef.current?.click()}
        title="Upload math or reasoning question image (JPEG, PNG, WebP)"
        aria-label="Upload image"
        className="inline-flex items-center gap-1.5 rounded-xl p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-indigo-600 disabled:opacity-50 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-indigo-400 cursor-pointer"
      >
        <ImagePlus className="h-5 w-5" />
        {label && <span className="text-xs font-medium">{label}</span>}
      </button>
    </>
  );
}
