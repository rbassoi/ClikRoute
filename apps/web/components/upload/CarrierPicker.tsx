"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";

type Carrier = { id: string; name: string; tech_identifier: string };

export function CarrierPicker({
  value,
  onChange,
}: {
  value: string | null;
  onChange: (carrierId: string) => void;
}) {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [techIdentifier, setTechIdentifier] = useState("");

  const carriersQuery = useQuery({
    queryKey: ["carriers"],
    queryFn: () => api.get<Carrier[]>("/carriers"),
  });

  const createCarrier = useMutation({
    mutationFn: () => api.post<Carrier>("/carriers", { name, tech_identifier: techIdentifier }),
    onSuccess: (carrier) => {
      queryClient.invalidateQueries({ queryKey: ["carriers"] });
      onChange(carrier.id);
      setShowForm(false);
      setName("");
      setTechIdentifier("");
    },
  });

  return (
    <div className="mb-3 space-y-2">
      <div className="flex items-center gap-2">
        <select
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className="min-w-0 flex-1 truncate rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-100"
        >
          <option value="" disabled>
            Selecione a operadora...
          </option>
          {carriersQuery.data?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} ({c.tech_identifier})
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={() => setShowForm((v) => !v)}
          className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-zinc-300 px-2.5 py-1.5 text-xs font-medium text-zinc-600 hover:bg-zinc-50 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
        >
          <Plus className="h-3.5 w-3.5" /> Nova
        </button>
      </div>
      {showForm && (
        <div className="flex gap-2 rounded-md border border-zinc-200 p-2 dark:border-zinc-800">
          <input
            placeholder="Nome"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="flex-1 rounded border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
          />
          <input
            placeholder="tech_identifier"
            value={techIdentifier}
            onChange={(e) => setTechIdentifier(e.target.value)}
            className="flex-1 rounded border border-zinc-300 px-2 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
          />
          <button
            type="button"
            disabled={!name || !techIdentifier || createCarrier.isPending}
            onClick={() => createCarrier.mutate()}
            className="shrink-0 rounded-md bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            Criar
          </button>
        </div>
      )}
    </div>
  );
}
