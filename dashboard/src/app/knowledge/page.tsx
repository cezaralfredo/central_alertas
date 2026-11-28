"use client";

import { useEffect, useState } from "react";
import { BookOpen, Bot, CheckSquare, Plus, Search, Send, Trash2 } from "lucide-react";
import { apiFetch, KnowledgeArticle, KnowledgeAskResponse, Station } from "@/lib/api";

export default function KnowledgeBasePage() {
  const [articles, setArticles] = useState<KnowledgeArticle[]>([]);
  const [stations, setStations] = useState<Station[]>([]);
  const [search, setSearch] = useState("");
  const [question, setQuestion] = useState("");
  const [selectedStation, setSelectedStation] = useState<string>("");
  const [asking, setAsking] = useState(false);
  const [aiReply, setAiReply] = useState<KnowledgeAskResponse | null>(null);

  const [showNew, setShowNew] = useState(false);
  const [newArt, setNewArt] = useState({
    title: "",
    category: "IMEX_SISTEMA",
    equipment_brand: "IMEX / Horustech",
    tags: "",
    symptom_keywords: "",
    scope_owner: "REPRESENTANTE",
    solution_steps: "",
  });

  const loadArticles = async (q = "") => {
    const query = q ? `?q=${encodeURIComponent(q)}` : "";
    const list = await apiFetch<KnowledgeArticle[]>(`/api/v1/knowledge${query}`);
    setArticles(list);
  };

  useEffect(() => {
    loadArticles();
    apiFetch<Station[]>("/api/v1/stations").then(setStations);
  }, []);

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    try {
      const res = await apiFetch<KnowledgeAskResponse>("/api/v1/knowledge/ask", {
        method: "POST",
        body: JSON.stringify({
          question,
          station_id: selectedStation ? Number(selectedStation) : null,
        }),
      });
      setAiReply(res);
    } finally {
      setAsking(false);
    }
  };

  const handleCreateArticle = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/api/v1/knowledge", {
      method: "POST",
      body: JSON.stringify(newArt),
    });
    setShowNew(false);
    setNewArt({
      title: "",
      category: "IMEX_SISTEMA",
      equipment_brand: "IMEX / Horustech",
      tags: "",
      symptom_keywords: "",
      scope_owner: "REPRESENTANTE",
      solution_steps: "",
    });
    await loadArticles(search);
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("Remover este artigo da Base de Conhecimento?")) return;
    await apiFetch(`/api/v1/knowledge/${id}`, { method: "DELETE" });
    await loadArticles(search);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <BookOpen className="h-6 w-6 text-emerald-400" /> Base de Conhecimento RAG & Consultor IA de Campo
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Fase 2: Procedimentos técnicos homologados (Companytec, Horustech, Veeder-Root, SEFAZ-CE, SiTef e IMEX) que alimentam os Agentes de IA automaticamente.
          </p>
        </div>

        <button
          onClick={() => setShowNew(!showNew)}
          className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5"
        >
          <Plus className="h-4 w-4" /> Registrar Novo Procedimento
        </button>
      </div>

      {/* RAG Field Consultant Box */}
      <div className="rounded-xl border border-emerald-500/40 bg-slate-900/90 p-5 space-y-4">
        <div className="flex items-center gap-2 text-emerald-300 font-bold text-sm">
          <Bot className="h-5 w-5" /> Consultor Técnico IA (Pesquisa RAG nos Manuais + Telemetria do Posto)
        </div>
        <form onSubmit={handleAsk} className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <input
            placeholder="Descreva a dúvida de campo (ex: Bico não libera no RFID ou Rejeição 778 NCM gasolina SEFAZ-CE)..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            className="md:col-span-2 bg-slate-950 border border-slate-700 rounded-lg px-3.5 py-2.5 text-white"
          />
          <select
            value={selectedStation}
            onChange={(e) => setSelectedStation(e.target.value)}
            className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2.5 text-white"
          >
            <option value="">Sem posto específico (Consulta Geral)</option>
            {stations.map((s) => (
              <option key={s.id} value={s.id}>
                Contexto: {s.name} ({s.overall_status})
              </option>
            ))}
          </select>
          <button
            type="submit"
            disabled={asking}
            className="rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold px-4 py-2.5 flex items-center justify-center gap-1.5 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" /> {asking ? "Consultando IA..." : "Perguntar ao Agente"}
          </button>
        </form>

        {aiReply && (
          <div className="rounded-lg bg-slate-950/90 border border-slate-800 p-4 space-y-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2.5 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-bold">
                Escopo Principal: {aiReply.scope_owner}
              </span>
              <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                Camada: {aiReply.layer}
              </span>
              <span className="text-slate-500">Motor: {aiReply.provider_used}</span>
            </div>
            <p className="text-slate-200 whitespace-pre-line leading-relaxed">{aiReply.answer}</p>
            {aiReply.checklist && aiReply.checklist.length > 0 && (
              <div className="pt-2 border-t border-slate-800/80">
                <div className="font-semibold text-slate-300 mb-1.5 flex items-center gap-1.5">
                  <CheckSquare className="h-3.5 w-3.5 text-emerald-400" /> Checklist Rápido de Campo:
                </div>
                <ul className="list-disc list-inside space-y-1 text-slate-300">
                  {aiReply.checklist.map((step, idx) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>

      {showNew && (
        <form onSubmit={handleCreateArticle} className="rounded-xl border border-slate-700 bg-slate-900 p-5 space-y-3 text-xs">
          <div className="font-bold text-sm text-white">Adicionar Solução / Manual à Base RAG</div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              required
              placeholder="Título do problema / equipamento"
              value={newArt.title}
              onChange={(e) => setNewArt({ ...newArt, title: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <select
              value={newArt.category}
              onChange={(e) => setNewArt({ ...newArt, category: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="CONCENTRADOR">Concentrador / Bombas / RFID</option>
              <option value="ATG_TANQUES">Medição de Tanques (ATG)</option>
              <option value="SEFAZ_CE">Fiscal / SEFAZ-CE / NFC-e</option>
              <option value="TEF_PAGAMENTOS">TEF / SiTef / Smart POS</option>
              <option value="IMEX_SISTEMA">Sistema IMEX / Xpert / MetaPosto</option>
              <option value="REDE_INFRA">Rede Local / TI do Posto</option>
            </select>
            <select
              value={newArt.scope_owner}
              onChange={(e) => setNewArt({ ...newArt, scope_owner: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="REPRESENTANTE">Escopo: Representante</option>
              <option value="TI_POSTO">Escopo: TI do Posto</option>
              <option value="TECNICO_BOMBA">Escopo: Assistência de Bombas/ATG</option>
              <option value="CONTADOR">Escopo: Contabilidade</option>
            </select>
            <input
              placeholder="Fabricante / Sistema (ex: Companytec Horustech)"
              value={newArt.equipment_brand}
              onChange={(e) => setNewArt({ ...newArt, equipment_brand: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <input
              placeholder="Tags (ex: erro 778, porta com, icom)"
              value={newArt.tags}
              onChange={(e) => setNewArt({ ...newArt, tags: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <input
              placeholder="Palavras-chave do sintoma"
              value={newArt.symptom_keywords}
              onChange={(e) => setNewArt({ ...newArt, symptom_keywords: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
          </div>
          <textarea
            required
            rows={4}
            placeholder="Passo a passo detalhado da solução e limite de responsabilidade..."
            value={newArt.solution_steps}
            onChange={(e) => setNewArt({ ...newArt, solution_steps: e.target.value })}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-white"
          />
          <div className="flex justify-end">
            <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white">
              Salvar na Base de Conhecimento
            </button>
          </div>
        </form>
      )}

      {/* Search bar */}
      <div className="flex items-center gap-2">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            placeholder="Filtrar manuais e soluções cadastradas..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              loadArticles(e.target.value);
            }}
            className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-4 py-2 text-xs text-white"
          />
        </div>
      </div>

      {/* Articles List */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {articles.map((art) => (
          <div key={art.id} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 space-y-3 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between gap-2 mb-1.5">
                <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-emerald-300">
                  {art.category} • {art.equipment_brand}
                </span>
                <span className="px-2 py-0.5 rounded bg-amber-500/10 border border-amber-500/20 text-[10px] text-amber-300 font-semibold">
                  Escopo: {art.scope_owner}
                </span>
              </div>
              <h3 className="font-bold text-sm text-white">{art.title}</h3>
              <p className="text-xs text-slate-300 whitespace-pre-line mt-2 leading-relaxed">{art.solution_steps}</p>
            </div>
            <div className="pt-2 border-t border-slate-800/70 flex items-center justify-between text-[11px] text-slate-500">
              <span>Tags: {art.tags || "—"}</span>
              <button
                onClick={() => handleDelete(art.id)}
                className="text-slate-500 hover:text-rose-400 p-1"
                title="Excluir artigo"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
