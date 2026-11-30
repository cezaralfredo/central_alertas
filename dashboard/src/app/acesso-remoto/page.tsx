"use client";

import { useEffect, useState } from "react";
import { Check, Copy, Edit3, ExternalLink, LaptopMinimal, RefreshCw, Search, Wrench } from "lucide-react";
import { apiFetch, RemoteAccessResponse } from "@/lib/api";

export default function RemoteAccessPage() {
  const [data, setData] = useState<RemoteAccessResponse | null>(null);
  const [query, setQuery] = useState("");
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState({ anydesk_id: "", rustdesk_id: "", remote_alias: "" });
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = async () => {
    const res = await apiFetch<RemoteAccessResponse>("/api/v1/remote-access");
    setData(res);
  };

  useEffect(() => {
    load();
  }, []);

  const handleCopy = async (key: string, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const handleSaveIds = async (pcId: number) => {
    await apiFetch(`/api/v1/computers/${pcId}/remote-access`, {
      method: "PUT",
      body: JSON.stringify(form),
    });
    setEditingId(null);
    await load();
  };

  const handleUnlockDaemon = async (pcId: number, tool: "anydesk" | "rustdesk") => {
    const res = await apiFetch<{ message: string }>(`/api/v1/computers/${pcId}/unlock-remote?tool=${tool}`, {
      method: "POST",
    });
    setFeedback(res.message);
    await load();
  };

  if (!data) {
    return <div className="text-slate-400 text-sm py-12">Carregando catálogo 1-Clique AnyDesk e RustDesk...</div>;
  }

  const { summary, items } = data;
  const q = query.toLowerCase().trim();
  const filtered = items.filter(({ computer: pc, station_name, neighborhood }) => {
    if (!q) return true;
    return (
      station_name.toLowerCase().includes(q) ||
      neighborhood.toLowerCase().includes(q) ||
      pc.machine_name.toLowerCase().includes(q) ||
      (pc.anydesk_id || "").includes(q) ||
      (pc.rustdesk_id || "").includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <LaptopMinimal className="h-6 w-6 text-emerald-400" /> Central de Acesso Remoto (AnyDesk + RustDesk)
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Conecte-se em 1 clique à tela de qualquer Servidor ou Caixa PDV. Se o serviço remoto travar no posto, destrave-o pelo Edge Agent sem ligar para o caixa.
          </p>
        </div>

        <button
          onClick={load}
          className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-white flex items-center gap-1.5"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Atualizar
        </button>
      </div>

      {feedback && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/25 p-3.5 text-xs text-emerald-300 flex items-center justify-between">
          <span className="font-semibold">{feedback}</span>
          <button onClick={() => setFeedback(null)} className="text-slate-400 hover:text-white">
            Fechar
          </button>
        </div>
      )}

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Estações Cadastradas</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.total_hosts}</div>
        </div>
        <div className="rounded-xl border border-rose-500/30 bg-rose-950/15 p-4">
          <div className="text-xs text-rose-300">AnyDesk Prontos</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.anydesk_ready}</div>
        </div>
        <div className="rounded-xl border border-sky-500/30 bg-sky-950/15 p-4">
          <div className="text-xs text-sky-300">RustDesk Prontos</div>
          <div className="text-2xl font-bold text-white mt-1">{summary.rustdesk_ready}</div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-4">
          <div className="text-xs text-amber-300">Agente Remoto Travado</div>
          <div className="text-2xl font-bold text-amber-300 mt-1">{summary.daemon_offline}</div>
          <div className="text-[11px] text-slate-400">PC online, mas remoto fechado</div>
        </div>
      </div>

      {/* Instant Search */}
      <div className="relative">
        <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
        <input
          placeholder="Buscar por nome do posto, bairro, Caixa/Servidor ou número do AnyDesk/RustDesk..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="w-full bg-slate-900 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-xs sm:text-sm text-white"
        />
      </div>

      {/* Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filtered.map(({ computer: pc, station_name, neighborhood, anydesk_uri, rustdesk_uri }) => (
          <div key={pc.id} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-xs font-semibold text-emerald-400">
                  {station_name} ({neighborhood})
                </div>
                <h2 className="font-bold text-base text-white mt-0.5">{pc.machine_name}</h2>
                <div className="text-[11px] font-mono text-slate-400">
                  {pc.machine_role} • IP Local: {pc.local_ip} • {pc.is_online ? "PC Online" : "PC Sem Rede"}
                </div>
              </div>

              <button
                onClick={() => {
                  setEditingId(editingId === pc.id ? null : pc.id);
                  setForm({
                    anydesk_id: pc.anydesk_id || "",
                    rustdesk_id: pc.rustdesk_id || "",
                    remote_alias: pc.remote_alias || "",
                  });
                }}
                className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
                title="Editar IDs AnyDesk / RustDesk"
              >
                <Edit3 className="h-3.5 w-3.5" />
              </button>
            </div>

            {editingId === pc.id && (
              <div className="rounded-lg bg-slate-950 border border-slate-700 p-3.5 space-y-2.5 text-xs">
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="text-slate-400 block mb-1">ID AnyDesk</label>
                    <input
                      placeholder="Ex: 892 310 554"
                      value={form.anydesk_id}
                      onChange={(e) => setForm({ ...form, anydesk_id: e.target.value })}
                      className="w-full bg-slate-900 border border-slate-700 rounded px-2.5 py-1.5 text-white font-mono"
                    />
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">ID RustDesk</label>
                    <input
                      placeholder="Ex: 210 994 118"
                      value={form.rustdesk_id}
                      onChange={(e) => setForm({ ...form, rustdesk_id: e.target.value })}
                      className="w-full bg-slate-900 border border-slate-700 rounded px-2.5 py-1.5 text-white font-mono"
                    />
                  </div>
                </div>
                <div className="flex justify-end">
                  <button
                    onClick={() => handleSaveIds(pc.id)}
                    className="px-3.5 py-1.5 rounded bg-emerald-600 text-white font-bold"
                  >
                    Salvar IDs
                  </button>
                </div>
              </div>
            )}

            {/* AnyDesk Row */}
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <div className="font-bold text-rose-400 flex items-center gap-2">
                  <span>AnyDesk</span>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] ${
                      pc.anydesk_status === "ONLINE"
                        ? "bg-emerald-500/15 text-emerald-300"
                        : "bg-amber-500/20 text-amber-300"
                    }`}
                  >
                    {pc.anydesk_status || "ONLINE"}
                  </span>
                </div>
                <div className="font-mono text-sm text-white mt-0.5">{pc.anydesk_id || "Não informado"}</div>
              </div>

              <div className="flex items-center gap-1.5">
                {pc.anydesk_status === "OFFLINE" && pc.is_online && (
                  <button
                    onClick={() => handleUnlockDaemon(pc.id, "anydesk")}
                    className="px-2.5 py-1.5 rounded bg-amber-500/20 border border-amber-500/40 text-amber-300 font-semibold flex items-center gap-1"
                    title="Reiniciar serviço AnyDesk via Edge Agent"
                  >
                    <Wrench className="h-3 w-3" /> Destravar
                  </button>
                )}
                {pc.anydesk_id && (
                  <>
                    <button
                      onClick={() => handleCopy(`ad-${pc.id}`, pc.anydesk_id || "")}
                      className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                      title="Copiar ID AnyDesk"
                    >
                      {copiedKey === `ad-${pc.id}` ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                    </button>
                    <a
                      href={anydesk_uri}
                      className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 font-bold text-white flex items-center gap-1"
                    >
                      Conectar <ExternalLink className="h-3 w-3" />
                    </a>
                  </>
                )}
              </div>
            </div>

            {/* RustDesk Row */}
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <div className="font-bold text-sky-400 flex items-center gap-2">
                  <span>RustDesk</span>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] ${
                      pc.rustdesk_status === "ONLINE"
                        ? "bg-emerald-500/15 text-emerald-300"
                        : "bg-amber-500/20 text-amber-300"
                    }`}
                  >
                    {pc.rustdesk_status || "ONLINE"}
                  </span>
                </div>
                <div className="font-mono text-sm text-white mt-0.5">{pc.rustdesk_id || "Não informado"}</div>
              </div>

              <div className="flex items-center gap-1.5">
                {pc.rustdesk_status === "OFFLINE" && pc.is_online && (
                  <button
                    onClick={() => handleUnlockDaemon(pc.id, "rustdesk")}
                    className="px-2.5 py-1.5 rounded bg-amber-500/20 border border-amber-500/40 text-amber-300 font-semibold flex items-center gap-1"
                  >
                    <Wrench className="h-3 w-3" /> Destravar
                  </button>
                )}
                {pc.rustdesk_id && (
                  <>
                    <button
                      onClick={() => handleCopy(`rd-${pc.id}`, pc.rustdesk_id || "")}
                      className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                      title="Copiar ID RustDesk"
                    >
                      {copiedKey === `rd-${pc.id}` ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                    </button>
                    <a
                      href={rustdesk_uri}
                      className="px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 font-bold text-white flex items-center gap-1"
                    >
                      Conectar <ExternalLink className="h-3 w-3" />
                    </a>
                  </>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
