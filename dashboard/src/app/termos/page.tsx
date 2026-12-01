"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, FileCheck2, Scale, ShieldAlert } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface CompanyInfo {
  legal_name: string;
  cnpj: string;
  address: string;
  dpo_email: string;
  support_phone: string;
}

export default function TermsOfServicePage() {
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
        <span className="text-xs text-slate-300">Última atualização: Dezembro de 2026</span>
      </div>

      <header className="rounded-2xl border border-slate-700 bg-slate-900/90 p-6 sm:p-8 space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
          <Scale className="h-3.5 w-3.5" /> Termos Contratuais, Uso Aceitável WhatsApp &amp; Transparência
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">Termos de Serviço e Condições de Uso</h1>
        <p className="text-sm text-slate-200 leading-relaxed">
          Estes Termos regulam o acesso e uso da plataforma <strong>QOS Tec — Central de Alertas e NOC</strong>{" "}
          operada por <strong>{company?.legal_name || "QOS Tecnologia e Automação Comercial Ltda."}</strong>.
        </p>
      </header>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-5 text-sm text-slate-200 leading-relaxed">
        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">1. Objeto Técnico e Limites de Atuação Segura</h2>
          <p>
            A plataforma realiza o monitoramento não intrusivo de infraestrutura lógica e serviços de automação em
            postos de combustíveis (camadas de Pista, Rede Local e Nuvem Fiscal).{" "}
            <strong>
              O sistema NÃO altera bancos de dados financeiros/fiscais do ERP, NÃO modifica preços em bombas e NÃO
              executa liberação física de abastecimento.
            </strong>
          </p>
          <p>
            Qualquer comando corretivo remoto (como reinício de serviço integrador ou sincronismo de relógio NTP) está
            restrito a uma lista branca (<em>whitelist</em>) pré-aprovada e exige autorização humana auditada (
            <em>Human-in-the-Loop</em>).
          </p>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">2. Compromisso de Veracidade — Sem Promessas Falsas e Sem Avaliações Falsas</h2>
          <ul className="list-disc list-inside space-y-1.5 text-slate-300">
            <li>
              <strong>Sem Promessas Falsas:</strong> O monitoramento proativo reduz substancialmente o tempo de
              diagnóstico (MTTR) e deslocamentos improdutivos, porém <strong>não garante disponibilidade de 100% nem
              imunidade contra falhas externas</strong> (como rompimento de fibra óptica de operadoras, indisponibilidade
              dos servidores da SEFAZ, queda de energia elétrica ou defeitos eletromecânicos em bombas).
            </li>
            <li>
              <strong>Sem Avaliações Falsas:</strong> Esta plataforma não exibe depoimentos fictícios, notas de estrelas
              fabricadas ou provas sociais simuladas. Os indicadores de SLA exibidos no painel refletem estritamente os
              registros técnicos auditados de cada unidade cadastrada (ou cenários explicitamente rotulados como{" "}
              <em>Simulador de Campo</em> para fins de treinamento).
            </li>
          </ul>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">3. Regras de Uso Aceitável do WhatsApp (Prevenção de Banimento Meta)</h2>
          <p>
            O módulo de integração WhatsApp destina-se exclusivamente a alertas técnicos operacionais e suporte
            receptivo solicitado pelo cliente. É expressamente proibido utilizar a plataforma para:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-300">
            <li>Envio de campanhas publicitárias em massa, mensagens não solicitadas (SPAM) ou listas compradas;</li>
            <li>Conteúdo enganoso, ilegal, ofensivo ou que viole a Política Comercial da Meta Platforms, Inc.;</li>
            <li>Desrespeito a pedidos de cancelamento de recebimento (<code>#parar</code> / opt-out).</li>
          </ul>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">4. Segregação de Responsabilidade Técnica em Postos</h2>
          <p>
            A triagem automatizada classifica incidentes de forma informativa, respeitando as fronteiras legais e
            regulatórias do setor:
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-300">
            <li>
              <strong>Bombas e Medidores Lacrados (INMETRO):</strong> Intervenções físicas em blocos medidores, placas e
              lacres são de competência exclusiva de Assistências Técnicas Credenciadas pelo INMETRO.
            </li>
            <li>
              <strong>Tributação e Escrita Fiscal:</strong> Definição de NCM, CFOP, CST e alíquotas de combustíveis
              compete exclusivamente à Contabilidade responsável pelo posto.
            </li>
          </ul>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">5. Propriedade Intelectual e Copyright das Imagens</h2>
          <p>
            Todo o código-fonte, layout, textos técnicos e infográficos ilustrativos presentes na plataforma (incluindo
            os diagramas originais <em>Mapa das 3 Camadas do Posto</em> e <em>Fluxo do Alerta Inteligente</em> em{" "}
            <Link href="/guia" className="text-emerald-400 underline font-semibold">
              /guia
            </Link>
            ) são de titularidade autoral exclusiva da <strong>QOS Tec</strong> ou utilizados sob licença aberta
            compatível (ícones Lucide ISC License). Marcas de terceiros citadas nominalmente para fins de
            interoperabilidade técnica (como Windows, WhatsApp, SEFAZ, IMEX, Companytec, Horustech, Veeder-Root)
            pertencem aos seus respectivos titulares, sem qualquer reivindicação de afiliação indevida.
          </p>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-bold text-white">6. Foro e Contato Jurídico</h2>
          <p>
            Estes Termos são regidos pelas leis da República Federativa do Brasil (incluindo o Marco Civil da Internet —
            Lei nº 12.965/2014 e a LGPD — Lei nº 13.709/2018), ficando eleito o Foro da Comarca de{" "}
            <strong>Fortaleza - CE</strong> para dirimir eventuais controvérsias. Contato:{" "}
            <strong>{company?.dpo_email || "privacidade@anauedesign.com.br"}</strong>.
          </p>
        </div>
      </section>

      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-300">
        <span className="inline-flex items-center gap-1.5 text-emerald-400 font-semibold">
          <FileCheck2 className="h-4 w-4" /> Sem Promessas ou Avaliações Falsas
        </span>
        <span className="inline-flex items-center gap-1.5">
          <ShieldAlert className="h-4 w-4 text-amber-400" /> Política Anti-Spam WhatsApp Ativa
        </span>
      </div>
    </article>
  );
}
