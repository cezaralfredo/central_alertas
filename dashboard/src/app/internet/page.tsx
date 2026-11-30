"use client";

import { useEffect, useState } from "react";
import { Clock, Edit3, Globe, Power, RefreshCw, Wifi, WifiOff } from "lucide-react";
import { apiFetch, InternetMonitoringResponse } from "@/lib/api";

export default function InternetMonitoringPage() {
  const [data, setData] = useState<InternetMonitoringResponse | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editForm, setEditForm] = useState({ isp_name: "", has_backup_link: false, public_ip: "" });

  const load = async () => {
    const res = await apiFetch<InternetMonitoringResponse>("/api/v1/internet");
    setData(res);
  };

  useEffect(() => {
    load();
  }, []);

  const handleToggleOutage = async (stationId: number) => {
    setBusyId(stationId);
    try {
      await apiFetch(`/api/v1/stations/${stationId}/internet-toggle`, { method: "POST" });
      await load();
    } finally {
      setBusyId(null);
    }
  };

  const handleSaveIsp = async (stationId: number) => {
    await apiFetch(`/api/v1/stations/${stationId}/internet-config`, {
      method: "PUT",
      body: JSON.stringify(editForm),
    });
    setEditingId(null);
    await load();
  };

  if (!data) {
    return <div className="text-slate-400 text-sm py-12">Consultando links de internet e histórico de quedas...</div>;
  }

  const { summary, links, outages } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Globe className="h-6 w-6 text-emerald-400" /> Controle de Internet Fora &amp; Histórico de Quedas
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Monitore operadora principal, redundância 4G, latência WAN e o registro automático de todas as quedas de internet por posto.
          </p>
        </div>

        <button
          onClick={load}
          className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-white flex items-center gap-1.5"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Atualizar
        </button>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4">
          <div className="text-xs text-emerald-300">Postos com Internet ON</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">
            {summary.stations_online} <span className="text-sm text-slate-500">/ {summary.total_stations}</span>
          </div>
        </div>
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/25 p-4">
          <div className="text-xs text-rose-300">Internet FORA Agora</div>
          <div className="text-2xl font-bold text-rose-300 mt-1">{summary.stations_offline}</div>
          <div className="text-[11px] text-slate-400">Operando em contingência</div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-4">
          <div className="text-xs text-amber-300">Sem Link Backup / 4G</div>
          <div className="text-2xl font-bold text-amber-300 mt-1">{summary.stations_without_backup}</div>
          <div className="text-[11px] text-slate-400">Vulneráveis a queda de fibra</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Quedas Registradas</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.total_outages_logged}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Tempo Acumulado Fora</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.total_downtime_minutes} min</div>
        </div>
      </div>

      {/* Links por Posto */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {links.map((lk) => (
          <div
            key={lk.station_id}
            className={`rounded-xl border p-5 space-y-3 ${
              lk.internet_online ? "border-slate-800 bg-slate-900/60" : "border-rose-500/50 bg-rose-950/20"
            }`}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="font-bold text-base text-white">{lk.station_name}</h2>
                <div className="text-xs text-slate-400">
                  {lk.neighborhood} • Operadora: <strong className="text-slate-200">{lk.isp_name}</strong>
                  {lk.public_ip ? ` • IP: ${lk.public_ip}` : ""}
                </div>
              </div>

              <span
                className={`px-3 py-1 rounded-full text-xs font-extrabold flex items-center gap-1.5 border ${
                  lk.internet_online
                    ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                    : "bg-rose-500/20 text-rose-300 border-rose-500/50 animate-pulse"
                }`}
              >
                {lk.internet_online ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
                {lk.internet_online ? "INTERNET ON" : "INTERNET FORA"}
              </span>
            </div>

            {editingId === lk.station_id && (
              <div className="rounded-lg bg-slate-950 border border-slate-700 p-3 space-y-2 text-xs">
                <div className="grid grid-cols-2 gap-2">
                  <input
                    placeholder="Operadora (ex: Brisanet Fibra)"
                    value={editForm.isp_name}
                    onChange={(e) => setEditForm({ ...editForm, isp_name: e.target.value })}
                    className="bg-slate-900 border border-slate-700 rounded px-2.5 py-1.5 text-white"
                  />
                  <input
                    placeholder="IP Público"
                    value={editForm.public_ip}
                    onChange={(e) => setEditForm({ ...editForm, public_ip: e.target.value })}
                    className="bg-slate-900 border border-slate-700 rounded px-2.5 py-1.5 text-white font-mono"
                  />
                </div>
                <div className="flex items-center justify-between">
                  <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={editForm.has_backup_link}
                      onChange={(e) => setEditForm({ ...editForm, has_backup_link: e.target.checked })}
                    />
                    Possui Link Secundário / Chip 4G Failover
                  </label>
                  <button
                    onClick={() => handleSaveIsp(lk.station_id)}
                    className="px-3 py-1 rounded bg-emerald-600 text-white font-bold"
                  >
                    Salvar
                  </button>
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-800 text-xs text-slate-400">
              <div className="flex items-center gap-3">
                <span
                  className={`px-2 py-0.5 rounded border text-[11px] ${
                    lk.has_backup_link
                      ? "border-sky-500/30 bg-sky-500/10 text-sky-300"
                      : "border-amber-500/30 bg-amber-500/10 text-amber-300"
                  }`}
                >
                  {lk.has_backup_link ? "Com Backup 4G" : "Sem Link Backup"}
                </span>
                <span>Quedas: <strong>{lk.outage_count}</strong> ({lk.total_downtime_minutes} min)</span>
              </div>

              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => {
                    setEditingId(editingId === lk.station_id ? null : lk.station_id);
                    setEditForm({
                      isp_name: lk.isp_name,
                      has_backup_link: lk.has_backup_link,
                      public_ip: lk.public_ip,
                    });
                  }}
                  className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                  title="Editar operadora e redundância"
                >
                  <Edit3 className="h-3.5 w-3.5" />
                </button>
                <button
                  disabled={busyId === lk.station_id}
                  onClick={() => handleToggleOutage(lk.station_id)}
                  className="px-2.5 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium flex items-center gap-1"
                >
                  <Power className="h-3.5 w-3.5" />
                  {lk.internet_online ? "Simular Queda" : "Registrar Retorno"}
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Histórico / Log de Quedas */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
        <div className="p-4 border-b border-slate-800 font-bold text-sm text-white flex items-center gap-2">
          <Clock className="h-4 w-4 text-emerald-400" /> Histórico Auditado de Quedas de Internet
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Posto / Operadora</th>
                <th className="py-3 px-4">Início da Queda</th>
                <th className="py-3 px-4">Duração</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Observações &amp; Contingência</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {outages.map(({ outage, station_name }) => (
                <tr key={outage.id} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4">
                    <div className="font-bold text-white">{station_name}</div>
                    <div className="text-[11px] text-slate-400">{outage.isp_name}</div>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-300">
                    {new Date(outage.started_at).toLocaleString("pt-BR")}
                  </td>
                  <td className="py-3 px-4 font-bold text-amber-300">
                    {outage.status === "ONGOING" ? "Em andamento..." : `${outage.duration_minutes} min`}
                  </td>
                  <td className="py-3 px-4">
                    <span
                      className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                        outage.status === "ONGOING"
                          ? "bg-rose-500 text-white"
                          : "bg-emerald-500/15 text-emerald-300"
                      }`}
                    >
                      {outage.status === "ONGOING" ? "FORA AGORA" : "RESTABELECIDA"}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-300">{outage.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
