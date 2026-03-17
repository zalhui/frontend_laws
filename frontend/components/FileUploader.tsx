import { ChangeEvent, useRef, useState } from "react";

import { uploadDocument, UploadResponse } from "../lib/api";

interface FileUploaderProps {
  label: string;
  description: string;
  uploaded?: UploadResponse | null;
  onUploaded: (document: UploadResponse) => void;
  disabled?: boolean;
}

export default function FileUploader({
  label,
  description,
  uploaded,
  onUploaded,
  disabled = false
}: FileUploaderProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const openPicker = () => {
    if (!disabled) {
      inputRef.current?.click();
    }
  };

  const handleFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }

    setError(null);
    setIsUploading(true);
    try {
      const response = await uploadDocument(file);
      onUploaded(response);
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "Не удалось загрузить файл.");
    } finally {
      setIsUploading(false);
      event.target.value = "";
    }
  };

  return (
    <div className="relative overflow-hidden rounded-[28px] border border-white/70 bg-[rgba(255,250,241,0.82)] p-6 shadow-soft backdrop-blur">
      <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-[#0f766e] via-[#e3a008] to-[#b42318]" />
      <p className="font-display text-2xl text-[#1c2c24]">{label}</p>
      <p className="mt-2 max-w-sm text-sm leading-6 text-[#475248]">{description}</p>

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx"
        className="hidden"
        onChange={handleFileChange}
        disabled={disabled || isUploading}
      />

      <button
        type="button"
        onClick={openPicker}
        disabled={disabled || isUploading}
        className="mt-6 inline-flex w-full items-center justify-center rounded-2xl bg-[#143d34] px-4 py-3 text-sm font-semibold text-[#fcfaf5] transition hover:bg-[#0f3028] disabled:cursor-not-allowed disabled:bg-[#7b8b84]"
      >
        {isUploading ? "Загрузка..." : "Выбрать PDF или DOCX"}
      </button>

      <div className="mt-5 rounded-2xl border border-[#d8ddcf] bg-white/70 p-4">
        <p className="text-xs uppercase tracking-[0.24em] text-[#758275]">Статус</p>
        <p className="mt-2 text-sm font-medium text-[#1f2f26]">
          {uploaded ? `${uploaded.filename} (${uploaded.document_id.slice(0, 8)}...)` : "Файл ещё не загружен"}
        </p>
        {error ? <p className="mt-3 text-sm text-[#b42318]">{error}</p> : null}
      </div>
    </div>
  );
}
