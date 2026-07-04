"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Plus, Trash2, Wand2 } from "lucide-react";
import { api } from "@/lib/api";
import { PatternSuggestion, RoutingPositionAction } from "@/lib/types";

type Carrier = { id: string; name: string };
type Table = { id: string; name: string };

type PositionDraft = {
  position: number;
  action: RoutingPositionAction;
  redirectTableId: string;
  carriers: { carrierId: string; weight: number }[];
};

const PATTERNS: { value: "lowest_cost" | "fastest" | "slowest"; label: string }[] = [
  { value: "lowest_cost", label: "Menor custo" },
  { value: "fastest", label: "Mais rápida" },
  { value: "slowest", label: "Mais demorada" },
];

function emptyPosition(position: number): PositionDraft {
  return { position, action: "route", redirectTableId: "", carriers: [{ carrierId: "", weight: 100 }] };
}

export function RuleForm({
  tableId,
  carriers,
  tables,
}: {
  tableId: string;
  carriers: Carrier[];
  tables: Table[];
}) {
  const queryClient = useQueryClient();
  const [prefix, setPrefix] = useState("");
  const [accountId, setAccountId] = useState("");
  const [positions, setPositions] = useState<PositionDraft[]>([emptyPosition(1)]);
  const [patternLoading, setPatternLoading] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  function updatePosition(index: number, patch: Partial<PositionDraft>) {
    setPositions((prev) => prev.map((p, i) => (i === index ? { ...p, ...patch } : p)));
  }

  function addPosition() {
    setPositions((prev) => [...prev, emptyPosition(prev.length + 1)]);
  }

  function removePosition(index: number) {
    setPositions((prev) => prev.filter((_, i) => i !== index).map((p, i) => ({ ...p, position: i + 1 })));
  }

  function addCarrierToPosition(index: number) {
    updatePosition(index, {
      carriers: [...positions[index].carriers, { carrierId: "", weight: 0 }],
    });
  }

  function removeCarrierFromPosition(index: number, carrierIndex: number) {
    updatePosition(index, {
      carriers: positions[index].carriers.filter((_, i) => i !== carrierIndex),
    });
  }

  async function applyPattern(pattern: "lowest_cost" | "fastest" | "slowest") {
    if (!prefix) {
      setFormError("Digite o prefixo antes de usar um padrão");
      return;
    }
    setPatternLoading(pattern);
    setFormError(null);
    try {
      const suggestions = await api.get<PatternSuggestion[]>(
        `/routing-tables/pattern-suggestions?prefix=${prefix}&pattern=${pattern}&limit=1`
      );
      if (suggestions.length === 0) {
        setFormError(
          pattern === "lowest_cost"
            ? "Nenhuma tarifa cadastrada para esse prefixo."
            : "Sem chamadas históricas para esse prefixo ainda (a métrica vem da duração média real de CDRs já processados)."
        );
        return;
      }
      updatePosition(0, {
        action: "route",
        carriers: [{ carrierId: suggestions[0].carrier_id, weight: 100 }],
      });
    } catch {
      setFormError("Falha ao buscar sugestão");
    } finally {
      setPatternLoading(null);
    }
  }

  const createRule = useMutation({
    mutationFn: () =>
      api.post(`/routing-tables/${tableId}/rules`, {
        prefix,
        account_id: accountId || null,
        positions: positions.map((p) => ({
          position: p.position,
          action: p.action,
          redirect_table_id: p.action === "redirect" ? p.redirectTableId || null : null,
          carriers:
            p.action === "route"
              ? p.carriers.filter((c) => c.carrierId).map((c) => ({ carrier_id: c.carrierId, weight_percent: c.weight }))
              : [],
        })),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["routing-tables", tableId] });
      setPrefix("");
      setAccountId("");
      setPositions([emptyPosition(1)]);
      setFormError(null);
    },
    onError: (err) => {
      setFormError(err instanceof Error ? err.message : "Falha ao criar regra");
    },
  });

  return (
    <div className="space-y-3 rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex gap-2">
        <input
          placeholder="Prefixo"
          value={prefix}
          onChange={(e) => setPrefix(e.target.value)}
          className="w-28 rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
        />
        <input
          placeholder="account_id (opcional — regra específica de cliente)"
          value={accountId}
          onChange={(e) => setAccountId(e.target.value)}
          className="flex-1 rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
        />
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-zinc-400">Preencher posição 1 com padrão:</span>
        {PATTERNS.map((p) => (
          <button
            key={p.value}
            type="button"
            disabled={patternLoading !== null}
            onClick={() => applyPattern(p.value)}
            className="inline-flex items-center gap-1 rounded-md border border-zinc-300 px-2 py-1 text-xs font-medium text-zinc-600 hover:bg-zinc-50 disabled:opacity-50 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
          >
            <Wand2 className="h-3 w-3" /> {patternLoading === p.value ? "..." : p.label}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {positions.map((pos, index) => {
          const totalWeight = pos.carriers.reduce((sum, c) => sum + (Number(c.weight) || 0), 0);
          return (
            <div key={index} className="rounded-lg border border-zinc-100 p-3 dark:border-zinc-800">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-semibold text-zinc-500">Posição {pos.position}</span>
                <div className="flex items-center gap-2">
                  <select
                    value={pos.action}
                    onChange={(e) => updatePosition(index, { action: e.target.value as RoutingPositionAction })}
                    className="rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
                  >
                    <option value="route">Rota</option>
                    <option value="block">Bloquear</option>
                    <option value="redirect">Redirecionar</option>
                  </select>
                  {positions.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removePosition(index)}
                      className="rounded-md p-1 text-zinc-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-900/20"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>

              {pos.action === "route" && (
                <div className="space-y-2">
                  {pos.carriers.map((c, carrierIndex) => (
                    <div key={carrierIndex} className="flex gap-2">
                      <select
                        value={c.carrierId}
                        onChange={(e) => {
                          const next = [...pos.carriers];
                          next[carrierIndex] = { ...c, carrierId: e.target.value };
                          updatePosition(index, { carriers: next });
                        }}
                        className="min-w-0 flex-1 truncate rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
                      >
                        <option value="" disabled>
                          Operadora...
                        </option>
                        {carriers.map((carrier) => (
                          <option key={carrier.id} value={carrier.id}>
                            {carrier.name}
                          </option>
                        ))}
                      </select>
                      <input
                        type="number"
                        value={c.weight}
                        onChange={(e) => {
                          const next = [...pos.carriers];
                          next[carrierIndex] = { ...c, weight: Number(e.target.value) };
                          updatePosition(index, { carriers: next });
                        }}
                        className="w-16 rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
                      />
                      <span className="self-center text-xs text-zinc-400">%</span>
                      {pos.carriers.length > 1 && (
                        <button
                          type="button"
                          onClick={() => removeCarrierFromPosition(index, carrierIndex)}
                          className="rounded-md p-1 text-zinc-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-900/20"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  ))}
                  <div className="flex items-center justify-between">
                    <button
                      type="button"
                      onClick={() => addCarrierToPosition(index)}
                      className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                    >
                      <Plus className="h-3 w-3" /> Split (adicionar operadora)
                    </button>
                    <span className={`text-xs font-medium ${totalWeight === 100 ? "text-emerald-600" : "text-red-500"}`}>
                      soma: {totalWeight}%
                    </span>
                  </div>
                </div>
              )}

              {pos.action === "redirect" && (
                <select
                  value={pos.redirectTableId}
                  onChange={(e) => updatePosition(index, { redirectTableId: e.target.value })}
                  className="w-full rounded-md border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
                >
                  <option value="" disabled>
                    Tabela alvo...
                  </option>
                  {tables
                    .filter((t) => t.id !== tableId)
                    .map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.name}
                      </option>
                    ))}
                </select>
              )}
            </div>
          );
        })}
      </div>

      <button
        type="button"
        onClick={addPosition}
        className="inline-flex items-center gap-1 text-xs font-medium text-zinc-500 hover:underline dark:text-zinc-400"
      >
        <Plus className="h-3 w-3" /> Adicionar posição
      </button>

      {formError && <p className="text-xs text-red-600 dark:text-red-400">{formError}</p>}

      <button
        type="button"
        disabled={!prefix || createRule.isPending}
        onClick={() => createRule.mutate()}
        className="inline-flex w-full items-center justify-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
      >
        <Plus className="h-4 w-4" /> Criar regra
      </button>
    </div>
  );
}
