"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Cpu, Plus, Save, Sparkles, Wifi } from "lucide-react";
import { apiFetch, LLMConfigItem } from "@/lib/api";

export default function LLMSettingsPage() {
  const [configs, setConfigs] = useState<LLMConfigItem[]>([]);
  const [editing, setEditing] = useState<Record<number, LLMConfigItem>>({});
  const [testingId, setTestingId] = useState<number | null>(null);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [newForm, setNewForm] = useState({
    name: "Novo Endpoint Compatível OpenAI",
    provider_type: "custom",
    base_url: "http://localhost:11434/v1",
    api_key: "",
    model_name: "llama3.1",
    is_primary: false,
    is_fallback: false,
    enabled: true,
    temperature: 0.1,
  });

  const load = async () => {
    const list = await apiFetch<LLMConfigItem[]>("/api/v1/llm-configs");
    setConfigs(list);
    const map: Record<number, LLMConfigItem> = {};
    list.forEach((c) => {
      map[c.id] = { ...c };
    });
    setEditing(map);
  };

  useEffect(() => {
    load();
  }, []);

  const updateField = <K extends keyof LLMConfigItem>(id: number, key: K, val: LLMConfigItem[K]) => {
    setEditing((prev) => ({
      ...prev,
      [id]: { ...prev[id], [key]: val },
    }));
  };

  const saveConfig = async (id: number) => {
    setSavingId(id);
    try {
      const item = editing[id];
      await apiFetch(`/api/v1/llm-configs/${id}`, {
        method: "PUT",
        body: JSON.stringify(item),
      });
      await load();
    } finally {
      setSavingId(null);
    }
  };

  const testConfig = async (id: number) => {
    await saveConfig(id);
    setTestingId(id);
    try {
      await apiFetch(`/api/v1/llm-configs/${id}/test`, { method: "POST" });
      await load();
    } finally {
      setTestingId(null);
    }
  };

  const createCustomProvider = async () => {
    await apiFetch("/api/v1/llm-configs", {
      method: "POST",
      body: JSON.stringify(newForm),
    });
    setShowNew(false);
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Cpu className="h-6 w-6 text-emerald-400" /> Roteador Multi-API de LLMs
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Conecte OpenRouter, NVIDIA NIM, OpenCode, Google Gemini, OpenAI ou qualquer servidor compatível (Ollama, Groq, vLLM) com fallback automático.
          </p>
        </div>

        <button
          onClick={() => setShowNew(!showNew)}
          className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5"
        >
          <Plus className="h-4 w-4" /> Adicionar Provedor Customizado
        </button>
      </div>

      {showNew && (
        <div className="rounded-xl border border-emerald-500/40 bg-slate-900 p-5 space-y-4">
          <h2 className="font-semibold text-sm text-emerald-300">Cadastrar Novo Endpoint de LLM</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <input
              placeholder="Nome amigável (ex: Groq / Ollama Local)"
              value={newForm.name}
              onChange={(e) => setNewForm({ ...newForm, name: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <select
              value={newForm.provider_type}
              onChange={(e) => setNewForm({ ...newForm, provider_type: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="openrouter">OpenRouter</option>
              <option value="nvidia">NVIDIA NIM</option>
              <option value="opencode">OpenCode</option>
              <option value="gemini">Google Gemini</option>
              <option value="openai">OpenAI</option>
              <option value="custom">Custom OpenAI-Compatible</option>
            </select>
            <input
              placeholder="Base URL (ex: https://integrate.api.nvidia.com/v1)"
              value={newForm.base_url}
              onChange={(e) => setNewForm({ ...newForm, base_url: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <input
              placeholder="Model ID (ex: meta/llama-3.1-70b-instruct)"
              value={newForm.model_name}
              onChange={(e) => setNewForm({ ...newForm, model_name: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <input
              type="password"
              placeholder="API Key"
              value={newForm.api_key}
              onChange={(e) => setNewForm({ ...newForm, api_key: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <button
              onClick={createCustomProvider}
              className="rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold px-4 py-2"
            >
              Salvar Novo Provedor
            </button>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4">
        {configs.map((orig) => {
          const item = editing[orig.id] || orig;
          const isRuleBased = item.provider_type === "rule_based";
          return (
            <div
              key={orig.id}
              className={`rounded-xl border p-5 space-y-4 ${
                item.is_primary ? "border-emerald-500/50 bg-slate-900/90" : "border-slate-800 bg-slate-900/60"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <Sparkles className="h-4 w-4 text-emerald-400" />
                  <h2 className="font-bold text-base text-white">{item.name}</h2>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-[11px] font-mono text-slate-300">
                    {item.provider_type}
                  </span>
                  {item.is_primary && (
                    <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[11px] font-bold">
                      PRIMÁRIO
                    </span>
                  )}
                  {item.is_fallback && (
                    <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[11px] font-bold">
                      FALLBACK
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-3 text-xs">
                  {!isRuleBased && (
                    <>
                      <label className="flex items-center gap-1.5 cursor-pointer text-slate-300">
                        <input
                          type="checkbox"
                          checked={item.is_primary}
                          onChange={(e) => updateField(orig.id, "is_primary", e.target.checked)}
                        />
                        Definir Primário
                      </label>
                      <label className="flex items-center gap-1.5 cursor-pointer text-slate-300">
                        <input
                          type="checkbox"
                          checked={item.is_fallback}
                          onChange={(e) => updateField(orig.id, "is_fallback", e.target.checked)}
                        />
                        Usar como Fallback
                      </label>
                    </>
                  )}
                </div>
              </div>

              {!isRuleBased && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  <div>
                    <label className="text-slate-400 block mb-1">Base URL (OpenAI-Compatible)</label>
                    <input
                      value={item.base_url}
                      onChange={(e) => updateField(orig.id, "base_url", e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono"
                    />
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">Model ID</label>
                    <input
                      value={item.model_name}
                      onChange={(e) => updateField(orig.id, "model_name", e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono"
                    />
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">
                      API Key {orig.has_api_key ? "(Chave configurada)" : "(Pendente)"}
                    </label>
                    <input
                      type="password"
                      placeholder="Cole sua API Key aqui..."
                      value={item.api_key}
                      onChange={(e) => updateField(orig.id, "api_key", e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono"
                    />
                  </div>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-800/80 text-xs">
                <div className="text-slate-400">
                  Status de teste:{" "}
                  <strong
                    className={
                      orig.last_test_status === "OK"
                        ? "text-emerald-400"
                        : orig.last_test_status === "ERROR"
                        ? "text-rose-400"
                        : "text-slate-300"
                    }
                  >
                    {orig.last_test_status}
                  </strong>
                  {orig.last_test_message ? ` — ${orig.last_test_message}` : ""}
                </div>

                <div className="flex items-center gap-2">
                  {!isRuleBased && (
                    <button
                      disabled={savingId === orig.id}
                      onClick={() => saveConfig(orig.id)}
                      className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-medium flex items-center gap-1.5"
                    >
                      <Save className="h-3.5 w-3.5" /> Salvar
                    </button>
                  )}
                  <button
                    disabled={testingId === orig.id}
                    onClick={() => testConfig(orig.id)}
                    className="px-3 py-1.5 rounded-lg bg-emerald-600/90 hover:bg-emerald-500 text-white font-semibold flex items-center gap-1.5"
                  >
                    <Wifi className="h-3.5 w-3.5" />
                    {testingId === orig.id ? "Testando..." : "Testar Conexão"}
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
