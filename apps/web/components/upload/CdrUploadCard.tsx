"use client";

import { useCallback, useRef, useState } from "react";
import { useDropzone } from "react-dropzone";
import { CheckCircle2, FileUp, Loader2, XCircle } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { UploadBatchResponse, UploadBatchStatus } from "@/lib/types";

const POLL_INTERVAL_MS = 1500;

export function CdrUploadCard() {
  const [status, setStatus] = useState<"idle" | "uploading" | "processing" | "done" | "error">(
    "idle"
  );
  const [batch, setBatch] = useState<UploadBatchStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const pollStatus = useCallback((batchId: string) => {
    pollRef.current = setInterval(async () => {
      try {
        const current = await api.get<UploadBatchStatus>(`/uploads/${batchId}`);
        setBatch(current);
        if (current.status === "completed" || current.status === "failed") {
          if (pollRef.current) clearInterval(pollRef.current);
          setStatus("done");
        }
      } catch {
        if (pollRef.current) clearInterval(pollRef.current);
        setStatus("error");
        setError("Falha ao consultar status do lote");
      }
    }, POLL_INTERVAL_MS);
  }, []);

  const onDrop = useCallback(
    async (accepted: File[]) => {
      const file = accepted[0];
      if (!file) return;
      setStatus("uploading");
      setError(null);
      setBatch(null);
      try {
        const res = await api.upload<UploadBatchResponse>("/cdr/upload", file);
        setStatus("processing");
        pollStatus(res.batch_id);
      } catch (err) {
        setStatus("error");
        setError(err instanceof ApiError ? err.message : "Falha no upload");
      }
    },
    [pollStatus]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"] },
    multiple: false,
  });

  return (
    <div className="flex h-full flex-col rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
      <h3 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">
        CDRs (bilhetes de chamada)
      </h3>
      <p className="mb-3 text-xs text-zinc-500 dark:text-zinc-400">
        Colunas: call_id, account_id, carrier_tech_identifier, destination_number, was_ported,
        original_carrier, current_carrier, duration_seconds
      </p>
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

      {status === "uploading" && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-zinc-500">
          <Loader2 className="h-3.5 w-3.5 animate-spin" /> Enviando...
        </p>
      )}
      {status === "processing" && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-zinc-500">
          <Loader2 className="h-3.5 w-3.5 animate-spin" /> Processando em segundo plano...
        </p>
      )}
      {status === "done" && batch && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400">
          <CheckCircle2 className="h-3.5 w-3.5" />
          {batch.ok_rows}/{batch.total_rows} linhas processadas
          {batch.error_rows > 0 ? ` (${batch.error_rows} com erro)` : ""}
        </p>
      )}
      {status === "error" && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-red-600 dark:text-red-400">
          <XCircle className="h-3.5 w-3.5" /> {error}
        </p>
      )}
    </div>
  );
}
