"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, BarChart3, Printer, ShieldCheck } from "lucide-react";
import { apiFetch, SLAReportResponse } from "@/lib/api";

export default function SLAReportPage() {
  const [report, setReport] = useState<SLAReportResponse | null>(null);

  useEffect(() => {
    apiFetch<SLAReportResponse>("/api/v1/sla/report").then(setReport);
  }, []);

  if (!report) {
    return <div className="text-slate-400 text-sm py-10">Calculando indicadores de SLA e escopo da carteira...</div>;
  }

  const { summary, stations } = report;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <BarChart3 className="h-6 w-6 text-emerald-400" /> Relatório Gerencial de SLA & Divisão de Escopo
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Fase 3: Comprove tecnicamente a disponibilidade do sistema e demonstre ao dono do posto quantos chamados vêm da falta de TI local, bombas ou contabilidade.
          </p>
        </div>

        <button
          onClick={() => window.print()}
          className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold text-white flex items-center gap-1.5 print:hidden"
        >
          <Printer className="h-4 w-4" /> Imprimir / Exportar PDF p/ Cliente
        </button>
      </div>

      {/* Executive Summary */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Disponibilidade Média</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{summary.average_portfolio_uptime_pct}%</div>
          <div className="text-[11px] text-slate-500">{summary.total_stations} postos monitorados</div>
        </div>
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4">
          <div className="text-xs text-emerald-300">Chamados do Sistema (Seu Escopo)</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.my_scope_incidents}</div>
          <div className="text-[11px] text-slate-400">Resolvidos remotamente</div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-4">
          <div className="text-xs text-amber-300">Falhas do TI do Posto</div>
          <div className="text-2xl font-bold text-amber-300 mt-1">{summary.ti_posto_incidents}</div>
          <div className="text-[11px] text-slate-400">Rede / Switch / Energia / USB</div>
        </div>
        <div className="rounded-xl border border-sky-500/30 bg-sky-950/20 p-4">
          <div className="text-xs text-sky-300">% Fora do Seu Escopo</div>
          <div className="text-2xl font-bold text-sky-300 mt-1">{summary.third_party_share_pct}%</div>
          <div className="text-[11px] text-slate-400">TI + Bombas + Contador + Link</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Ações IA/MCP Executadas</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.automated_actions_executed}</div>
          <div className="text-[11px] text-slate-500">Com auditoria humana</div>
        </div>
      </div>

      {/* Per-Station SLA Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900/95 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Cliente / Posto</th>
                <th className="py-3 px-4">SLA Uptime</th>
                <th className="py-3 px-4">Seu Escopo</th>
                <th className="py-3 px-4">TI do Posto</th>
                <th className="py-3 px-4">Bombas / Contab. / Link</th>
                <th className="py-3 px-4">% Remoto</th>
                <th className="py-3 px-4">Cert A1</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {stations.map((row) => (
                <tr key={row.station_id} className="hover:bg-slate-800/30">
                  <td className="py-3.5 px-4">
                    <div className="font-bold text-white text-sm">{row.station_name}</div>
                    <div className="text-[11px] text-slate-400">
                      {row.neighborhood} • {row.brand} • {row.has_local_it ? "Com TI Fixo" : "Sem TI Fixo"}
                    </div>
                  </td>
                  <td className="py-3.5 px-4 font-bold text-emerald-400">{row.estimated_uptime_pct}%</td>
                  <td className="py-3.5 px-4 text-slate-200 font-semibold">{row.my_scope_count}</td>
                  <td className="py-3.5 px-4">
                    <span className={row.ti_posto_count > 0 ? "text-amber-300 font-bold" : "text-slate-400"}>
                      {row.ti_posto_count}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-300">
                    {row.bomba_count + row.contador_count + row.operadora_count}
                  </td>
                  <td className="py-3.5 px-4 text-slate-300">{row.remote_resolvable_pct}%</td>
                  <td className="py-3.5 px-4">
                    <span className={row.cert_days_remaining <= 15 ? "text-rose-300 font-bold" : "text-slate-300"}>
                      {row.cert_days_remaining} dias
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Commercial Insights for Stations without IT */}
      <div className="space-y-3">
        {stations
          .filter((s) => s.commercial_alert)
          .map((s) => (
            <div
              key={s.station_id}
              className="rounded-xl border border-amber-500/40 bg-amber-950/20 p-4 flex items-start gap-3 text-xs"
            >
              <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
              <div>
                <div className="font-bold text-amber-200">{s.station_name} — Diagnóstico Comercial de Escopo</div>
                <p className="text-slate-300 mt-0.5">{s.commercial_alert}</p>
              </div>
            </div>
          ))}
      </div>
    </div>
  );
}
