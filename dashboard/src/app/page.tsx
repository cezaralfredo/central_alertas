"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Cpu, ExternalLink, Fuel, HardDrive, RefreshCw, ShieldAlert, Wifi } from "lucide-react";
import { apiFetch, Station } from "@/lib/api";

interface OverviewResponse {
  kpis: {
    total_stations: number;
    stations_healthy: number;
    open_incidents: number;
    my_scope_incidents: number;
    third_party_incidents: number;
    pending_approvals: number;
    expiring_certificates: number;
  };
  active_llm: {
    name: string;
    provider_type: string;
    model_name: string;
    has_api_key: boolean;
  };
  telegram_configured: boolean;
  stations: Station[];
}

function LayerPill({ label, status }: { label: string; status: string }) {
  const color =
    status === "OK"
      ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
      : status === "WARNING"
      ? "bg-amber-500/15 text-amber-300 border-amber-500/30"
      : "bg-rose-500/15 text-rose-300 border-rose-500/40";
  return (
    <div className={`rounded-lg border px-2.5 py-2 flex items-center justify-between text-xs ${color}`}>
      <span className="font-medium">{label}</span>
      <span className="font-bold">{status}</span>
    </div>
  );
}

export default function HomePage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await apiFetch<OverviewResponse>("/api/v1/overview");
      setData(res);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao conectar na Central API");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-6">
        <h2 className="text-lg font-semibold text-rose-300 flex items-center gap-2">
          <AlertCircle className="h-5 w-5" /> Central API indisponível no momento
        </h2>
        <p className="text-sm text-slate-300 mt-2">
          Verifique se o serviço <code className="text-rose-200">central-api</code> está em execução para visualizar os postos e agentes de IA.
        </p>
        <button onClick={load} className="mt-4 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm">
          Tentar novamente
        </button>
      </div>
    );
  }

  if (loading || !data) {
    return <div className="text-slate-400 text-sm py-12">Carregando telemetria dos postos de Fortaleza - CE...</div>;
  }

  const { kpis, active_llm, stations } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Central de Operações — Carteira Fortaleza / CE</h1>
          <p className="text-sm text-slate-400 mt-0.5">
            Alinhamento contínuo das 3 camadas e separação automática entre seu escopo e o TI/terceiros do posto.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            href="/stations"
            className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white"
          >
            + Gerenciar Clientes / Postos
          </Link>
          <Link
            href="/settings/llm"
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-slate-300 hover:border-emerald-500/50 flex items-center gap-2"
          >
            <Cpu className="h-3.5 w-3.5 text-emerald-400" />
            <span>
              IA: <strong>{active_llm.provider_type.toUpperCase()}</strong> ({active_llm.model_name})
            </span>
          </Link>
          <button
            onClick={load}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium flex items-center gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Atualizar
          </button>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Postos Saudáveis</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">
            {kpis.stations_healthy} <span className="text-sm text-slate-500">/ {kpis.total_stations}</span>
          </div>
        </div>
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4">
          <div className="text-xs text-emerald-300">Seu Escopo (Remoto)</div>
          <div className="text-2xl font-bold text-white mt-1">{kpis.my_scope_incidents}</div>
          <div className="text-[11px] text-slate-400">Sistema / Serviços / Fiscal</div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-4">
          <div className="text-xs text-amber-300">Escopo TI / Bombas / Contador</div>
          <div className="text-2xl font-bold text-white mt-1">{kpis.third_party_incidents}</div>
          <div className="text-[11px] text-slate-400">Apenas despacho c/ evidência</div>
        </div>
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/25 p-4">
          <div className="text-xs text-rose-300">Aprovações Pendentes</div>
          <div className="text-2xl font-bold text-rose-300 mt-1">{kpis.pending_approvals}</div>
          <Link href="/incidents" className="text-[11px] text-rose-200 underline">
            Revisar ações assistidas →
          </Link>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Certificados A1 ≤ 15 dias</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">{kpis.expiring_certificates}</div>
          <div className="text-[11px] text-slate-400">Monitoramento preventivo</div>
        </div>
      </div>

      {/* Stations Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {stations.map((st) => {
          const isHealthy = st.overall_status === "ONLINE";
          return (
            <div
              key={st.id}
              className={`rounded-xl border p-5 transition ${
                isHealthy ? "border-slate-800 bg-slate-900/60" : "border-rose-500/40 bg-slate-900/90"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Fuel className="h-4 w-4 text-emerald-400" />
                    <h2 className="font-semibold text-base text-white">{st.name}</h2>
                  </div>
                  <div className="text-xs text-slate-400 mt-0.5">
                    {st.neighborhood}, {st.city}-{st.state} • Bandeira <strong>{st.brand}</strong> • {st.erp_system}
                  </div>
                </div>
                <span
                  className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
                    isHealthy
                      ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                      : "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                  }`}
                >
                  {st.overall_status}
                </span>
              </div>

              {/* 3 Layers */}
              <div className="grid grid-cols-3 gap-2 mt-4">
                <LayerPill label="1. Pista / ATG" status={st.pista_status} />
                <LayerPill label="2. Rede Local" status={st.rede_status} />
                <LayerPill label="3. Nuvem/SEFAZ" status={st.nuvem_status} />
              </div>

              <div className="mt-4 pt-3 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                <div className="flex items-center gap-3">
                  <span
                    className={`px-2 py-0.5 rounded border ${
                      st.has_local_it
                        ? "border-sky-500/30 bg-sky-500/10 text-sky-300"
                        : "border-amber-500/30 bg-amber-500/10 text-amber-300"
                    }`}
                  >
                    {st.has_local_it ? "Possui TI Próprio" : "Sem TI Fixo (Atenção Escopo)"}
                  </span>
                  <span className={st.cert_days_remaining <= 15 ? "text-amber-300 font-semibold" : ""}>
                    Cert A1: {st.cert_days_remaining}d
                  </span>
                  <span className="flex items-center gap-1">
                    <HardDrive className="h-3.5 w-3.5" /> {st.disk_free_pct}% livre
                  </span>
                </div>

                <Link
                  href={`/stations/${st.id}`}
                  className="text-emerald-400 hover:text-emerald-300 font-medium flex items-center gap-1"
                >
                  Inspecionar Camadas <ExternalLink className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
