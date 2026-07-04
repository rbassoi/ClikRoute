"use client";

import { useQuery } from "@tanstack/react-query";
import {
  DollarSign,
  Clock,
  Phone,
  Wallet,
  TrendingUp as TrendingUpIcon,
  Percent,
  Wifi,
  WifiOff,
} from "lucide-react";
import { api } from "@/lib/api";
import {
  formatCompactCurrency,
  formatCompactNumber,
  formatCurrency,
  formatDateTime,
  formatNumber,
  percentChange,
} from "@/lib/format";
import { useMarginUpdates } from "@/lib/realtime";
import { MarginSummary, PaginatedCalls } from "@/lib/types";
import { StatCard } from "@/components/charts/StatCard";
import { CostRevenueChart } from "@/components/charts/CostRevenueChart";
import Link from "next/link";

function startOfUtcDay(offsetDays: number): string {
  const d = new Date();
  d.setUTCHours(0, 0, 0, 0);
  d.setUTCDate(d.getUTCDate() + offsetDays);
  return d.toISOString();
}

export default function DashboardPage() {
  const { connected } = useMarginUpdates();

  const summaryQuery = useQuery({
    queryKey: ["reports", "summary", "today"],
    queryFn: () => api.get<MarginSummary>("/reports/summary/today"),
    refetchInterval: 30_000,
  });

  const yesterdayQuery = useQuery({
    queryKey: ["reports", "summary", "yesterday"],
    queryFn: () =>
      api.get<MarginSummary>(
        `/reports/summary?date_from=${startOfUtcDay(-1)}&date_to=${startOfUtcDay(0)}`
      ),
    refetchInterval: 60_000,
  });

  const deviationsQuery = useQuery({
    queryKey: ["reports", "calls", "route_deviation"],
    queryFn: () =>
      api.get<PaginatedCalls>("/reports/calls?filter=route_deviation&page=1&page_size=5"),
    refetchInterval: 30_000,
  });

  const recentQuery = useQuery({
    queryKey: ["reports", "calls", "recent"],
    queryFn: () => api.get<PaginatedCalls>("/reports/calls?page=1&page_size=6"),
    refetchInterval: 30_000,
  });

  const summary = summaryQuery.data;
  const yesterday = yesterdayQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="page-title">Visão geral (hoje)</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Resumo financeiro e operacional da rede de voz nas últimas 24h.
          </p>
        </div>
        <span
          className={`pill ${
            connected ? "pill-emerald" : "pill-zinc"
          }`}
        >
          <span className="relative flex h-2 w-2">
            {connected && (
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
            )}
            <span className={`relative inline-flex h-2 w-2 rounded-full ${connected ? "bg-emerald-500" : "bg-zinc-400"}`} />
          </span>
          {connected ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
          {connected ? "Tempo real conectado" : "Conectando..."}
        </span>
      </div>

      {summaryQuery.isLoading && <p className="text-sm text-zinc-500">Carregando...</p>}

      {summary && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3 lg:grid-cols-6">
            <StatCard
              label="Chamadas"
              value={formatCompactNumber(summary.total_calls)}
              icon={Phone}
              trend={yesterday ? percentChange(summary.total_calls, yesterday.total_calls) : undefined}
            />
            <StatCard
              label="Minutos"
              value={formatCompactNumber(summary.total_minutes)}
              icon={Clock}
              trend={yesterday ? percentChange(summary.total_minutes, yesterday.total_minutes) : undefined}
            />
            <StatCard
              label="Receita bruta"
              value={formatCompactCurrency(summary.gross_revenue)}
              icon={DollarSign}
              trend={yesterday ? percentChange(summary.gross_revenue, yesterday.gross_revenue) : undefined}
            />
            <StatCard
              label="Custo total"
              value={formatCompactCurrency(summary.total_cost)}
              icon={Wallet}
              trend={yesterday ? percentChange(summary.total_cost, yesterday.total_cost) : undefined}
            />
            <StatCard
              label="Lucro líquido"
              value={formatCompactCurrency(summary.net_profit)}
              icon={TrendingUpIcon}
              tone={summary.net_profit >= 0 ? "positive" : "negative"}
              trend={yesterday ? percentChange(summary.net_profit, yesterday.net_profit) : undefined}
            />
            <StatCard
              label="Margem %"
              value={`${formatNumber(summary.margin_percentage)}%`}
              icon={Percent}
              tone={summary.margin_percentage >= 0 ? "positive" : "negative"}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-6 lg:col-span-2">
              <CostRevenueChart
                cost={summary.total_cost}
                revenue={summary.gross_revenue}
                profit={summary.net_profit}
              />

              <div className="surface-card">
                <div className="surface-header flex items-center justify-between">
                  <h2 className="section-title">Rotas com desvio recentes</h2>
                  <Link
                    href="/calls?filter=route_deviation"
                    className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                  >
                    Ver todas
                  </Link>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="table-head">
                        <th className="px-5 py-2.5 font-semibold">Call ID</th>
                        <th className="px-5 py-2.5 font-semibold">Destino</th>
                        <th className="px-5 py-2.5 font-semibold">Custo</th>
                        <th className="px-5 py-2.5 font-semibold">Melhor custo</th>
                        <th className="px-5 py-2.5 font-semibold">Margem</th>
                      </tr>
                    </thead>
                    <tbody>
                      {deviationsQuery.data?.items.map((call) => (
                        <tr key={call.id} className="table-row">
                          <td className="px-5 py-2.5 font-mono text-xs text-zinc-500 dark:text-zinc-400">{call.call_id}</td>
                          <td className="px-5 py-2.5 text-zinc-700 dark:text-zinc-200">{call.destination_number}</td>
                          <td className="tabular px-5 py-2.5">{formatCurrency(call.estimated_cost)}</td>
                          <td className="tabular px-5 py-2.5">
                            {call.best_possible_cost !== null ? formatCurrency(call.best_possible_cost) : "-"}
                          </td>
                          <td
                            className={`tabular px-5 py-2.5 font-semibold ${
                              call.net_margin >= 0
                                ? "text-emerald-600 dark:text-emerald-400"
                                : "text-red-600 dark:text-red-400"
                            }`}
                          >
                            {formatCurrency(call.net_margin)}
                          </td>
                        </tr>
                      ))}
                      {deviationsQuery.data?.items.length === 0 && (
                        <tr>
                          <td colSpan={5} className="px-5 py-8 text-center text-sm text-zinc-400">
                            Nenhum desvio de rota encontrado.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            <div className="surface-card">
              <div className="surface-header">
                <h2 className="section-title">Atividade recente</h2>
                <p className="mt-0.5 text-xs text-zinc-400">Últimas chamadas processadas pelo engine</p>
              </div>
              <ul className="divide-y divide-zinc-100 dark:divide-zinc-800">
                {recentQuery.data?.items.map((call) => (
                  <li key={call.id} className="px-5 py-3 transition-colors hover:bg-zinc-50/70 dark:hover:bg-zinc-800/30">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-zinc-800 dark:text-zinc-100">
                          {call.destination_number}
                          {call.is_route_deviation && (
                            <span className="pill pill-amber ml-2 px-1.5 py-0.5 text-[10px]">
                              desvio
                            </span>
                          )}
                        </p>
                        <p className="truncate font-mono text-xs text-zinc-400">{call.call_id}</p>
                      </div>
                      <span
                        className={`tabular shrink-0 text-xs font-semibold ${
                          call.net_margin >= 0
                            ? "text-emerald-600 dark:text-emerald-400"
                            : "text-red-600 dark:text-red-400"
                        }`}
                      >
                        {formatCurrency(call.net_margin)}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-zinc-400">{formatDateTime(call.processed_at)}</p>
                  </li>
                ))}
                {recentQuery.data?.items.length === 0 && (
                  <li className="px-5 py-8 text-center text-sm text-zinc-400">
                    Nenhuma chamada processada ainda.
                  </li>
                )}
              </ul>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
