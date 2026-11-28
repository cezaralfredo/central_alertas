"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, Lock, Server, Shield, Wifi } from "lucide-react";
import { apiFetch, Incident, MonitoredAsset, Station } from "@/lib/api";

interface StationDetailResponse {
  station: Station;
  assets: MonitoredAsset[];
  incidents: Incident[];
}

export default function StationDetailPage() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<StationDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!params?.id) return;
    apiFetch<StationDetailResponse>(`/api/v1/stations/${params.id}`)
      .then(setData)
      .finally(() => setLoading(false));
  }, [params?.id]);

  if (loading || !data) {
    return <div className="text-slate-400 text-sm py-10">Carregando inventário das 3 camadas do posto...</div>;
  }

  const { station, assets, incidents } = data;
  const layers = [
    { key: "PISTA", title: "Camada 1 — Pista / Campo (Concentrador, Bombas e ATG)" },
    { key: "REDE_LOCAL", title: "Camada 2 — Rede Local, Serviços Windows, TEF & Wi-Fi Pista" },
    { key: "NUVEM_FISCAL", title: "Camada 3 — Nuvem (IMEX WEB), Internet & SEFAZ-CE" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <Link href="/" className="text-xs text-slate-400 hover:text-white inline-flex items-center gap-1 mb-2">
          <ArrowLeft className="h-3.5 w-3.5" /> Voltar ao NOC Geral
        </Link>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">{station.name}</h1>
            <p className="text-sm text-slate-400">
              Código: <code className="text-slate-200">{station.code}</code> • {station.neighborhood}, {station.city}-{station.state} • Gerente: {station.manager_name} ({station.manager_phone})
            </p>
          </div>
          <Link
            href="/simulator"
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
          >
            Simular Falha neste Posto
          </Link>
        </div>
      </div>

      {layers.map((layer) => {
        const layerAssets = assets.filter((a) => a.layer === layer.key);
        return (
          <div key={layer.key} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-sm text-slate-200 mb-3 flex items-center gap-2">
              <Server className="h-4 w-4 text-emerald-400" /> {layer.title}
            </h2>
            <div className="divide-y divide-slate-800/80">
              {layerAssets.map((asset) => (
                <div key={asset.id} className="py-3 flex flex-wrap items-center justify-between gap-3 text-sm">
                  <div>
                    <div className="font-medium text-white flex items-center gap-2">
                      <span>{asset.name}</span>
                      {asset.is_whitelisted_action && (
                        <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-[10px] text-emerald-300 flex items-center gap-1">
                          <Shield className="h-3 w-3" /> Whitelist MCP
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-slate-400">
                      Alvo: <code>{asset.target}</code> • {asset.details}
                      {asset.latency_ms !== null ? ` (${asset.latency_ms} ms)` : ""}
                    </div>
                  </div>
                  <span
                    className={`px-2.5 py-1 rounded text-xs font-bold ${
                      asset.status === "OK"
                        ? "bg-emerald-500/15 text-emerald-300"
                        : "bg-rose-500/20 text-rose-300"
                    }`}
                  >
                    {asset.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        );
      })}

      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
        <h2 className="font-semibold text-sm text-slate-200 mb-3">Histórico Recente de Incidentes</h2>
        {incidents.length === 0 ? (
          <p className="text-xs text-slate-400">Nenhum incidente registrado para este posto.</p>
        ) : (
          <div className="space-y-2">
            {incidents.map((inc) => (
              <div key={inc.id} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 flex items-center justify-between text-xs">
                <div>
                  <div className="font-semibold text-white">{inc.title}</div>
                  <div className="text-slate-400 mt-0.5">
                    Camada: {inc.layer} • Escopo: <strong>{inc.responsible_party}</strong> • IA: {inc.llm_provider_used}
                  </div>
                </div>
                <span className="px-2 py-1 rounded bg-slate-800 text-slate-200 font-semibold">{inc.status}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
