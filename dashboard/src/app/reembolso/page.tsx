"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, BadgeCheck, ReceiptText } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface CompanyInfo {
  legal_name: string;
  cnpj: string;
  dpo_email: string;
  support_phone: string;
}

export default function RefundPolicyPage() {
  const [company, setCompany] = useState<CompanyInfo | null>(null);

  useEffect(() => {
    apiFetch<{ company: CompanyInfo }>("/api/v1/public/compliance-info")
      .then((res) => setCompany(res.company))
      .catch(() => {});
  }, []);

  return (
    <article className="max-w-4xl mx-auto space-y-6 pb-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/conformidade"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-400 hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Central de Conformidade &amp; LGPD
        </Link>
        <span className="text-xs text-slate-300">Vigência: Dezembro de 2026</span>
      </div>

      <header className="rounded-2xl border border-emerald-500/35 bg-slate-900/90 p-6 sm:p-8 space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
          <ReceiptText className="h-3.5 w-3.5" /> Transparência Comercial &amp; CDC (Lei nº 8.078/1990)
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
          Política de Reembolso, Arrependimento e Cancelamento
        </h1>
        <p className="text-sm text-slate-200 leading-relaxed">
          Regras claras, objetivas e sem letras miúdas sobre reembolso e cancelamento dos serviços de monitoramento e
          suporte prestados pela <strong>{company?.legal_name || "QOS Tec"}</strong>.
        </p>
      </header>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-5 text-sm text-slate-200 leading-relaxed">
        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">1. Garantia Incondicional de 7 Dias (Art. 49 do CDC)</h2>
          <p>
            Para contratações realizadas de forma remota/online (via site, link digital ou WhatsApp), o contratante tem
            o direito de desistir da assinatura no prazo de <strong>até 7 (sete) dias corridos</strong> contados da
            ativação ou do primeiro pagamento, recebendo o <strong>reembolso integral (100%)</strong> dos valores pagos,
            sem qualquer retenção ou multa.
          </p>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">2. Cancelamento de Assinatura Recorrente Mensal</h2>
          <ul className="list-disc list-inside space-y-1.5 text-slate-300">
            <li>
              Após o período inicial de 7 dias, o cancelamento de planos mensais pode ser solicitado a qualquer momento,
              sem cobrança de multa rescisória, salvo se houver aditivo B2B específico de comodato de equipamentos
              físicos previamente assinado entre as partes.
            </li>
            <li>
              Solicitações feitas antes da data de fechamento do ciclo interrompem imediatamente a geração de novas
              faturas, mantendo o acesso ativo até o fim do período já quitado.
            </li>
            <li>
              Caso ocorra cobrança duplicada ou indevida por erro sistêmico, o estorno integral do valor excedente é
              realizado em até <strong>3 dias úteis</strong>.
            </li>
          </ul>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">3. Prazos e Meios de Estorno</h2>
          <ul className="list-disc list-inside space-y-1 text-slate-300">
            <li>
              <strong>Pagamentos via PIX ou Transferência/Boleto:</strong> devolução em conta bancária da mesma
              titularidade (CNPJ/CPF contratante) em até <strong>5 dias úteis</strong> após a confirmação do pedido.
            </li>
            <li>
              <strong>Pagamentos via Cartão de Crédito:</strong> solicitação de estorno enviada à operadora/gateway em
              até <strong>5 dias úteis</strong>, constando na fatura subsequente conforme regras da emissora do cartão.
            </li>
          </ul>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">4. Como Solicitar Reembolso ou Cancelamento</h2>
          <p>
            Basta enviar uma solicitação simples informando a Razão Social/CNPJ do posto pelos canais oficiais abaixo,
            sem burocracia ou retenção forçada:
          </p>
          <div className="rounded-xl border border-slate-700 bg-slate-950 p-4 text-xs space-y-1">
            <div>
              <strong>E-mail Financeiro / Atendimento:</strong> {company?.dpo_email || "privacidade@anauedesign.com.br"}
            </div>
            <div>
              <strong>Telefone / WhatsApp Oficial:</strong> {company?.support_phone || "+55 (85) 99999-0000"}
            </div>
          </div>
        </div>
      </section>

      <div className="inline-flex items-center gap-2 text-xs text-emerald-400 font-semibold">
        <BadgeCheck className="h-4 w-4" /> Política compatível com auditorias comerciais da Meta e Código de Defesa do Consumidor
      </div>
    </article>
  );
}
