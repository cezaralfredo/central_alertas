"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bot,
  CheckCircle2,
  MessageSquare,
  RefreshCw,
  Send,
  Settings2,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Zap,
} from "lucide-react";
import { apiFetch } from "@/lib/api";

interface JevHubResponse {
  config: {
    id: number;
    enabled: boolean;
    mode: string;
    engine_provider: string;
    typesafe_api_key: string;
    has_typesafe_key: boolean;
    ignore_groups: boolean;
    anti_ban_jitter: boolean;
    auto_handoff_on_critical: boolean;
    opt_out_keywords: string;
  };
  summary: {
    total_triaged: number;
    auto_replied: number;
    handoff_pending: number;
    avg_confidence_pct: number;
  };
  logs: {
    log: {
      id: number;
      sender_phone: string;
      sender_name: string;
      inbound_text: string;
      detected_intent: string;
      urgency_score: number;
      confidence: number;
      responsible_scope: string;
      handoff_to_human: boolean;
      suggested_reply: string;
      auto_replied: boolean;
      engine_used: string;
      status: string;
      created_at: string;
    };
    station_name: string;
  }[];
}

export default function JevOrchestratorPage() {
  const [data, setData] = useState<JevHubResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [toast, setToast] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  // Config state
  const [enabled, setEnabled] = useState(true);
  const [mode, setMode] = useState("COPILOT");
  const [engineProvider, setEngineProvider] = useState("HYBRID_SYSTEM_ONE");
  const [typesafeKey, setTypesafeKey] = useState("");
  const [ignoreGroups, setIgnoreGroups] = useState(true);
  const [antiBanJitter, setAntiBanJitter] = useState(true);
  const [autoHandoff, setAutoHandoff] = useState(TrueOrFalseDefault(true));
  const [optOutKeywords, setOptOutKeywords] = useState("#parar,parar,#humano,atendente");

  // Simulator state
  const [simPhone, setSimPhone] = useState("5585988112233");
  const [simName, setSimName] = useState("Gerente Posto Messejana");
  const [simText, setSimText] = useState(
    "Cezar, o caixa 01 parou de passar cartão no Pinpad e a NFC-e deu rejeição 704 de horário!"
  );

  function TrueOrFalseDefault(v: boolean) {
    return v;
  }

  const showToast = (type: "ok" | "err", text: string) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 5500);
  };

  const loadData = async () => {
    try {
      setLoading(true);
      const res = await apiFetch<JevHubResponse>("/api/v1/jev");
      setData(res);
      setEnabled(res.config.enabled);
      setMode(res.config.mode);
      setEngineProvider(res.config.engine_provider);
      setTypesafeKey(res.config.typesafe_api_key || "");
      setIgnoreGroups(res.config.ignore_groups);
      setAntiBanJitter(res.config.anti_ban_jitter);
      setAutoHandoff(res.config.auto_handoff_on_critical);
      setOptOutKeywords(res.config.opt_out_keywords);
    } catch (e: unknown) {
      showToast("err", e instanceof Error ? e.message : "Erro ao carregar Agente JEV");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSaving(true);
      await apiFetch("/api/v1/jev/config", {
        method: "PUT",
        body: JSON.stringify({
          enabled,
          mode,
          engine_provider: engineProvider,
          typesafe_api_key: typesafeKey,
          ignore_groups: ignoreGroups,
          anti_ban_jitter: antiBanJitter,
          auto_handoff_on_critical: autoHandoff,
          opt_out_keywords: optOutKeywords,
        }),
      });
      showToast("ok", "Configuração do Orquestrador JEV atualizada!");
      await loadData();
    } catch (e: unknown) {
      showToast("err", e instanceof Error ? e.message : "Erro ao salvar");
    } finally {
      setSaving(false);
    }
  };

  const handleSimulate = async (presetText?: string, presetName?: string) => {
    const finalTxt = presetText || simText;
    const finalName = presetName || simName;
    if (presetText) setSimText(presetText);
    if (presetName) setSimName(presetName);

    try {
      setSimulating(true);
      await apiFetch("/api/v1/jev/simulate-inbound", {
        method: "POST",
        body: JSON.stringify({
          sender_phone: simPhone,
          sender_name: finalName,
          message_text: finalTxt,
        }),
      });
      showToast("ok", "Mensagem triada pelo JEV cruzando Base RAG e telemetria ao vivo do posto!");
      await loadData();
    } catch (e: unknown) {
      showToast("err", e instanceof Error ? e.message : "Erro ao simular triagem JEV");
    } finally {
      setSimulating(false);
    }
  };

  const handleApproveAndSend = async (logId: number) => {
    try {
      setBusyId(logId);
      const res = await apiFetch<{ ok: boolean; message: string }>(
        `/api/v1/jev/logs/${logId}/approve-send`,
        { method: "POST" }
      );
      showToast(res.ok ? "ok" : "err", `Resposta enviada ao cliente: ${res.message}`);
      await loadData();
    } catch (e: unknown) {
      showToast("err", e instanceof Error ? e.message : "Erro ao enviar resposta");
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
            <Bot className="h-3.5 w-3.5" />
            Orquestrador JEV • Decisão Rápida System-One + Telemetria Ao Vivo + Handoff Humano
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            Agente JEV — Triagem Receptiva Inteligente no WhatsApp
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Inspirado na arquitetura DeskcommCRM + TypeSafe Jev: classifica mensagens recebidas de gerentes e caixas em
            milissegundos, consulta a telemetria real do posto antes de responder, filtra escopo de terceiros e faz
            handoff humano seguro.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start">
          <Link
            href="/whatsapp"
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition"
          >
            QR Code WAHA
          </Link>
          <button
            onClick={loadData}
            disabled={loading}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Atualizar
          </button>
        </div>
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
            <div className="text-xs text-slate-400">Mensagens Triadas pelo JEV</div>
            <div className="mt-1 text-2xl font-bold text-white">{data.summary.total_triaged}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Respondidas / Aprovadas</div>
            <div className="mt-1 text-2xl font-bold text-emerald-400">{data.summary.auto_replied}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Aguardando Handoff Humano</div>
            <div className="mt-1 text-2xl font-bold text-amber-400">{data.summary.handoff_pending}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Confiança Média System-One</div>
            <div className="mt-1 text-2xl font-bold text-cyan-400">{data.summary.avg_confidence_pct}%</div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: JEV Configuration */}
        <form
          onSubmit={handleSaveConfig}
          className="xl:col-span-6 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4"
        >
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Settings2 className="h-4 w-4 text-emerald-400" />
              <h2 className="text-sm font-bold text-white">Política de Operação & Anti-Banimento</h2>
            </div>
            <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={enabled}
                onChange={(e) => setEnabled(e.target.checked)}
              />
              JEV Ativo
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {[
              {
                id: "COPILOT",
                title: "Modo Copiloto",
                desc: "Classifica e sugere resposta p/ 1 clique",
              },
              {
                id: "AUTOPILOT",
                title: "Piloto Automático",
                desc: "Responde dúvidas técnicas sozinho c/ jitter",
              },
              {
                id: "DISABLED",
                title: "Pausado",
                desc: "Apenas disparo ativo de alertas",
              },
            ].map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => setMode(m.id)}
                className={`p-3 rounded-xl border text-left transition ${
                  mode === m.id
                    ? "border-emerald-500/60 bg-emerald-500/15 text-emerald-200"
                    : "border-slate-800 bg-slate-950/60 text-slate-400 hover:text-white"
                }`}
              >
                <div className="text-xs font-bold">{m.title}</div>
                <div className="text-[10px] opacity-80 mt-0.5">{m.desc}</div>
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-300 mb-1">Motor de Decisão</label>
              <select
                value={engineProvider}
                onChange={(e) => setEngineProvider(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
              >
                <option value="HYBRID_SYSTEM_ONE">JEV Híbrido Local + Telemetria + RAG (Zero Custo)</option>
                <option value="TYPESAFE_JEV_API">TypeSafe Jev Cloud API (/v1/systemone)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">TypeSafe API Key (Opcional `jv_live_...`)</label>
              <input
                type="password"
                value={typesafeKey}
                onChange={(e) => setTypesafeKey(e.target.value)}
                placeholder="Opcional — só para TypeSafe Cloud"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1">
              Palavras-chave de Opt-Out / Chamada Humana Imediata
            </label>
            <input
              type="text"
              value={optOutKeywords}
              onChange={(e) => setOptOutKeywords(e.target.value)}
              className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
            />
          </div>

          <div className="space-y-2 text-xs text-slate-300">
            <label className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={ignoreGroups}
                onChange={(e) => setIgnoreGroups(e.target.checked)}
              />
              <span>Ignorar grupos de WhatsApp (`@g.us`) para evitar ruído</span>
            </label>
            <label className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={antiBanJitter}
                onChange={(e) => setAntiBanJitter(e.target.checked)}
              />
              <span>Proteção Anti-Banimento (Throttle & Jitter humano entre 1.1s e 2.4s)</span>
            </label>
            <label className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={autoHandoff}
                onChange={(e) => setAutoHandoff(e.target.checked)}
              />
              <span>Handoff Humano automático em urgência ≥ 85 ou falha física de bomba</span>
            </label>
          </div>

          <div className="flex justify-end pt-2 border-t border-slate-800">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white transition"
            >
              <CheckCircle2 className="h-4 w-4" />
              {saving ? "Salvando..." : "Salvar Política JEV"}
            </button>
          </div>
        </form>

        {/* Right: Interactive Inbound Simulator */}
        <div className="xl:col-span-6 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
            <Sparkles className="h-4 w-4 text-amber-400" />
            <h2 className="text-sm font-bold text-white">Simulador Receptivo WhatsApp → JEV</h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-300 mb-1">Nome do Remetente</label>
              <input
                type="text"
                value={simName}
                onChange={(e) => setSimName(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1">Telefone WhatsApp</label>
              <input
                type="text"
                value={simPhone}
                onChange={(e) => setSimPhone(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1">Mensagem recebida do Posto</label>
            <textarea
              rows={3}
              value={simText}
              onChange={(e) => setSimText(e.target.value)}
              className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>

          <div className="space-y-1.5">
            <div className="text-[11px] text-slate-400 flex items-center gap-1">
              <Zap className="h-3.5 w-3.5 text-amber-400" />
              Cenários rápidos de teste:
            </div>
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() =>
                  handleSimulate(
                    "No Posto Messejana o Pinpad USB parou de passar cartão e o caixa deu erro 704 na NFC-e!",
                    "Gerente Messejana"
                  )
                }
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 border border-slate-700 transition"
              >
                Pinpad + Erro 704 (Messejana)
              </button>
              <button
                type="button"
                onClick={() =>
                  handleSimulate(
                    "No Posto Beira Mar a bomba 04 vazou no bloco medidor e apagou o display!",
                    "Pista Beira Mar"
                  )
                }
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 border border-slate-700 transition"
              >
                Falha Física Bomba (Escopo Terceiro)
              </button>
              <button
                type="button"
                onClick={() =>
                  handleSimulate(
                    "Qual NCM e CFOP devo colocar na gasolina aditivada para não rejeitar na SEFAZ?",
                    "Caixa Aldeota"
                  )
                }
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 border border-slate-700 transition"
              >
                Regra Fiscal (Contador)
              </button>
              <button
                type="button"
                onClick={() =>
                  handleSimulate("Quero falar com um atendente #humano urgente por favor", "Cliente Posto")
                }
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 border border-slate-700 transition"
              >
                Pedido #humano
              </button>
            </div>
          </div>

          <button
            type="button"
            onClick={() => handleSimulate()}
            disabled={simulating}
            className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center justify-center gap-2 transition"
          >
            <MessageSquare className="h-4 w-4" />
            {simulating ? "Processando no JEV..." : "Testar Triagem & Resposta Contextual"}
          </button>
        </div>
      </div>

      {/* Triaged Inbound Queue */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-white flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Fila Receptiva Triada pelo JEV (Intenção, Escopo & Resposta Cruzada c/ Telemetria)
          </h2>
          <span className="text-xs text-slate-400">{data?.logs.length || 0} interações</span>
        </div>

        <div className="space-y-3">
          {data?.logs.map(({ log, station_name }) => (
            <div
              key={log.id}
              className={`rounded-xl border p-4 space-y-3 ${
                log.status === "HANDOFF_PENDING"
                  ? "border-amber-500/40 bg-slate-950/85"
                  : "border-slate-800 bg-slate-950/70"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-500/40">
                    {log.detected_intent}
                  </span>
                  <span className="text-xs font-bold text-white">{station_name}</span>
                  <span className="text-xs text-slate-400">
                    {log.sender_name} (+{log.sender_phone})
                  </span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] text-slate-300">
                    Escopo: {log.responsible_scope}
                  </span>
                </div>

                <div className="flex items-center gap-2 text-[11px]">
                  <span className="text-slate-400">
                    Urgência: <strong className="text-white">{log.urgency_score}/100</strong>
                  </span>
                  <span className="text-cyan-300 font-mono">{Math.round(log.confidence * 100)}% conf.</span>
                  {log.handoff_to_human && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/40 text-[10px] font-bold">
                      <UserCheck className="h-3 w-3" />
                      HANDOFF HUMANO
                    </span>
                  )}
                </div>
              </div>

              <div className="text-xs text-slate-200 bg-slate-900/90 p-3 rounded-lg border border-slate-800">
                <span className="text-slate-400 font-semibold">Cliente enviou: </span>“{log.inbound_text}”
              </div>

              <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 bg-emerald-500/5 border border-emerald-500/20 rounded-lg p-3">
                <div className="space-y-1 flex-1">
                  <div className="text-[11px] font-semibold text-emerald-300">
                    Resposta elaborada pelo JEV ({log.status}):
                  </div>
                  <pre className="whitespace-pre-wrap font-sans text-xs text-slate-300">{log.suggested_reply}</pre>
                </div>

                {log.status !== "AUTO_REPLIED" && log.status !== "APPROVED_SENT" && (
                  <button
                    onClick={() => handleApproveAndSend(log.id)}
                    disabled={busyId === log.id}
                    className="shrink-0 inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white transition"
                  >
                    <Send className="h-3.5 w-3.5" />
                    {busyId === log.id ? "Enviando..." : "Aprovar & Enviar"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
