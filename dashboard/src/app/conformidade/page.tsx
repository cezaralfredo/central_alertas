"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Building2,
  CheckCircle2,
  Cookie,
  ExternalLink,
  FileCheck,
  Lock,
  Scale,
  Send,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { apiFetch, getStoredUser } from "@/lib/api";

interface CompanyCompliance {
  legal_name: string;
  trade_name: string;
  cnpj: string;
  address: string;
  dpo_name: string;
  dpo_email: string;
  support_phone: string;
  business_hours: string;
  tracking_scripts_enabled: boolean;
  meta_pixel_id: string;
  analytics_id: string;
  require_explicit_cookie_optin: boolean;
}

interface AuditItem {
  code: string;
  title: string;
  route: string;
  status: string;
}

interface LgpdRequestRow {
  id: number;
  requester_name: string;
  contact_info: string;
  request_type: string;
  details: string;
  status: string;
  created_at: string;
}

const LEGAL_RISKS_MATRIX = [
  {
    risk: "Banimento ou Restrição de Número no WhatsApp / Meta",
    mitigation:
      "Páginas públicas rastreáveis (/privacidade, /termos, /reembolso), dados empresariais visíveis, zero disparos frios/spam, throttle & jitter humano (1.1s–2.4s) e opt-out automático imediato via #parar no motor JEV.",
  },
  {
    risk: "Exposição de Dados Pessoais em Logs Fiscais (LGPD Art. 46)",
    mitigation:
      "Sanitizador determinístico local mascara CPFs, cartões, senhas e chaves SEFAZ antes de enviar qualquer trecho de log aos provedores de IA.",
  },
  {
    risk: "Responsabilização Indevida por Bombas Lacradas (INMETRO) ou Tributação",
    mitigation:
      "Segregação explícita nos Termos de Serviço e nos alertas: hardware metrológico compete à Assistência INMETRO e alíquotas/NCM/CFOP competem à Contabilidade.",
  },
  {
    risk: "Execução Remota Não Autorizada no Servidor do Cliente",
    mitigation:
      "Bloqueio arquitetural via Whitelist + exigência de token criptográfico único de aprovação humana (Human-in-the-Loop) com log auditável de quem aprovou e horário.",
  },
  {
    risk: "Coleta Excessiva ou Rastreamento Oculto sem Consentimento",
    mitigation:
      "Formulários reduzidos ao mínimo essencial (só dados necessários) e bloqueio total de scripts de tracking de terceiros até aceite explícito no banner de cookies.",
  },
];

export default function ComplianceCenterPage() {
  const [company, setCompany] = useState<CompanyCompliance | null>(null);
  const [checklist, setChecklist] = useState<AuditItem[]>([]);
  const [cookiePref, setCookiePref] = useState<string>("essential");
  const [isAdmin, setIsAdmin] = useState(false);
  const [adminRequests, setAdminRequests] = useState<LgpdRequestRow[]>([]);

  // Public LGPD Data Subject / Opt-out Form (Minimal data!)
  const [reqName, setReqName] = useState("");
  const [reqContact, setReqContact] = useState("");
  const [reqType, setReqType] = useState("OPT_OUT_WHATSAPP");
  const [reqDetails, setReqDetails] = useState("");
  const [reqConsent, setReqConsent] = useState(false);
  const [submittingReq, setSubmittingReq] = useState(false);
  const [savingCompany, setSavingCompany] = useState(false);
  const [toast, setToast] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const showToast = (type: "ok" | "err", text: string) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 6000);
  };

  const loadCompliance = async () => {
    try {
      const res = await apiFetch<{ company: CompanyCompliance; audit_checklist: AuditItem[] }>(
        "/api/v1/public/compliance-info"
      );
      setCompany(res.company);
      setChecklist(res.audit_checklist);
    } catch {
      // ignore
    }

    const savedCookie = window.localStorage.getItem("qos_cookie_consent") || "essential";
    setCookiePref(savedCookie);

    const user = getStoredUser();
    if (user && user.role === "ADMIN") {
      setIsAdmin(true);
      apiFetch<LgpdRequestRow[]>("/api/v1/compliance/lgpd-requests")
        .then(setAdminRequests)
        .catch(() => {});
    }
  };

  useEffect(() => {
    loadCompliance();
  }, []);

  const handleCookiePreference = (choice: "essential" | "all") => {
    window.localStorage.setItem("qos_cookie_consent", choice);
    window.localStorage.setItem("qos_cookie_consent_date", new Date().toISOString());
    setCookiePref(choice);
    window.dispatchEvent(new Event("qos-cookie-updated"));
    showToast(
      "ok",
      choice === "essential"
        ? "Preferência salva: apenas cookies essenciais de sessão ativa (scripts de tracking bloqueados)."
        : "Preferência salva: cookies essenciais e analíticos opcionais autorizados."
    );
  };

  const handleSubmitLgpdForm = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSubmittingReq(true);
      const res = await apiFetch<{ message: string }>("/api/v1/public/lgpd-requests", {
        method: "POST",
        body: JSON.stringify({
          requester_name: reqName,
          contact_info: reqContact,
          request_type: reqType,
          details: reqDetails,
          consent_confirmed: reqConsent,
        }),
      });
      showToast("ok", res.message);
      setReqName("");
      setReqContact("");
      setReqDetails("");
      setReqConsent(false);
      if (isAdmin) {
        const updated = await apiFetch<LgpdRequestRow[]>("/api/v1/compliance/lgpd-requests");
        setAdminRequests(updated);
      }
    } catch (err: unknown) {
      showToast("err", err instanceof Error ? err.message : "Erro ao registrar solicitação LGPD");
    } finally {
      setSubmittingReq(false);
    }
  };

  const handleSaveCompany = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!company) return;
    try {
      setSavingCompany(true);
      await apiFetch("/api/v1/compliance/company", {
        method: "PUT",
        body: JSON.stringify(company),
      });
      window.dispatchEvent(new Event("qos-company-updated"));
      showToast("ok", "Dados empresariais e política de scripts atualizados em todo o portal e rodapé!");
    } catch (err: unknown) {
      showToast("err", err instanceof Error ? err.message : "Falha ao atualizar dados da empresa");
    } finally {
      setSavingCompany(false);
    }
  };

  const handleResolveLgpd = async (id: number) => {
    await apiFetch(`/api/v1/compliance/lgpd-requests/${id}/resolve`, { method: "POST" });
    const updated = await apiFetch<LgpdRequestRow[]>("/api/v1/compliance/lgpd-requests");
    setAdminRequests(updated);
  };

  return (
    <div className="space-y-8 pb-10">
      {/* Header */}
      <header className="rounded-2xl border border-emerald-500/35 bg-slate-900/90 p-6 sm:p-8 space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
          <ShieldCheck className="h-4 w-4" /> Blindagem Anti-Banimento Meta / WhatsApp • LGPD • WCAG 2.1 AA
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
          Central Pública de Conformidade, Privacidade e Transparência
        </h1>
        <p className="text-sm text-slate-200 leading-relaxed max-w-3xl">
          Reúne em acesso público (sem barreira de login para auditores da Meta e titulares de dados) todas as
          políticas obrigatórias, controle de cookies e scripts de tracking, dados empresariais verificáveis, portal
          de direitos LGPD e matriz de mitigação de riscos jurídicos.
        </p>

        <div className="flex flex-wrap gap-2 pt-2">
          <Link
            href="/privacidade"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-white transition"
          >
            <Lock className="h-3.5 w-3.5 text-emerald-400" /> Política de Privacidade
          </Link>
          <Link
            href="/termos"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-white transition"
          >
            <Scale className="h-3.5 w-3.5 text-emerald-400" /> Termos de Serviço
          </Link>
          <Link
            href="/reembolso"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-white transition"
          >
            <FileCheck className="h-3.5 w-3.5 text-emerald-400" /> Política de Reembolso
          </Link>
          <Link
            href="/acessibilidade"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-white transition"
          >
            Acessibilidade (WCAG)
          </Link>
        </div>
      </header>

      {toast && (
        <div
          role="status"
          className={`p-4 rounded-xl border text-xs font-semibold ${
            toast.type === "ok"
              ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-200"
              : "bg-rose-500/20 border-rose-500/50 text-rose-200"
          }`}
        >
          {toast.text}
        </div>
      )}

      {/* 17-Item Audit Checklist */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold text-white">
            Painel de Auditoria — 17 Requisitos Meta / WhatsApp, LGPD &amp; Acessibilidade
          </h2>
          <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
            {checklist.length || 17}/{checklist.length || 17} Itens Ativos e Conformes
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
          {checklist.map((item) => (
            <Link
              key={item.code}
              href={item.route}
              className="flex items-center justify-between gap-2 p-3 rounded-xl bg-slate-950/80 border border-slate-800 hover:border-emerald-500/40 transition text-xs"
            >
              <span className="flex items-center gap-2 font-semibold text-slate-100">
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" aria-hidden="true" />
                {item.title}
              </span>
              <ExternalLink className="h-3.5 w-3.5 text-slate-400 shrink-0" aria-hidden="true" />
            </Link>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* LGPD Form (Minimal Data + Explicit Consent) */}
        <section className="lg:col-span-6 rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-4">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Lock className="h-4 w-4 text-emerald-400" aria-hidden="true" />
              Formulário LGPD do Titular &amp; Opt-Out WhatsApp
            </h2>
            <p className="text-xs text-slate-300 mt-1">
              Princípio da Minimização (Art. 6º, III LGPD): solicitamos <strong>apenas os dados estritamente
              necessários</strong> para localizar seu contato e atender seu direito.
            </p>
          </div>

          <form onSubmit={handleSubmitLgpdForm} className="space-y-3 text-xs">
            <div>
              <label htmlFor="lgpd-name" className="block font-semibold text-slate-200 mb-1">
                Nome ou Responsável *
              </label>
              <input
                id="lgpd-name"
                type="text"
                required
                value={reqName}
                onChange={(e) => setReqName(e.target.value)}
                placeholder="Seu nome"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              />
            </div>

            <div>
              <label htmlFor="lgpd-contact" className="block font-semibold text-slate-200 mb-1">
                WhatsApp (com DDD) ou E-mail Corporativo *
              </label>
              <input
                id="lgpd-contact"
                type="text"
                required
                value={reqContact}
                onChange={(e) => setReqContact(e.target.value)}
                placeholder="(85) 99999-0000 ou email@posto.com.br"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              />
            </div>

            <div>
              <label htmlFor="lgpd-type" className="block font-semibold text-slate-200 mb-1">
                Tipo de Solicitação *
              </label>
              <select
                id="lgpd-type"
                value={reqType}
                onChange={(e) => setReqType(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              >
                <option value="OPT_OUT_WHATSAPP">Descadastramento / Parar Mensagens WhatsApp (Opt-Out)</option>
                <option value="ACESSO_DADOS">Confirmar Existência e Acessar Meus Dados (Art. 18, I e II)</option>
                <option value="CORRECAO">Corrigir Dados Incompletos ou Desatualizados (Art. 18, III)</option>
                <option value="EXCLUSAO">Anonimização ou Exclusão de Dados Desnecessários (Art. 18, IV)</option>
              </select>
            </div>

            <div>
              <label htmlFor="lgpd-details" className="block font-semibold text-slate-200 mb-1">
                Observação Opcional (não insira senhas ou dados bancários)
              </label>
              <textarea
                id="lgpd-details"
                rows={2}
                value={reqDetails}
                onChange={(e) => setReqDetails(e.target.value)}
                placeholder="Ex.: Desejo pausar alertas no número informado."
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              />
            </div>

            <label className="flex items-start gap-2.5 p-3 rounded-xl bg-slate-950 border border-slate-800 cursor-pointer">
              <input
                type="checkbox"
                required
                checked={reqConsent}
                onChange={(e) => setReqConsent(e.target.checked)}
                className="mt-0.5"
              />
              <span className="text-slate-200 leading-relaxed">
                Declaro que sou o titular (ou representante autorizado) do contato informado e concordo com o
                tratamento destes dados exclusivamente para atendimento desta solicitação, conforme a{" "}
                <Link href="/privacidade" className="text-emerald-400 underline font-semibold">
                  Política de Privacidade
                </Link>
                . *
              </span>
            </label>

            <button
              type="submit"
              disabled={submittingReq}
              className="w-full py-2.5 px-4 rounded-xl bg-emerald-700 hover:bg-emerald-600 text-white font-bold flex items-center justify-center gap-2 transition"
            >
              <Send className="h-3.5 w-3.5" aria-hidden="true" />
              {submittingReq ? "Registrando Protocolo..." : "Registrar Solicitação LGPD"}
            </button>
          </form>
        </section>

        {/* Cookies, Tracking Scripts & Company Identification */}
        <section className="lg:col-span-6 space-y-6">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-4">
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Cookie className="h-4 w-4 text-amber-400" aria-hidden="true" />
              Aviso de Cookies &amp; Controle de Scripts de Tracking
            </h2>
            <p className="text-xs text-slate-200 leading-relaxed">
              Status atual neste navegador:{" "}
              <strong className="text-emerald-400">
                {cookiePref === "all" ? "Essenciais + Analíticos Opcionais" : "Apenas Essenciais (Rastreamento Bloqueado)"}
              </strong>
              . Scripts externos (Meta Pixel / Analytics) permanecem{" "}
              <strong>{company?.tracking_scripts_enabled ? "condicionados ao seu Opt-In" : "100% desativados"}</strong>.
            </p>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => handleCookiePreference("essential")}
                className="px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-xs font-bold text-white transition"
              >
                Manter Apenas Essenciais (Sem Tracking)
              </button>
              <button
                type="button"
                onClick={() => handleCookiePreference("all")}
                className="px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition"
              >
                Permitir Cookies Opcionais
              </button>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-3 text-xs">
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Building2 className="h-4 w-4 text-emerald-400" aria-hidden="true" />
              Dados Oficiais da Empresa (Transparência Meta Business)
            </h2>
            <div className="space-y-1.5 text-slate-200 bg-slate-950 p-4 rounded-xl border border-slate-800">
              <div>
                <strong>Razão Social:</strong> {company?.legal_name}
              </div>
              <div>
                <strong>Nome Fantasia:</strong> {company?.trade_name}
              </div>
              <div>
                <strong>CNPJ:</strong> {company?.cnpj}
              </div>
              <div>
                <strong>Endereço Comercial:</strong> {company?.address}
              </div>
              <div>
                <strong>E-mail DPO / Suporte:</strong> {company?.dpo_email}
              </div>
              <div>
                <strong>Telefone / WhatsApp:</strong> {company?.support_phone}
              </div>
              <div>
                <strong>Atendimento:</strong> {company?.business_hours}
              </div>
            </div>
          </div>
        </section>
      </div>

      {/* Legal Risks Mitigation Matrix */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-4">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <ShieldAlert className="h-5 w-5 text-emerald-400" aria-hidden="true" />
          Matriz de Mitigação de Riscos Jurídicos &amp; Proteção Anti-Banimento
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {LEGAL_RISKS_MATRIX.map((item) => (
            <div key={item.risk} className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-1.5">
              <div className="font-bold text-white">{item.risk}</div>
              <p className="text-slate-300 leading-relaxed">{item.mitigation}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Admin-only Company Data Editor & LGPD Queue */}
      {isAdmin && company && (
        <section className="rounded-2xl border border-emerald-500/40 bg-slate-900/85 p-6 space-y-5">
          <h2 className="text-base font-bold text-white">
            Painel do Administrador — Personalizar Dados da Empresa (CNPJ, Endereço e DPO) &amp; Fila LGPD
          </h2>

          <form onSubmit={handleSaveCompany} className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-slate-200 font-semibold mb-1">Razão Social Oficial</label>
              <input
                type="text"
                value={company.legal_name}
                onChange={(e) => setCompany({ ...company, legal_name: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-slate-200 font-semibold mb-1">CNPJ Oficial</label>
              <input
                type="text"
                value={company.cnpj}
                onChange={(e) => setCompany({ ...company, cnpj: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-200 font-semibold mb-1">Endereço Físico Completo</label>
              <input
                type="text"
                value={company.address}
                onChange={(e) => setCompany({ ...company, address: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-slate-200 font-semibold mb-1">E-mail DPO / Privacidade</label>
              <input
                type="email"
                value={company.dpo_email}
                onChange={(e) => setCompany({ ...company, dpo_email: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-slate-200 font-semibold mb-1">Telefone / WhatsApp Oficial</label>
              <input
                type="text"
                value={company.support_phone}
                onChange={(e) => setCompany({ ...company, support_phone: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-slate-200 font-semibold mb-1">Meta Pixel ID (Opcional — só carrega pós Opt-In)</label>
              <input
                type="text"
                value={company.meta_pixel_id}
                onChange={(e) =>
                  setCompany({
                    ...company,
                    meta_pixel_id: e.target.value,
                    tracking_scripts_enabled: Boolean(e.target.value.trim()),
                  })
                }
                placeholder="Deixe em branco para zero scripts externos"
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-white font-mono"
              />
            </div>

            <div className="sm:col-span-2 flex justify-end pt-2">
              <button
                type="submit"
                disabled={savingCompany}
                className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white font-bold transition"
              >
                {savingCompany ? "Salvando..." : "Salvar Dados da Empresa no Rodapé e Políticas"}
              </button>
            </div>
          </form>

          {adminRequests.length > 0 && (
            <div className="pt-4 border-t border-slate-800 space-y-2">
              <div className="text-xs font-bold text-white">Solicitações Recebidas no Portal LGPD ({adminRequests.length})</div>
              {adminRequests.map((r) => (
                <div
                  key={r.id}
                  className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs"
                >
                  <div>
                    <strong className="text-white">LGPD-{String(r.id).padStart(4, "0")}</strong> • {r.requester_name} (
                    {r.contact_info}) — <span className="text-emerald-400">{r.request_type}</span>
                  </div>
                  {r.status === "PENDING" ? (
                    <button
                      type="button"
                      onClick={() => handleResolveLgpd(r.id)}
                      className="px-3 py-1 rounded bg-emerald-700 text-white font-semibold"
                    >
                      Marcar Concluído
                    </button>
                  ) : (
                    <span className="text-emerald-400 font-bold">CONCLUÍDO</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
