"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Database,
  FileWarning,
  FolderOpen,
  HardDriveDownload,
  Printer,
  RefreshCw,
  Settings2,
  ShieldAlert,
  Usb,
  Zap,
} from "lucide-react";
import { apiFetch, SentinelResponse, StationSentinelState } from "@/lib/api";

function statusPill(status: string) {
  if (status === "OK") {
    return "bg-emerald-500/15 text-emerald-300 border-emerald-500/40";
  }
  if (status === "WARNING" || status === "PORT_CHANGED") {
    return "bg-amber-500/20 text-amber-300 border-amber-500/40";
  }
  return "bg-rose-500/20 text-rose-300 border-rose-500/50 animate-pulse";
}

export default function SentinelaPage() {
  const [data, setData] = useState<SentinelResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [toast, setToast] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [editingStation, setEditingStation] = useState<StationSentinelState | null>(null);
  const [formBackupFolder, setFormBackupFolder] = useState("");
  const [formContingencyFolder, setFormContingencyFolder] = useState("");
  const [formPinpadPort, setFormPinpadPort] = useState("");
  const [formPrinterName, setFormPrinterName] = useState("");

  const loadData = async () => {
    try {
      setLoading(true);
      const res = await apiFetch<SentinelResponse>("/api/v1/sentinel");
      setData(res);
    } catch (e: unknown) {
      setToast({ type: "err", text: e instanceof Error ? e.message : "Erro ao carregar Sentinela" });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const showMessage = (type: "ok" | "err", text: string) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 5000);
  };

  const handleSyncClock = async (stationId: number) => {
    try {
      setBusyId(stationId);
      const res = await apiFetch<{ message: string }>(`/api/v1/stations/${stationId}/sync-clock`, {
        method: "POST",
      });
      showMessage("ok", res.message);
      await loadData();
    } catch (e: unknown) {
      showMessage("err", e instanceof Error ? e.message : "Falha ao sincronizar relógio");
    } finally {
      setBusyId(null);
    }
  };

  const handleRepointPinpad = async (stationId: number) => {
    try {
      setBusyId(stationId);
      const res = await apiFetch<{ message: string }>(`/api/v1/stations/${stationId}/repoint-pinpad`, {
        method: "POST",
      });
      showMessage("ok", res.message);
      await loadData();
    } catch (e: unknown) {
      showMessage("err", e instanceof Error ? e.message : "Falha ao alinhar porta COM");
    } finally {
      setBusyId(null);
    }
  };

  const handleSimulate = async (stationId: number, kind: string) => {
    try {
      setBusyId(stationId);
      await apiFetch(`/api/v1/stations/${stationId}/simulate-sentinel?kind=${kind}`, {
        method: "POST",
      });
      showMessage("ok", "Anomalia simulada e triada pelo Agente NOC! Verifique também a fila de Incidentes.");
      await loadData();
    } catch (e: unknown) {
      showMessage("err", e instanceof Error ? e.message : "Erro ao simular cenário");
    } finally {
      setBusyId(null);
    }
  };

  const openEditor = (s: StationSentinelState) => {
    setEditingStation(s);
    setFormBackupFolder(s.backup_folder);
    setFormContingencyFolder(s.contingency_folder);
    setFormPinpadPort(s.pinpad_expected_port);
    setFormPrinterName(s.printer_name);
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingStation) return;
    try {
      setBusyId(editingStation.station_id);
      await apiFetch(`/api/v1/stations/${editingStation.station_id}/sentinel-config`, {
        method: "PUT",
        body: JSON.stringify({
          backup_folder: formBackupFolder,
          contingency_folder: formContingencyFolder,
          pinpad_expected_port: formPinpadPort,
          printer_name: formPrinterName,
        }),
      });
      showMessage("ok", "Parâmetros de pastas, porta COM e impressora salvos com sucesso!");
      setEditingStation(null);
      await loadData();
    } catch (err: unknown) {
      showMessage("err", err instanceof Error ? err.message : "Falha ao salvar configuração");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-semibold mb-2">
            <ShieldAlert className="h-3.5 w-3.5" />
            Pacote 2 • Prevenção de Parada Fiscal & Perda de Banco
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            Sentinela de Caixa, Backup Local & Periféricos USB
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Auditoria automática de arquivos de backup (`.gbk`/`.fbk`/`.bak`), desvio de relógio contra `NTP.br`
            (Rejeição 704 SEFAZ), fila de XMLs em contingência e portas `COM` do Pinpad TEF.
          </p>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition self-start"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Atualizar Auditoria
        </button>
      </div>

      {toast && (
        <div
          className={`p-3.5 rounded-xl border text-xs font-medium flex items-center justify-between ${
            toast.type === "ok"
              ? "bg-emerald-500/10 border-emerald-500/40 text-emerald-200"
              : "bg-rose-500/15 border-rose-500/40 text-rose-200"
          }`}
        >
          <span>{toast.text}</span>
          <Link href="/incidents" className="underline font-semibold ml-4 shrink-0">
            Ver Incidentes →
          </Link>
        </div>
      )}

      {/* KPI Summary Cards */}
      {data && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Alertas de Backup (&gt;24h / 0 MB)</span>
              <HardDriveDownload className="h-4 w-4 text-rose-400" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-bold text-white">{data.summary.backup_alerts}</span>
              <span className="text-xs text-slate-400">de {data.summary.total_monitored} postos</span>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Desvio Relógio NTP.br (SEFAZ 704)</span>
              <Clock className="h-4 w-4 text-amber-400" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-bold text-white">{data.summary.clock_alerts}</span>
              <span className="text-xs text-slate-400">caixas desalinhados</span>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>XMLs Presos em Contingência</span>
              <FileWarning className="h-4 w-4 text-amber-400" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-bold text-white">{data.summary.contingency_alerts}</span>
              <span className="text-xs text-slate-400">prazo SEFAZ-CE 24h</span>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Periféricos USB / Porta COM</span>
              <Usb className="h-4 w-4 text-cyan-400" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-bold text-white">{data.summary.usb_alerts}</span>
              <span className="text-xs text-slate-400">Pinpad TEF / Impressora</span>
            </div>
          </div>
        </div>
      )}

      {/* Station Sentinel Cards */}
      {loading && !data ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center text-sm text-slate-400">
          Consultando telemetria do Sentinela nos postos...
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
          {data?.items.map((item) => {
            const s = item.sentinel;
            const hasAnyAlert =
              s.backup_status !== "OK" ||
              s.clock_status !== "OK" ||
              s.contingency_status !== "OK" ||
              s.pinpad_status !== "OK" ||
              s.printer_status !== "OK";

            return (
              <div
                key={s.id}
                className={`rounded-2xl border p-5 space-y-4 transition ${
                  hasAnyAlert
                    ? "border-amber-500/40 bg-slate-900/85 shadow-lg shadow-amber-950/10"
                    : "border-slate-800 bg-slate-900/60"
                }`}
              >
                {/* Card Header */}
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-800/80 pb-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <Link
                        href={`/stations/${s.station_id}`}
                        className="text-base font-bold text-white hover:text-emerald-300 transition"
                      >
                        {item.station_name}
                      </Link>
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-slate-300">
                        {item.station_code}
                      </span>
                    </div>
                    <div className="text-xs text-slate-400 mt-0.5">
                      {item.neighborhood || "Fortaleza"} •{" "}
                      {item.has_local_it ? "Possui TI Própria" : "Sem TI Local (Gestão Direta)"}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => openEditor(s)}
                      className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 border border-slate-700 transition"
                    >
                      <Settings2 className="h-3.5 w-3.5" />
                      Pastas & COM
                    </button>
                  </div>
                </div>

                {/* 4 Quadrants inside Station Card */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {/* 1. Backup */}
                  <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                        <Database className="h-3.5 w-3.5 text-emerald-400" />
                        Backup Banco Local
                      </span>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${statusPill(s.backup_status)}`}>
                        {s.backup_status}
                      </span>
                    </div>
                    <div className="text-xs text-white font-mono truncate" title={s.latest_backup_file}>
                      {s.latest_backup_file || "Nenhum arquivo encontrado"}
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-slate-400">
                      <span>Idade: <strong className="text-slate-200">{s.backup_age_hours.toFixed(1)}h</strong></span>
                      <span>Tamanho: <strong className="text-slate-200">{s.backup_size_mb.toFixed(1)} MB</strong></span>
                    </div>
                    <div className="text-[10px] text-slate-500 flex items-center gap-1 truncate" title={s.backup_folder}>
                      <FolderOpen className="h-3 w-3 shrink-0" />
                      {s.backup_folder}
                    </div>
                  </div>

                  {/* 2. NTP Clock */}
                  <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-1.5 flex flex-col justify-between">
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                          <Clock className="h-3.5 w-3.5 text-amber-400" />
                          Relógio Fiscal ({s.ntp_server})
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${statusPill(s.clock_status)}`}>
                          {s.clock_status}
                        </span>
                      </div>
                      <div className="text-xs text-slate-300">
                        Desvio medido:{" "}
                        <strong
                          className={
                            Math.abs(s.clock_drift_seconds) >= 120
                              ? "text-rose-300 font-mono"
                              : "text-emerald-300 font-mono"
                          }
                        >
                          {s.clock_drift_seconds > 0 ? `+${s.clock_drift_seconds.toFixed(1)}s` : `${s.clock_drift_seconds.toFixed(1)}s`}
                        </strong>
                      </div>
                      <div className="text-[10px] text-slate-500">
                        SEFAZ-CE rejeita NFC-e acima de ±300s (Erro 704).
                      </div>
                    </div>

                    {s.clock_status !== "OK" && (
                      <button
                        onClick={() => handleSyncClock(s.station_id)}
                        disabled={busyId === s.station_id}
                        className="mt-2 w-full inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-semibold transition"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Sincronizar Relógio (w32tm)
                      </button>
                    )}
                  </div>

                  {/* 3. Contingency XMLs */}
                  <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                        <FileWarning className="h-3.5 w-3.5 text-amber-400" />
                        XMLs em Contingência
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${statusPill(s.contingency_status)}`}
                      >
                        {s.contingency_status}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-slate-300">
                      <span>
                        Pendentes: <strong className="text-white">{s.pending_xml_count} XML(s)</strong>
                      </span>
                      <span>
                        Mais antigo: <strong className="text-slate-200">{s.oldest_xml_hours.toFixed(1)}h</strong>
                      </span>
                    </div>
                    <div className="text-[10px] text-slate-500 flex items-center gap-1 truncate" title={s.contingency_folder}>
                      <FolderOpen className="h-3 w-3 shrink-0" />
                      {s.contingency_folder}
                    </div>
                  </div>

                  {/* 4. USB / COM Peripherals */}
                  <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-1.5 flex flex-col justify-between">
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                          <Usb className="h-3.5 w-3.5 text-cyan-400" />
                          Pinpad USB & Impressora
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${statusPill(s.pinpad_status)}`}>
                          {s.pinpad_status}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-300 flex items-center justify-between">
                        <span>
                          SiTef: <strong className="font-mono text-white">{s.pinpad_expected_port}</strong>
                        </span>
                        <span>
                          Detectado:{" "}
                          <strong
                            className={`font-mono ${
                              s.pinpad_detected_port === s.pinpad_expected_port ? "text-emerald-300" : "text-amber-300"
                            }`}
                          >
                            {s.pinpad_detected_port || "NENHUMA"}
                          </strong>
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-400 flex items-center justify-between">
                        <span className="flex items-center gap-1 truncate">
                          <Printer className="h-3 w-3 shrink-0" />
                          {s.printer_name}
                        </span>
                        <span className={s.printer_status === "OK" ? "text-emerald-400 font-semibold" : "text-rose-400 font-semibold"}>
                          {s.printer_status}
                        </span>
                      </div>
                    </div>

                    {s.pinpad_status !== "OK" && (
                      <button
                        onClick={() => handleRepointPinpad(s.station_id)}
                        disabled={busyId === s.station_id}
                        className="mt-2 w-full inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-200 text-[11px] font-semibold transition"
                      >
                        Alinhar Porta COM ({s.pinpad_detected_port || s.pinpad_expected_port})
                      </button>
                    )}
                  </div>
                </div>

                {/* Quick Simulation Bar */}
                <div className="pt-2 border-t border-slate-800/70 flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[11px] text-slate-500 flex items-center gap-1">
                    <Zap className="h-3 w-3 text-amber-400" />
                    Testar Triagem IA:
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <button
                      onClick={() => handleSimulate(s.station_id, "backup_stale")}
                      disabled={busyId === s.station_id}
                      className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[10px] text-slate-300 border border-slate-700 transition"
                    >
                      Simular Backup 48h
                    </button>
                    <button
                      onClick={() => handleSimulate(s.station_id, "clock_drift")}
                      disabled={busyId === s.station_id}
                      className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[10px] text-slate-300 border border-slate-700 transition"
                    >
                      Simular Relógio -5min
                    </button>
                    <button
                      onClick={() => handleSimulate(s.station_id, "pinpad_com_changed")}
                      disabled={busyId === s.station_id}
                      className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[10px] text-slate-300 border border-slate-700 transition"
                    >
                      Simular Troca Porta COM
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Modal for Editing Folders & COM Port */}
      {editingStation && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-emerald-400" />
                Configurar Sentinela do Posto
              </h2>
              <button
                onClick={() => setEditingStation(null)}
                className="text-xs text-slate-400 hover:text-white"
              >
                Fechar
              </button>
            </div>

            <form onSubmit={handleSaveConfig} className="space-y-3">
              <div>
                <label className="block text-xs text-slate-300 mb-1">Pasta de Backup Local (.gbk / .fbk / .bak)</label>
                <input
                  type="text"
                  value={formBackupFolder}
                  onChange={(e) => setFormBackupFolder(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
                  required
                />
              </div>

              <div>
                <label className="block text-xs text-slate-300 mb-1">Pasta de Contingência NFC-e (.xml)</label>
                <input
                  type="text"
                  value={formContingencyFolder}
                  onChange={(e) => setFormContingencyFolder(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Porta COM Esperada (Pinpad)</label>
                  <input
                    type="text"
                    value={formPinpadPort}
                    onChange={(e) => setFormPinpadPort(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
                    placeholder="COM3"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Impressora de Cupom</label>
                  <input
                    type="text"
                    value={formPrinterName}
                    onChange={(e) => setFormPrinterName(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
                    required
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingStation(null)}
                  className="px-3 py-2 rounded-lg bg-slate-800 text-xs text-slate-300 hover:text-white"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
                >
                  Salvar Parâmetros
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
