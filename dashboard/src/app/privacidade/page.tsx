"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, Lock, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface CompanyInfo {
  legal_name: string;
  trade_name: string;
  cnpj: string;
  address: string;
  dpo_name: string;
  dpo_email: string;
  support_phone: string;
}

export default function PrivacyPolicyPage() {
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
        <span className="text-xs text-slate-300">Vigência e última revisão: Dezembro de 2026</span>
      </div>

      <header className="rounded-2xl border border-emerald-500/35 bg-slate-900/90 p-6 sm:p-8 space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
          <Lock className="h-3.5 w-3.5" /> LGPD (Lei nº 13.709/2018) &amp; Políticas Meta / WhatsApp
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">Política de Privacidade e Proteção de Dados</h1>
        <p className="text-sm text-slate-200 leading-relaxed">
          Esta Política descreve de forma clara e transparente como a{" "}
          <strong>{company?.legal_name || "QOS Tecnologia e Automação Comercial"}</strong> coleta, trata, protege e
          elimina dados pessoais estritamente necessários para a operação da Central de Monitoramento Proativo (NOC) e
          comunicação técnica via WhatsApp.
        </p>
      </header>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-5 text-sm text-slate-200 leading-relaxed">
        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">1. Princípio da Minimização — Só Dados Necessários (Art. 6º, III LGPD)</h2>
          <p>
            Coletamos exclusivamente os dados mínimos indispensáveis à prestação de suporte técnico B2B e envio de
            alertas operacionais contratados pelos postos de combustíveis:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-300">
            <li>
              <strong>Dados Cadastrais Corporativos e de Gestores:</strong> Razão Social, CNPJ do posto, nome do
              responsável operacional/gerente e telefone corporativo/WhatsApp para recebimento de alertas críticos.
            </li>
            <li>
              <strong>Telemetria Técnica Não Pessoal:</strong> Status de conectividade TCP/IP, saúde de disco/memória
              dos computadores do caixa, validade de Certificado Digital ICP-Brasil e integridade de serviços Windows.
            </li>
            <li>
              <strong>O que NÃO coletamos:</strong> Não coletamos dados bancários pessoais, dados sensíveis (Art. 11 da
              LGPD), histórico de compras de consumidores finais do posto nem números de cartões de crédito/débito.
            </li>
          </ul>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">2. Sanitização Automática de Logs Antes do Processamento por IA</h2>
          <p>
            Todo trecho de log técnico capturado pelo Agente Local passa obrigatoriamente por um filtro determinístico
            de privacidade (<em>Log Sanitizer LGPD</em>) antes de qualquer análise diagnóstica, mascarando
            automaticamente eventuais CPFs, CNPJs em trânsito, chaves de acesso fiscais, tokens e credenciais.
          </p>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">3. Uso do WhatsApp, Opt-In e Cancelamento Imediato (Opt-Out Meta)</h2>
          <p>
            Em estrita conformidade com as Políticas de Mensagens Comerciais da Meta / WhatsApp:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-300">
            <li>
              Enviamos mensagens apenas para gestores, técnicos e representantes previamente vinculados contratualmente
              ou que iniciaram contato voluntário com nosso canal de suporte.
            </li>
            <li>
              <strong>Não praticamos spam, disparos publicitários frios ou compra de listas.</strong>
            </li>
            <li>
              <strong>Opt-Out Imediato:</strong> A qualquer momento, basta responder <code>#parar</code> ou{" "}
              <code>parar</code> no próprio WhatsApp (ou preencher o formulário em{" "}
              <Link href="/conformidade" className="text-emerald-400 underline font-semibold">
                /conformidade
              </Link>
              ) para interromper imediatamente notificações automáticas. Para atendimento humano direto, envie{" "}
              <code>#humano</code>.
            </li>
          </ul>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">4. Cookies e Scripts de Tracking</h2>
          <p>
            Por padrão, utilizamos <strong>apenas armazenamento local estritamente necessário</strong> para manter sua
            sessão autenticada (token JWT), preferência de tema visual (Claro/Escuro) e registro de escolha no banner
            de cookies. <strong>Nenhum script de rastreamento publicitário de terceiros (como pixels de anúncios) é
            executado sem o seu consentimento prévio e explícito (Opt-In).</strong>
          </p>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">5. Compartilhamento, Segurança e Tempo de Retenção</h2>
          <p>
            Não vendemos nem comercializamos dados pessoais a terceiros. As comunicações trafegam sob criptografia
            HTTPS/TLS, senhas são protegidas com hash criptográfico PBKDF2-HMAC-SHA256 (120.000 iterações) e os
            registros operacionais de incidentes são mantidos pelo período contratual para comprovação de SLA, sendo
            eliminados ou anonimizados mediante encerramento contratual ou solicitação legítima.
          </p>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">6. Direitos do Titular (Art. 18 da LGPD) e Contato do DPO</h2>
          <p>
            Você pode solicitar confirmação de tratamento, acesso, correção, anonimização, portabilidade ou exclusão de
            seus dados pessoais gratuitamente através do nosso Portal do Titular em{" "}
            <Link href="/conformidade" className="text-emerald-400 underline font-semibold">
              /conformidade
            </Link>{" "}
            ou diretamente com nosso Encarregado pelo Tratamento de Dados Pessoais (DPO):
          </p>
          <div className="rounded-xl border border-slate-700 bg-slate-950 p-4 text-xs space-y-1">
            <div>
              <strong>Controladora:</strong> {company?.legal_name || "QOS Tecnologia e Automação Comercial Ltda."} —{" "}
              <strong>CNPJ:</strong> {company?.cnpj || "Consulte /conformidade"}
            </div>
            <div>
              <strong>Endereço:</strong> {company?.address || "Fortaleza - CE"}
            </div>
            <div>
              <strong>Encarregado (DPO):</strong> {company?.dpo_name || "DPO QOS Tec"} •{" "}
              <strong>E-mail:</strong> {company?.dpo_email || "privacidade@anauedesign.com.br"} •{" "}
              <strong>Telefone:</strong> {company?.support_phone || "+55 (85) 99999-0000"}
            </div>
          </div>
        </div>
      </section>

      <div className="flex flex-wrap items-center gap-3 text-xs">
        <span className="inline-flex items-center gap-1.5 text-emerald-400 font-semibold">
          <ShieldCheck className="h-4 w-4" /> Auditado para Conformidade LGPD &amp; Meta Business
        </span>
        <span className="inline-flex items-center gap-1.5 text-slate-300">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Zero Venda de Dados
        </span>
      </div>
    </article>
  );
}
