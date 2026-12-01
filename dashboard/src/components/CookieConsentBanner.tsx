"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Cookie, ShieldCheck } from "lucide-react";

export function CookieConsentBanner() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const checkConsent = () => {
      const saved = window.localStorage.getItem("qos_cookie_consent");
      setVisible(!saved);
    };
    checkConsent();
    window.addEventListener("qos-cookie-updated", checkConsent);

    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === "Escape" && !window.localStorage.getItem("qos_cookie_consent")) {
        saveChoice("essential");
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("qos-cookie-updated", checkConsent);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, []);

  const saveChoice = (choice: "essential" | "all") => {
    window.localStorage.setItem("qos_cookie_consent", choice);
    window.localStorage.setItem("qos_cookie_consent_date", new Date().toISOString());
    setVisible(false);
    window.dispatchEvent(new Event("qos-cookie-updated"));
  };

  if (!visible) return null;

  return (
    <div
      role="region"
      aria-label="Aviso de cookies e privacidade na LGPD"
      className="fixed bottom-4 left-4 right-4 z-50 max-w-4xl mx-auto rounded-2xl border border-emerald-500/45 bg-slate-900/95 backdrop-blur p-4 sm:p-5 shadow-2xl print:hidden"
    >
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1 text-xs text-slate-200 leading-relaxed">
          <div className="font-bold text-white flex items-center gap-2 text-sm">
            <Cookie className="h-4 w-4 text-amber-400 shrink-0" aria-hidden="true" />
            Aviso de Cookies, Minimização de Dados e Scripts de Tracking (LGPD)
          </div>
          <p>
            Utilizamos por padrão <strong>apenas cookies essenciais</strong> para autenticação segura e tema visual,
            coletando somente os dados mínimos necessários. Nenhum script de rastreamento externo (Meta Pixel /
            Analytics) é carregado sem o seu consentimento explícito. Consulte nossa{" "}
            <Link href="/privacidade" className="text-emerald-400 underline font-semibold">
              Política de Privacidade
            </Link>{" "}
            e{" "}
            <Link href="/conformidade" className="text-emerald-400 underline font-semibold">
              Central LGPD
            </Link>
            .
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => saveChoice("essential")}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-600 text-xs font-bold text-white transition"
          >
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Apenas Essenciais
          </button>
          <button
            type="button"
            onClick={() => saveChoice("all")}
            className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-100 transition"
          >
            Aceitar Opcionais
          </button>
        </div>
      </div>
    </div>
  );
}
