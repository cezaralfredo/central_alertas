"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  FileBadge,
  MessageCircle,
  RefreshCw,
  Send,
  Settings,
  Smartphone,
  Sparkles,
} from "lucide-react";
import { apiFetch } from "@/lib/api";

interface WhatsAppHubData {
  config: {
    id: number;
    provider_type: string;
    base_url: string;
    instance_name: string;
    api_key: string;
    has_api_key: boolean;
    representative_phone: string;
    public_dashboard_url: string;
    enabled: boolean;
    notify_critical_incidents: boolean;
    auto_dispatch_manager: boolean;
    notify_expiring_certificates: boolean;
    include_approval_link: boolean;
    last_test_status: string;
    last_test_message: string;
  };
  presets: Record<
    string,
    {
      label: string;
      default_url: string;
      hint: string;
    }
  >;
  summary: {
    total_dispatched: number;
    sent_live: number;
    simulated: number;
    failed: number;
  };
  quick_incidents: {
    incident: {
      id: number;
      title: string;
      severity: string;
      dispatch_target_role: string;
      status: string;
    };
    station_name: string;
    manager_phone: string;
  }[];
  expiring_certificates: {
    certificate: {
      id: number;
      cert_type: string;
      days_remaining: number;
      status: string;
    };
    station_name: string;
    manager_phone: string;
  }[];
  logs: {
    log: {
      id: number;
      recipient_role: string;
      recipient_phone: string;
      provider_used: string;
      message_preview: string;
      delivery_status: string;
      error_detail: string;
      approval_url: string;
      created_at: string;
    };
    station_name: string;
  }[];
}

export default function WhatsAppDispatchPage() {
  const [data, setData] = useState<WhatsAppHubData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [busyAction, setBusyAction] = useState<string>("");
  const [toast, setToast] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  // Config Form State
  const [providerType, setProviderType] = useState("SIMULATED_LOG");
  const [baseUrl, setBaseUrl] = useState("");
  const [instanceName, setInstanceName] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [repPhone, setRepPhone] = useState("");
  const [publicUrl, setPublicUrl] = useState("");
  const [enabled, setEnabled] = useState(true);
  const [notifyIncidents, setNotifyIncidents] = useState(true);
  const [autoDispatchMgr, setAutoDispatchMgr] = useState(false);
  const [notifyCerts, setNotifyCerts] = useState(true);
  const [includeApprovalLink, setIncludeApprovalLink] = useState(true);

  const showToast = (type: "ok" | "err", text: string) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 5500);
  };

  const loadHub = async () => {
    try {
      setLoading(true);
      const res = await apiFetch<WhatsAppHubData>("/api/v1/whatsapp");
      setData(res);
      setProviderType(res.config.provider_type);
      setBaseUrl(res.config.base_url);
      setInstanceName(res.config.instance_name);
      setApiKey(res.config.api_key || "");
      setRepPhone(res.config.representative_phone);
      setPublicUrl(res.config.public_dashboard_url);
      setEnabled(res.config.enabled);
      setNotifyIncidents(res.config.notify_critical_incidents);
      setAutoDispatchMgr(res.config.auto_dispatch_manager);
      setNotifyCerts(res.config.notify_expiring_certificates);
      setIncludeApprovalLink(res.config.include_approval_link);
    } catch (e: unknown) {
      showToast("err", e instanceof Error ? e.message : "Erro ao carregar Central WhatsApp");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHub();
  }, []);

  const handleSelectPreset = (key: string) => {
    setProviderType(key);
    if (data?.presets[key]) {
      setBaseUrl(data.presets[key].default_url);
    }
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSaving(true);
      await apiFetch("/api/v1/whatsapp/config", {
        method: "PUT",
        body: JSON.stringify({
          provider_type: providerType,
          base_url: baseUrl,
          instance_name: instanceName,
          api_key: apiKey,
          representative_phone: repPhone,
          public_dashboard_url: publicUrl,
          enabled,
          notify_critical_incidents: notifyIncidents,
          auto_dispatch_manager: autoDispatchMgr,
          notify_expiring_certificates: notifyCerts,
          include_approval_link: includeApprovalLink,
        }),
      });
      showToast("ok", "Configuração do Gateway WhatsApp salva com sucesso!");
      await loadHub();
    } catch (err: unknown) {
      showToast("err", err instanceof Error ? err.message : "Falha ao salvar");
    } finally {
      setSaving(false);
    }
  };

  const handleSendTest = async () => {
    try {
      setTesting(true);
      const res = await apiFetch<{ ok: boolean; message: string }>("/api/v1/whatsapp/test", {
        method: "POST",
        body: JSON.stringify({ phone: repPhone }),
      });
      showToast(res.ok ? "ok" : "err", `Teste de envio: ${res.message}`);
      await loadHub();
    } catch (err: unknown) {
      showToast("err", err instanceof Error ? err.message : "Erro no disparo de teste");
    } finally {
      setTesting(false);
    }
  };

  const handleDispatchIncident = async (incId: number) => {
    try {
      setBusyAction(`inc-${incId}`);
      const res = await apiFetch<{ ok: boolean; message: string }>(
        `/api/v1/whatsapp/dispatch-incident/${incId}`,
        {
          method: "POST",
          body: JSON.stringify({}),
        }
      );
      showToast(res.ok ? "ok" : "err", `Disparo do incidente: ${res.message}`);
      await loadHub();
    } catch (err: unknown) {
      showToast("err", err instanceof Error ? err.message : "Falha ao disparar incidente");
    } finally {
      setBusyAction("");
    }
  };

  const handleSendCertAlert = async (certId: number) => {
    try {
      setBusyAction(`cert-${certId}`);
      const res = await apiFetch<{ ok: boolean; message: string }>(
        `/api/v1/whatsapp/send-certificate/${certId}`,
        {
          method: "POST",
          body: JSON.stringify({}),
        }
      );
      showToast(res.ok ? "ok" : "err", `Alerta de Certificado: ${res.message}`);
      await loadHub();
    } catch (err: unknown) {
      showToast("err", err instanceof Error ? err.message : "Falha ao enviar alerta de certificado");
    } finally {
      setBusyAction("");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-semibold mb-2">
            <MessageCircle className="h-3.5 w-3.5" />
            Pacote 3 • Evolution API / WAHA / Webhook + Aprovação Mobile 1-Clique
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            Central de Disparo Ativo WhatsApp & Links Mobile
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Receba alertas proativos no celular com link direto de aprovação em 1 clique (`/aprovar/token`) e acione
            gerentes ou contadores automaticamente via Evolution API, WAHA ou n8n.
          </p>
        </div>

        <button
          onClick={loadHub}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition self-start"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Atualizar Fila
        </button>
      </div>

      {toast && (
        <div
          className={`p-3.5 rounded-xl border text-xs font-medium ${
            toast.type === "ok"
              ? "bg-emerald-500/10 border-emerald-500/40 text-emerald-200"
              : "bg-rose-500/15 border-rose-500/40 text-rose-200"
          }`}
        >
          {toast.text}
        </div>
      )}

      {/* KPIs */}
      {data && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Total Registrado (Últimos 50)</div>
            <div className="mt-1 text-2xl font-bold text-white">{data.summary.total_dispatched}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Enviados via Gateway Real</div>
            <div className="mt-1 text-2xl font-bold text-emerald-400">{data.summary.sent_live}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Auditados em Modo Simulado</div>
            <div className="mt-1 text-2xl font-bold text-cyan-400">{data.summary.simulated}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Falhas de Entrega</div>
            <div className="mt-1 text-2xl font-bold text-rose-400">{data.summary.failed}</div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: Gateway Configuration */}
        <form
          onSubmit={handleSaveConfig}
          className="xl:col-span-7 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4"
        >
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Settings className="h-4 w-4 text-emerald-400" />
              <h2 className="text-sm font-bold text-white">Configuração do Motor de Envio</h2>
            </div>
            <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={enabled}
                onChange={(e) => setEnabled(e.target.checked)}
                className="rounded border-slate-600 bg-slate-950 text-emerald-500"
              />
              Motor Ativo
            </label>
          </div>

          {/* Gateway Presets */}
          {data && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {Object.entries(data.presets).map(([key, p]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => handleSelectPreset(key)}
                  className={`p-2.5 rounded-xl border text-left transition ${
                    providerType === key
                      ? "border-emerald-500/60 bg-emerald-500/15 text-emerald-200"
                      : "border-slate-800 bg-slate-950/60 text-slate-400 hover:text-white"
                  }`}
                >
                  <div className="text-[11px] font-bold truncate">{p.label}</div>
                  <div className="text-[10px] opacity-75 truncate mt-0.5">{key}</div>
                </button>
              ))}
            </div>
          )}

          {data?.presets[providerType] && (
            <div className="text-[11px] text-slate-400 bg-slate-950/70 border border-slate-800 rounded-lg px-3 py-2">
              💡 {data.presets[providerType].hint}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-300 mb-1">URL do Gateway / Container</label>
              <input
                type="text"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                placeholder="http://evolution_api:8080"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">Instância / Sessão</label>
              <input
                type="text"
                value={instanceName}
                onChange={(e) => setInstanceName(e.target.value)}
                placeholder="qos_noc_fortaleza"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">API Key / Token do Gateway</label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Opcional em modo simulado"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">WhatsApp do Representante (DDI+DDD)</label>
              <input
                type="text"
                value={repPhone}
                onChange={(e) => setRepPhone(e.target.value)}
                placeholder="5585999990000"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1">
              Domínio Público para Links de Aprovação 1-Clique (`/aprovar/token`)
            </label>
            <input
              type="text"
              value={publicUrl}
              onChange={(e) => setPublicUrl(e.target.value)}
              className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
            />
          </div>

          {/* Automation Toggles */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1 text-xs text-slate-300">
            <label className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={notifyIncidents}
                onChange={(e) => setNotifyIncidents(e.target.checked)}
              />
              <span>Alertar representante a cada novo incidente</span>
            </label>

            <label className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={includeApprovalLink}
                onChange={(e) => setIncludeApprovalLink(e.target.checked)}
              />
              <span>Incluir link mobile de aprovação 1-clique</span>
            </label>

            <label className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={autoDispatchMgr}
                onChange={(e) => setAutoDispatchMgr(e.target.checked)}
              />
              <span>Enviar orientação automática ao gerente do posto</span>
            </label>

            <label className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={notifyCerts}
                onChange={(e) => setNotifyCerts(e.target.checked)}
              />
              <span>Habilitar avisos de Certificado Digital vencendo</span>
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-800">
            <button
              type="button"
              onClick={handleSendTest}
              disabled={testing}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-emerald-300 transition"
            >
              <Send className="h-3.5 w-3.5" />
              {testing ? "Enviando..." : "Disparar Mensagem de Teste"}
            </button>

            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white transition"
            >
              <CheckCircle2 className="h-4 w-4" />
              {saving ? "Salvando..." : "Salvar Configuração"}
            </button>
          </div>
        </form>

        {/* Right: Quick 1-Click Dispatch Panel */}
        <div className="xl:col-span-5 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
            <Sparkles className="h-4 w-4 text-amber-400" />
            <h2 className="text-sm font-bold text-white">Disparo Rápido (Incidentes & Certificados)</h2>
          </div>

          <div className="space-y-2.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Incidentes Abertos ({data?.quick_incidents.length || 0})
            </div>
            {data?.quick_incidents.length === 0 && (
              <div className="text-xs text-slate-500 py-2">Nenhum incidente pendente no momento.</div>
            )}
            {data?.quick_incidents.slice(0, 4).map((item) => (
              <div
                key={item.incident.id}
                className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <div className="text-xs font-bold text-white truncate">{item.station_name}</div>
                  <div className="text-[11px] text-slate-400 truncate">{item.incident.title}</div>
                  <div className="text-[10px] text-slate-500 font-mono">
                    Destino: {item.manager_phone || data.config.representative_phone}
                  </div>
                </div>
                <button
                  onClick={() => handleDispatchIncident(item.incident.id)}
                  disabled={busyAction === `inc-${item.incident.id}`}
                  className="shrink-0 inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/40 text-emerald-300 text-[11px] font-semibold transition"
                >
                  <Send className="h-3 w-3" />
                  Disparar
                </button>
              </div>
            ))}
          </div>

          <div className="space-y-2.5 pt-2 border-t border-slate-800">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
              <FileBadge className="h-3.5 w-3.5 text-amber-400" />
              Certificados Vencendo ≤ 35 dias ({data?.expiring_certificates.length || 0})
            </div>
            {data?.expiring_certificates.map((c) => (
              <div
                key={c.certificate.id}
                className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <div className="text-xs font-bold text-white truncate">{c.station_name}</div>
                  <div className="text-[11px] text-amber-300">
                    {c.certificate.cert_type} • Restam {c.certificate.days_remaining} dias
                  </div>
                </div>
                <button
                  onClick={() => handleSendCertAlert(c.certificate.id)}
                  disabled={busyAction === `cert-${c.certificate.id}`}
                  className="shrink-0 inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-200 text-[11px] font-semibold transition"
                >
                  <Send className="h-3 w-3" />
                  Avisar
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Audit Log of Dispatched WhatsApp Messages */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-white flex items-center gap-2">
            <Smartphone className="h-4 w-4 text-emerald-400" />
            Fila Auditada de Mensagens & Links 1-Clique Gerados
          </h2>
          <span className="text-xs text-slate-400">Últimos {data?.logs.length || 0} disparos</span>
        </div>

        <div className="space-y-3">
          {data?.logs.map(({ log, station_name }) => {
            // Convert full URL to relative path if same host for instant preview testing
            let relativeApprovalHref = "";
            if (log.approval_url && log.approval_url.includes("/aprovar/")) {
              relativeApprovalHref = `/aprovar/${log.approval_url.split("/aprovar/")[1]}`;
            }

            return (
              <div
                key={log.id}
                className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                        log.delivery_status === "SENT"
                          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                          : log.delivery_status === "SIMULATED"
                          ? "bg-cyan-500/15 text-cyan-300 border-cyan-500/40"
                          : "bg-rose-500/20 text-rose-300 border-rose-500/40"
                      }`}
                    >
                      {log.delivery_status}
                    </span>
                    <span className="text-xs font-bold text-white">{station_name}</span>
                    <span className="text-xs text-slate-400 font-mono">→ +{log.recipient_phone}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] text-slate-300">
                      {log.recipient_role}
                    </span>
                  </div>

                  <div className="flex items-center gap-3 text-[11px] text-slate-500">
                    <span>{log.provider_used}</span>
                    {relativeApprovalHref && (
                      <Link
                        href={relativeApprovalHref}
                        target="_blank"
                        className="inline-flex items-center gap-1 text-emerald-400 hover:underline font-semibold"
                      >
                        Abrir Tela Mobile 1-Clique
                        <ExternalLink className="h-3 w-3" />
                      </Link>
                    )}
                  </div>
                </div>

                <pre className="whitespace-pre-wrap font-sans text-xs text-slate-300 bg-slate-900/80 rounded-lg p-3 border border-slate-800/80">
                  {log.message_preview}
                </pre>

                {log.error_detail && (
                  <div className="text-[11px] text-rose-300 flex items-center gap-1.5">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    {log.error_detail}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
