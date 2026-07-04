"use client";

import { useState } from "react";
import { FileSpreadsheet } from "lucide-react";
import { api } from "@/lib/api";
import { UploadResult } from "@/lib/types";
import { UploadDropzone } from "@/components/upload/UploadDropzone";
import { CarrierPicker } from "@/components/upload/CarrierPicker";
import { CdrUploadCard } from "@/components/upload/CdrUploadCard";
import { PricelistGenerator } from "@/components/upload/PricelistGenerator";

export default function UploadPage() {
  const [carrierId, setCarrierId] = useState<string | null>(null);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-500/10 dark:text-indigo-400">
          <FileSpreadsheet className="h-5 w-5" />
        </span>
        <div>
          <h1 className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">
            Upload de arquivos
          </h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Fase 1 — Batch Simulator: processa CDRs e tarifários retroativamente.
          </p>
        </div>
      </div>

      <div className="grid items-stretch gap-6 md:grid-cols-3">
        <div className="flex flex-col gap-3">
          <CarrierPicker value={carrierId} onChange={setCarrierId} />
          <div className="flex-1">
            <UploadDropzone
              title="Tarifário da operadora (custo)"
              description="Colunas: prefix, rate_per_minute, billing_increment, effective_from, effective_to"
              onUpload={async (file) => {
                if (!carrierId) throw new Error("Selecione uma operadora primeiro");
                return api.upload<UploadResult>(`/carriers/${carrierId}/tariffs/upload`, file);
              }}
            />
          </div>
        </div>

        <UploadDropzone
          title="Tabela de venda (selling rates)"
          description="Colunas: account_id, destination_prefix, price_per_minute, billing_increment"
          onUpload={(file) => api.upload<UploadResult>("/selling-rates/upload", file)}
        />

        <CdrUploadCard />
      </div>

      <PricelistGenerator />
    </div>
  );
}
