"use client";

import { useQuery } from "@tanstack/react-query";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ChevronLeft, ChevronRight, Hash, ListFilter, Radio, Search, TrendingDown } from "lucide-react";
import { api } from "@/lib/api";
import { formatCurrency, formatDateTime } from "@/lib/format";
import { CallMarginLog, PaginatedCalls } from "@/lib/types";

type Filter = "all" | "no_margin" | "route_deviation";
type Carrier = { id: string; name: string };

const FILTERS: { value: Filter; label: string; icon: typeof ListFilter }[] = [
  { value: "all", label: "Todas", icon: ListFilter },
  { value: "no_margin", label: "Sem margem", icon: TrendingDown },
  { value: "route_deviation", label: "Desvio de rota", icon: Radio },
];

export default function CallsPage() {
  return (
    <Suspense fallback={<p className="text-sm text-zinc-500">Carregando...</p>}>
      <CallsPageContent />
    </Suspense>
  );
}

function DeviationBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">
      Desvio
    </span>
  );
}

function MarginValue({ value }: { value: number }) {
  return (
    <span
      className={`font-medium ${
        value >= 0 ? "text-emerald-600 dark:text-emerald-400" : "text-red-600 dark:text-red-400"
      }`}
    >
      {formatCurrency(value)}
    </span>
  );
}

function CallCard({ call }: { call: CallMarginLog }) {
  return (
    <div className="rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate font-mono text-xs text-zinc-400">{call.call_id}</p>
          <p className="text-sm font-medium text-zinc-900 dark:text-zinc-50">{call.destination_number}</p>
        </div>
        {call.is_route_deviation && <DeviationBadge />}
      </div>
      <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-1.5 text-xs">
        <div className="flex justify-between">
          <dt className="text-zinc-400">Duração</dt>
          <dd className="text-zinc-700 dark:text-zinc-300">{call.duration_seconds}s</dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-zinc-400">Região</dt>
          <dd className="text-zinc-700 dark:text-zinc-300">{call.resolved_region ?? "-"}</dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-zinc-400">Custo</dt>
          <dd className="text-zinc-700 dark:text-zinc-300">{formatCurrency(call.estimated_cost)}</dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-zinc-400">Receita</dt>
          <dd className="text-zinc-700 dark:text-zinc-300">{formatCurrency(call.estimated_revenue)}</dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-zinc-400">Margem</dt>
          <dd>
            <MarginValue value={call.net_margin} />
          </dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-zinc-400">Portado</dt>
          <dd className="text-zinc-700 dark:text-zinc-300">{call.was_ported ? "Sim" : "Não"}</dd>
        </div>
      </dl>
      <p className="mt-3 text-[11px] text-zinc-400">{formatDateTime(call.processed_at)}</p>
    </div>
  );
}

function CallsPageContent() {
  const searchParams = useSearchParams();
  const initialFilter = (searchParams.get("filter") as Filter) ?? "all";
  const [filter, setFilter] = useState<Filter>(initialFilter);
  const [prefix, setPrefix] = useState("");
  const [carrierId, setCarrierId] = useState("");
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const carriersQuery = useQuery({
    queryKey: ["carriers"],
    queryFn: () => api.get<Carrier[]>("/carriers"),
  });

  const callsQuery = useQuery({
    queryKey: ["reports", "calls", filter, prefix, carrierId, page],
    queryFn: () => {
      const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
      if (filter !== "all") params.set("filter", filter);
      if (prefix) params.set("prefix", prefix);
      if (carrierId) params.set("carrier_id", carrierId);
      return api.get<PaginatedCalls>(`/reports/calls?${params.toString()}`);
    },
  });

  const totalPages = callsQuery.data ? Math.ceil(callsQuery.data.total / pageSize) : 1;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">Chamadas</h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          Detalhe de cada CDR processado, com carrier, tarifa aplicada e margem.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {FILTERS.map((opt) => {
          const Icon = opt.icon;
          const active = filter === opt.value;
          return (
            <button
              key={opt.value}
              onClick={() => {
                setFilter(opt.value);
                setPage(1);
              }}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                active
                  ? "bg-indigo-600 text-white shadow-sm"
                  : "bg-white text-zinc-600 ring-1 ring-inset ring-zinc-200 hover:bg-zinc-50 dark:bg-zinc-900 dark:text-zinc-300 dark:ring-zinc-800 dark:hover:bg-zinc-800"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {opt.label}
            </button>
          );
        })}
      </div>

      <div className="flex flex-wrap gap-2">
        <div className="relative flex-1 min-w-[180px]">
          <Hash className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-400" />
          <input
            placeholder="Filtrar por prefixo..."
            value={prefix}
            onChange={(e) => {
              setPrefix(e.target.value);
              setPage(1);
            }}
            className="w-full rounded-lg border border-zinc-300 py-1.5 pl-8 pr-3 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div className="relative min-w-[180px]">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-400" />
          <select
            value={carrierId}
            onChange={(e) => {
              setCarrierId(e.target.value);
              setPage(1);
            }}
            className="w-full min-w-0 rounded-lg border border-zinc-300 py-1.5 pl-8 pr-3 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          >
            <option value="">Todas as operadoras</option>
            {carriersQuery.data?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Mobile: cards */}
      <div className="space-y-3 md:hidden">
        {callsQuery.data?.items.map((call) => (
          <CallCard key={call.id} call={call} />
        ))}
        {callsQuery.data?.items.length === 0 && (
          <p className="rounded-xl border border-zinc-200 bg-white py-8 text-center text-sm text-zinc-400 dark:border-zinc-800 dark:bg-zinc-900">
            Nenhuma chamada encontrada.
          </p>
        )}
      </div>

      {/* Desktop: table */}
      <div className="hidden overflow-x-auto rounded-xl border border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900 md:block">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-zinc-500 dark:text-zinc-400">
              <th className="px-4 py-2 font-medium">Call ID</th>
              <th className="px-4 py-2 font-medium">Destino</th>
              <th className="px-4 py-2 font-medium">Região</th>
              <th className="px-4 py-2 font-medium">Duração</th>
              <th className="px-4 py-2 font-medium">Taxa custo/venda</th>
              <th className="px-4 py-2 font-medium">Custo</th>
              <th className="px-4 py-2 font-medium">Receita</th>
              <th className="px-4 py-2 font-medium">Margem</th>
              <th className="px-4 py-2 font-medium">Portado</th>
              <th className="px-4 py-2 font-medium">Desvio</th>
              <th className="px-4 py-2 font-medium">Processado em</th>
            </tr>
          </thead>
          <tbody>
            {callsQuery.data?.items.map((call) => (
              <tr
                key={call.id}
                className="border-t border-zinc-100 hover:bg-zinc-50 dark:border-zinc-800 dark:hover:bg-zinc-800/50"
              >
                <td className="px-4 py-2 font-mono text-xs">{call.call_id}</td>
                <td className="px-4 py-2">{call.destination_number}</td>
                <td className="px-4 py-2 text-xs text-zinc-500">{call.resolved_region ?? "-"}</td>
                <td className="px-4 py-2">{call.duration_seconds}s</td>
                <td className="px-4 py-2 text-xs text-zinc-500">
                  {call.applied_cost_rate !== null ? formatCurrency(call.applied_cost_rate) : "-"}/
                  {call.applied_sell_rate !== null ? formatCurrency(call.applied_sell_rate) : "-"}
                </td>
                <td className="px-4 py-2">{formatCurrency(call.estimated_cost)}</td>
                <td className="px-4 py-2">{formatCurrency(call.estimated_revenue)}</td>
                <td className="px-4 py-2">
                  <MarginValue value={call.net_margin} />
                </td>
                <td className="px-4 py-2">{call.was_ported ? "Sim" : "Não"}</td>
                <td className="px-4 py-2">{call.is_route_deviation ? <DeviationBadge /> : "-"}</td>
                <td className="px-4 py-2 text-xs text-zinc-500">
                  {formatDateTime(call.processed_at)}
                </td>
              </tr>
            ))}
            {callsQuery.data?.items.length === 0 && (
              <tr>
                <td colSpan={11} className="px-4 py-8 text-center text-sm text-zinc-400">
                  Nenhuma chamada encontrada.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between text-sm text-zinc-500">
        <span>
          Página {page} de {totalPages} ({callsQuery.data?.total ?? 0} chamadas)
        </span>
        <div className="flex gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="inline-flex items-center gap-1 rounded-md border border-zinc-300 px-3 py-1 disabled:opacity-40 dark:border-zinc-700"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Anterior</span>
          </button>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="inline-flex items-center gap-1 rounded-md border border-zinc-300 px-3 py-1 disabled:opacity-40 dark:border-zinc-700"
          >
            <span className="hidden sm:inline">Próxima</span>
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
