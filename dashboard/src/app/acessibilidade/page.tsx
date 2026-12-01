"use client";

import Link from "next/link";
import { ArrowLeft, CheckCircle2, Eye, Keyboard, Image as ImageIcon, SunMoon } from "lucide-react";

export default function AccessibilityPage() {
  const toggleThemeNow = () => {
    const isLight = document.documentElement.classList.contains("theme-light");
    if (isLight) {
      document.documentElement.classList.remove("theme-light");
      window.localStorage.setItem("qos_theme", "dark");
    } else {
      document.documentElement.classList.add("theme-light");
      window.localStorage.setItem("qos_theme", "light");
    }
  };

  return (
    <article className="max-w-4xl mx-auto space-y-6 pb-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/conformidade"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-400 hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Central de Conformidade &amp; LGPD
        </Link>
        <button
          type="button"
          onClick={toggleThemeNow}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-white transition"
        >
          <SunMoon className="h-4 w-4 text-emerald-400" />
          Alternar Contraste Claro / Escuro Agora
        </button>
      </div>

      <header className="rounded-2xl border border-emerald-500/35 bg-slate-900/90 p-6 sm:p-8 space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
          <Eye className="h-3.5 w-3.5" /> WCAG 2.1 Nível AA &amp; Lei Brasileira de Inclusão (Lei nº 13.146/2015)
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">Declaração de Acessibilidade Digital</h1>
        <p className="text-sm text-slate-200 leading-relaxed">
          A plataforma <strong>QOS Tec NOC</strong> foi projetada e revisada para garantir leitura nítida, contraste
          corrigido, descrições textuais em imagens e operação integral por teclado para todos os usuários.
        </p>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-white text-sm">
            <Eye className="h-4 w-4 text-emerald-400" /> Contraste Corrigido (WCAG AA)
          </div>
          <p className="text-xs text-slate-200 leading-relaxed">
            As paletas de texto secundário e botões primários possuem relação mínima de contraste de{" "}
            <strong>4.5:1</strong> tanto no modo Escuro quanto no modo Claro, sem depender exclusivamente de cor para
            indicar status críticos (sempre acompanhados de rótulos textuais explícitos como <code>CRÍTICO</code>,{" "}
            <code>OK</code> ou <code>ATENÇÃO</code>).
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-white text-sm">
            <Keyboard className="h-4 w-4 text-emerald-400" /> Navegação por Teclado
          </div>
          <p className="text-xs text-slate-200 leading-relaxed">
            Todos os links, menus, botões e campos contam com anel visível de foco (<code>:focus-visible</code>), link
            rápido no topo (<strong>Pular para o conteúdo principal</strong> ao pressionar <code>Tab</code>) e
            fechamento de janelas/gavetas com a tecla <code>Esc</code>.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-white text-sm">
            <ImageIcon className="h-4 w-4 text-emerald-400" /> Atributo Alt nas Imagens
          </div>
          <p className="text-xs text-slate-200 leading-relaxed">
            Todas as ilustrações técnicas, infográficos e códigos QR possuem atributos <code>alt</code> descritivos em
            português claro para leitores de tela (NVDA, JAWS, VoiceOver e TalkBack), enquanto ícones meramente
            decorativos recebem <code>aria-hidden=&quot;true&quot;</code>.
          </p>
        </div>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-4 text-sm text-slate-200">
        <h2 className="text-lg font-bold text-white">Guia Rápido de Atalhos por Teclado</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <span>Saltar direto ao conteúdo principal</span>
            <kbd className="px-2 py-1 rounded bg-slate-800 font-mono text-white">Tab (1º toque) + Enter</kbd>
          </div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <span>Avançar entre botões, menus e campos</span>
            <kbd className="px-2 py-1 rounded bg-slate-800 font-mono text-white">Tab</kbd>
          </div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <span>Voltar ao elemento anterior</span>
            <kbd className="px-2 py-1 rounded bg-slate-800 font-mono text-white">Shift + Tab</kbd>
          </div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
            <span>Fechar menu móvel ou janelas modais</span>
            <kbd className="px-2 py-1 rounded bg-slate-800 font-mono text-white">Esc</kbd>
          </div>
        </div>

        <div className="pt-2 flex items-center gap-2 text-xs text-emerald-400 font-semibold">
          <CheckCircle2 className="h-4 w-4" /> Idioma semântico declarado (lang=&quot;pt-BR&quot;), rótulos explícitos em formulários e impressão A4 limpa.
        </div>
      </section>
    </article>
  );
}
