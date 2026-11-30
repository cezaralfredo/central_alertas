"use client";

import { useEffect, useState } from "react";
import { Check, Copy, FileBadge, Plus, Trash2 } from "lucide-react";
import { apiFetch, CertificatesResponse, Station } from "@/lib/api";

export default function CertificatesPage() {
  const [data, setData] = useState<CertificatesResponse | null>(null);
  const [stations, setStations] = useState<Station[]>([]);
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    station_id: 1,
    holder_name: "",
    cnpj: "",
    cert_type: "A1_PFX",
    issuer: "Soluti / ICP-Brasil",
    applied_to: "Servidor Fiscal (NFC-e / SEFAZ-CE)",
    expiration_date: "2027-06-30",
    notes: "",
  });

  const load = async () => {
    const [certRes, stRes] = await Promise.all([
      apiFetch<CertificatesResponse>("/api/v1/certificates"),
      apiFetch<Station[]>("/api/v1/stations"),
    ]);
    setData(certRes);
    setStations(stRes);
    if (stRes.length > 0 && form.station_id === 1) {
      setForm((prev) => ({
        ...prev,
        station_id: stRes[0].id,
        holder_name: stRes[0].name,
        cnpj: stRes[0].cnpj || "",
      }));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/api/v1/certificates", {
      method: "POST",
      body: JSON.stringify(form),
    });
    setShowAdd(false);
    await load();
  };

  const handleCopyMsg = async (id: number, msg: string) => {
    await navigator.clipboard.writeText(msg);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("Remover este certificado do controle de vencimentos?")) return;
    await apiFetch(`/api/v1/certificates/${id}`, { method: "DELETE" });
    await load();
  };

  if (!data) {
    return <div className="text-slate-400 text-sm py-12">Carregando controle de Certificados Digitais A1/A3...</div>;
  }

  const { summary, items } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <FileBadge className="h-6 w-6 text-emerald-400" /> Controle de Vencimentos de Certificados Digitais
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Antecipe renovações de Certificados A1 (.PFX) e A3 (Token/Cartão) com régua preventiva de 30, 15 e 7 dias para nenhum posto parar de emitir NFC-e na SEFAZ-CE.
          </p>
        </div>

        <button
          onClick={() => setShowAdd(!showAdd)}
          className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5"
        >
          <Plus className="h-4 w-4" /> Cadastrar Certificado
        </button>
      </div>

      {/* Régua de Vencimento */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4">
          <div className="text-xs text-emerald-300">Em Dia (&gt; 30 dias)</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{summary.ok_gt_30d}</div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-4">
          <div className="text-xs text-amber-300">Atenção (16 a 30 dias)</div>
          <div className="text-2xl font-bold text-amber-300 mt-1">{summary.attention_16_30d}</div>
        </div>
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/25 p-4">
          <div className="text-xs text-rose-300">Urgente (&le; 15 dias)</div>
          <div className="text-2xl font-bold text-rose-300 mt-1">{summary.urgent_le_15d}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Vencidos (Bloqueio Fiscal)</div>
          <div className="text-2xl font-bold text-rose-400 mt-1">{summary.expired}</div>
        </div>
      </div>

      {showAdd && (
        <form onSubmit={handleAdd} className="rounded-xl border border-emerald-500/40 bg-slate-900 p-5 space-y-3 text-xs">
          <div className="font-bold text-sm text-emerald-300">Registrar Certificado Digital (A1 ou A3)</div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div>
              <label className="text-slate-400 block mb-1">Posto *</label>
              <select
                value={form.station_id}
                onChange={(e) => {
                  const id = Number(e.target.value);
                  const st = stations.find((s) => s.id === id);
                  setForm({
                    ...form,
                    station_id: id,
                    holder_name: st?.name || "",
                    cnpj: st?.cnpj || "",
                  });
                }}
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
              <label className="text-slate-400 block mb-1">Razão Social / Titular *</label>
              <input
                required
                value={form.holder_name}
                onChange={(e) => setForm({ ...form, holder_name: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">CNPJ</label>
              <input
                placeholder="00.000.000/0001-00"
                value={form.cnpj}
                onChange={(e) => setForm({ ...form, cnpj: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Tipo</label>
              <select
                value={form.cert_type}
                onChange={(e) => setForm({ ...form, cert_type: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              >
                <option value="A1_PFX">A1 (Arquivo .PFX — Recomendado)</option>
                <option value="A3_TOKEN">A3 (Token USB / Cartão)</option>
              </select>
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Data Exata de Vencimento *</label>
              <input
                required
                type="date"
                value={form.expiration_date}
                onChange={(e) => setForm({ ...form, expiration_date: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="text-slate-400 block mb-1">Certificadora / Aplicação</label>
              <input
                value={form.applied_to}
                onChange={(e) => setForm({ ...form, applied_to: e.target.value })}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
              />
            </div>
          </div>
          <div className="flex justify-end">
            <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white">
              Salvar Certificado
            </button>
          </div>
        </form>
      )}

      {/* Certificates Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Posto / CNPJ</th>
                <th className="py-3 px-4">Tipo &amp; Uso</th>
                <th className="py-3 px-4">Vencimento</th>
                <th className="py-3 px-4">Prazo Restante</th>
                <th className="py-3 px-4 text-right">Ações Preventivas</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {items.map(({ certificate: cert, station_name, renewal_whatsapp_message }) => {
                const badgeStyle =
                  cert.status === "OK"
                    ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                    : cert.status === "ATTENTION"
                    ? "bg-amber-500/15 text-amber-300 border-amber-500/30"
                    : "bg-rose-500/20 text-rose-300 border-rose-500/40";

                const formattedDate = cert.expiration_date.split("-").reverse().join("/");

                return (
                  <tr key={cert.id} className="hover:bg-slate-800/30">
                    <td className="py-3.5 px-4">
                      <div className="font-bold text-white text-sm">{station_name}</div>
                      <div className="font-mono text-[11px] text-slate-400">{cert.cnpj}</div>
                    </td>
                    <td className="py-3.5 px-4 text-slate-300">
                      <div className="font-semibold">{cert.cert_type === "A1_PFX" ? "A1 (.PFX)" : "A3 (Token)"} • {cert.issuer}</div>
                      <div className="text-[11px] text-slate-400">{cert.applied_to}</div>
                    </td>
                    <td className="py-3.5 px-4 font-mono font-semibold text-white">{formattedDate}</td>
                    <td className="py-3.5 px-4">
                      <span className={`px-2.5 py-1 rounded-full border font-bold text-[11px] ${badgeStyle}`}>
                        {cert.days_remaining < 0 ? `Vencido há ${Math.abs(cert.days_remaining)}d` : `${cert.days_remaining} dias`}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handleCopyMsg(cert.id, renewal_whatsapp_message)}
                          className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium flex items-center gap-1.5"
                        >
                          {copiedId === cert.id ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                          {copiedId === cert.id ? "Copiado!" : "Cobrar Renovação"}
                        </button>
                        <button
                          onClick={() => handleDelete(cert.id)}
                          className="p-1.5 rounded-lg bg-rose-950/40 hover:bg-rose-900/50 text-rose-300 border border-rose-500/30"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
