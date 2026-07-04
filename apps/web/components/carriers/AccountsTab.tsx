"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, Plus, Star, Trash2 } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { CarrierAccount } from "@/lib/types";
import { formatCurrencyIn, formatDateTime } from "@/lib/format";

const THRESHOLD_KEYS = [1, 2, 3, 4, 5] as const;

type EditDraft = {
  credit_limit: string;
  billing_model: "prepaid" | "postpaid";
  manager: string;
  description: string;
  send_balance_alerts: boolean;
  is_default: boolean;
  credit_thresholds: string[];
  balance_thresholds: string[];
};

function draftFromAccount(account: CarrierAccount): EditDraft {
  return {
    credit_limit: account.credit_limit !== null ? String(account.credit_limit) : "",
    billing_model: account.billing_model,
    manager: account.manager ?? "",
    description: account.description ?? "",
    send_balance_alerts: account.send_balance_alerts,
    is_default: account.is_default,
    credit_thresholds: THRESHOLD_KEYS.map((n) => {
      const v = account[`credit_threshold_${n}` as keyof CarrierAccount];
      return v !== null && v !== undefined ? String(v) : "";
    }),
    balance_thresholds: THRESHOLD_KEYS.map((n) => {
      const v = account[`balance_threshold_${n}` as keyof CarrierAccount];
      return v !== null && v !== undefined ? String(v) : "";
    }),
  };
}

function AccountCard({ carrierId, account }: { carrierId: string; account: CarrierAccount }) {
  const queryClient = useQueryClient();
  const [expanded, setExpanded] = useState(false);
  const [draft, setDraft] = useState<EditDraft>(() => draftFromAccount(account));
  const [error, setError] = useState<string | null>(null);

  function toggleExpanded() {
    if (!expanded) setDraft(draftFromAccount(account));
    setExpanded((v) => !v);
  }

  const updateAccount = useMutation({
    mutationFn: () =>
      api.patch(`/carriers/${carrierId}/accounts/${account.id}`, {
        credit_limit: draft.credit_limit ? Number(draft.credit_limit) : null,
        billing_model: draft.billing_model,
        manager: draft.manager || null,
        description: draft.description || null,
        send_balance_alerts: draft.send_balance_alerts,
        is_default: draft.is_default || undefined,
        ...Object.fromEntries(
          THRESHOLD_KEYS.map((n, i) => [
            `credit_threshold_${n}`,
            draft.credit_thresholds[i] ? Number(draft.credit_thresholds[i]) : null,
          ])
        ),
        ...Object.fromEntries(
          THRESHOLD_KEYS.map((n, i) => [
            `balance_threshold_${n}`,
            draft.balance_thresholds[i] ? Number(draft.balance_thresholds[i]) : null,
          ])
        ),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["carriers", carrierId, "accounts"] });
      setExpanded(false);
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Falha ao salvar conta"),
  });

  const deleteAccount = useMutation({
    mutationFn: () => api.del(`/carriers/${carrierId}/accounts/${account.id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["carriers", carrierId, "accounts"] }),
    onError: (err) => setError(err instanceof ApiError ? err.message : "Falha ao remover conta"),
  });

  return (
    <div className="rounded-xl border border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex items-center justify-between gap-2 p-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-sm font-semibold text-zinc-900 dark:text-zinc-50">{account.currency}</span>
            {account.is_default && (
              <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100 px-2 py-0.5 text-[11px] font-medium text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-300">
                <Star className="h-3 w-3" /> padrão
              </span>
            )}
            {account.over_limit && (
              <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2 py-0.5 text-[11px] font-medium text-red-800 dark:bg-red-900/40 dark:text-red-300">
                <AlertTriangle className="h-3 w-3" /> acima do limite
              </span>
            )}
            <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-[11px] font-medium capitalize text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300">
              {account.billing_model === "prepaid" ? "pré-pago" : "pós-pago"}
            </span>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-zinc-500 dark:text-zinc-400">
            <span>Saldo: {formatCurrencyIn(account.balance, account.currency)}</span>
            <span>Limite: {account.credit_limit !== null ? formatCurrencyIn(account.credit_limit, account.currency) : "-"}</span>
            {account.balance_updated_at && <span>atualizado {formatDateTime(account.balance_updated_at)}</span>}
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-1">
          <button
            onClick={toggleExpanded}
            className="rounded-md p-1.5 text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-800"
          >
            {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>
          <button
            disabled={deleteAccount.isPending}
            onClick={() => {
              if (confirm(`Remover a conta ${account.currency}?`)) deleteAccount.mutate();
            }}
            className="rounded-md p-1.5 text-zinc-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50 dark:hover:bg-red-900/20"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>

      {expanded && (
        <div className="space-y-3 border-t border-zinc-100 p-4 dark:border-zinc-800">
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Limite de crédito</label>
              <input
                type="number"
                value={draft.credit_limit}
                onChange={(e) => setDraft((d) => ({ ...d, credit_limit: e.target.value }))}
                className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Modelo</label>
              <select
                value={draft.billing_model}
                onChange={(e) => setDraft((d) => ({ ...d, billing_model: e.target.value as "prepaid" | "postpaid" }))}
                className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
              >
                <option value="postpaid">Pós-pago</option>
                <option value="prepaid">Pré-pago</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Gestor</label>
              <input
                value={draft.manager}
                onChange={(e) => setDraft((d) => ({ ...d, manager: e.target.value }))}
                className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Descrição</label>
              <input
                value={draft.description}
                onChange={(e) => setDraft((d) => ({ ...d, description: e.target.value }))}
                className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
            <input
              type="checkbox"
              checked={draft.send_balance_alerts}
              onChange={(e) => setDraft((d) => ({ ...d, send_balance_alerts: e.target.checked }))}
              className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
            />
            Enviar alertas de saldo
          </label>
          {!account.is_default && (
            <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
              <input
                type="checkbox"
                checked={draft.is_default}
                onChange={(e) => setDraft((d) => ({ ...d, is_default: e.target.checked }))}
                className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
              />
              Tornar conta padrão (debitada automaticamente pelos CDRs)
            </label>
          )}

          <div>
            <p className="mb-1 text-xs font-medium text-zinc-600 dark:text-zinc-300">Limiares de alerta (% de crédito usado)</p>
            <div className="grid grid-cols-5 gap-1.5">
              {THRESHOLD_KEYS.map((n, i) => (
                <input
                  key={n}
                  type="number"
                  placeholder={`${n}`}
                  value={draft.credit_thresholds[i]}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      credit_thresholds: d.credit_thresholds.map((v, vi) => (vi === i ? e.target.value : v)),
                    }))
                  }
                  className="min-w-0 rounded-md border border-zinc-300 px-1.5 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
                />
              ))}
            </div>
          </div>

          <div>
            <p className="mb-1 text-xs font-medium text-zinc-600 dark:text-zinc-300">
              Limiares de alerta (saldo absoluto em {account.currency})
            </p>
            <div className="grid grid-cols-5 gap-1.5">
              {THRESHOLD_KEYS.map((n, i) => (
                <input
                  key={n}
                  type="number"
                  placeholder={`${n}`}
                  value={draft.balance_thresholds[i]}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      balance_thresholds: d.balance_thresholds.map((v, vi) => (vi === i ? e.target.value : v)),
                    }))
                  }
                  className="min-w-0 rounded-md border border-zinc-300 px-1.5 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
                />
              ))}
            </div>
          </div>

          {error && <p className="text-xs text-red-600 dark:text-red-400">{error}</p>}

          <button
            disabled={updateAccount.isPending}
            onClick={() => {
              setError(null);
              updateAccount.mutate();
            }}
            className="w-full rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            Salvar conta
          </button>
        </div>
      )}
    </div>
  );
}

export function AccountsTab({ carrierId }: { carrierId: string }) {
  const queryClient = useQueryClient();
  const [currency, setCurrency] = useState("");
  const [balance, setBalance] = useState("");
  const [creditLimit, setCreditLimit] = useState("");
  const [billingModel, setBillingModel] = useState<"prepaid" | "postpaid">("postpaid");
  const [isDefault, setIsDefault] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  const accountsQuery = useQuery({
    queryKey: ["carriers", carrierId, "accounts"],
    queryFn: () => api.get<CarrierAccount[]>(`/carriers/${carrierId}/accounts`),
  });

  const createAccount = useMutation({
    mutationFn: () =>
      api.post<CarrierAccount>(`/carriers/${carrierId}/accounts`, {
        currency: currency.toUpperCase(),
        balance: balance ? Number(balance) : 0,
        credit_limit: creditLimit ? Number(creditLimit) : null,
        billing_model: billingModel,
        is_default: isDefault,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["carriers", carrierId, "accounts"] });
      setCurrency("");
      setBalance("");
      setCreditLimit("");
      setIsDefault(false);
      setCreateError(null);
    },
    onError: (err) => setCreateError(err instanceof Error ? err.message : "Falha ao criar conta"),
  });

  const accounts = accountsQuery.data ?? [];

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-2 rounded-xl border border-zinc-200 bg-white p-3 dark:border-zinc-800 dark:bg-zinc-900">
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Moeda</label>
          <input
            placeholder="USD"
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            maxLength={3}
            className="w-20 rounded-md border border-zinc-300 px-2 py-1.5 text-sm uppercase dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Saldo inicial</label>
          <input
            type="number"
            value={balance}
            onChange={(e) => setBalance(e.target.value)}
            className="w-28 rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Limite</label>
          <input
            type="number"
            value={creditLimit}
            onChange={(e) => setCreditLimit(e.target.value)}
            className="w-28 rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Modelo</label>
          <select
            value={billingModel}
            onChange={(e) => setBillingModel(e.target.value as "prepaid" | "postpaid")}
            className="rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          >
            <option value="postpaid">Pós-pago</option>
            <option value="prepaid">Pré-pago</option>
          </select>
        </div>
        <label className="flex items-center gap-1.5 pb-1.5 text-xs text-zinc-600 dark:text-zinc-300">
          <input
            type="checkbox"
            checked={isDefault}
            onChange={(e) => setIsDefault(e.target.checked)}
            className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
          />
          Padrão
        </label>
        <button
          disabled={!currency || createAccount.isPending}
          onClick={() => createAccount.mutate()}
          className="inline-flex items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          <Plus className="h-4 w-4" /> Nova conta
        </button>
      </div>
      {createError && <p className="text-xs text-red-600 dark:text-red-400">{createError}</p>}

      <p className="text-xs text-zinc-400">
        Apenas a conta padrão é debitada automaticamente ao processar CDRs — o motor de tarifação não distingue moeda por
        chamada. As demais contas são para controle administrativo manual.
      </p>

      <div className="space-y-2">
        {accounts.map((account) => (
          <AccountCard key={account.id} carrierId={carrierId} account={account} />
        ))}
        {accounts.length === 0 && (
          <p className="rounded-xl border border-dashed border-zinc-300 px-4 py-6 text-center text-sm text-zinc-400 dark:border-zinc-700">
            Nenhuma conta cadastrada ainda.
          </p>
        )}
      </div>
    </div>
  );
}
