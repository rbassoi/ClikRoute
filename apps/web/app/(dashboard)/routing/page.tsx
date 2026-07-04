"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Copy, Plus, Route, Trash2, Zap } from "lucide-react";
import { api } from "@/lib/api";
import { RoutingTable, RoutingTableDetail } from "@/lib/types";
import { formatDateTime } from "@/lib/format";
import { PositionBadge } from "@/components/routing/PositionBadge";
import { RuleForm } from "@/components/routing/RuleForm";

type Carrier = { id: string; name: string; tech_identifier: string };

function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    active: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300",
    draft: "bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300",
    archived: "bg-zinc-100 text-zinc-400 dark:bg-zinc-800 dark:text-zinc-500",
  };
  return (
    <span className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${styles[status] ?? styles.draft}`}>
      {status}
    </span>
  );
}

export default function RoutingPage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [newTableName, setNewTableName] = useState("");

  const tablesQuery = useQuery({
    queryKey: ["routing-tables"],
    queryFn: () => api.get<RoutingTable[]>("/routing-tables"),
  });

  const detailQuery = useQuery({
    queryKey: ["routing-tables", selectedId],
    queryFn: () => api.get<RoutingTableDetail>(`/routing-tables/${selectedId}`),
    enabled: !!selectedId,
  });

  const carriersQuery = useQuery({
    queryKey: ["carriers"],
    queryFn: () => api.get<Carrier[]>("/carriers"),
  });

  const createTable = useMutation({
    mutationFn: () => api.post<RoutingTable>("/routing-tables", { name: newTableName }),
    onSuccess: (table) => {
      queryClient.invalidateQueries({ queryKey: ["routing-tables"] });
      setNewTableName("");
      setSelectedId(table.id);
    },
  });

  const activateTable = useMutation({
    mutationFn: (id: string) => api.post(`/routing-tables/${id}/activate`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["routing-tables"] }),
  });

  const cloneTable = useMutation({
    mutationFn: (id: string) => api.post<RoutingTable>(`/routing-tables/${id}/clone`),
    onSuccess: (table) => {
      queryClient.invalidateQueries({ queryKey: ["routing-tables"] });
      setSelectedId(table.id);
    },
  });

  const deleteRule = useMutation({
    mutationFn: (ruleId: string) => api.del(`/routing-tables/${selectedId}/rules/${ruleId}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["routing-tables", selectedId] }),
  });

  const tablesForRedirect = tablesQuery.data?.map((t) => ({ id: t.id, name: t.name })) ?? [];
  const carriersList = carriersQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-500/10 dark:text-indigo-400">
          <Route className="h-5 w-5" />
        </span>
        <div>
          <h1 className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">
            Tabelas de roteamento (LCR Policy)
          </h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Cada regra tem posições ordenadas (posição 1 = principal): uma operadora, um split
            ponderado entre várias, ou uma ação de Bloquear/Redirecionar. Uma chamada faturada fora
            da posição 1 da política ativa conta como desvio de rota.
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
          <div className="flex gap-2 rounded-xl border border-zinc-200 bg-white p-3 dark:border-zinc-800 dark:bg-zinc-900">
            <input
              placeholder="Nome da nova tabela"
              value={newTableName}
              onChange={(e) => setNewTableName(e.target.value)}
              className="flex-1 rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
            />
            <button
              disabled={!newTableName || createTable.isPending}
              onClick={() => createTable.mutate()}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" /> Criar
            </button>
          </div>

          <div className="divide-y divide-zinc-100 rounded-xl border border-zinc-200 bg-white dark:divide-zinc-800 dark:border-zinc-800 dark:bg-zinc-900">
            {tablesQuery.data?.map((table) => (
              <div
                key={table.id}
                onClick={() => setSelectedId(table.id)}
                className={`cursor-pointer px-4 py-3 text-sm transition-colors ${
                  selectedId === table.id ? "bg-indigo-50/60 dark:bg-indigo-500/10" : "hover:bg-zinc-50 dark:hover:bg-zinc-800/50"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="min-w-0 truncate font-medium text-zinc-900 dark:text-zinc-50">
                    {table.name} <span className="text-xs font-normal text-zinc-400">v{table.version}</span>
                  </span>
                  <StatusBadge status={table.status} />
                </div>
                <div className="mt-1.5 flex items-center gap-3 text-xs text-zinc-400">
                  <span>criada {formatDateTime(table.created_at)}</span>
                  {table.status !== "active" && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        activateTable.mutate(table.id);
                      }}
                      className="inline-flex items-center gap-1 font-medium text-emerald-600 hover:underline dark:text-emerald-400"
                    >
                      <Zap className="h-3 w-3" /> Ativar
                    </button>
                  )}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      cloneTable.mutate(table.id);
                    }}
                    className="inline-flex items-center gap-1 font-medium text-zinc-600 hover:underline dark:text-zinc-300"
                  >
                    <Copy className="h-3 w-3" /> Clonar
                  </button>
                </div>
              </div>
            ))}
            {tablesQuery.data?.length === 0 && (
              <p className="px-4 py-6 text-center text-sm text-zinc-400">Nenhuma tabela criada ainda.</p>
            )}
          </div>
        </div>

        <div className="space-y-4">
          <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">Regras</h2>
          {!selectedId && (
            <p className="rounded-xl border border-dashed border-zinc-300 px-4 py-8 text-center text-sm text-zinc-400 dark:border-zinc-700">
              Selecione uma tabela à esquerda para ver ou editar as regras.
            </p>
          )}
          {selectedId && (
            <>
              <RuleForm tableId={selectedId} carriers={carriersList} tables={tablesForRedirect} />

              <div className="divide-y divide-zinc-100 rounded-xl border border-zinc-200 bg-white dark:divide-zinc-800 dark:border-zinc-800 dark:bg-zinc-900">
                {detailQuery.data?.rules.map((rule) => (
                  <div key={rule.id} className="px-4 py-3 text-sm">
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="rounded-md bg-zinc-100 px-2 py-0.5 font-mono text-xs text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300">
                          {rule.prefix}
                        </span>
                        {rule.account_id && (
                          <span className="text-xs text-zinc-400">conta: {rule.account_id.slice(0, 8)}</span>
                        )}
                      </div>
                      <button
                        onClick={() => deleteRule.mutate(rule.id)}
                        className="shrink-0 rounded-md p-1 text-zinc-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-900/20"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <div className="flex flex-wrap gap-4">
                      {rule.positions.map((position) => (
                        <div key={position.id} className="flex flex-col gap-1">
                          <span className="text-[10px] font-semibold uppercase text-zinc-400">
                            Posição {position.position}
                          </span>
                          <PositionBadge position={position} carriers={carriersList} tables={tablesForRedirect} />
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
                {detailQuery.data?.rules.length === 0 && (
                  <p className="px-4 py-6 text-center text-sm text-zinc-400">Sem regras ainda.</p>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
