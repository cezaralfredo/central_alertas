"use client";

import { useEffect, useState } from "react";
import { AppWindow, CheckCircle2, Flame, Play, Plus, RefreshCw, Shield, Trash2 } from "lucide-react";
import { apiFetch, Station, SystemAppsResponse } from "@/lib/api";

export default function SystemAppsPage() {
  const [data, setData] = useState<SystemAppsResponse | null>(null);
  const [stations, setStations] = useState<Station[]>([]);
  const [filter, setFilter] = useState<"ALL" | "GERENCIADOR_PDV" | "METAPISTA" | "GLOBAL" | "ISSUES">("ALL");
  const [busyId, setBusyId] = useState<number | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    station_id: 1,
    machine_name: "Servidor Retaguarda",
    app_code: "GERENCIADOR_PDV",
    app_name: "Gerenciador PDV",
    exe_name: "GerenciadorPDV.exe",
    executable_path: "C:\\IMEX\\GerenciadorPDV.exe",
    version: "4.12.0",
    allow_remote_restart: true,
  });

  const load = async () => {
    const [appsRes, stRes] = await Promise.all([
      apiFetch<SystemAppsResponse>("/api/v1/system-apps"),
      apiFetch<Station[]>("/api/v1/stations"),
    ]);
    setData(appsRes);
    setStations(stRes);
    if (stRes.length > 0 && form.station_id === 1) {
      setForm((prev) => ({ ...prev, station_id: stRes[0].id }));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleRestartApproved = async (appId: number) => {
    setBusyId(appId);
    try {
      const res = await apiFetch<{ message: string }>(`/api/v1/system-apps/${appId}/restart-approved`, {
        method: "POST",
      });
      setFeedback(res.message);
      await load();
    } finally {
      setBusyId(null);
    }
  };

  const handleSimulateToggle = async (appId: number) => {
    setBusyId(appId);
    try {
      await apiFetch(`/api/v1/system-apps/${appId}/toggle-status`, { method: "POST" });
      await load();
    } finally {
      setBusyId(null);
    }
  };

  const handleAddApp = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/api/v1/system-apps", {
      method: "POST",
      body: JSON.stringify(form),
    });
    setShowAdd(false);
    await load();
  };

  const handleDelete = async (appId: number, name: string) => {
    if (!window.confirm(`Remover "${name}" do monitoramento?`)) return;
    await apiFetch(`/api/v1/system-apps/${appId}`, { method: "DELETE" });
    await load();
  };

  if (!data) {
    return <div className="text-slate-400 text-sm py-12">Consultando processos Gerenciador PDV, MetaPista e Global...</div>;
  }

  const { summary, items } = data;
  const filtered = items.filter(({ app }) => {
    if (filter === "ISSUES") return app.status !== "RUNNING";
    if (filter !== "ALL") return app.app_code === filter;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <AppWindow className="h-6 w-6 text-emerald-400" /> Aplicativos do Sistema (Gerenciador PDV, MetaPista e Global)
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Monitora processos <code>.exe</code> abertos no Windows de cada posto, detecta fechamento ou congelamento (&ldquo;Não está respondendo&rdquo;) e permite reabrir remotamente com aprovação.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowAdd(!showAdd)}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5"
          >
            <Plus className="h-4 w-4" /> Adicionar Aplicativo
          </button>
          <button
            onClick={load}
            className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-white flex items-center gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Atualizar
          </button>
        </div>
      </div>

      {feedback && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/25 p-3.5 text-xs text-emerald-300 flex items-center justify-between">
          <span className="flex items-center gap-2 font-medium">
            <CheckCircle2 className="h-4 w-4" /> {feedback}
          </span>
          <button onClick={() => setFeedback(null)} className="text-slate-400 hover:text-white">
            Fechar
          </button>
        </div>
      )}

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4">
          <div className="text-xs text-emerald-300">Em Execução Normal</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">
            {summary.running} <span className="text-sm text-slate-500">/ {summary.total_apps}</span>
          </div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-4">
          <div className="text-xs text-amber-300">Gerenciador PDV c/ Falha</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.gerenciador_pdv_issues}</div>
          <div className="text-[11px] text-slate-400">Frente de caixa</div>
        </div>
        <div className="rounded-xl border border-rose-500/30 bg-rose-950/20 p-4">
          <div className="text-xs text-rose-300">MetaPista c/ Falha</div>
          <div className="text-2xl font-bold text-rose-300 mt-1">{summary.metapista_issues}</div>
          <div className="text-[11px] text-slate-400">Comunicação de bombas</div>
        </div>
        <div className="rounded-xl border border-sky-500/30 bg-sky-950/20 p-4">
          <div className="text-xs text-sky-300">Global c/ Falha</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.global_issues}</div>
          <div className="text-[11px] text-slate-400">Retaguarda / Sincronismo</div>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2 text-xs">
        {[
          { key: "ALL", label: `Todos (${items.length})` },
          { key: "ISSUES", label: `Com Alerta (${summary.frozen + summary.stopped})` },
          { key: "GERENCIADOR_PDV", label: "Gerenciador PDV" },
          { key: "METAPISTA", label: "MetaPista" },
          { key: "GLOBAL", label: "Global" },
        ].map((tab) => (
          <button
            key={tab.key}
            onClick={() => setFilter(tab.key as typeof filter)}
            className={`px-3 py-1.5 rounded-lg font-medium border transition ${
              filter === tab.key
                ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                : "bg-slate-900 text-slate-400 border-slate-800 hover:text-white"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {showAdd && (
        <form onSubmit={handleAddApp} className="rounded-xl border border-emerald-500/40 bg-slate-900 p-5 space-y-3 text-xs">
          <div className="font-bold text-sm text-emerald-300">Monitorar Novo Executável (.exe) em Posto</div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <select
              value={form.station_id}
              onChange={(e) => setForm({ ...form, station_id: Number(e.target.value) })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              {stations.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <select
              value={form.app_code}
              onChange={(e) => {
                const code = e.target.value;
                const presets: Record<string, { name: string; exe: string; path: string }> = {
                  GERENCIADOR_PDV: { name: "Gerenciador PDV", exe: "GerenciadorPDV.exe", path: "C:\\IMEX\\GerenciadorPDV.exe" },
                  METAPISTA: { name: "MetaPista", exe: "MetaPista.exe", path: "C:\\IMEX\\MetaPista.exe" },
                  GLOBAL: { name: "Global", exe: "Global.exe", path: "C:\\IMEX\\Global.exe" },
                  CUSTOM: { name: "Outro Módulo", exe: "Modulo.exe", path: "C:\\IMEX\\Modulo.exe" },
                };
                const p = presets[code] || presets.CUSTOM;
                setForm({ ...form, app_code: code, app_name: p.name, exe_name: p.exe, executable_path: p.path });
              }}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="GERENCIADOR_PDV">Gerenciador PDV</option>
              <option value="METAPISTA">MetaPista</option>
              <option value="GLOBAL">Global</option>
              <option value="CUSTOM">Outro Executável</option>
            </select>
            <input
              placeholder="Máquina (ex: PDV Caixa 02)"
              value={form.machine_name}
              onChange={(e) => setForm({ ...form, machine_name: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <input
              placeholder="Caminho do .exe no Windows"
              value={form.executable_path}
              onChange={(e) => setForm({ ...form, executable_path: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono"
            />
          </div>
          <div className="flex justify-end">
            <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white">
              Salvar Monitoramento
            </button>
          </div>
        </form>
      )}

      {/* Apps Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filtered.map(({ app, station_name, neighborhood }) => {
          const isRunning = app.status === "RUNNING";
          return (
            <div
              key={app.id}
              className={`rounded-xl border p-5 space-y-3 ${
                isRunning ? "border-slate-800 bg-slate-900/60" : "border-rose-500/50 bg-rose-950/15"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-xs font-semibold text-emerald-400">
                    {station_name} ({neighborhood}) • {app.machine_name}
                  </div>
                  <h2 className="font-bold text-base text-white mt-0.5 flex items-center gap-2">
                    <span>{app.app_name}</span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                      v{app.version}
                    </span>
                  </h2>
                  <div className="text-[11px] font-mono text-slate-400 mt-0.5">{app.executable_path}</div>
                </div>

                <span
                  className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${
                    isRunning
                      ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                      : app.status === "FROZEN"
                      ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                      : "bg-rose-500/20 text-rose-300 border-rose-500/40"
                  }`}
                >
                  {isRunning ? "ABERTO / RODANDO" : app.status === "FROZEN" ? "TRAVADO (NÃO RESPONDE)" : "FECHADO"}
                </span>
              </div>

              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
                <span>
                  Processo: <code>{app.exe_name}</code> {app.pid ? `(PID ${app.pid})` : ""}
                </span>
                <span>
                  RAM: <strong>{app.memory_mb} MB</strong> • CPU: <strong>{app.cpu_percent}%</strong>
                </span>
                {app.allow_remote_restart && (
                  <span className="text-[10px] text-emerald-300 flex items-center gap-1">
                    <Shield className="h-3 w-3" /> Whitelist Reabertura
                  </span>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs">
                {!isRunning && app.allow_remote_restart ? (
                  <button
                    disabled={busyId === app.id}
                    onClick={() => handleRestartApproved(app.id)}
                    className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white flex items-center gap-1.5"
                  >
                    <Play className="h-3.5 w-3.5" /> Aprovar e Reabrir {app.exe_name} Agora
                  </button>
                ) : (
                  <span className="text-slate-400 text-[11px]">Monitorado a cada 30s pelo Edge Agent</span>
                )}

                <div className="flex items-center gap-1.5">
                  <button
                    disabled={busyId === app.id}
                    onClick={() => handleSimulateToggle(app.id)}
                    title="Simular travamento ou retorno para testar alerta IA"
                    className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center gap-1"
                  >
                    <Flame className="h-3.5 w-3.5 text-amber-400" /> {isRunning ? "Simular Travamento" : "Marcar Normal"}
                  </button>
                  <button
                    onClick={() => handleDelete(app.id, app.app_name)}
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
