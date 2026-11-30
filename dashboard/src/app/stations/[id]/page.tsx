"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Download, HardDrive, Monitor, Plus, Server, Shield, Trash2, Wifi, WifiOff } from "lucide-react";
import { apiFetch, Incident, MonitoredAsset, Station, StationComputer } from "@/lib/api";

interface StationDetailResponse {
  station: Station;
  computers: StationComputer[];
  assets: MonitoredAsset[];
  incidents: Incident[];
}

export default function StationDetailPage() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<StationDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAssetForm, setShowAssetForm] = useState(false);
  const [assetForm, setAssetForm] = useState({
    name: "",
    asset_type: "CONCENTRADOR",
    layer: "PISTA",
    target: "192.168.1.51:1771",
    is_whitelisted_action: false,
    details: "",
  });

  const load = async () => {
    if (!params?.id) return;
    const res = await apiFetch<StationDetailResponse>(`/api/v1/stations/${params.id}`);
    setData(res);
    setLoading(false);
  };

  useEffect(() => {
    load();
  }, [params?.id]);

  const handleAddAsset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!params?.id) return;
    await apiFetch(`/api/v1/stations/${params.id}/assets`, {
      method: "POST",
      body: JSON.stringify(assetForm),
    });
    setShowAssetForm(false);
    setAssetForm({
      name: "",
      asset_type: "CONCENTRADOR",
      layer: "PISTA",
      target: "192.168.1.51:1771",
      is_whitelisted_action: false,
      details: "",
    });
    await load();
  };

  const handleDeleteAsset = async (assetId: number) => {
    if (!window.confirm("Remover este ativo do monitoramento do posto?")) return;
    await apiFetch(`/api/v1/assets/${assetId}`, { method: "DELETE" });
    await load();
  };

  const handleDownloadConfig = async () => {
    if (!params?.id) return;
    const cfg = await apiFetch<{ filename: string; yaml: string }>(
      `/api/v1/stations/${params.id}/edge-config?central_url=${encodeURIComponent(window.location.origin)}`
    );
    const blob = new Blob([cfg.yaml], { type: "text/yaml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = cfg.filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading || !data) {
    return <div className="text-slate-400 text-sm py-10">Carregando inventário das 3 camadas do posto...</div>;
  }

  const { station, computers = [], assets, incidents } = data;
  const layers = [
    { key: "PISTA", title: "Camada 1 — Pista / Campo (Concentrador, Bombas e ATG)" },
    { key: "REDE_LOCAL", title: "Camada 2 — Rede Local, Serviços Windows, TEF & Wi-Fi Pista" },
    { key: "NUVEM_FISCAL", title: "Camada 3 — Nuvem (IMEX WEB), Internet & SEFAZ-CE" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <Link href="/stations" className="text-xs text-slate-400 hover:text-white inline-flex items-center gap-1 mb-2">
          <ArrowLeft className="h-3.5 w-3.5" /> Voltar para Clientes / Postos
        </Link>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">{station.name}</h1>
            <p className="text-sm text-slate-400">
              Código: <code className="text-slate-200">{station.code}</code> {station.cnpj ? `• CNPJ: ${station.cnpj}` : ""} • {station.neighborhood}, {station.city}-{station.state} • Gerente: {station.manager_name || "—"} ({station.manager_phone || "—"})
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={handleDownloadConfig}
              className="px-3 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white flex items-center gap-1.5"
            >
              <Download className="h-3.5 w-3.5" /> Baixar config.yaml
            </button>
            <button
              onClick={() => setShowAssetForm(!showAssetForm)}
              className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white flex items-center gap-1.5"
            >
              <Plus className="h-3.5 w-3.5" /> Adicionar Ativo / Serviço
            </button>
            <Link
              href="/simulator"
              className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
            >
              Simular Falha
            </Link>
          </div>
        </div>
      </div>

      {showAssetForm && (
        <form onSubmit={handleAddAsset} className="rounded-xl border border-emerald-500/40 bg-slate-900 p-4 space-y-3 text-xs">
          <div className="font-bold text-emerald-300">Novo Ativo ou Serviço Windows Monitorado</div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <input
              required
              placeholder="Nome (ex: Impressora Caixa 02)"
              value={assetForm.name}
              onChange={(e) => setAssetForm({ ...assetForm, name: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <select
              value={assetForm.layer}
              onChange={(e) => setAssetForm({ ...assetForm, layer: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="PISTA">Camada 1: PISTA</option>
              <option value="REDE_LOCAL">Camada 2: REDE_LOCAL</option>
              <option value="NUVEM_FISCAL">Camada 3: NUVEM_FISCAL</option>
            </select>
            <select
              value={assetForm.asset_type}
              onChange={(e) => setAssetForm({ ...assetForm, asset_type: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="CONCENTRADOR">Concentrador de Bombas (TCP)</option>
              <option value="ATG">Console ATG Tanques (TCP)</option>
              <option value="SERVICO_WINDOWS">Serviço Windows</option>
              <option value="ACCESS_POINT">Access Point Wi-Fi</option>
              <option value="IMPRESSORA">Impressora Térmica Rede</option>
              <option value="SEFAZ">Endpoint Fiscal / Nuvem</option>
            </select>
            <input
              required
              placeholder="IP:Porta ou Nome do Serviço"
              value={assetForm.target}
              onChange={(e) => setAssetForm({ ...assetForm, target: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={assetForm.is_whitelisted_action}
                onChange={(e) => setAssetForm({ ...assetForm, is_whitelisted_action: e.target.checked })}
              />
              Permitir reinício remoto assistido na Whitelist MCP (apenas Serviços Windows)
            </label>
            <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white">
              Salvar Ativo
            </button>
          </div>
        </form>
      )}

      {/* Station Computers (PCs / PDVs) */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-semibold text-sm text-slate-200 flex items-center gap-2">
            <Monitor className="h-4 w-4 text-emerald-400" /> Computadores &amp; Caixas PDV Monitorados ({computers.length})
          </h2>
          <Link href="/pcs" className="text-xs text-emerald-400 hover:underline">
            Gerenciar todos os PCs →
          </Link>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {computers.map((pc) => (
            <div key={pc.id} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3.5 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="font-bold text-white">{pc.machine_name}</span>
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold flex items-center gap-1 ${
                    pc.is_online ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/20 text-rose-300"
                  }`}
                >
                  {pc.is_online ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
                  {pc.is_online ? "REDE ON" : "REDE OFF"}
                </span>
              </div>
              <div className="text-slate-400 flex flex-wrap gap-3">
                <span className="flex items-center gap-1">
                  <HardDrive className="h-3 w-3 text-emerald-400" /> {pc.disk_type} SMART:{" "}
                  <strong className={pc.disk_smart_status === "OK" ? "text-emerald-300" : "text-rose-300"}>
                    {pc.disk_smart_status}
                  </strong>{" "}
                  ({pc.disk_free_gb} GB / {pc.disk_free_pct}% livre)
                </span>
                <span>
                  RAM: <strong className="text-slate-200">{pc.ram_percent}%</strong> ({pc.ram_used_gb}/{pc.ram_total_gb} GB)
                </span>
                <span>IP: {pc.local_ip}</span>
              </div>
            </div>
          ))}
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
                  <div className="flex items-center gap-2">
                    <span
                      className={`px-2.5 py-1 rounded text-xs font-bold ${
                        asset.status === "OK"
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-rose-500/20 text-rose-300"
                      }`}
                    >
                      {asset.status}
                    </span>
                    <button
                      onClick={() => handleDeleteAsset(asset.id)}
                      title="Remover ativo"
                      className="p-1.5 rounded hover:bg-slate-800 text-slate-400 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
              {layerAssets.length === 0 && (
                <p className="text-xs text-slate-500 py-2">Nenhum ativo configurado nesta camada.</p>
              )}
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
