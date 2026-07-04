"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Sparkles, Wand2 } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { MarginPolicy, PricelistGenerateResult } from "@/lib/types";

export function PricelistGenerator() {
  const queryClient = useQueryClient();
  const [scopeLevel, setScopeLevel] = useState<"global" | "country" | "region" | "prefix">("global");
  const [scopeValue, setScopeValue] = useState("");
  const [marginType, setMarginType] = useState<"percentage" | "fixed">("percentage");
  const [marginValue, setMarginValue] = useState("");
  const [accountId, setAccountId] = useState("");
  const [genAccountId, setGenAccountId] = useState("");
  const [result, setResult] = useState<PricelistGenerateResult | null>(null);

  const policiesQuery = useQuery({
    queryKey: ["margin-policies"],
    queryFn: () => api.get<MarginPolicy[]>("/margin-policies"),
  });

  const createPolicy = useMutation({
    mutationFn: () =>
      api.post<MarginPolicy>("/margin-policies", {
        account_id: accountId || null,
        scope_level: scopeLevel,
        scope_value: scopeLevel === "global" ? null : scopeValue,
        margin_type: marginType,
        margin_value: Number(marginValue),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["margin-policies"] });
      setScopeValue("");
      setMarginValue("");
      setAccountId("");
    },
  });

  const generate = useMutation({
    mutationFn: () => api.post<PricelistGenerateResult>(`/accounts/${genAccountId}/pricelist/generate`),
    onSuccess: (res) => setResult(res),
  });

  return (
    <div className="rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex items-center gap-2">
        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-500/10 dark:text-indigo-400">
          <Sparkles className="h-4 w-4" />
        </span>
        <h3 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">
          Intelligent Pricelist Generation
        </h3>
      </div>
      <p className="mb-4 mt-1 text-xs text-zinc-500 dark:text-zinc-400">
        Margem global com overrides por país/região/prefixo (o mais específico vence). Gera a
        tabela de venda automaticamente a partir do menor custo elegível por prefixo.
      </p>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-2 rounded-lg border border-zinc-100 p-3 dark:border-zinc-800">
          <p className="text-xs font-medium text-zinc-600 dark:text-zinc-300">Nova margin policy</p>
          <div className="flex flex-wrap gap-2">
            <select
              value={scopeLevel}
              onChange={(e) => setScopeLevel(e.target.value as typeof scopeLevel)}
              className="rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
            >
              <option value="global">global</option>
              <option value="country">country</option>
              <option value="region">region</option>
              <option value="prefix">prefix</option>
            </select>
            {scopeLevel !== "global" && (
              <input
                placeholder="valor do escopo"
                value={scopeValue}
                onChange={(e) => setScopeValue(e.target.value)}
                className="w-28 rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
              />
            )}
            <select
              value={marginType}
              onChange={(e) => setMarginType(e.target.value as typeof marginType)}
              className="rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
            >
              <option value="percentage">%</option>
              <option value="fixed">fixo</option>
            </select>
            <input
              placeholder="valor"
              value={marginValue}
              onChange={(e) => setMarginValue(e.target.value)}
              className="w-20 rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
            />
          </div>
          <input
            placeholder="account_id (opcional - vazio = default global)"
            value={accountId}
            onChange={(e) => setAccountId(e.target.value)}
            className="w-full rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
          />
          <button
            disabled={!marginValue || createPolicy.isPending}
            onClick={() => createPolicy.mutate()}
            className="rounded-md bg-indigo-600 px-3 py-1 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            Salvar policy
          </button>
        </div>

        <div className="rounded-lg border border-zinc-100 p-3 dark:border-zinc-800">
          <p className="mb-2 text-xs font-medium text-zinc-600 dark:text-zinc-300">Policies cadastradas</p>
          <div className="flex flex-wrap gap-1.5">
            {policiesQuery.data?.map((p) => (
              <span
                key={p.id}
                className="inline-flex items-center gap-1 rounded-full bg-zinc-100 px-2 py-1 text-[11px] font-medium text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300"
              >
                {p.scope_level}
                {p.scope_value ? `:${p.scope_value}` : ""} → {p.margin_value}
                {p.margin_type === "percentage" ? "%" : ""}
                <span className="text-zinc-400">
                  {p.account_id ? ` (${p.account_id.slice(0, 8)})` : " (default)"}
                </span>
              </span>
            ))}
            {policiesQuery.data?.length === 0 && (
              <p className="text-xs text-zinc-400">Nenhuma policy cadastrada ainda.</p>
            )}
          </div>
        </div>
      </div>

      <div className="mt-4 flex flex-col gap-2 border-t border-zinc-100 pt-4 dark:border-zinc-800 sm:flex-row">
        <input
          placeholder="account_id para gerar pricelist"
          value={genAccountId}
          onChange={(e) => setGenAccountId(e.target.value)}
          className="flex-1 rounded-md border border-zinc-300 px-3 py-1.5 text-xs dark:border-zinc-700 dark:bg-zinc-800"
        />
        <button
          disabled={!genAccountId || generate.isPending}
          onClick={() => generate.mutate()}
          className="inline-flex items-center justify-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          <Wand2 className="h-3.5 w-3.5" /> Gerar pricelist
        </button>
      </div>
      {result && (
        <p className="mt-2 text-xs text-emerald-600 dark:text-emerald-400">
          {result.rates_updated} tarifas de venda atualizadas para a conta {result.account_id}.
        </p>
      )}
    </div>
  );
}
