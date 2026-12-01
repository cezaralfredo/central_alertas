"use client";

import { useState } from "react";
import Link from "next/link";
import {
  BellRing,
  BookOpen,
  Check,
  CheckCircle2,
  Cloud,
  Cpu,
  Fuel,
  Lock,
  Printer,
  Server,
  Share2,
  ShieldCheck,
  Sparkles,
  Wrench,
} from "lucide-react";

const TICKET_CHART = [
  { label: "Sistema (Resolvível Remotamente)", pct: 35, color: "bg-emerald-500", note: "Seu escopo — 1 clique" },
  { label: "TI do Posto (Rede / Wi-Fi / PC / Energia)", pct: 32, color: "bg-amber-500", note: "Infraestrutura local" },
  { label: "Fiscal / Contabilidade (SEFAZ-CE / NCM)", pct: 15, color: "bg-sky-500", note: "Orientação contábil" },
  { label: "Bombas / Tanques (Pista / INMETRO)", pct: 10, color: "bg-orange-500", note: "Assistência técnica" },
  { label: "Operadora de Internet / Adquirente", pct: 8, color: "bg-purple-500", note: "Link externo" },
];

const ROLES = [
  {
    icon: "🛠️",
    role: "Representante (Seu Escopo)",
    examples: "Programa integrador travou, serviço do TEF/SiTef parou, fila de NFC-e presa, atualizar Certificado A1.",
    remote: "Sim (100% Remoto)",
    badge: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  },
  {
    icon: "🔌",
    role: "TI do Posto (Infraestrutura)",
    examples: "Cabo de rede oxidado (maresia), Wi-Fi da pista sem sinal, roteador trocou IP, Windows travou, falta de energia / nobreak.",
    remote: "Geralmente Presencial",
    badge: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  },
  {
    icon: "🔧",
    role: "Técnico de Bombas / Tanques",
    examples: "Bomba travada no modo manual, cabo RS-485 rompido na pista, bomba lacrada pelo INMETRO, alarme físico de água no tanque.",
    remote: "Somente Presencial",
    badge: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  },
  {
    icon: "🧾",
    role: "Contador do Posto",
    examples: "SEFAZ-CE rejeitou a nota fiscal por erro de imposto (NCM, CFOP ou tributação monofásica do combustível).",
    remote: "Orientação Remota",
    badge: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  },
  {
    icon: "🌐",
    role: "Operadora de Internet / Cartão",
    examples: "Fibra óptica rompida na rua ou sistema da adquirente/cartão fora do ar nacionalmente.",
    remote: "Aguardar Operadora",
    badge: "bg-purple-500/15 text-purple-300 border-purple-500/30",
  },
];

const STEPS = [
  {
    num: "01",
    title: "Cadastrar o Posto / Cliente",
    href: "/stations",
    cta: "Abrir Clientes / Postos",
    desc: "Clique em '+ Cadastrar Novo Posto / Cliente', informe Nome, CNPJ, Bandeira, Gerente, IPs da pista e marque se o cliente possui TI próprio fixo.",
  },
  {
    num: "02",
    title: "Baixar o Crachá (config.yaml)",
    href: "/stations",
    cta: "Gerar Agente YAML",
    desc: "O sistema cria automaticamente uma chave secreta exclusiva e disponibiliza o arquivo config.yaml já apontando para https://alerta.anauedesign.com.br.",
  },
  {
    num: "03",
    title: "Instalar o Vigilante no PC do Posto",
    href: "/stations",
    cta: "Ver Inventário",
    desc: "Coloque o config.yaml na pasta edge-agent do servidor Windows do posto e inicie o vigilante leve. Ele envia sinais de vida a cada 30 segundos sem mexer no ERP.",
  },
  {
    num: "04",
    title: "Conectar o Cérebro de IA (LLMs)",
    href: "/settings/llm",
    cta: "Configurar LLMs",
    desc: "Escolha OpenRouter, NVIDIA NIM, OpenCode, Gemini ou OpenAI — ou opere 100% gratuitamente com o Motor Especialista Offline já incluso.",
  },
  {
    num: "05",
    title: "Aprovar Ações & Gerar SLA em PDF",
    href: "/sla",
    cta: "Ver Relatórios SLA",
    desc: "Receba alertas já diagnosticados, autorize reinícios seguros com 1 clique e envie o relatório mensal de SLA provando a disponibilidade ao dono do posto.",
  },
];

const GLOSSARY = [
  {
    term: "Concentrador (Horustech / Companytec)",
    plain: "Caixinha eletrônica instalada no posto que traduz os sinais das bombas de combustível para o computador do caixa.",
  },
  {
    term: "ATG (Veeder-Root)",
    plain: "Painel eletrônico que mede quantos litros existem nos tanques subterrâneos e avisa se houver água ou vazamento.",
  },
  {
    term: "PDV / TEF / SiTef",
    plain: "PDV é o programa do caixa; TEF/SiTef é o sistema que manda o valor direto para a maquininha de cartão sem redigitação.",
  },
  {
    term: "Edge Agent (Vigilante)",
    plain: "Programinha leve no servidor do posto que apenas vigia se os equipamentos estão respondendo e avisa a central.",
  },
  {
    term: "MCP (Model Context Protocol)",
    plain: "Padrão moderno de comunicação segura entre a Inteligência Artificial e o computador do posto, com regras rígidas.",
  },
  {
    term: "Whitelist (Lista Branca)",
    plain: "Trava de segurança: apenas serviços listados nela podem ser reiniciados após sua aprovação. Todo o resto é bloqueado.",
  },
  {
    term: "RAG (Base de Conhecimento)",
    plain: "Estante digital de manuais técnicos que a IA consulta antes de responder, garantindo precisão sem inventar respostas.",
  },
  {
    term: "SLA (Relatório de Disponibilidade)",
    plain: "Indicador gerencial que mostra quanto tempo o posto operou sem paradas e separa os problemas do sistema dos de TI.",
  },
];

export default function VisualGuidePage() {
  const [copiedLink, setCopiedLink] = useState(false);

  const handleCopyLink = async () => {
    await navigator.clipboard.writeText(window.location.href);
    setCopiedLink(true);
    setTimeout(() => setCopiedLink(false), 2500);
  };

  return (
    <div className="space-y-8 pb-12 max-w-5xl mx-auto">
      {/* Hero Banner */}
      <section className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 via-slate-900 to-emerald-950/40 p-6 sm:p-8 print-card">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">
              <Sparkles className="h-3.5 w-3.5" /> GUIA VISUAL PARA CLIENTES E EQUIPE (SEM &ldquo;TECNIQUÊS&rdquo;)
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight print-heading">
              Como Funciona a Central de Alertas QOS Tec
            </h1>
            <p className="text-sm sm:text-base text-slate-300 mt-2.5 leading-relaxed print-muted">
              Um <strong>vigilante eletrônico 24 horas por dia</strong> que monitora seus postos de combustível da bomba
              até a nota fiscal, identifica exatamente <strong>de quem é a responsabilidade</strong> em cada falha e
              permite resolver problemas à distância com <strong>1 clique</strong>.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 print:hidden">
            <Link
              href="/manual"
              className="px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-emerald-500/40 text-xs font-bold text-emerald-400 flex items-center gap-1.5"
            >
              <BookOpen className="h-4 w-4" aria-hidden="true" /> Manual Completo Gestor (20 pág. PDF)
            </Link>
            <button
              onClick={handleCopyLink}
              className="px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-white flex items-center gap-1.5"
            >
              {copiedLink ? <Check className="h-4 w-4 text-emerald-400" /> : <Share2 className="h-4 w-4" />}
              {copiedLink ? "Link Copiado!" : "Copiar Link"}
            </button>
            <button
              onClick={() => window.print()}
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white flex items-center gap-1.5 shadow-lg shadow-emerald-900/30"
            >
              <Printer className="h-4 w-4" /> Baixar / Imprimir PDF
            </button>
          </div>
        </div>

        {/* Before vs After */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6 text-xs sm:text-sm">
          <div className="rounded-xl border border-rose-500/30 bg-rose-950/20 p-4 print-card">
            <div className="font-bold text-rose-300 mb-1">❌ Antes (Modo Reativo)</div>
            <p className="text-slate-300 leading-relaxed print-muted">
              O caixa trava, forma fila na pista, o frentista liga desesperado, o técnico pega trânsito até o posto — e
              chegando lá descobre que era um cabo de rede oxidado ou a internet que caiu.
            </p>
          </div>
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4 print-card">
            <div className="font-bold text-emerald-300 mb-1">✅ Agora (Com QOS Tec + IA)</div>
            <p className="text-slate-300 leading-relaxed print-muted">
              Em segundos a IA testa as 3 camadas, separa se o problema é do sistema ou do TI do posto, oferece reinício
              seguro à distância ou gera a mensagem pronta para o responsável certo.
            </p>
          </div>
        </div>
      </section>

      {/* Section 1: The 3 Layers */}
      <section className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-white print-heading">1. Entendendo o Posto em 3 Camadas Simples</h2>
          <p className="text-sm text-slate-400 print-muted">
            Todo posto moderno funciona como uma linha de montagem em 3 etapas. Se uma falhar, o sistema aponta exatamente qual parou:
          </p>
        </div>

        <figure className="rounded-2xl overflow-hidden border border-slate-800 bg-slate-900 print-card">
          <img
            src="/images/camadas_posto_qos.jpg"
            alt="Mapa Visual das 3 Camadas do Posto de Combustível: Pista com bombas e concentrador, Rede Local com servidor e PDV, e Nuvem Fiscal com SEFAZ-CE e IA"
            className="w-full h-auto object-cover"
          />
          <figcaption className="px-4 py-2 text-[11px] text-slate-300 border-t border-slate-800 bg-slate-950/70">
            © QOS Tec — Infográfico técnico autoral original, livre de direitos autorais de terceiros.
          </figcaption>
        </figure>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs sm:text-sm">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2 print-card">
            <div className="flex items-center gap-2 font-bold text-emerald-400">
              <Fuel className="h-4 w-4" /> Camada 1 — Pista / Campo
            </div>
            <p className="text-slate-300 print-muted">
              <strong>Onde fica:</strong> Lá fora, nas bombas e tanques. Contém as bombas, leitor RFID do frentista,
              <strong> Concentrador</strong> e medidor de tanques (<strong>ATG</strong>).
            </p>
            <div className="text-[11px] text-slate-400 italic">Analogia: o &ldquo;chão de fábrica&rdquo; do posto.</div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2 print-card">
            <div className="flex items-center gap-2 font-bold text-sky-400">
              <Server className="h-4 w-4" /> Camada 2 — Rede Local
            </div>
            <p className="text-slate-300 print-muted">
              <strong>Onde fica:</strong> Escritório e caixa. Contém o Servidor, PDV, Wi-Fi da pista (Smart POS), Pinpad
              (TEF/SiTef), impressoras e cabos de rede.
            </p>
            <div className="text-[11px] text-slate-400 italic">Analogia: a &ldquo;estrada interna&rdquo; até o caixa.</div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2 print-card">
            <div className="flex items-center gap-2 font-bold text-amber-400">
              <Cloud className="h-4 w-4" /> Camada 3 — Nuvem &amp; Fiscal
            </div>
            <p className="text-slate-300 print-muted">
              <strong>Onde fica:</strong> Na internet. Contém o link WAN, sistema na nuvem (<strong>IMEX WEB</strong>),
              <strong> SEFAZ-CE</strong> (NFC-e), Certificado Digital A1 e apps de fidelidade.
            </p>
            <div className="text-[11px] text-slate-400 italic">Analogia: a &ldquo;ligação com o mundo&rdquo;.</div>
          </div>
        </div>
      </section>

      {/* Section 2: Responsibility Matrix */}
      <section className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-white print-heading">2. A Regra de Ouro: De Quem é Cada Problema?</h2>
          <p className="text-sm text-slate-400 print-muted">
            Para evitar desgaste quando o posto não tem equipe de TI própria, a IA classifica cada alerta em uma destas 5 caixas:
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden print-card">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs sm:text-sm">
              <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Responsável</th>
                  <th className="py-3 px-4">Exemplos Reais no Dia a Dia</th>
                  <th className="py-3 px-4 text-right">Atuação</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {ROLES.map((item) => (
                  <tr key={item.role}>
                    <td className="py-3.5 px-4 font-bold text-white whitespace-nowrap print-heading">
                      <span className="mr-2">{item.icon}</span>
                      {item.role}
                    </td>
                    <td className="py-3.5 px-4 text-slate-300 print-muted">{item.examples}</td>
                    <td className="py-3.5 px-4 text-right whitespace-nowrap">
                      <span className={`px-2.5 py-1 rounded-full border text-[11px] font-bold ${item.badge}`}>
                        {item.remote}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Section 3: AI Alert Flow + Security */}
      <section className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-white print-heading">3. Como o Alerta Inteligente Funciona na Prática</h2>
          <p className="text-sm text-slate-400 print-muted">
            Da detecção do erro até a solução remota segura em menos de 1 minuto — sempre com sua aprovação final:
          </p>
        </div>

        <figure className="rounded-2xl overflow-hidden border border-slate-800 bg-slate-900 print-card">
          <img
            src="/images/fluxo_alerta_ia.jpg"
            alt="Diagrama do Fluxo do Alerta Inteligente em 4 etapas: 1. Detecção do alerta no posto, 2. Análise da IA nas 3 camadas, 3. Aprovação humana em 1 clique, 4. Serviço normalizado"
            className="w-full h-auto object-cover"
          />
          <figcaption className="px-4 py-2 text-[11px] text-slate-300 border-t border-slate-800 bg-slate-950/70">
            © QOS Tec — Ilustração autoral licenciada para uso institucional da plataforma.
          </figcaption>
        </figure>

        {/* Security Guarantees */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/15 p-4 flex items-start gap-3 print-card">
            <ShieldCheck className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <div className="font-bold text-white print-heading">Zero Intrusão no ERP</div>
              <p className="text-slate-300 mt-1 print-muted">
                O sistema nunca altera vendas, financeiro, estoque ou preços de bomba do IMEX/Xpert/MetaPosto.
              </p>
            </div>
          </div>
          <div className="rounded-xl border border-sky-500/30 bg-sky-950/15 p-4 flex items-start gap-3 print-card">
            <Lock className="h-5 w-5 text-sky-400 shrink-0 mt-0.5" />
            <div>
              <div className="font-bold text-white print-heading">Proteção LGPD Automática</div>
              <p className="text-slate-300 mt-1 print-muted">
                Antes de ir para a IA, um filtro esconde CPFs, cartões, senhas e chaves fiscais dos logs.
              </p>
            </div>
          </div>
          <div className="rounded-xl border border-amber-500/30 bg-amber-950/15 p-4 flex items-start gap-3 print-card">
            <BellRing className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <div className="font-bold text-white print-heading">Aprovação Humana + Whitelist</div>
              <p className="text-slate-300 mt-1 print-muted">
                A IA nunca reinicia nada escondida: você aprova com 1 clique e apenas serviços liberados executam.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Section 4: Visual Bar Chart */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4 print-card">
        <div>
          <h2 className="text-xl font-bold text-white print-heading">4. Origem Típica de Chamados em Postos (%)</h2>
          <p className="text-xs sm:text-sm text-slate-400 print-muted">
            Cerca de <strong>65% dos chamados</strong> são causados por fatores externos ao software do posto (TI local,
            tributação, bombas ou internet). Com o diagnóstico pronto, você elimina visitas desnecessárias:
          </p>
        </div>

        <div className="space-y-3">
          {TICKET_CHART.map((bar) => (
            <div key={bar.label} className="space-y-1">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-200 print-heading">{bar.label}</span>
                <span className="text-slate-400 print-muted">
                  <strong className="text-white print-heading">{bar.pct}%</strong> — {bar.note}
                </span>
              </div>
              <div className="w-full h-3.5 rounded-full bg-slate-800 overflow-hidden">
                <div className={`h-full rounded-full ${bar.color}`} style={{ width: `${bar.pct * 2.2}%` }} />
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Section 5: Step by Step */}
      <section className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-white print-heading">5. Passo a Passo para Colocar um Posto no Ar</h2>
          <p className="text-sm text-slate-400 print-muted">
            Siga estas 5 etapas simples diretamente no painel <strong>alerta.anauedesign.com.br</strong>:
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          {STEPS.map((st) => (
            <div
              key={st.num}
              className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex flex-col justify-between gap-3 print-card"
            >
              <div>
                <div className="text-2xl font-black text-emerald-400/80">{st.num}</div>
                <h3 className="font-bold text-sm text-white mt-1 print-heading">{st.title}</h3>
                <p className="text-xs text-slate-300 mt-1.5 leading-relaxed print-muted">{st.desc}</p>
              </div>
              <Link
                href={st.href}
                className="text-[11px] font-bold text-emerald-400 hover:text-emerald-300 print:hidden"
              >
                {st.cta} →
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* Section 6: Plain-Portuguese Dictionary */}
      <section className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2 print-heading">
            <BookOpen className="h-5 w-5 text-emerald-400" /> 6. Mini Dicionário &ldquo;Sem Tecniquês&rdquo;
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {GLOSSARY.map((item) => (
            <div key={item.term} className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 print-card">
              <div className="font-bold text-emerald-300 text-sm print-heading">{item.term}</div>
              <p className="text-slate-300 mt-1 leading-relaxed print-muted">{item.plain}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer note for printed PDF */}
      <footer className="pt-4 border-t border-slate-800 text-center text-xs text-slate-500">
        QOS Tec • Plataforma de Monitoramento Proativo com Agentes de IA &amp; MCP • Fortaleza - CE • https://alerta.anauedesign.com.br
      </footer>
    </div>
  );
}
