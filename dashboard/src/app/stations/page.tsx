"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, Check, Copy, Download, Edit3, ExternalLink, KeyRound, Plus, Trash2, X } from "lucide-react";
import { apiFetch, Station } from "@/lib/api";

interface EdgeConfigPayload {
  station_code: string;
  filename: string;
  yaml: string;
}

const EMPTY_FORM = {
  code: "",
  cnpj: "",
  name: "",
  brand: "Petrobras",
  neighborhood: "",
  city: "Fortaleza",
  state: "CE",
  erp_system: "IMEX WEB / Xpert",
  has_local_it: false,
  manager_name: "",
  manager_phone: "",
  concentrador_target: "192.168.1.50:1771",
  atg_target: "192.168.1.55:10001",
  ap_target: "192.168.1.60:80",
  create_default_assets: true,
};

export default function StationsManagementPage() {
  const [stations, setStations] = useState<Station[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [yamlModal, setYamlModal] = useState<EdgeConfigPayload | null>(null);
  const [copiedYaml, setCopiedYaml] = useState(false);

  const load = async () => {
    const list = await apiFetch<Station[]>("/api/v1/stations");
    setStations(list);
  };

  useEffect(() => {
    load();
  }, []);

  const openNew = () => {
    setEditingId(null);
    setForm({ ...EMPTY_FORM });
    setErrorMsg(null);
    setShowForm(true);
  };

  const openEdit = (st: Station) => {
    setEditingId(st.id);
    setForm({
      code: st.code,
      cnpj: st.cnpj || "",
      name: st.name,
      brand: st.brand,
      neighborhood: st.neighborhood,
      city: st.city,
      state: st.state,
      erp_system: st.erp_system,
      has_local_it: st.has_local_it,
      manager_name: st.manager_name,
      manager_phone: st.manager_phone,
      concentrador_target: "192.168.1.50:1771",
      atg_target: "192.168.1.55:10001",
      ap_target: "192.168.1.60:80",
      create_default_assets: false,
    });
    setErrorMsg(null);
    setShowForm(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setErrorMsg(null);
    try {
      if (editingId) {
        await apiFetch(`/api/v1/stations/${editingId}`, {
          method: "PUT",
          body: JSON.stringify(form),
        });
      } else {
        const created = await apiFetch<Station>("/api/v1/stations", {
          method: "POST",
          body: JSON.stringify(form),
        });
        const cfg = await apiFetch<EdgeConfigPayload>(
          `/api/v1/stations/${created.id}/edge-config?central_url=${encodeURIComponent(window.location.origin)}`
        );
        setYamlModal(cfg);
      }
      setShowForm(false);
      await load();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao salvar posto");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (st: Station) => {
    if (!window.confirm(`Deseja realmente excluir o posto "${st.name}" (${st.code}) e todo o seu histórico?`)) return;
    await apiFetch(`/api/v1/stations/${st.id}`, { method: "DELETE" });
    await load();
  };

  const handleShowConfig = async (st: Station) => {
    const cfg = await apiFetch<EdgeConfigPayload>(
      `/api/v1/stations/${st.id}/edge-config?central_url=${encodeURIComponent(window.location.origin)}`
    );
    setYamlModal(cfg);
  };

  const handleDownloadWinInstaller = async (st: Station) => {
    const res = await apiFetch<{ filename: string; script: string }>(
      `/api/v1/stations/${st.id}/windows-installer?central_url=${encodeURIComponent(window.location.origin)}`
    );
    const blob = new Blob([res.script], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = res.filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDownloadYaml = () => {
    if (!yamlModal) return;
    const blob = new Blob([yamlModal.yaml], { type: "text/yaml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = yamlModal.filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCopyYaml = async () => {
    if (!yamlModal) return;
    await navigator.clipboard.writeText(yamlModal.yaml);
    setCopiedYaml(true);
    setTimeout(() => setCopiedYaml(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Building2 className="h-6 w-6 text-emerald-400" /> Gestão de Clientes / Postos
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Cadastre novos postos da sua carteira, defina se possuem TI próprio, configure os ativos das 3 camadas e baixe o <code>config.yaml</code> pronto para o Edge Agent.
          </p>
        </div>

        <button
          onClick={openNew}
          className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5"
        >
          <Plus className="h-4 w-4" /> Cadastrar Novo Posto / Cliente
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="rounded-xl border border-emerald-500/40 bg-slate-900 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base text-emerald-300">
              {editingId ? "Editar Cadastro do Posto" : "Novo Cliente / Posto de Combustível"}
            </h2>
            <button type="button" onClick={() => setShowForm(false)} className="text-slate-400 hover:text-white">
              <X className="h-4 w-4" />
            </button>
          </div>

          {errorMsg && (
            <div className="rounded-lg bg-rose-950/50 border border-rose-500/40 p-3 text-xs text-rose-200">{errorMsg}</div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div>
              <label className="text-slate-400 block mb-1">Nome do Posto *</label>
              <input
                required
                placeholder="Ex: Posto Cocó Sul"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Código Identificador Único *</label>
              <input
                required
                placeholder="Ex: POSTO-COCO-05"
                value={form.code}
                onChange={(e) => setForm({ ...form, code: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono uppercase"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">CNPJ</label>
              <input
                placeholder="00.000.000/0001-00"
                value={form.cnpj}
                onChange={(e) => setForm({ ...form, cnpj: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>

            <div>
              <label className="text-slate-400 block mb-1">Bandeira</label>
              <select
                value={form.brand}
                onChange={(e) => setForm({ ...form, brand: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              >
                <option value="Petrobras">Petrobras (Vibra)</option>
                <option value="Ipiranga">Ipiranga</option>
                <option value="Shell">Shell (Raízen)</option>
                <option value="SP / ALE">ALE / SP</option>
                <option value="Bandeira Branca">Bandeira Branca</option>
              </select>
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Sistema / Plataforma</label>
              <select
                value={form.erp_system}
                onChange={(e) => setForm({ ...form, erp_system: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              >
                <option value="IMEX WEB">IMEX WEB (Nuvem)</option>
                <option value="IMEX WEB / Xpert">IMEX WEB / Xpert</option>
                <option value="IMEX WEB / MetaPosto">IMEX WEB / MetaPosto</option>
                <option value="Xpert Desktop">Xpert Legado</option>
                <option value="Meta.Net / MetaPosto">Meta.Net / MetaPosto Legado</option>
              </select>
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Bairro / Cidade / UF</label>
              <div className="grid grid-cols-3 gap-1.5">
                <input
                  placeholder="Bairro"
                  value={form.neighborhood}
                  onChange={(e) => setForm({ ...form, neighborhood: e.target.value })}
                  className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-white"
                />
                <input
                  placeholder="Cidade"
                  value={form.city}
                  onChange={(e) => setForm({ ...form, city: e.target.value })}
                  className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-white"
                />
                <input
                  placeholder="UF"
                  maxLength={2}
                  value={form.state}
                  onChange={(e) => setForm({ ...form, state: e.target.value })}
                  className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-white uppercase"
                />
              </div>
            </div>

            <div>
              <label className="text-slate-400 block mb-1">Nome do Gerente / Responsável</label>
              <input
                placeholder="Ex: João Paulo"
                value={form.manager_name}
                onChange={(e) => setForm({ ...form, manager_name: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">WhatsApp do Gerente</label>
              <input
                placeholder="(85) 99999-0000"
                value={form.manager_phone}
                onChange={(e) => setForm({ ...form, manager_phone: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2 cursor-pointer text-slate-200 font-medium">
                <input
                  type="checkbox"
                  checked={form.has_local_it}
                  onChange={(e) => setForm({ ...form, has_local_it: e.target.checked })}
                />
                Cliente possui TI próprio / terceirizado fixo
              </label>
            </div>
          </div>

          {!editingId && (
            <div className="pt-3 border-t border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">IP:Porta Concentrador Pista (Padrão)</label>
                <input
                  value={form.concentrador_target}
                  onChange={(e) => setForm({ ...form, concentrador_target: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">IP:Porta Console ATG Veeder-Root</label>
                <input
                  value={form.atg_target}
                  onChange={(e) => setForm({ ...form, atg_target: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">IP:Porta Access Point Wi-Fi Pista</label>
                <input
                  value={form.ap_target}
                  onChange={(e) => setForm({ ...form, ap_target: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono"
                />
              </div>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white disabled:opacity-50"
            >
              {saving ? "Salvando..." : editingId ? "Salvar Alterações" : "Criar Posto e Gerar config.yaml"}
            </button>
          </div>
        </form>
      )}

      {yamlModal && (
        <div className="rounded-xl border border-sky-500/40 bg-slate-900 p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-bold text-sm text-sky-300 flex items-center gap-2">
                <KeyRound className="h-4 w-4" /> Arquivo <code>{yamlModal.filename}</code> Pronto para o Servidor do Posto
              </h2>
              <p className="text-xs text-slate-400">
                Salve como <code>config.yaml</code> na pasta do <code>edge-agent</code> no Windows do cliente e execute <code>python -m agent.runner --config config.yaml</code>.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={handleCopyYaml}
                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-white flex items-center gap-1.5"
              >
                {copiedYaml ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                {copiedYaml ? "Copiado!" : "Copiar YAML"}
              </button>
              <button
                onClick={handleDownloadYaml}
                className="px-3.5 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white flex items-center gap-1.5"
              >
                <Download className="h-3.5 w-3.5" /> Baixar {yamlModal.filename}
              </button>
              <button onClick={() => setYamlModal(null)} className="p-1.5 text-slate-400 hover:text-white">
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
          <pre className="rounded-lg bg-black/60 border border-slate-800 p-3.5 text-[11px] font-mono text-emerald-200 overflow-x-auto max-h-72">
            {yamlModal.yaml}
          </pre>
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900/90 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Posto / Código</th>
                <th className="py-3 px-4">Local / Bandeira</th>
                <th className="py-3 px-4">Plataforma</th>
                <th className="py-3 px-4">TI do Posto</th>
                <th className="py-3 px-4">Gerente</th>
                <th className="py-3 px-4 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {stations.map((st) => (
                <tr key={st.id} className="hover:bg-slate-800/30">
                  <td className="py-3.5 px-4">
                    <div className="font-bold text-white text-sm">{st.name}</div>
                    <div className="font-mono text-[11px] text-slate-400">
                      {st.code} {st.cnpj ? `• ${st.cnpj}` : ""}
                    </div>
                  </td>
                  <td className="py-3.5 px-4 text-slate-300">
                    {st.neighborhood || "—"}, {st.city}-{st.state}
                    <div className="text-[11px] text-slate-400">Bandeira: {st.brand}</div>
                  </td>
                  <td className="py-3.5 px-4 text-slate-300">{st.erp_system}</td>
                  <td className="py-3.5 px-4">
                    <span
                      className={`px-2 py-0.5 rounded border text-[11px] ${
                        st.has_local_it
                          ? "border-sky-500/30 bg-sky-500/10 text-sky-300"
                          : "border-amber-500/30 bg-amber-500/10 text-amber-300"
                      }`}
                    >
                      {st.has_local_it ? "Com TI Fixo" : "Sem TI Fixo"}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-300">
                    <div>{st.manager_name || "—"}</div>
                    <div className="text-[11px] text-slate-400">{st.manager_phone}</div>
                  </td>
                  <td className="py-3.5 px-4">
                    <div className="flex items-center justify-end gap-1.5">
                      <button
                        onClick={() => handleDownloadWinInstaller(st)}
                        title="Baixar Instalador 1-Clique Serviço Invisível do Windows (.ps1)"
                        className="px-2.5 py-1.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/25 font-bold flex items-center gap-1"
                      >
                        <Download className="h-3.5 w-3.5" /> Serviço Win
                      </button>
                      <button
                        onClick={() => handleShowConfig(st)}
                        title="Gerar config.yaml do Edge Agent"
                        className="px-2.5 py-1.5 rounded bg-sky-500/15 border border-sky-500/30 text-sky-300 hover:bg-sky-500/25 font-medium flex items-center gap-1"
                      >
                        <Download className="h-3.5 w-3.5" /> YAML
                      </button>
                      <Link
                        href={`/stations/${st.id}`}
                        className="px-2.5 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1"
                      >
                        Camadas <ExternalLink className="h-3 w-3" />
                      </Link>
                      <button
                        onClick={() => openEdit(st)}
                        title="Editar posto"
                        className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => handleDelete(st)}
                        title="Excluir posto"
                        className="p-1.5 rounded bg-rose-950/50 hover:bg-rose-900/60 text-rose-300 border border-rose-500/30"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {stations.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-400">
                    Nenhum posto cadastrado. Clique em &ldquo;Cadastrar Novo Posto / Cliente&rdquo; para iniciar.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
