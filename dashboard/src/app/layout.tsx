import type { Metadata } from "next";
import "./globals.css";
import { Navbar } from "@/components/Navbar";

export const metadata: Metadata = {
  title: "QOS Tec — NOC Inteligente para Postos de Combustíveis",
  description: "Monitoramento em 3 camadas, Triagem por Agentes de IA (Multi-LLM) e MCP para Postos em Fortaleza - CE",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen flex flex-col">
        <Navbar />
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">{children}</main>
      </body>
    </html>
  );
}
