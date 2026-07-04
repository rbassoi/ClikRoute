"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Building2, FileSignature, Plus, Radio, Trash2, Wallet } from "lucide-react";
import { api } from "@/lib/api";
import { Carrier } from "@/lib/types";
import { formatDateTime } from "@/lib/format";
import { AccountsTab } from "@/components/carriers/AccountsTab";
import { AgreementsTab } from "@/components/carriers/AgreementsTab";

type Tab = "perfil" | "contas" | "agreements";

type ProfileDraft = {
  name: string;
  tech_identifier: string;
  webhook_enabled: boolean;
  webhook_secret: string;
  country: string;
  region: string;
  address: string;
  comments: string;
  contract_company: string;
  credibility: string;
  is_trusted_customer: boolean;
  inbound_traffic_allowed: boolean;
  outbound_traffic_allowed: boolean;
  is_test: boolean;
  self_signed_up: boolean;
};

function draftFromCarrier(carrier: Carrier): ProfileDraft {
  return {
    name: carrier.name,
    tech_identifier: carrier.tech_identifier,
    webhook_enabled: carrier.webhook_enabled,
    webhook_secret: "",
    country: carrier.country ?? "",
    region: carrier.region ?? "",
    address: carrier.address ?? "",
    comments: carrier.comments ?? "",
    contract_company: carrier.contract_company ?? "",
    credibility: carrier.credibility !== null ? String(carrier.credibility) : "",
    is_trusted_customer: carrier.is_trusted_customer,
    inbound_traffic_allowed: carrier.inbound_traffic_allowed,
    outbound_traffic_allowed: carrier.outbound_traffic_allowed,
    is_test: carrier.is_test,
    self_signed_up: carrier.self_signed_up,
  };
}

const TABS: { id: Tab; label: string; icon: typeof Building2 }[] = [
  { id: "perfil", label: "Perfil", icon: Building2 },
  { id: "contas", label: "Contas", icon: Wallet },
  { id: "agreements", label: "Agreements", icon: FileSignature },
];

export default function CarriersPage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("perfil");
  const [name, setName] = useState("");
  const [techIdentifier, setTechIdentifier] = useState("");
  const [draft, setDraft] = useState<ProfileDraft | null>(null);

  const carriersQuery = useQuery({
    queryKey: ["carriers"],
    queryFn: () => api.get<Carrier[]>("/carriers"),
  });

  const selected = carriersQuery.data?.find((c) => c.id === selectedId) ?? null;

  function selectCarrier(carrier: Carrier) {
    setSelectedId(carrier.id);
    setTab("perfil");
    setDraft(draftFromCarrier(carrier));
  }

  const createCarrier = useMutation({
    mutationFn: () => api.post<Carrier>("/carriers", { name, tech_identifier: techIdentifier }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["carriers"] });
      setName("");
      setTechIdentifier("");
    },
  });

  const updateCarrier = useMutation({
    mutationFn: () => {
      if (!draft) return Promise.reject(new Error("Nada selecionado"));
      return api.patch<Carrier>(`/carriers/${selectedId}`, {
        name: draft.name,
        tech_identifier: draft.tech_identifier,
        webhook_enabled: draft.webhook_enabled,
        ...(draft.webhook_secret ? { webhook_secret: draft.webhook_secret } : {}),
        country: draft.country || null,
        region: draft.region || null,
        address: draft.address || null,
        comments: draft.comments || null,
        contract_company: draft.contract_company || null,
        credibility: draft.credibility ? Number(draft.credibility) : null,
        is_trusted_customer: draft.is_trusted_customer,
        inbound_traffic_allowed: draft.inbound_traffic_allowed,
        outbound_traffic_allowed: draft.outbound_traffic_allowed,
        is_test: draft.is_test,
        self_signed_up: draft.self_signed_up,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["carriers"] });
      setDraft((d) => (d ? { ...d, webhook_secret: "" } : d));
    },
  });

  const deleteCarrier = useMutation({
    mutationFn: (id: string) => api.del(`/carriers/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["carriers"] });
      setSelectedId(null);
      setDraft(null);
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-500/10 dark:text-indigo-400">
          <Building2 className="h-5 w-5" />
        </span>
        <div>
          <h1 className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">Operadoras</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Cadastro das operadoras de atacado (carriers): perfil, contas multi-moeda e agreements.
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
          <div className="flex gap-2 rounded-xl border border-zinc-200 bg-white p-3 dark:border-zinc-800 dark:bg-zinc-900">
            <input
              placeholder="Nome (ex: Claro SP)"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="flex-1 rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
            />
            <input
              placeholder="tech_identifier"
              value={techIdentifier}
              onChange={(e) => setTechIdentifier(e.target.value)}
              className="flex-1 rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
            />
            <button
              disabled={!name || !techIdentifier || createCarrier.isPending}
              onClick={() => createCarrier.mutate()}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" /> Criar
            </button>
          </div>

          <div className="divide-y divide-zinc-100 rounded-xl border border-zinc-200 bg-white dark:divide-zinc-800 dark:border-zinc-800 dark:bg-zinc-900">
            {carriersQuery.data?.map((carrier) => (
              <div
                key={carrier.id}
                onClick={() => selectCarrier(carrier)}
                className={`cursor-pointer px-4 py-3 text-sm transition-colors ${
                  selectedId === carrier.id
                    ? "bg-indigo-50/60 dark:bg-indigo-500/10"
                    : "hover:bg-zinc-50 dark:hover:bg-zinc-800/50"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="min-w-0 truncate font-medium text-zinc-900 dark:text-zinc-50">
                    {carrier.name}
                  </span>
                  <div className="flex shrink-0 items-center gap-1.5">
                    {carrier.is_test && (
                      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">
                        teste
                      </span>
                    )}
                    {carrier.webhook_enabled && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
                        <Radio className="h-3 w-3" /> webhook
                      </span>
                    )}
                  </div>
                </div>
                <div className="mt-0.5 flex items-center gap-2 text-xs text-zinc-400">
                  <span className="font-mono">{carrier.tech_identifier}</span>
                  {carrier.country && <span>· {carrier.country}</span>}
                  <span>· criada {formatDateTime(carrier.created_at)}</span>
                </div>
              </div>
            ))}
            {carriersQuery.data?.length === 0 && (
              <p className="px-4 py-6 text-center text-sm text-zinc-400">Nenhuma operadora cadastrada ainda.</p>
            )}
          </div>
        </div>

        <div className="space-y-4">
          <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">Detalhes</h2>
          {!selected && (
            <p className="rounded-xl border border-dashed border-zinc-300 px-4 py-8 text-center text-sm text-zinc-400 dark:border-zinc-700">
              Selecione uma operadora à esquerda para editar.
            </p>
          )}
          {selected && draft && (
            <div className="space-y-3">
              <div className="flex gap-1 rounded-lg border border-zinc-200 bg-white p-1 dark:border-zinc-800 dark:bg-zinc-900">
                {TABS.map(({ id, label, icon: Icon }) => (
                  <button
                    key={id}
                    onClick={() => setTab(id)}
                    className={`flex flex-1 items-center justify-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-medium transition-colors ${
                      tab === id
                        ? "bg-indigo-600 text-white"
                        : "text-zinc-500 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" /> {label}
                  </button>
                ))}
              </div>

              {tab === "perfil" && (
                <div className="space-y-3 rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Nome</label>
                      <input
                        value={draft.name}
                        onChange={(e) => setDraft({ ...draft, name: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">
                        tech_identifier
                      </label>
                      <input
                        value={draft.tech_identifier}
                        onChange={(e) => setDraft({ ...draft, tech_identifier: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm font-mono dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">País</label>
                      <input
                        value={draft.country}
                        onChange={(e) => setDraft({ ...draft, country: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Região</label>
                      <input
                        value={draft.region}
                        onChange={(e) => setDraft({ ...draft, region: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                    <div className="col-span-2">
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Endereço</label>
                      <input
                        value={draft.address}
                        onChange={(e) => setDraft({ ...draft, address: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                    <div className="col-span-2">
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">
                        Empresa contratante
                      </label>
                      <input
                        value={draft.contract_company}
                        onChange={(e) => setDraft({ ...draft, contract_company: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">
                        Credibilidade (0-100, estimativa)
                      </label>
                      <input
                        type="number"
                        min={0}
                        max={100}
                        value={draft.credibility}
                        onChange={(e) => setDraft({ ...draft, credibility: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                    <div className="col-span-2">
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">
                        Comentários
                      </label>
                      <textarea
                        value={draft.comments}
                        onChange={(e) => setDraft({ ...draft, comments: e.target.value })}
                        rows={2}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-x-2 gap-y-1.5 border-t border-zinc-100 pt-3 dark:border-zinc-800">
                    <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                      <input
                        type="checkbox"
                        checked={draft.is_trusted_customer}
                        onChange={(e) => setDraft({ ...draft, is_trusted_customer: e.target.checked })}
                        className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      Cliente confiável
                    </label>
                    <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                      <input
                        type="checkbox"
                        checked={draft.is_test}
                        onChange={(e) => setDraft({ ...draft, is_test: e.target.checked })}
                        className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      É teste
                    </label>
                    <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                      <input
                        type="checkbox"
                        checked={draft.inbound_traffic_allowed}
                        onChange={(e) => setDraft({ ...draft, inbound_traffic_allowed: e.target.checked })}
                        className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      Tráfego inbound permitido
                    </label>
                    <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                      <input
                        type="checkbox"
                        checked={draft.outbound_traffic_allowed}
                        onChange={(e) => setDraft({ ...draft, outbound_traffic_allowed: e.target.checked })}
                        className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      Tráfego outbound permitido
                    </label>
                    <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                      <input
                        type="checkbox"
                        checked={draft.self_signed_up}
                        onChange={(e) => setDraft({ ...draft, self_signed_up: e.target.checked })}
                        className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      Auto-cadastro
                    </label>
                  </div>

                  <label className="flex items-center gap-2 border-t border-zinc-100 pt-3 text-sm text-zinc-700 dark:border-zinc-800 dark:text-zinc-300">
                    <input
                      type="checkbox"
                      checked={draft.webhook_enabled}
                      onChange={(e) => setDraft({ ...draft, webhook_enabled: e.target.checked })}
                      className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
                    />
                    Webhook habilitado (Fase 2 / FreeSWITCH)
                  </label>
                  {draft.webhook_enabled && (
                    <div>
                      <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">
                        Novo webhook secret (deixe em branco para manter o atual)
                      </label>
                      <input
                        value={draft.webhook_secret}
                        onChange={(e) => setDraft({ ...draft, webhook_secret: e.target.value })}
                        className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
                      />
                    </div>
                  )}

                  <div className="flex gap-2 pt-1">
                    <button
                      disabled={updateCarrier.isPending}
                      onClick={() => updateCarrier.mutate()}
                      className="flex-1 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
                    >
                      Salvar
                    </button>
                    <button
                      disabled={deleteCarrier.isPending}
                      onClick={() => {
                        if (confirm(`Remover a operadora "${selected.name}"? Isso também remove seus tarifários.`)) {
                          deleteCarrier.mutate(selected.id);
                        }
                      }}
                      className="inline-flex items-center gap-1.5 rounded-md border border-red-200 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50 dark:border-red-900/40 dark:text-red-400 dark:hover:bg-red-900/20"
                    >
                      <Trash2 className="h-4 w-4" /> Remover
                    </button>
                  </div>
                </div>
              )}

              {tab === "contas" && <AccountsTab carrierId={selected.id} />}
              {tab === "agreements" && <AgreementsTab carrierId={selected.id} />}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
