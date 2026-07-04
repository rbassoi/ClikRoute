"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { AlertTriangle, Plus, Users, Wallet } from "lucide-react";
import { api } from "@/lib/api";
import { formatCompactCurrency, formatCurrency, formatCurrencyIn } from "@/lib/format";
import { Account, CarrierBilling } from "@/lib/types";
import { StatCard } from "@/components/charts/StatCard";

function StatusPill({ overLimit }: { overLimit: boolean }) {
  return overLimit ? (
    <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2 py-0.5 text-xs font-medium text-red-800 dark:bg-red-900/40 dark:text-red-300">
      <AlertTriangle className="h-3 w-3" /> Acima do limite
    </span>
  ) : (
    <span className="text-xs text-zinc-400">OK</span>
  );
}

function DefaultPill({ isDefault }: { isDefault: boolean }) {
  return isDefault ? (
    <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[11px] font-medium text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-300">
      padrão
    </span>
  ) : (
    <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-[11px] font-medium text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400">
      manual
    </span>
  );
}

export default function BillingPage() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [billingModel, setBillingModel] = useState<"prepaid" | "postpaid">("postpaid");
  const [creditLimit, setCreditLimit] = useState("");

  const accountsQuery = useQuery({
    queryKey: ["billing", "accounts"],
    queryFn: () => api.get<Account[]>("/billing/accounts"),
  });

  const carriersQuery = useQuery({
    queryKey: ["billing", "carriers"],
    queryFn: () => api.get<CarrierBilling[]>("/billing/carriers"),
  });

  const createAccount = useMutation({
    mutationFn: () =>
      api.post<Account>("/billing/accounts", {
        name,
        billing_model: billingModel,
        credit_limit: creditLimit ? Number(creditLimit) : null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["billing", "accounts"] });
      setName("");
      setCreditLimit("");
    },
  });

  const accounts = accountsQuery.data ?? [];
  const carriers = carriersQuery.data ?? [];
  const totalReceivable = accounts.reduce((sum, a) => sum + a.balance, 0);
  // Soma apenas as contas default: contas extras (outras moedas) sao bookkeeping manual e
  // misturar moedas diferentes numa unica soma nao faria sentido sem taxa de cambio.
  const totalPayable = carriers.filter((c) => c.is_default).reduce((sum, c) => sum + c.balance, 0);
  const overLimitCount = accounts.filter((a) => a.over_limit).length + carriers.filter((c) => c.over_limit).length;

  return (
    <div className="space-y-8">
      <div className="flex items-center gap-2.5">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-500/10 dark:text-indigo-400">
          <Wallet className="h-5 w-5" />
        </span>
        <div>
          <h1 className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">Billing Portal</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Saldo e limite de crédito por conta (cliente) e por operadora, pré-pago ou pós-pago.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <StatCard label="A receber (contas)" value={formatCompactCurrency(totalReceivable)} icon={Users} tone="positive" />
        <StatCard label="A pagar (operadoras)" value={formatCompactCurrency(totalPayable)} icon={Wallet} tone="negative" />
        <StatCard
          label="Acima do limite"
          value={String(overLimitCount)}
          icon={AlertTriangle}
          tone={overLimitCount > 0 ? "negative" : "neutral"}
        />
      </div>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">Contas (clientes)</h2>
        <div className="flex flex-wrap items-end gap-2 rounded-xl border border-zinc-200 bg-white p-3 dark:border-zinc-800 dark:bg-zinc-900">
          <input
            placeholder="Nome da conta"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
          <select
            value={billingModel}
            onChange={(e) => setBillingModel(e.target.value as "prepaid" | "postpaid")}
            className="rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          >
            <option value="postpaid">Pós-pago</option>
            <option value="prepaid">Pré-pago</option>
          </select>
          <input
            placeholder="Limite de crédito (opcional)"
            value={creditLimit}
            onChange={(e) => setCreditLimit(e.target.value)}
            className="rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
          <button
            disabled={!name || createAccount.isPending}
            onClick={() => createAccount.mutate()}
            className="inline-flex items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            <Plus className="h-4 w-4" /> Criar conta
          </button>
        </div>

        {/* Mobile: cards */}
        <div className="space-y-3 md:hidden">
          {accounts.map((acc) => (
            <div key={acc.id} className="rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
              <div className="flex items-center justify-between">
                <p className="font-medium text-zinc-900 dark:text-zinc-50">{acc.name}</p>
                <StatusPill overLimit={acc.over_limit} />
              </div>
              <dl className="mt-2 grid grid-cols-3 gap-2 text-xs">
                <div>
                  <dt className="text-zinc-400">Modelo</dt>
                  <dd className="capitalize text-zinc-700 dark:text-zinc-300">{acc.billing_model}</dd>
                </div>
                <div>
                  <dt className="text-zinc-400">Saldo</dt>
                  <dd className="text-zinc-700 dark:text-zinc-300">{formatCurrency(acc.balance)}</dd>
                </div>
                <div>
                  <dt className="text-zinc-400">Limite</dt>
                  <dd className="text-zinc-700 dark:text-zinc-300">
                    {acc.credit_limit !== null ? formatCurrency(acc.credit_limit) : "-"}
                  </dd>
                </div>
              </dl>
            </div>
          ))}
          {accounts.length === 0 && (
            <p className="rounded-xl border border-zinc-200 bg-white py-6 text-center text-sm text-zinc-400 dark:border-zinc-800 dark:bg-zinc-900">
              Nenhuma conta cadastrada.
            </p>
          )}
        </div>

        {/* Desktop: table */}
        <div className="hidden overflow-x-auto rounded-xl border border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900 md:block">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-zinc-500 dark:text-zinc-400">
                <th className="px-4 py-2 font-medium">Nome</th>
                <th className="px-4 py-2 font-medium">Modelo</th>
                <th className="px-4 py-2 font-medium">Saldo</th>
                <th className="px-4 py-2 font-medium">Limite</th>
                <th className="px-4 py-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {accounts.map((acc) => (
                <tr key={acc.id} className="border-t border-zinc-100 hover:bg-zinc-50 dark:border-zinc-800 dark:hover:bg-zinc-800/50">
                  <td className="px-4 py-2 font-medium text-zinc-900 dark:text-zinc-50">{acc.name}</td>
                  <td className="px-4 py-2 capitalize">{acc.billing_model}</td>
                  <td className="px-4 py-2">{formatCurrency(acc.balance)}</td>
                  <td className="px-4 py-2">{acc.credit_limit !== null ? formatCurrency(acc.credit_limit) : "-"}</td>
                  <td className="px-4 py-2">
                    <StatusPill overLimit={acc.over_limit} />
                  </td>
                </tr>
              ))}
              {accounts.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-sm text-zinc-400">
                    Nenhuma conta cadastrada.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="space-y-3">
        <div>
          <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">Operadoras (saldo a pagar)</h2>
          <p className="text-xs text-zinc-400">
            Uma linha por conta (operadora + moeda). Só a conta padrão é debitada automaticamente pelos CDRs.
          </p>
        </div>

        <div className="space-y-3 md:hidden">
          {carriers.map((c) => (
            <div key={c.account_id} className="rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
              <div className="flex items-center justify-between gap-2">
                <p className="font-medium text-zinc-900 dark:text-zinc-50">
                  {c.name} <span className="font-mono text-xs font-normal text-zinc-400">{c.currency}</span>
                </p>
                <StatusPill overLimit={c.over_limit} />
              </div>
              <div className="mt-1">
                <DefaultPill isDefault={c.is_default} />
              </div>
              <dl className="mt-2 grid grid-cols-3 gap-2 text-xs">
                <div>
                  <dt className="text-zinc-400">Modelo</dt>
                  <dd className="capitalize text-zinc-700 dark:text-zinc-300">{c.billing_model}</dd>
                </div>
                <div>
                  <dt className="text-zinc-400">Saldo devido</dt>
                  <dd className="text-zinc-700 dark:text-zinc-300">{formatCurrencyIn(c.balance, c.currency)}</dd>
                </div>
                <div>
                  <dt className="text-zinc-400">Limite</dt>
                  <dd className="text-zinc-700 dark:text-zinc-300">
                    {c.credit_limit !== null ? formatCurrencyIn(c.credit_limit, c.currency) : "-"}
                  </dd>
                </div>
              </dl>
            </div>
          ))}
        </div>

        <div className="hidden overflow-x-auto rounded-xl border border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900 md:block">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-zinc-500 dark:text-zinc-400">
                <th className="px-4 py-2 font-medium">Operadora</th>
                <th className="px-4 py-2 font-medium">Moeda</th>
                <th className="px-4 py-2 font-medium">Conta</th>
                <th className="px-4 py-2 font-medium">Modelo</th>
                <th className="px-4 py-2 font-medium">Saldo devido</th>
                <th className="px-4 py-2 font-medium">Limite</th>
                <th className="px-4 py-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {carriers.map((c) => (
                <tr key={c.account_id} className="border-t border-zinc-100 hover:bg-zinc-50 dark:border-zinc-800 dark:hover:bg-zinc-800/50">
                  <td className="px-4 py-2 font-medium text-zinc-900 dark:text-zinc-50">{c.name}</td>
                  <td className="px-4 py-2 font-mono text-xs">{c.currency}</td>
                  <td className="px-4 py-2">
                    <DefaultPill isDefault={c.is_default} />
                  </td>
                  <td className="px-4 py-2 capitalize">{c.billing_model}</td>
                  <td className="px-4 py-2">{formatCurrencyIn(c.balance, c.currency)}</td>
                  <td className="px-4 py-2">{c.credit_limit !== null ? formatCurrencyIn(c.credit_limit, c.currency) : "-"}</td>
                  <td className="px-4 py-2">
                    <StatusPill overLimit={c.over_limit} />
                  </td>
                </tr>
              ))}
              {carriers.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-sm text-zinc-400">
                    Nenhuma conta de operadora cadastrada.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
