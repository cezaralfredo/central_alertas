"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface CompanyInfo {
  legal_name: string;
  trade_name: string;
  cnpj: string;
  address: string;
  dpo_email: string;
  support_phone: string;
}

export function LegalFooter() {
  const [company, setCompany] = useState<CompanyInfo>({
    legal_name: "QOS Tecnologia e Automação Comercial Ltda.",
    trade_name: "QOS Tec • Automação & NOC para Postos",
    cnpj: "00.000.000/0001-00",
    address: "Fortaleza - CE, Brasil",
    dpo_email: "privacidade@anauedesign.com.br",
    support_phone: "+55 (85) 99999-0000",
  });

  useEffect(() => {
    const fetchInfo = () => {
      apiFetch<{ company: CompanyInfo }>("/api/v1/public/compliance-info")
        .then((res) => {
          if (res?.company) setCompany(res.company);
        })
        .catch(() => {});
    };
    fetchInfo();
    window.addEventListener("qos-company-updated", fetchInfo);
    return () => window.removeEventListener("qos-company-updated", fetchInfo);
  }, []);

  return (
    <footer
      role="contentinfo"
      className="mt-12 pt-6 pb-8 border-t border-slate-800 text-xs text-slate-300 space-y-4 print:hidden"
    >
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2 font-bold text-white">
            <ShieldCheck className="h-4 w-4 text-emerald-400" aria-hidden="true" />
            <span>{company.legal_name}</span>
          </div>
          <p className="text-slate-300">
            CNPJ: <span className="font-mono">{company.cnpj}</span> • {company.address}
          </p>
          <p className="text-slate-300">
            DPO / Privacidade: <span>{company.dpo_email}</span> • Suporte: <span>{company.support_phone}</span>
          </p>
        </div>

        <nav aria-label="Links institucionais, privacidade e conformidade legal" className="flex flex-wrap gap-x-4 gap-y-2 font-semibold">
          <Link href="/privacidade" className="text-emerald-400 hover:underline">
            Política de Privacidade
          </Link>
          <Link href="/termos" className="text-emerald-400 hover:underline">
            Termos de Serviço
          </Link>
          <Link href="/reembolso" className="text-emerald-400 hover:underline">
            Política de Reembolso
          </Link>
          <Link href="/acessibilidade" className="text-emerald-400 hover:underline">
            Acessibilidade (WCAG)
          </Link>
          <Link href="/conformidade" className="text-emerald-400 hover:underline">
            Cookies, LGPD &amp; Empresa
          </Link>
        </nav>
      </div>

      <div className="pt-3 border-t border-slate-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[11px] text-slate-300">
        <span>
          © {new Date().getFullYear()} {company.trade_name}. Conteúdo e ilustrações técnicas sob licença autoral
          própria (proibida reprodução não autorizada).
        </span>
        <span>
          Transparência Meta Business: Sem promessas falsas • Sem avaliações falsas • Opt-out WhatsApp via{" "}
          <code>#parar</code>.
        </span>
      </div>
    </footer>
  );
}
