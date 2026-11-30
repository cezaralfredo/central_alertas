"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  BookOpen,
  Building2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  FileText,
  Menu,
  Monitor,
  Radio,
  ShieldCheck,
  X,
} from "lucide-react";
import { apiFetch } from "@/lib/api";

interface SidebarBadges {
  openIncidents: number;
  pendingApprovals: number;
  pcsAlert: number;
  llmProvider: string;
}

export function Sidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [badges, setBadges] = useState<SidebarBadges>({
    openIncidents: 0,
    pendingApprovals: 0,
    pcsAlert: 0,
    llmProvider: "IA",
  });

  useEffect(() => {
    const saved = window.localStorage.getItem("qos_sidebar_collapsed");
    if (saved === "1") setCollapsed(true);
  }, []);

  const toggleCollapsed = () => {
    const next = !collapsed;
    setCollapsed(next);
    window.localStorage.setItem("qos_sidebar_collapsed", next ? "1" : "0");
  };

  useEffect(() => {
    setMobileOpen(false);
    apiFetch<{
      kpis: { open_incidents: number; pending_approvals: number; pcs_alert?: number };
      active_llm: { provider_type: string };
    }>("/api/v1/overview")
      .then((res) => {
        setBadges({
          openIncidents: res.kpis.open_incidents || 0,
          pendingApprovals: res.kpis.pending_approvals || 0,
          pcsAlert: res.kpis.pcs_alert || 0,
          llmProvider: (res.active_llm?.provider_type || "rule_based").toUpperCase(),
        });
      })
      .catch(() => {});
  }, [pathname]);

  const navGroups = [
    {
      title: "Operação Ao Vivo",
      items: [
        { href: "/", label: "NOC Geral", icon: Activity, badge: 0, badgeStyle: "" },
        {
          href: "/incidents",
          label: "Incidentes & Aprovações",
          icon: AlertTriangle,
          badge: badges.pendingApprovals || badges.openIncidents,
          badgeStyle:
            badges.pendingApprovals > 0
              ? "bg-rose-500 text-white animate-pulse"
              : "bg-amber-500/20 text-amber-300 border border-amber-500/40",
        },
      ],
    },
    {
      title: "Parque & Clientes",
      items: [
        { href: "/stations", label: "Clientes / Postos", icon: Building2, badge: 0, badgeStyle: "" },
        {
          href: "/pcs",
          label: "PCs & Hardware",
          icon: Monitor,
          badge: badges.pcsAlert,
          badgeStyle: "bg-amber-500/20 text-amber-300 border border-amber-500/40",
        },
      ],
    },
    {
      title: "Inteligência & Gestão",
      items: [
        { href: "/knowledge", label: "Base RAG & IA", icon: BookOpen, badge: 0, badgeStyle: "" },
        { href: "/sla", label: "SLA & Escopo", icon: BarChart3, badge: 0, badgeStyle: "" },
        { href: "/simulator", label: "Simulador de Campo", icon: Radio, badge: 0, badgeStyle: "" },
      ],
    },
    {
      title: "Sistema & Apoio",
      items: [
        { href: "/settings/llm", label: "Provedores IA (LLMs)", icon: Cpu, badge: 0, badgeStyle: "" },
        { href: "/guia", label: "Guia Visual / PDF", icon: FileText, badge: 0, badgeStyle: "" },
      ],
    },
  ];

  const renderLinks = (isMobile = false) => (
    <div className="flex-1 overflow-y-auto py-4 px-3 space-y-5">
      {navGroups.map((group) => (
        <div key={group.title}>
          {(!collapsed || isMobile) && (
            <div className="px-2.5 mb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-500">
              {group.title}
            </div>
          )}
          <div className="space-y-1">
            {group.items.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  title={collapsed && !isMobile ? item.label : undefined}
                  className={`flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg text-xs font-medium transition ${
                    active
                      ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/40 shadow-sm"
                      : "text-slate-300 hover:text-white hover:bg-slate-800/80 border border-transparent"
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <Icon className={`h-4 w-4 shrink-0 ${active ? "text-emerald-400" : "text-slate-400"}`} />
                    {(!collapsed || isMobile) && <span className="truncate">{item.label}</span>}
                  </div>
                  {(!collapsed || isMobile) && item.badge > 0 && (
                    <span className={`px-1.5 py-0.5 rounded-full text-[10px] font-bold ${item.badgeStyle}`}>
                      {item.badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );

  return (
    <>
      {/* Mobile Top Header */}
      <div className="lg:hidden border-b border-slate-800 bg-slate-900/95 backdrop-blur sticky top-0 z-30 h-14 px-4 flex items-center justify-between print:hidden">
        <Link href="/" className="flex items-center gap-2">
          <div className="h-8 w-8 rounded-lg bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
            <ShieldCheck className="h-4 w-4" />
          </div>
          <div>
            <div className="font-bold text-xs tracking-wide text-white">QOS TEC • NOC POSTOS</div>
            <div className="text-[10px] text-slate-400">Fortaleza - CE</div>
          </div>
        </Link>

        <button
          onClick={() => setMobileOpen(true)}
          className="p-2 rounded-lg bg-slate-800 text-slate-200 hover:text-white"
          aria-label="Abrir menu"
        >
          <Menu className="h-5 w-5" />
        </button>
      </div>

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen && (
        <div className="lg:hidden fixed inset-0 z-50 flex print:hidden">
          <div className="fixed inset-0 bg-black/70 backdrop-blur-xs" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-72 max-w-[85vw] bg-slate-900 border-r border-slate-800 flex flex-col z-10">
            <div className="h-14 px-4 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-emerald-400" />
                <span className="font-bold text-sm text-white">QOS TEC • MENU</span>
              </div>
              <button onClick={() => setMobileOpen(false)} className="p-1.5 text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderLinks(true)}
            <div className="p-3 border-t border-slate-800 text-[11px] text-slate-400 flex items-center justify-between">
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-emerald-400" /> Central Online
              </span>
              <span className="font-mono text-emerald-300">{badges.llmProvider}</span>
            </div>
          </aside>
        </div>
      )}

      {/* Desktop Left Sidebar */}
      <aside
        className={`hidden lg:flex flex-col shrink-0 border-r border-slate-800 bg-slate-900/90 backdrop-blur sticky top-0 h-screen transition-all duration-200 print:hidden ${
          collapsed ? "w-16" : "w-64"
        }`}
      >
        {/* Brand Header */}
        <div className="h-16 px-3.5 border-b border-slate-800 flex items-center justify-between gap-2">
          <Link href="/" className="flex items-center gap-2.5 min-w-0">
            <div className="h-9 w-9 shrink-0 rounded-lg bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
              <ShieldCheck className="h-5 w-5" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <div className="font-bold text-xs tracking-wide text-white truncate">QOS TEC • NOC</div>
                <div className="text-[10px] text-slate-400 truncate">3 Camadas &amp; Agentes IA</div>
              </div>
            )}
          </Link>

          <button
            onClick={toggleCollapsed}
            title={collapsed ? "Expandir menu lateral" : "Recolher menu lateral"}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white shrink-0"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        {renderLinks(false)}

        {/* Footer Status */}
        <div className="p-3 border-t border-slate-800">
          {collapsed ? (
            <div className="flex justify-center" title={`Online • IA: ${badges.llmProvider}`}>
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
            </div>
          ) : (
            <div className="rounded-lg bg-slate-950/80 border border-slate-800 px-3 py-2 text-[11px] flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-slate-300">
                <span className="h-2 w-2 rounded-full bg-emerald-400" /> Fortaleza - CE
              </span>
              <span className="font-mono text-[10px] text-emerald-400">{badges.llmProvider}</span>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}
