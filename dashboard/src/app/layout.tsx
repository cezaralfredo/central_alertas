import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";
import { AuthGuard } from "@/components/AuthGuard";
import { LegalFooter } from "@/components/LegalFooter";
import { CookieConsentBanner } from "@/components/CookieConsentBanner";

export const metadata: Metadata = {
  title: "QOS Tec — NOC Inteligente para Postos de Combustíveis",
  description: "Monitoramento em 3 camadas, Triagem por Agentes de IA (Multi-LLM) e MCP para Postos em Fortaleza - CE",
};

const themeInitScript = `
(function() {
  try {
    var saved = localStorage.getItem('qos_theme');
    if (saved === 'light') {
      document.documentElement.classList.add('theme-light');
    }
  } catch (e) {}
})();
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="min-h-screen flex flex-col lg:flex-row">
        <a href="#conteudo-principal" className="skip-link">
          Pular para o conteúdo principal
        </a>
        <Sidebar />
        <main
          id="conteudo-principal"
          tabIndex={-1}
          className="flex-1 min-w-0 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 print:p-0 print:max-w-none outline-none"
        >
          <AuthGuard>{children}</AuthGuard>
          <LegalFooter />
        </main>
        <CookieConsentBanner />
      </body>
    </html>
  );
}
