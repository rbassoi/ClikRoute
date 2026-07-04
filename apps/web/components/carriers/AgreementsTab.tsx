"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, FileText, Plus, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { CarrierAccount, CarrierAgreement } from "@/lib/types";
import { formatDate } from "@/lib/format";

function toIsoDate(value: string): string {
  return new Date(`${value}T00:00:00Z`).toISOString();
}

function toDateInput(iso: string): string {
  return iso.slice(0, 10);
}

type Draft = {
  agreement_code: string;
  company_registered_name: string;
  carrier_account_id: string;
  incoming: boolean;
  outgoing: boolean;
  is_active: boolean;
  start_date: string;
  end_date: string;
  attachment_link: string;
  document_link: string;
};

const emptyDraft: Draft = {
  agreement_code: "",
  company_registered_name: "",
  carrier_account_id: "",
  incoming: false,
  outgoing: true,
  is_active: true,
  start_date: "",
  end_date: "",
  attachment_link: "",
  document_link: "",
};

function draftFromAgreement(agreement: CarrierAgreement): Draft {
  return {
    agreement_code: agreement.agreement_code ?? "",
    company_registered_name: agreement.company_registered_name ?? "",
    carrier_account_id: agreement.carrier_account_id ?? "",
    incoming: agreement.incoming,
    outgoing: agreement.outgoing,
    is_active: agreement.is_active,
    start_date: toDateInput(agreement.start_date),
    end_date: toDateInput(agreement.end_date),
    attachment_link: agreement.attachment_link ?? "",
    document_link: agreement.document_link ?? "",
  };
}

function payloadFromDraft(draft: Draft) {
  return {
    agreement_code: draft.agreement_code || null,
    company_registered_name: draft.company_registered_name || null,
    carrier_account_id: draft.carrier_account_id || null,
    incoming: draft.incoming,
    outgoing: draft.outgoing,
    is_active: draft.is_active,
    start_date: toIsoDate(draft.start_date),
    end_date: toIsoDate(draft.end_date),
    attachment_link: draft.attachment_link || null,
    document_link: draft.document_link || null,
  };
}

function DraftFields({
  draft,
  setDraft,
  accounts,
}: {
  draft: Draft;
  setDraft: (updater: (d: Draft) => Draft) => void;
  accounts: CarrierAccount[];
}) {
  return (
    <div className="space-y-2">
      <div className="grid grid-cols-2 gap-2">
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Código do acordo</label>
          <input
            value={draft.agreement_code}
            onChange={(e) => setDraft((d) => ({ ...d, agreement_code: e.target.value }))}
            className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Razão social</label>
          <input
            value={draft.company_registered_name}
            onChange={(e) => setDraft((d) => ({ ...d, company_registered_name: e.target.value }))}
            className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Início da vigência</label>
          <input
            type="date"
            value={draft.start_date}
            onChange={(e) => setDraft((d) => ({ ...d, start_date: e.target.value }))}
            className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Fim da vigência</label>
          <input
            type="date"
            value={draft.end_date}
            onChange={(e) => setDraft((d) => ({ ...d, end_date: e.target.value }))}
            className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Link de anexo</label>
          <input
            value={draft.attachment_link}
            onChange={(e) => setDraft((d) => ({ ...d, attachment_link: e.target.value }))}
            className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">Link do documento</label>
          <input
            value={draft.document_link}
            onChange={(e) => setDraft((d) => ({ ...d, document_link: e.target.value }))}
            className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          />
        </div>
      </div>

      {accounts.length > 0 && (
        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600 dark:text-zinc-300">
            Conta vinculada (opcional)
          </label>
          <select
            value={draft.carrier_account_id}
            onChange={(e) => setDraft((d) => ({ ...d, carrier_account_id: e.target.value }))}
            className="w-full rounded-md border border-zinc-300 px-2 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
          >
            <option value="">Nenhuma</option>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.currency}
                {a.is_default ? " (padrão)" : ""}
              </option>
            ))}
          </select>
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        <label className="flex items-center gap-1.5 text-sm text-zinc-700 dark:text-zinc-300">
          <input
            type="checkbox"
            checked={draft.incoming}
            onChange={(e) => setDraft((d) => ({ ...d, incoming: e.target.checked }))}
            className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
          />
          Incoming
        </label>
        <label className="flex items-center gap-1.5 text-sm text-zinc-700 dark:text-zinc-300">
          <input
            type="checkbox"
            checked={draft.outgoing}
            onChange={(e) => setDraft((d) => ({ ...d, outgoing: e.target.checked }))}
            className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
          />
          Outgoing
        </label>
        <label className="flex items-center gap-1.5 text-sm text-zinc-700 dark:text-zinc-300">
          <input
            type="checkbox"
            checked={draft.is_active}
            onChange={(e) => setDraft((d) => ({ ...d, is_active: e.target.checked }))}
            className="h-4 w-4 rounded border-zinc-300 text-indigo-600 focus:ring-indigo-500"
          />
          Ativo
        </label>
      </div>
    </div>
  );
}

function AgreementCard({
  carrierId,
  agreement,
  accounts,
}: {
  carrierId: string;
  agreement: CarrierAgreement;
  accounts: CarrierAccount[];
}) {
  const queryClient = useQueryClient();
  const [expanded, setExpanded] = useState(false);
  const [draft, setDraft] = useState<Draft>(() => draftFromAgreement(agreement));
  const [error, setError] = useState<string | null>(null);

  function toggleExpanded() {
    if (!expanded) setDraft(draftFromAgreement(agreement));
    setExpanded((v) => !v);
  }

  const updateAgreement = useMutation({
    mutationFn: () => api.patch(`/carriers/${carrierId}/agreements/${agreement.id}`, payloadFromDraft(draft)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["carriers", carrierId, "agreements"] });
      setExpanded(false);
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Falha ao salvar acordo"),
  });

  const deleteAgreement = useMutation({
    mutationFn: () => api.del(`/carriers/${carrierId}/agreements/${agreement.id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["carriers", carrierId, "agreements"] }),
  });

  const account = accounts.find((a) => a.id === agreement.carrier_account_id);

  return (
    <div className="rounded-xl border border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex items-center justify-between gap-2 p-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium text-zinc-900 dark:text-zinc-50">
              {agreement.agreement_code || agreement.company_registered_name || "Acordo sem código"}
            </span>
            <span
              className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                agreement.is_active
                  ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300"
                  : "bg-zinc-100 text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400"
              }`}
            >
              {agreement.is_active ? "ativo" : "inativo"}
            </span>
            {agreement.incoming && (
              <span className="rounded-full bg-sky-100 px-2 py-0.5 text-[11px] font-medium text-sky-800 dark:bg-sky-900/40 dark:text-sky-300">
                incoming
              </span>
            )}
            {agreement.outgoing && (
              <span className="rounded-full bg-violet-100 px-2 py-0.5 text-[11px] font-medium text-violet-800 dark:bg-violet-900/40 dark:text-violet-300">
                outgoing
              </span>
            )}
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-zinc-500 dark:text-zinc-400">
            <span>
              {formatDate(agreement.start_date)} — {formatDate(agreement.end_date)}
            </span>
            {account && <span>conta {account.currency}</span>}
            {agreement.document_link && (
              <a
                href={agreement.document_link}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-indigo-600 hover:underline dark:text-indigo-400"
              >
                <FileText className="h-3 w-3" /> documento <ExternalLink className="h-2.5 w-2.5" />
              </a>
            )}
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
            disabled={deleteAgreement.isPending}
            onClick={() => {
              if (confirm("Remover este acordo?")) deleteAgreement.mutate();
            }}
            className="rounded-md p-1.5 text-zinc-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50 dark:hover:bg-red-900/20"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>

      {expanded && (
        <div className="space-y-3 border-t border-zinc-100 p-4 dark:border-zinc-800">
          <DraftFields draft={draft} setDraft={setDraft} accounts={accounts} />
          {error && <p className="text-xs text-red-600 dark:text-red-400">{error}</p>}
          <button
            disabled={updateAgreement.isPending}
            onClick={() => {
              setError(null);
              updateAgreement.mutate();
            }}
            className="w-full rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            Salvar acordo
          </button>
        </div>
      )}
    </div>
  );
}

export function AgreementsTab({ carrierId }: { carrierId: string }) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [createError, setCreateError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);

  const agreementsQuery = useQuery({
    queryKey: ["carriers", carrierId, "agreements"],
    queryFn: () => api.get<CarrierAgreement[]>(`/carriers/${carrierId}/agreements`),
  });

  const accountsQuery = useQuery({
    queryKey: ["carriers", carrierId, "accounts"],
    queryFn: () => api.get<CarrierAccount[]>(`/carriers/${carrierId}/accounts`),
  });

  const createAgreement = useMutation({
    mutationFn: () => api.post<CarrierAgreement>(`/carriers/${carrierId}/agreements`, payloadFromDraft(draft)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["carriers", carrierId, "agreements"] });
      setDraft(emptyDraft);
      setCreateError(null);
      setShowForm(false);
    },
    onError: (err) => setCreateError(err instanceof Error ? err.message : "Falha ao criar acordo"),
  });

  const agreements = agreementsQuery.data ?? [];
  const accounts = accountsQuery.data ?? [];

  return (
    <div className="space-y-3">
      {!showForm && (
        <button
          onClick={() => setShowForm(true)}
          className="inline-flex items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500"
        >
          <Plus className="h-4 w-4" /> Novo acordo
        </button>
      )}

      {showForm && (
        <div className="space-y-3 rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
          <DraftFields draft={draft} setDraft={setDraft} accounts={accounts} />
          {createError && <p className="text-xs text-red-600 dark:text-red-400">{createError}</p>}
          <div className="flex gap-2">
            <button
              disabled={!draft.start_date || !draft.end_date || createAgreement.isPending}
              onClick={() => createAgreement.mutate()}
              className="flex-1 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              Criar acordo
            </button>
            <button
              onClick={() => {
                setShowForm(false);
                setDraft(emptyDraft);
                setCreateError(null);
              }}
              className="rounded-md border border-zinc-300 px-3 py-1.5 text-sm font-medium text-zinc-600 hover:bg-zinc-50 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
            >
              Cancelar
            </button>
          </div>
        </div>
      )}

      <div className="space-y-2">
        {agreements.map((agreement) => (
          <AgreementCard key={agreement.id} carrierId={carrierId} agreement={agreement} accounts={accounts} />
        ))}
        {agreements.length === 0 && (
          <p className="rounded-xl border border-dashed border-zinc-300 px-4 py-6 text-center text-sm text-zinc-400 dark:border-zinc-700">
            Nenhum acordo cadastrado ainda.
          </p>
        )}
      </div>
    </div>
  );
}
