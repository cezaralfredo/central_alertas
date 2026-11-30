"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Cpu,
  Download,
  HardDrive,
  MemoryStick,
  Monitor,
  Plus,
  Power,
  RefreshCw,
  Trash2,
  Wifi,
  WifiOff,
} from "lucide-react";
import { apiFetch, ComputersFleetResponse, Station } from "@/lib/api";

export default function ComputersFleetPage() {
  const [data, setData] = useState<ComputersFleetResponse | null>(null);
  const [stations, setStations] = useState<Station[]>([]);
  const [filter, setFilter] = useState<"ALL" | "OFFLINE" | "DISK" | "RAM">("ALL");
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    station_id: 1,
    machine_code: "",
    machine_name: "",
    machine_role: "PDV_CAIXA",
    local_ip: "192.168.1.22",
    os_info: "Windows 11 Pro",
    ram_total_gb: 8,
    disk_total_gb: 240,
    disk_type: "SSD",
    disk_model: "Kingston SSD 240GB",
  });

  const load = async () => {
    const [pcsRes, stRes] = await Promise.all([
      apiFetch<ComputersFleetResponse>("/api/v1/computers"),
      apiFetch<Station[]>("/api/v1/stations"),
    ]);
    setData(pcsRes);
    setStations(stRes);
    if (stRes.length > 0 && form.station_id === 1) {
      setForm((prev) => ({ ...prev, station_id: stRes[0].id }));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAddComputer = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch(`/api/v1/stations/${form.station_id}/computers`, {
      method: "POST",
      body: JSON.stringify(form),
    });
    setShowAdd(false);
    setForm((prev) => ({ ...prev, machine_code: "", machine_name: "" }));
    await load();
  };

  const handleToggleOnline = async (pcId: number) => {
    await apiFetch(`/api/v1/computers/${pcId}/toggle-online`, { method: "POST" });
    await load();
  };

  const handleDelete = async (pcId: number, name: string) => {
    if (!window.confirm(`Remover o computador "${name}" do monitoramento?`)) return;
    await apiFetch(`/api/v1/computers/${pcId}`, { method: "DELETE" });
    await load();
  };

  const handleDownloadPcConfig = async (
    stationId: number,
    machineCode: string,
    machineName: string,
    machineRole: string
  ) => {
    const qs = new URLSearchParams({
      central_url: window.location.origin,
      machine_code: machineCode,
      machine_name: machineName,
      machine_role: machineRole,
    });
    const cfg = await apiFetch<{ filename: string; yaml: string }>(
      `/api/v1/stations/${stationId}/edge-config?${qs.toString()}`
    );
    const blob = new Blob([cfg.yaml], { type: "text/yaml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = cfg.filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!data) {
    return <div className="text-slate-400 text-sm py-12">Carregando saúde de HD/SSD, Memória e Rede dos PCs...</div>;
  }

  const { summary, items } = data;
  const filtered = items.filter(({ computer: pc }) => {
    if (filter === "OFFLINE") return !pc.is_online;
    if (filter === "DISK") return pc.disk_smart_status !== "OK" || pc.disk_free_pct <= 15;
    if (filter === "RAM") return pc.ram_percent >= 85;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Monitor className="h-6 w-6 text-emerald-400" /> Monitoramento de PCs — HD/SSD, Memória &amp; Rede
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Acompanhe em tempo real a saúde física SMART dos SSDs/HDs, espaço livre, consumo de memória RAM e status de rede (ON / OFF) dos servidores e caixas PDV.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowAdd(!showAdd)}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5"
          >
            <Plus className="h-4 w-4" /> Cadastrar PC / PDV
          </button>
          <button
            onClick={load}
            className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-white flex items-center gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Atualizar
          </button>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <button
          onClick={() => setFilter("ALL")}
          className={`text-left rounded-xl border p-4 transition ${
            filter === "ALL" ? "border-emerald-500/50 bg-slate-900" : "border-slate-800 bg-slate-900/60"
          }`}
        >
          <div className="text-xs text-slate-400">Total de Computadores</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.total_pcs}</div>
          <div className="text-[11px] text-slate-500">Servidores + PDVs</div>
        </button>

        <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4">
          <div className="text-xs text-emerald-300">Rede ON (Online)</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{summary.online_pcs}</div>
          <div className="text-[11px] text-slate-400">Enviando telemetria</div>
        </div>

        <button
          onClick={() => setFilter("OFFLINE")}
          className={`text-left rounded-xl border p-4 transition ${
            filter === "OFFLINE" ? "border-rose-500 bg-rose-950/40" : "border-rose-500/30 bg-rose-950/20"
          }`}
        >
          <div className="text-xs text-rose-300">Rede OFF (Offline)</div>
          <div className="text-2xl font-bold text-rose-300 mt-1">{summary.offline_pcs}</div>
          <div className="text-[11px] text-slate-400">Filtrar máquinas sem rede</div>
        </button>

        <button
          onClick={() => setFilter("DISK")}
          className={`text-left rounded-xl border p-4 transition ${
            filter === "DISK" ? "border-amber-500 bg-amber-950/40" : "border-amber-500/30 bg-amber-950/20"
          }`}
        >
          <div className="text-xs text-amber-300">Alerta HD / SSD (SMART ou &le;15%)</div>
          <div className="text-2xl font-bold text-amber-300 mt-1">{summary.disk_alerts}</div>
          <div className="text-[11px] text-slate-400">Risco físico ou disco cheio</div>
        </button>

        <button
          onClick={() => setFilter("RAM")}
          className={`text-left rounded-xl border p-4 transition ${
            filter === "RAM" ? "border-sky-500 bg-sky-950/40" : "border-sky-500/30 bg-sky-950/20"
          }`}
        >
          <div className="text-xs text-sky-300">Alerta Memória RAM (&ge;85%)</div>
          <div className="text-2xl font-bold text-sky-300 mt-1">{summary.ram_alerts}</div>
          <div className="text-[11px] text-slate-400">Lentidão / risco de travar</div>
        </button>
      </div>

      {showAdd && (
        <form onSubmit={handleAddComputer} className="rounded-xl border border-emerald-500/40 bg-slate-900 p-5 space-y-4 text-xs">
          <div className="font-bold text-sm text-emerald-300">Adicionar Novo Computador / PDV ao Monitoramento</div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <div>
              <label className="text-slate-400 block mb-1">Posto *</label>
              <select
                value={form.station_id}
                onChange={(e) => setForm({ ...form, station_id: Number(e.target.value) })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              >
                {stations.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Código da Máquina *</label>
              <input
                required
                placeholder="Ex: PDV-CAIXA-02"
                value={form.machine_code}
                onChange={(e) => setForm({ ...form, machine_code: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono uppercase"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Descrição amigável *</label>
              <input
                required
                placeholder="Ex: PDV Caixa Pista 02"
                value={form.machine_name}
                onChange={(e) => setForm({ ...form, machine_name: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Função no Posto</label>
              <select
                value={form.machine_role}
                onChange={(e) => setForm({ ...form, machine_role: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              >
                <option value="SERVIDOR">Servidor Retaguarda</option>
                <option value="PDV_CAIXA">PDV Caixa Pista</option>
                <option value="CONVENIENCIA">PDV Loja de Conveniência</option>
                <option value="ESCRITORIO">PC Administrativo / Escritório</option>
              </select>
            </div>
            <div>
              <label className="text-slate-400 block mb-1">IP Local Esperado</label>
              <input
                value={form.local_ip}
                onChange={(e) => setForm({ ...form, local_ip: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Memória RAM Total (GB)</label>
              <input
                type="number"
                value={form.ram_total_gb}
                onChange={(e) => setForm({ ...form, ram_total_gb: Number(e.target.value) })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Tipo e Tamanho de Disco (GB)</label>
              <div className="grid grid-cols-2 gap-1.5">
                <select
                  value={form.disk_type}
                  onChange={(e) => setForm({ ...form, disk_type: e.target.value })}
                  className="bg-slate-950 border border-slate-700 rounded-lg px-2 py-2 text-white"
                >
                  <option value="SSD">SSD</option>
                  <option value="NVME">NVMe</option>
                  <option value="HDD">HD Mecânico</option>
                </select>
                <input
                  type="number"
                  value={form.disk_total_gb}
                  onChange={(e) => setForm({ ...form, disk_total_gb: Number(e.target.value) })}
                  className="bg-slate-950 border border-slate-700 rounded-lg px-2 py-2 text-white"
                />
              </div>
            </div>
            <div className="flex items-end">
              <button type="submit" className="w-full py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white">
                Salvar Computador
              </button>
            </div>
          </div>
        </form>
      )}

      {/* PCs Cards Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {filtered.map(({ computer: pc, station_name, neighborhood, has_local_it }) => {
          const diskUsedPct = Math.max(0, Math.min(100, Math.round(100 - pc.disk_free_pct)));
          const smartBad = pc.disk_smart_status !== "OK";
          const lowSpace = pc.disk_free_pct <= 15;
          const highRam = pc.ram_percent >= 85;

          return (
            <div
              key={pc.id}
              className={`rounded-xl border p-5 space-y-4 ${
                !pc.is_online
                  ? "border-rose-500/50 bg-rose-950/15"
                  : pc.overall_health !== "OK"
                  ? "border-amber-500/40 bg-slate-900/90"
                  : "border-slate-800 bg-slate-900/60"
              }`}
            >
              {/* Header + Network ON/OFF */}
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-slate-300">
                      {pc.machine_role}
                    </span>
                    <Link
                      href={`/stations/${pc.station_id}`}
                      className="text-xs font-semibold text-emerald-400 hover:underline"
                    >
                      {station_name} ({neighborhood})
                    </Link>
                  </div>
                  <h2 className="font-bold text-base text-white mt-1">{pc.machine_name}</h2>
                  <div className="text-[11px] text-slate-400 font-mono">
                    {pc.machine_code} • {pc.os_info} • IP: {pc.local_ip}
                  </div>
                </div>

                {/* REDE ON / OFF Badge */}
                <div className="flex flex-col items-end gap-1">
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-extrabold flex items-center gap-1.5 border ${
                      pc.is_online
                        ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                        : "bg-rose-500/20 text-rose-300 border-rose-500/50"
                    }`}
                  >
                    {pc.is_online ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
                    {pc.is_online ? "REDE ON" : "REDE OFF"}
                  </span>
                  <span className="text-[10px] text-slate-400">
                    {pc.is_online ? `Link ${pc.nic_speed_mbps || 1000} Mbps` : "Sem sinal de rede"}
                  </span>
                </div>
              </div>

              {/* HD / SSD Health & Free Space */}
              <div className="rounded-lg bg-slate-950/70 border border-slate-800/90 p-3.5 space-y-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-semibold text-slate-200 flex items-center gap-1.5">
                    <HardDrive className="h-4 w-4 text-emerald-400" />
                    <span>
                      {pc.disk_type}: {pc.disk_model}
                    </span>
                  </div>
                  <span
                    className={`px-2 py-0.5 rounded font-bold text-[10px] border ${
                      pc.disk_smart_status === "OK"
                        ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/30"
                        : pc.disk_smart_status === "WARNING"
                        ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                        : "bg-rose-500/20 text-rose-300 border-rose-500/50"
                    }`}
                  >
                    SAÚDE SMART: {pc.disk_smart_status === "OK" ? "SAUDÁVEL" : pc.disk_smart_status}
                  </span>
                </div>

                <div className="w-full h-2.5 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      lowSpace || smartBad ? "bg-rose-500" : diskUsedPct > 75 ? "bg-amber-500" : "bg-emerald-500"
                    }`}
                    style={{ width: `${diskUsedPct}%` }}
                  />
                </div>
                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span>
                    Livre:{" "}
                    <strong className={lowSpace ? "text-rose-300" : "text-white"}>
                      {pc.disk_free_gb} GB ({pc.disk_free_pct}%)
                    </strong>
                  </span>
                  <span>Capacidade Total: {pc.disk_total_gb} GB</span>
                </div>
              </div>

              {/* RAM Memory & CPU */}
              <div className="rounded-lg bg-slate-950/70 border border-slate-800/90 p-3.5 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <div className="font-semibold text-slate-200 flex items-center gap-1.5">
                    <MemoryStick className="h-4 w-4 text-sky-400" /> Memória RAM
                  </div>
                  <span className={highRam ? "text-amber-300 font-bold" : "text-slate-300"}>
                    {pc.ram_used_gb} GB / {pc.ram_total_gb} GB ({pc.ram_percent}%)
                  </span>
                </div>
                <div className="w-full h-2.5 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      pc.ram_percent >= 92 ? "bg-rose-500" : highRam ? "bg-amber-500" : "bg-sky-500"
                    }`}
                    style={{ width: `${Math.min(100, pc.ram_percent)}%` }}
                  />
                </div>
                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span className="flex items-center gap-1">
                    <Cpu className="h-3.5 w-3.5" /> CPU: <strong className="text-slate-200">{pc.cpu_percent}%</strong>
                  </span>
                  <span>
                    Tempo ligado: <strong className="text-slate-200">{Math.round(pc.uptime_hours)}h</strong>
                    {!has_local_it ? " • Posto Sem TI Fixo" : ""}
                  </span>
                </div>
              </div>

              {/* Actions */}
              <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs">
                <button
                  onClick={() =>
                    handleDownloadPcConfig(pc.station_id, pc.machine_code, pc.machine_name, pc.machine_role)
                  }
                  className="px-3 py-1.5 rounded-lg bg-sky-500/15 border border-sky-500/30 text-sky-300 hover:bg-sky-500/25 font-medium flex items-center gap-1.5"
                >
                  <Download className="h-3.5 w-3.5" /> Baixar config.yaml deste PC
                </button>

                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => handleToggleOnline(pc.id)}
                    title="Alternar estado ON/OFF para teste"
                    className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center gap-1"
                  >
                    <Power className="h-3.5 w-3.5" /> {pc.is_online ? "Simular OFF" : "Voltar ON"}
                  </button>
                  <button
                    onClick={() => handleDelete(pc.id, pc.machine_name)}
                    title="Excluir computador"
                    className="p-1.5 rounded-lg bg-rose-950/40 hover:bg-rose-900/50 text-rose-300 border border-rose-500/30"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
