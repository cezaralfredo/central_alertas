"use client";

import { useEffect, useState } from "react";
import { Check, Copy, Play, ShieldAlert, UserCheck, Wrench, X } from "lucide-react";
import { apiFetch, IncidentWithContext } from "@/lib/api";

const SCOPE_BADGE: Record<string, { label: string; style: string }> = {
  REPRESENTANTE: {
    label: "SEU ESCOPO (Representante — Remoto)",
    style: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
  },
  TI_POSTO: {
    label: "CAMADA TI DO POSTO (Infra / Rede Local)",
    style: "bg-amber-500/15 text-amber-300 border-amber-500/40",
  },
  TECNICO_BOMBA: {
    label: "ASSISTÊNCIA DE BOMBAS / TANQUES (Presencial)",
    style: "bg-orange-500/15 text-orange-300 border-orange-500/40",
  },
  CONTADOR: {
    label: "CONTABILIDADE / REGRAS TRIBUTÁRIAS SEFAZ-CE",
    style: "bg-sky-500/15 text-sky-300 border-sky-500/40",
  },
  OPERADORA: {
    label: "OPERADORA DE INTERNET / LINK EXTERNO",
    style: "bg-purple-500/15 text-purple-300 border-purple-500/40",
  },
};

export default function IncidentsPage() {
  const [items, setItems] = useState<IncidentWithContext[]>([]);
  const [filter, setFilter] = useState<"ALL" | "MINE" | "THIRD_PARTY">("ALL");
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = async () => {
    const res = await apiFetch<IncidentWithContext[]>("/api/v1/incidents");
    setItems(res);
  };

  useEffect(() => {
    load();
  }, []);

  const filtered = items.filter((it) => {
    if (filter === "MINE") return it.incident.responsible_party === "REPRESENTANTE";
    if (filter === "THIRD_PARTY") return it.incident.responsible_party !== "REPRESENTANTE";
    return true;
  });

  const handleCopy = async (id: number, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleApproveAndExecute = async (approvalId: number) => {
    setBusyId(approvalId);
    try {
      await apiFetch(`/api/v1/approvals/${approvalId}/execute-simulated`, { method: "POST" });
      await load();
    } finally {
      setBusyId(null);
    }
  };

  const handleReject = async (approvalId: number) => {
    setBusyId(approvalId);
    try {
      await apiFetch(`/api/v1/approvals/${approvalId}/reject`, {
        method: "POST",
        body: JSON.stringify({ decided_by: "Representante Fortaleza", channel: "DASHBOARD" }),
      });
      await load();
    } finally {
      setBusyId(null);
    }
  };

  const handleResolve = async (incidentId: number) => {
    await apiFetch(`/api/v1/incidents/${incidentId}/resolve`, { method: "POST" });
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Triagem de Incidentes & Aprovação Humana</h1>
          <p className="text-sm text-slate-400">
            Os agentes de IA isolam a camada afetada, mascaram logs (LGPD), separam o seu escopo do TI do posto e aguardam seu clique para ações remotas.
          </p>
        </div>

        <div className="flex items-center gap-2 bg-slate-900 p-1 rounded-lg border border-slate-800 text-xs">
          <button
            onClick={() => setFilter("ALL")}
            className={`px-3 py-1.5 rounded-md font-medium ${filter === "ALL" ? "bg-slate-800 text-white" : "text-slate-400"}`}
          >
            Todos ({items.length})
          </button>
          <button
            onClick={() => setFilter("MINE")}
            className={`px-3 py-1.5 rounded-md font-medium ${filter === "MINE" ? "bg-emerald-500/20 text-emerald-300" : "text-slate-400"}`}
          >
            Meu Escopo
          </button>
          <button
            onClick={() => setFilter("THIRD_PARTY")}
            className={`px-3 py-1.5 rounded-md font-medium ${filter === "THIRD_PARTY" ? "bg-amber-500/20 text-amber-300" : "text-slate-400"}`}
          >
            TI do Posto / Terceiros
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {filtered.map(({ incident, station_name, station_neighborhood, has_local_it, approval }) => {
          const scope = SCOPE_BADGE[incident.responsible_party] || {
            label: incident.responsible_party,
            style: "bg-slate-800 text-slate-200 border-slate-700",
          };

          return (
            <div key={incident.id} className="rounded-xl border border-slate-800 bg-slate-900/75 p-5 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2 mb-1.5">
                    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${scope.style}`}>
                      {scope.label}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-[11px] text-slate-300 font-mono">
                      Camada: {incident.layer}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-[11px] text-slate-400">
                      {incident.requires_onsite ? "Exige Ação no Local" : "100% Remoto"}
                    </span>
                    {!has_local_it && incident.responsible_party === "TI_POSTO" && (
                      <span className="px-2 py-0.5 rounded bg-rose-500/15 border border-rose-500/30 text-[11px] text-rose-300">
                        Posto sem TI fixo — Não assuma sem OS avulsa!
                      </span>
                    )}
                  </div>
                  <h2 className="text-lg font-bold text-white">
                    {station_name} ({station_neighborhood}) — {incident.title}
                  </h2>
                  <p className="text-xs text-slate-400 mt-0.5">Sintoma: {incident.symptom}</p>
                </div>

                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-1 rounded bg-slate-800 text-xs font-semibold text-slate-200">
                    {incident.status}
                  </span>
                  {incident.status !== "RESOLVED" && (
                    <button
                      onClick={() => handleResolve(incident.id)}
                      className="px-2.5 py-1 rounded border border-slate-700 hover:bg-slate-800 text-xs text-slate-300"
                    >
                      Concluir
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg bg-slate-950/70 border border-slate-800/80 p-3.5">
                  <div className="font-semibold text-slate-300 mb-1 flex items-center gap-1.5">
                    <ShieldAlert className="h-3.5 w-3.5 text-emerald-400" /> Diagnóstico Causa Raiz (IA: {incident.llm_provider_used})
                  </div>
                  <p className="text-slate-300 leading-relaxed">{incident.root_cause}</p>
                </div>
                <div className="rounded-lg bg-slate-950/70 border border-slate-800/80 p-3.5">
                  <div className="font-semibold text-slate-300 mb-1 flex items-center gap-1.5">
                    <Wrench className="h-3.5 w-3.5 text-amber-400" /> Plano de Ação Recomendado
                  </div>
                  <p className="text-slate-300 leading-relaxed">{incident.recommended_action}</p>
                </div>
              </div>

              {incident.sanitized_log_excerpt && (
                <div className="rounded-lg bg-black/50 border border-slate-800 p-3 font-mono text-[11px] text-slate-300 overflow-x-auto">
                  <div className="text-slate-500 mb-1">Log Sanitizado (Filtro LGPD Ativo):</div>
                  {incident.sanitized_log_excerpt}
                </div>
              )}

              {/* Human-in-the-loop Approval Box */}
              {approval && approval.status === "PENDING" && (
                <div className="rounded-lg border border-emerald-500/40 bg-emerald-950/25 p-4 flex flex-wrap items-center justify-between gap-4">
                  <div className="text-xs">
                    <div className="font-bold text-emerald-300 flex items-center gap-1.5">
                      <UserCheck className="h-4 w-4" /> Ação Remota Segura Disponível (Aprovação Obrigatória)
                    </div>
                    <div className="text-slate-300 mt-0.5">
                      Comando MCP: <code>{approval.command_name}</code> → Alvo na Whitelist: <code>{approval.target_name}</code>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      disabled={busyId === approval.id}
                      onClick={() => handleApproveAndExecute(approval.id)}
                      className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5 disabled:opacity-50"
                    >
                      <Play className="h-3.5 w-3.5" /> Autorizar e Executar Agora
                    </button>
                    <button
                      disabled={busyId === approval.id}
                      onClick={() => handleReject(approval.id)}
                      className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 flex items-center gap-1"
                    >
                      <X className="h-3.5 w-3.5" /> Rejeitar
                    </button>
                  </div>
                </div>
              )}

              {approval && approval.execution_output && (
                <div className="rounded-lg border border-emerald-500/30 bg-emerald-950/15 p-3 text-xs text-emerald-200">
                  <strong>Resultado Auditado ({approval.status}):</strong> {approval.execution_output}
                </div>
              )}

              {/* Ready-to-send WhatsApp message */}
              {incident.dispatch_message && (
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                  <div className="flex-1 min-w-[240px]">
                    <span className="text-slate-400 font-semibold block mb-0.5">
                      Mensagem Pronta p/ WhatsApp ({incident.dispatch_target_role}):
                    </span>
                    <span className="text-slate-200 italic">&ldquo;{incident.dispatch_message}&rdquo;</span>
                  </div>
                  <button
                    onClick={() => handleCopy(incident.id, incident.dispatch_message)}
                    className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium flex items-center gap-1.5"
                  >
                    {copiedId === incident.id ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                    {copiedId === incident.id ? "Copiado!" : "Copiar Texto"}
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
