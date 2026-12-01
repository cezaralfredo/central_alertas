"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  MapPin,
  ShieldCheck,
  Terminal,
  XCircle,
} from "lucide-react";
import { apiFetch } from "@/lib/api";

interface PublicApprovalBundle {
  approval: {
    id: number;
    command_name: string;
    target_name: string;
    status: string;
    decided_by: string | null;
    execution_output: string;
    created_at: string;
    executed_at: string | null;
  };
  station: {
    name: string;
    neighborhood: string;
    city: string;
    erp_system: string;
  };
  incident: {
    title: string;
    severity: string;
    layer: string;
    root_cause: string;
    recommended_action: string;
    status: string;
  };
}

export default function MobileOneClickApprovalPage() {
  const params = useParams<{ token: string }>();
  const token = params?.token || "";
  const [data, setData] = useState<PublicApprovalBundle | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [doneMessage, setDoneMessage] = useState("");

  const loadTokenDetails = async () => {
    if (!token) return;
    try {
      setLoading(true);
      setError("");
      const res = await apiFetch<PublicApprovalBundle>(`/api/v1/public-approvals/${token}`);
      setData(res);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Link inválido ou expirado.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTokenDetails();
  }, [token]);

  const handleDecision = async (action: "APPROVE_AND_EXECUTE" | "REJECT") => {
    try {
      setBusy(true);
      setError("");
      await apiFetch(`/api/v1/public-approvals/${token}/decide`, {
        method: "POST",
        body: JSON.stringify({
          action,
          decided_by: "Representante (WhatsApp Mobile 1-Clique)",
        }),
      });
      setDoneMessage(
        action === "APPROVE_AND_EXECUTE"
          ? "Comando autorizado e executado com sucesso no posto!"
          : "Solicitação rejeitada manualmente."
      );
      await loadTokenDetails();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Erro ao processar decisão.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-[85vh] flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/95 p-6 shadow-2xl space-y-5">
        {/* Brand Header */}
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <div className="text-xs font-bold tracking-wider text-white">QOS TEC • APROVAÇÃO MOBILE</div>
              <div className="text-[11px] text-slate-400">Human-in-the-Loop Auditado</div>
            </div>
          </div>
          <Link href="/" className="text-[11px] text-emerald-400 hover:underline">
            Abrir Painel
          </Link>
        </div>

        {loading ? (
          <div className="py-10 text-center text-xs text-slate-400">
            Validando token criptográfico da ação remota...
          </div>
        ) : error && !data ? (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-xs text-rose-200 space-y-2">
            <div className="font-bold flex items-center gap-1.5">
              <AlertTriangle className="h-4 w-4" />
              Link indisponível
            </div>
            <p>{error}</p>
          </div>
        ) : data ? (
          <>
            {/* Station & Incident Info */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-base font-bold text-white">{data.station.name}</span>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40">
                  {data.incident.layer}
                </span>
              </div>
              <div className="text-xs text-slate-400 flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5 text-slate-500" />
                {data.station.neighborhood || data.station.city} • {data.station.erp_system}
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2">
              <div className="text-xs font-bold text-rose-300">{data.incident.title}</div>
              <p className="text-xs text-slate-300 leading-relaxed">{data.incident.root_cause}</p>
            </div>

            {/* Whitelisted Command Box */}
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4 space-y-1.5">
              <div className="text-[11px] font-semibold text-emerald-300 flex items-center gap-1.5">
                <Terminal className="h-3.5 w-3.5" />
                Comando Seguro na Whitelist
              </div>
              <div className="font-mono text-xs text-white bg-slate-950 rounded-lg px-3 py-2 border border-slate-800">
                {data.approval.command_name} → {data.approval.target_name}
              </div>
              <p className="text-[11px] text-slate-400">
                Nenhum banco de dados, preço de bomba ou bico de pista é alterado por esta ação.
              </p>
            </div>

            {doneMessage && (
              <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/15 p-3 text-xs font-medium text-emerald-200">
                {doneMessage}
              </div>
            )}

            {error && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-500/15 p-3 text-xs text-rose-200">
                {error}
              </div>
            )}

            {/* Decision Buttons or Final Status */}
            {data.approval.status === "PENDING" || data.approval.status === "APPROVED" ? (
              <div className="space-y-2.5 pt-1">
                <button
                  onClick={() => handleDecision("APPROVE_AND_EXECUTE")}
                  disabled={busy}
                  className="w-full py-3 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-emerald-950/40 transition"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  {busy ? "Executando..." : "Autorizar e Executar Agora"}
                </button>
                <button
                  onClick={() => handleDecision("REJECT")}
                  disabled={busy}
                  className="w-full py-2.5 px-4 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold text-xs flex items-center justify-center gap-1.5 border border-slate-700 transition"
                >
                  <XCircle className="h-4 w-4 text-rose-400" />
                  Rejeitar Execução Remota
                </button>
              </div>
            ) : (
              <div className="rounded-xl border border-slate-700 bg-slate-950 p-4 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-400">Status Final:</span>
                  <span
                    className={`font-bold ${
                      data.approval.status === "EXECUTED" ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    {data.approval.status}
                  </span>
                </div>
                {data.approval.decided_by && (
                  <div className="text-[11px] text-slate-400">
                    Auditado por: <strong className="text-slate-200">{data.approval.decided_by}</strong>
                  </div>
                )}
                {data.approval.execution_output && (
                  <div className="text-[11px] font-mono text-emerald-300 bg-slate-900 p-2.5 rounded-lg border border-slate-800">
                    {data.approval.execution_output}
                  </div>
                )}
              </div>
            )}
          </>
        ) : null}
      </div>
    </div>
  );
}
