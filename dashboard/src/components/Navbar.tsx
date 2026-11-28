"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, AlertTriangle, Cpu, Radio, ShieldCheck } from "lucide-react";

const navItems = [
  { href: "/", label: "NOC Geral (Fortaleza)", icon: Activity },
  { href: "/incidents", label: "Incidentes & Aprovações", icon: AlertTriangle },
  { href: "/simulator", label: "Simulador de Campo", icon: Radio },
  { href: "/settings/llm", label: "Provedores IA (LLMs)", icon: Cpu },
];

export function Navbar() {
  const pathname = usePathname();
  return (
    <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <div className="font-bold text-sm tracking-wide text-white">QOS TEC • NOC POSTOS</div>
            <div className="text-[11px] text-slate-400">Pista • Rede Local • Nuvem & SEFAZ-CE</div>
          </div>
        </Link>

        <nav className="flex items-center gap-1 sm:gap-2 overflow-x-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-medium transition whitespace-nowrap ${
                  active
                    ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/40"
                    : "text-slate-300 hover:text-white hover:bg-slate-800"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
