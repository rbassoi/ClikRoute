"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { CheckCircle2, FileUp, Loader2, XCircle } from "lucide-react";
import { ApiError } from "@/lib/api";

type Props = {
  title: string;
  description: string;
  onUpload: (file: File) => Promise<{ total_rows: number; ok_rows: number; error_rows: number }>;
};

export function UploadDropzone({ title, description, onUpload }: Props) {
  const [status, setStatus] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [message, setMessage] = useState<string | null>(null);

  const onDrop = useCallback(
    async (accepted: File[]) => {
      const file = accepted[0];
      if (!file) return;
      setStatus("loading");
      setMessage(null);
      try {
        const result = await onUpload(file);
        setStatus("done");
        setMessage(
          `${result.ok_rows}/${result.total_rows} linhas processadas` +
            (result.error_rows > 0 ? ` (${result.error_rows} com erro)` : "")
        );
      } catch (err) {
        setStatus("error");
        setMessage(err instanceof ApiError ? err.message : "Falha no upload");
      }
    },
    [onUpload]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"] },
    multiple: false,
  });

  return (
    <div className="flex h-full flex-col rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
      <h3 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">{title}</h3>
      <p className="mb-3 text-xs text-zinc-500 dark:text-zinc-400">{description}</p>
      <div
        {...getRootProps()}
        className={`flex h-28 cursor-pointer flex-col items-center justify-center gap-1.5 rounded-lg border-2 border-dashed text-sm transition-colors ${
          isDragActive
            ? "border-indigo-400 bg-indigo-50 dark:border-indigo-500 dark:bg-indigo-500/10"
            : "border-zinc-300 hover:border-zinc-400 hover:bg-zinc-50 dark:border-zinc-700 dark:hover:bg-zinc-800/50"
        }`}
      >
        <input {...getInputProps()} />
        <FileUp className={`h-5 w-5 ${isDragActive ? "text-indigo-500" : "text-zinc-400"}`} />
        <span className="px-2 text-center text-zinc-500 dark:text-zinc-400">
          {isDragActive ? "Solte o arquivo aqui" : "Arraste um CSV ou clique para selecionar"}
        </span>
      </div>
      {status === "loading" && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-zinc-500">
          <Loader2 className="h-3.5 w-3.5 animate-spin" /> Enviando...
        </p>
      )}
      {status === "done" && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400">
          <CheckCircle2 className="h-3.5 w-3.5" /> {message}
        </p>
      )}
      {status === "error" && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-red-600 dark:text-red-400">
          <XCircle className="h-3.5 w-3.5" /> {message}
        </p>
      )}
    </div>
  );
}
