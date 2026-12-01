"use client";

import { useState } from "react";
import Link from "next/link";
import {
  BookOpen,
  Check,
  CheckCircle2,
  Download,
  ExternalLink,
  GraduationCap,
  Search,
  Share2,
  ShieldCheck,
  Wrench,
} from "lucide-react";

interface ModuleSpec {
  num: string;
  name: string;
  route: string;
  href: string;
  goal: string;
  fields: {
    field: string;
    desc: string;
    integrated: string;
    whereToGet: string;
  }[];
}

const MODULES_LIST: ModuleSpec[] = [
  {
    num: "01",
    name: "NOC Geral — Visão Panorâmica da Carteira",
    route: "Operação Ao Vivo → NOC Geral (/)",
    href: "/",
    goal: "Tela principal de abertura diária: resume a saúde de todos os postos, separando meu escopo de terceiros e exibindo o semáforo Pista / Rede / Nuvem.",
    fields: [
      {
        field: "Postos Saudáveis",
        desc: "Postos sem alertas frente ao total cadastrado.",
        integrated: "Status consolidado dos ativos + internet + PCs.",
        whereToGet: "Automático a cada sinal de vida (30s) do Agente Local.",
      },
      {
        field: "Meu Escopo vs. Terceiros",
        desc: "Divide falhas remotas do sistema dos problemas externos.",
        integrated: "Classificação automática da Triagem IA.",
        whereToGet: "Calculado automaticamente na abertura dos incidentes.",
      },
      {
        field: "Aprovações Pendentes",
        desc: "Comandos remotos seguros aguardando 1 clique humano.",
        integrated: "Fila Human-in-the-Loop (ActionApproval).",
        whereToGet: "Gerado quando um serviço da whitelist para ou o relógio atrasa.",
      },
    ],
  },
  {
    num: "02",
    name: "Incidentes & Aprovações Human-in-the-Loop",
    route: "Operação Ao Vivo → Incidentes & Aprovações (/incidents)",
    href: "/incidents",
    goal: "Exibir diagnóstico de causa raiz, aprovar comandos seguros em 1 clique (PC ou celular /aprovar/token) e fornecer mensagens prontas para acionar terceiros.",
    fields: [
      {
        field: "Severidade & Camada",
        desc: "Impacto (CRITICAL/HIGH/MEDIUM) e camada (PISTA/REDE/NUVEM).",
        integrated: "Orquestrador de IA em 3 camadas.",
        whereToGet: "Automático conforme o ativo que falhou.",
      },
      {
        field: "Responsável Técnico",
        desc: "REPRESENTANTE, TI_POSTO, TECNICO_BOMBA, CONTADOR ou OPERADORA.",
        integrated: "Matriz de Escopo + Base RAG.",
        whereToGet: "Automático (respeita flag 'Possui TI Local' do posto).",
      },
      {
        field: "Comando Seguro Sugerido",
        desc: "Ação pré-autorizada na Whitelist (ex.: restart_service / sync_windows_clock).",
        integrated: "Protocolo MCP + Whitelist.",
        whereToGet: "Lista allowed_restart_services do config.yaml.",
      },
    ],
  },
  {
    num: "03",
    name: "Aplicativos do Sistema (PDV, MetaPista e Global)",
    route: "Operação Ao Vivo → Aplicativos Sistema (/aplicativos)",
    href: "/aplicativos",
    goal: "Garantir que Gerenciador PDV, MetaPista e Global estejam abertos e respondendo no Windows, permitindo reabertura remota aprovada.",
    fields: [
      {
        field: "Executável & Caminho",
        desc: "Nome do .exe (ex.: MetaPista.exe) e pasta completa.",
        integrated: "Monitoramento de processos Windows (psutil).",
        whereToGet: "No PC do posto: botão direito no ícone → Propriedades → 'Destino' (ex.: C:\\IMEX\\MetaPista.exe).",
      },
      {
        field: "Status, PID, RAM & CPU",
        desc: "Indica RUNNING, FROZEN (Não Respondendo) ou STOPPED.",
        integrated: "Telemetria de processos a cada 30s.",
        whereToGet: "Coletado automaticamente pelo Agente Local.",
      },
    ],
  },
  {
    num: "04",
    name: "Central de Acesso Remoto (AnyDesk & RustDesk)",
    route: "Operação Ao Vivo → Acesso Remoto (/acesso-remoto)",
    href: "/acesso-remoto",
    goal: "Conectar em 1 clique na máquina desejada do posto sem pedir código por telefone e destravar o serviço remoto caso esteja parado.",
    fields: [
      {
        field: "ID AnyDesk / ID RustDesk",
        desc: "Código de 9–10 dígitos para abrir anydesk:ID ou rustdesk://.",
        integrated: "Configuração + checagem do processo ativo.",
        whereToGet: "Abra o AnyDesk ('Este Trabalho') ou RustDesk ('Seu ID') no PC do posto e copie os dígitos.",
      },
      {
        field: "Status do Daemon",
        desc: "Mostra se o serviço AnyDesk/RustDesk está ONLINE ou OFFLINE.",
        integrated: "Monitoramento de serviços Windows.",
        whereToGet: "Automático; use o botão 'Destravar Serviço' caso caia.",
      },
    ],
  },
  {
    num: "05",
    name: "WhatsApp, QR Code WAHA & Fila de Alertas",
    route: "Operação Ao Vivo → WhatsApp & Alertas (/whatsapp)",
    href: "/whatsapp",
    goal: "Conectar o WhatsApp lendo o QR Code direto na tela, enviar alertas com link mobile 1-clique e auditar todos os disparos.",
    fields: [
      {
        field: "QR Code / Código 8 Dígitos",
        desc: "Pareamento direto na tela com o motor interno WAHA NOWEB.",
        integrated: "Container central_alerta_waha.",
        whereToGet: "No celular: WhatsApp → Menu → Aparelhos Conectados → Conectar um aparelho.",
      },
      {
        field: "WhatsApp do Representante",
        desc: "Celular de plantão que recebe alertas e links 1-clique.",
        integrated: "Telefone DDI+DDD normalizado.",
        whereToGet: "Informe o número com 55 + DDD (ex.: 5585999990000).",
      },
    ],
  },
  {
    num: "06",
    name: "Clientes / Postos & Gerador de Instalador (.ps1)",
    route: "Parque & Controles → Clientes / Postos (/stations)",
    href: "/stations",
    goal: "Cadastrar postos, registrar IPs de pista e baixar em 1 clique o instalador automático do Agente Invisível Windows (.ps1).",
    fields: [
      {
        field: "Concentrador (IP:Porta)",
        desc: "Endereço TCP na rede local da automação de bombas.",
        integrated: "Teste TCP Camada 1 (Pista).",
        whereToGet: "Tela de configuração do MetaPista/Integrador no servidor (ex.: 192.168.1.50:1771).",
      },
      {
        field: "Medidor ATG (IP:Porta)",
        desc: "Endereço TCP do medidor eletrônico de tanques.",
        integrated: "Teste TCP Camada 1 (Tanques).",
        whereToGet: "Visor do Veeder-Root TLS-350 ou software de tanques (ex.: 192.168.1.55:10001).",
      },
      {
        field: "Access Point Ilha (IP:Porta)",
        desc: "Antena Wi-Fi usada pelas maquininhas Smart POS.",
        integrated: "Teste TCP Camada 2 (Rede).",
        whereToGet: "Painel do roteador / controladora UniFi / Intelbras (ex.: 192.168.1.60:80).",
      },
    ],
  },
  {
    num: "07",
    name: "Sentinela de Caixa, Backup Local & USB/COM",
    route: "Parque & Controles → Sentinela Caixa & Backup (/sentinela)",
    href: "/sentinela",
    goal: "Auditar backup diário (.gbk/.fbk/.bak), desvio de relógio contra NTP.br (Erro 704 SEFAZ), fila de XMLs em contingência e porta COM do Pinpad.",
    fields: [
      {
        field: "Pasta de Backup Local",
        desc: "Valida se há backup recente (≤ 24h) e tamanho > 0 MB.",
        integrated: "Auditor local station_sentinel.",
        whereToGet: "Rotina agendada de backup do ERP no servidor (ex.: C:\\IMEX\\Backups).",
      },
      {
        field: "Relógio Fiscal (NTP.br)",
        desc: "Diferença em segundos contra a.st1.ntp.br + ajuste w32tm.",
        integrated: "Consulta UDP SNTP.",
        whereToGet: "Automático! Clique em 'Sincronizar Relógio' se desviar.",
      },
      {
        field: "Pasta Contingência XML",
        desc: "Quantidade e idade dos XMLs aguardando envio à SEFAZ.",
        integrated: "Leitura da pasta fiscal.",
        whereToGet: "Configuração fiscal do PDV (ex.: C:\\IMEX\\NFCe\\Contingencia).",
      },
      {
        field: "Porta COM do Pinpad",
        desc: "Compara porta esperada no SiTef com porta detectada no Windows.",
        integrated: "Win32_SerialPort + Get-Printer.",
        whereToGet: "No caixa: Win+R → digite devmgmt.msc → expanda 'Portas (COM e LPT)'.",
      },
    ],
  },
  {
    num: "08",
    name: "PCs & Hardware (SSD SMART, RAM e Rede)",
    route: "Parque & Controles → PCs & Hardware (/pcs)",
    href: "/pcs",
    goal: "Prevenir queima física de SSD/HD, falta de espaço em C:, travamento por memória cheia e queda de cabo de rede.",
    fields: [
      {
        field: "Saúde SMART & Espaço Livre",
        desc: "Estado físico do disco (OK/WARNING/CRITICAL) e % livre.",
        integrated: "Get-PhysicalDisk + psutil.",
        whereToGet: "Coletado automaticamente pelo Agente em cada PC.",
      },
      {
        field: "Memória RAM & Uptime",
        desc: "% de RAM ocupada e horas ligado direto sem reiniciar.",
        integrated: "Telemetria psutil.",
        whereToGet: "Coletado automaticamente pelo Agente.",
      },
    ],
  },
  {
    num: "09",
    name: "Internet & Histórico de Quedas",
    route: "Parque & Controles → Internet & Quedas (/internet)",
    href: "/internet",
    goal: "Cronometrar quedas de operadora, mapear quem tem link 4G backup e documentar notas emitidas em contingência.",
    fields: [
      {
        field: "Operadora & Link Backup",
        desc: "Provedor principal e presença de failover 4G/2ª fibra.",
        integrated: "Cadastro + transições de Heartbeat.",
        whereToGet: "Confirme com o gerente qual operadora atende o posto e se há chip 4G no roteador.",
      },
    ],
  },
  {
    num: "10",
    name: "Controle de Certificados Digitais (A1 / A3)",
    route: "Parque & Controles → Certificados Digitais (/certificados)",
    href: "/certificados",
    goal: "Impedir parada total de emissão de NFC-e por certificado expirado, alertando com 30 e 15 dias de antecedência.",
    fields: [
      {
        field: "Validade & Dias Restantes",
        desc: "Contagem regressiva automática e disparo de lembrete no WhatsApp.",
        integrated: "Leitura X.509 do .pfx ou cadastro A3.",
        whereToGet: "Informe certificate_pfx_path no config.yaml (A1) ou veja Opções da Internet → Certificados (A3).",
      },
    ],
  },
  {
    num: "11",
    name: "Agente JEV — IA Receptiva no WhatsApp",
    route: "Inteligência & Gestão → Agente JEV (/jev)",
    href: "/jev",
    goal: "Responder dúvidas de gerentes/caixas cruzando a mensagem com a telemetria ao vivo do posto, filtrando escopo e acionando humano (#humano).",
    fields: [
      {
        field: "Modo Copiloto vs. Piloto Automático",
        desc: "Sugere resposta p/ 1 clique (Copiloto) ou responde sozinho c/ jitter (Autopilot).",
        integrated: "Motor System-One + RAG + Telemetria.",
        whereToGet: "Selecione na própria tela /jev (recomendado iniciar em Copiloto).",
      },
    ],
  },
  {
    num: "12",
    name: "Base de Conhecimento RAG & Consulta IA",
    route: "Inteligência & Gestão → Base RAG & IA (/knowledge)",
    href: "/knowledge",
    goal: "Armazenar manuais e soluções validadas da equipe para embasar a IA e o JEV sem alucinações.",
    fields: [
      {
        field: "Sintomas & Passos de Solução",
        desc: "Palavras-chave do erro e roteiro prático numerado.",
        integrated: "Busca híbrida RAG local.",
        whereToGet: "Alimente com procedimentos reais resolvidos no suporte.",
      },
    ],
  },
  {
    num: "13",
    name: "Relatórios Gerenciais de SLA & Escopo",
    route: "Inteligência & Gestão → SLA & Escopo (/sla)",
    href: "/sla",
    goal: "Gerar relatório mensal imprimível em PDF A4 provando disponibilidade (Uptime %), MTTR e separação de chamados de terceiros.",
    fields: [
      {
        field: "Uptime %, MTTR & Escopo",
        desc: "Indicadores executivos por posto prontos para impressão PDF.",
        integrated: "Consolidação automática do histórico.",
        whereToGet: "Automático; envie mensalmente ao proprietário do posto.",
      },
    ],
  },
  {
    num: "14",
    name: "Simulador de Campo",
    route: "Inteligência & Gestão → Simulador de Campo (/simulator)",
    href: "/simulator",
    goal: "Disparar cenários de treinamento e demonstrações comerciais sem tocar em postos reais.",
    fields: [
      {
        field: "Cenário Simulado",
        desc: "Injeta falha controlada para testar triagem, WhatsApp e aprovação.",
        integrated: "Motor de simulação NOC.",
        whereToGet: "Escolha na tela durante treinamentos ou reuniões comerciais.",
      },
    ],
  },
  {
    num: "15",
    name: "Segurança, Usuários & Watchdog de Silêncio",
    route: "Sistema & Apoio → Segurança & Watchdog (/usuarios)",
    href: "/usuarios",
    goal: "Gerenciar acessos ADMIN / VIEWER por posto e ativar o monitoramento de silêncio 24h na nuvem.",
    fields: [
      {
        field: "Usuários & Chave Watchdog",
        desc: "Cria login restrito p/ cliente (VIEWER) e detecta apagão total (> 3 min sem sinal).",
        integrated: "RBAC JWT + Watchdog Loop.",
        whereToGet: "Ative o Watchdog assim que o Agente estiver rodando no posto.",
      },
    ],
  },
  {
    num: "16",
    name: "Provedores IA Multi-LLM",
    route: "Sistema & Apoio → Provedores IA (/settings/llm)",
    href: "/settings/llm",
    goal: "Conectar opcionalmente OpenRouter, NVIDIA NIM, Gemini ou OpenAI com fallback automático para o motor local gratuito.",
    fields: [
      {
        field: "API Key & Modelo",
        desc: "Chave do provedor externo (opcional).",
        integrated: "Roteador Multi-LLM.",
        whereToGet: "Painel do provedor escolhido ou mantenha o motor local gratuito.",
      },
    ],
  },
  {
    num: "17",
    name: "Conformidade Meta, LGPD & Dados da Empresa",
    route: "Sistema & Apoio → Conformidade Meta & LGPD (/conformidade)",
    href: "/conformidade",
    goal: "Proteger o domínio contra banimento na Meta, editar CNPJ/Razão Social do rodapé e atender solicitações LGPD.",
    fields: [
      {
        field: "Razão Social, CNPJ, Endereço & DPO",
        desc: "Identificação oficial exibida nas políticas públicas e rodapé.",
        integrated: "CompanyComplianceConfig.",
        whereToGet: "Atualize com os dados oficiais da sua empresa logo no primeiro acesso!",
      },
    ],
  },
];

export default function FullOperationsManualPage() {
  const [search, setSearch] = useState("");
  const [copied, setCopied] = useState(false);

  const filteredModules = MODULES_LIST.filter(
    (m) =>
      m.name.toLowerCase().includes(search.toLowerCase()) ||
      m.goal.toLowerCase().includes(search.toLowerCase()) ||
      m.fields.some(
        (f) =>
          f.field.toLowerCase().includes(search.toLowerCase()) ||
          f.whereToGet.toLowerCase().includes(search.toLowerCase())
      )
  );

  const handleCopyPdfUrl = async () => {
    const url = `${window.location.origin}/docs/Manual_Gestao_Implantacao_QOS_Tec.pdf`;
    await navigator.clipboard.writeText(url);
    setCopied(true);
    setTimeout(() => setCopied(false), 3000);
  };

  return (
    <div className="space-y-8 pb-12 max-w-6xl mx-auto">
      {/* Hero + Direct PDF Download CTA */}
      <header className="rounded-2xl border border-emerald-500/40 bg-slate-900/90 p-6 sm:p-8 space-y-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div className="space-y-2 max-w-3xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
              <GraduationCap className="h-4 w-4" aria-hidden="true" />
              MATERIAL OFICIAL DE APOIO • IMPLANTAÇÃO &amp; GESTÃO OPERACIONAL (20 PÁGINAS A4)
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
              Manual Completo de Gestão, Integração e Módulos — QOS Tec NOC
            </h1>
            <p className="text-sm text-slate-200 leading-relaxed">
              Documento completo com textos didáticos, gráficos analíticos, 4 ilustrações visuais, passo a passo de
              integração ao posto e dicionário campo a campo dos 17 módulos (explicando exatamente o que é integrado e{" "}
              <strong>onde obter cada dado no posto</strong>).
            </p>
          </div>

          <div className="flex flex-col sm:flex-row lg:flex-col gap-2.5 shrink-0">
            <a
              href="/docs/Manual_Gestao_Implantacao_QOS_Tec.pdf"
              download="Manual_Gestao_Implantacao_QOS_Tec.pdf"
              className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-emerald-700 hover:bg-emerald-600 text-white font-bold text-xs sm:text-sm shadow-lg transition"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Baixar PDF Oficial Completo (20 pág.)
            </a>

            <div className="flex items-center gap-2">
              <a
                href="/docs/Manual_Gestao_Implantacao_QOS_Tec.pdf"
                target="_blank"
                rel="noopener noreferrer"
                className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-white transition"
              >
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                Abrir PDF na Aba
              </a>
              <button
                type="button"
                onClick={handleCopyPdfUrl}
                className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-white transition"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Share2 className="h-3.5 w-3.5" />}
                {copied ? "Link Copiado!" : "Link do PDF"}
              </button>
            </div>
          </div>
        </div>

        {/* Quick Section Anchors */}
        <nav aria-label="Índice rápido do manual" className="pt-4 border-t border-slate-800 flex flex-wrap gap-2 text-xs">
          <a href="#parte-1" className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-semibold">
            Parte 1: Funcionamento &amp; Gráficos
          </a>
          <a href="#parte-2" className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-semibold">
            Parte 2: Integração ao Posto
          </a>
          <a href="#parte-3" className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-semibold">
            Parte 3: Os 17 Módulos (Campo a Campo)
          </a>
          <a href="#parte-4" className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-semibold">
            Parte 4: Rotina Diária, Segurança &amp; Anti-Ban
          </a>
        </nav>
      </header>

      {/* PARTE 1 */}
      <section id="parte-1" className="space-y-5">
        <div>
          <div className="text-xs font-bold uppercase tracking-wider text-emerald-400">Parte 1</div>
          <h2 className="text-xl sm:text-2xl font-extrabold text-white">
            Como Funciona, Para Que Serve e Indicadores Operacionais
          </h2>
          <p className="text-sm text-slate-300 mt-1">
            A plataforma vigia continuamente as 3 camadas do posto a cada 30 segundos, separa imediatamente problemas do
            sistema dos problemas externos (65% dos casos) e reduz horas de espera para poucos minutos.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <figure className="rounded-2xl overflow-hidden border border-slate-800 bg-slate-900 p-3 space-y-2">
            <img
              src="/images/grafico_origem_chamados.png"
              alt="Gráfico horizontal mostrando a origem típica dos chamados em postos: 35% Sistema Resolvível Remotamente, 32% Infraestrutura TI Local, 15% Fiscal Contabilidade, 10% Bombas INMETRO e 8% Operadora"
              className="w-full h-auto rounded-xl"
            />
            <figcaption className="text-xs text-slate-300 text-center">
              Gráfico 1 — Por que a separação automática de escopo protege a equipe de gestão contra visitas improdutivas.
            </figcaption>
          </figure>

          <figure className="rounded-2xl overflow-hidden border border-slate-800 bg-slate-900 p-3 space-y-2">
            <img
              src="/images/grafico_reducao_mttr.png"
              alt="Gráfico comparativo de redução do tempo de parada em minutos antes e depois da QOS Tec em quatro cenários críticos do caixa e da pista"
              className="w-full h-auto rounded-xl"
            />
            <figcaption className="text-xs text-slate-300 text-center">
              Gráfico 2 — Redução do tempo médio até diagnóstico e retomada (MTTR) com ações seguras em 1 clique.
            </figcaption>
          </figure>
        </div>
      </section>

      {/* PARTE 2 */}
      <section id="parte-2" className="space-y-5">
        <div>
          <div className="text-xs font-bold uppercase tracking-wider text-emerald-400">Parte 2</div>
          <h2 className="text-xl sm:text-2xl font-extrabold text-white">
            Como Configurar a Integração ao Ecossistema do Posto
          </h2>
          <p className="text-sm text-slate-300 mt-1">
            Implantação em menos de 10 minutos via túnel HTTPS de saída (porta 443), sem abrir portas no roteador e sem
            tocar no banco de dados do ERP.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <figure className="rounded-2xl overflow-hidden border border-slate-800 bg-slate-900">
            <img
              src="/images/integracao_segura_agente_posto.jpg"
              alt="Infográfico da Integração Segura do Agente no Posto mostrando equipamentos locais à esquerda, saída criptografada HTTPS porta 443 ao centro e Nuvem QOS Tec à direita"
              className="w-full h-auto object-cover"
            />
            <figcaption className="px-4 py-2 text-xs text-slate-300 border-t border-slate-800">
              Ilustração 1 — Conexão 100% somente-leitura saindo do posto para a Central via HTTPS (Porta 443).
            </figcaption>
          </figure>

          <figure className="rounded-2xl overflow-hidden border border-slate-800 bg-slate-900">
            <img
              src="/images/ciclo_gestao_whatsapp_noc.jpg"
              alt="Infográfico do Ciclo de Gestão Inteligente no WhatsApp mostrando Disparo Ativo com link de 1 clique na raia superior e Atendimento Receptivo com Agente JEV na raia inferior"
              className="w-full h-auto object-cover"
            />
            <figcaption className="px-4 py-2 text-xs text-slate-300 border-t border-slate-800">
              Ilustração 2 — Operação combinada do WhatsApp (QR Code WAHA + Aprovação 1-Clique + Agente JEV).
            </figcaption>
          </figure>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-3 text-xs sm:text-sm">
          <h3 className="font-bold text-base text-white flex items-center gap-2">
            <Wrench className="h-4 w-4 text-emerald-400" aria-hidden="true" />
            Resumo das 5 Etapas de Implantação (Detalhadas nas Páginas 7 a 10 do PDF)
          </h3>
          <ol className="list-decimal list-inside space-y-2 text-slate-200 leading-relaxed">
            <li>
              <strong>Levantar os dados locais no servidor do posto:</strong> IP:Porta do Concentrador (ex.:{" "}
              <code>192.168.1.50:1771</code>), ATG (<code>192.168.1.55:10001</code>), pasta de Backup (
              <code>C:\IMEX\Backups</code>), porta COM do Pinpad em <code>devmgmt.msc</code> e ID do AnyDesk/RustDesk.
            </li>
            <li>
              <strong>Cadastrar o Posto em Clientes / Postos (<code>/stations</code>):</strong> gera automaticamente a
              chave exclusiva do Agente e os ativos padrão das 3 camadas.
            </li>
            <li>
              <strong>Baixar e rodar o Instalador 1-Clique (<code>.ps1</code>) no PowerShell Admin:</strong> instala em{" "}
              <code>C:\QOSTec\EdgeAgent</code> como serviço invisível <code>SYSTEM</code> que inicia com o Windows.
            </li>
            <li>
              <strong>Parear o QR Code do WhatsApp (<code>/whatsapp</code>) e ajustar o Agente JEV (<code>/jev</code>):</strong>{" "}
              escaneie direto na tela e valide com uma mensagem de teste.
            </li>
            <li>
              <strong>Confirmar status ONLINE em 30s e ligar o Watchdog (<code>/usuarios</code>):</strong> ativa a
              vigilância na nuvem contra quedas totais de energia ou internet.
            </li>
          </ol>
        </div>
      </section>

      {/* PARTE 3: ALL 17 MODULES */}
      <section id="parte-3" className="space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-emerald-400">Parte 3</div>
            <h2 className="text-xl sm:text-2xl font-extrabold text-white">
              Referência Campo a Campo dos 17 Módulos (e Onde Obter Cada Dado)
            </h2>
          </div>

          <div className="relative w-full sm:w-80">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" aria-hidden="true" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filtrar módulo, campo ou COM3..."
              aria-label="Filtrar módulos e campos do manual"
              className="w-full rounded-xl bg-slate-900 border border-slate-700 pl-9 pr-3 py-2 text-xs text-white"
            />
          </div>
        </div>

        <div className="space-y-4">
          {filteredModules.map((mod) => (
            <div key={mod.num} className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-800 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
                      Módulo {mod.num}
                    </span>
                    <h3 className="text-base font-bold text-white">{mod.name}</h3>
                  </div>
                  <div className="text-xs text-slate-300 mt-1">{mod.route}</div>
                </div>
                <Link
                  href={mod.href}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-emerald-400 transition"
                >
                  Abrir Módulo →
                </Link>
              </div>

              <p className="text-xs sm:text-sm text-slate-200 leading-relaxed">
                <strong>Objetivo:</strong> {mod.goal}
              </p>

              <div className="overflow-x-auto rounded-xl border border-slate-800">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-950 text-slate-200 border-b border-slate-800">
                    <tr>
                      <th className="py-2.5 px-3 w-1/5">Campo na Tela</th>
                      <th className="py-2.5 px-3 w-1/4">Descrição</th>
                      <th className="py-2.5 px-3 w-1/5">Dado Integrado</th>
                      <th className="py-2.5 px-3">Onde Obter na Prática</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/80">
                    {mod.fields.map((f) => (
                      <tr key={f.field}>
                        <td className="py-2.5 px-3 font-bold text-white">{f.field}</td>
                        <td className="py-2.5 px-3 text-slate-200">{f.desc}</td>
                        <td className="py-2.5 px-3 text-slate-300">{f.integrated}</td>
                        <td className="py-2.5 px-3 text-emerald-300 font-medium">{f.whereToGet}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* PARTE 4: COMPLEMENTARY GOVERNANCE */}
      <section id="parte-4" className="rounded-2xl border border-emerald-500/35 bg-slate-900/85 p-6 space-y-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-emerald-400" aria-hidden="true" />
          <h2 className="text-lg sm:text-xl font-extrabold text-white">
            Parte 4 — Rotina Diária do Gestor, Segurança INMETRO/LGPD &amp; Anti-Ban Meta
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-1.5">
            <div className="font-bold text-emerald-400 text-sm">Rotina Diária (3 min às 08h)</div>
            <p className="text-slate-200 leading-relaxed">
              Conferir cartões verdes em <code>/</code>, checar backups e contingência em <code>/sentinela</code> e
              revisar sugestões do Agente JEV em <code>/jev</code>.
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-1.5">
            <div className="font-bold text-emerald-400 text-sm">Fronteiras Intocáveis</div>
            <p className="text-slate-200 leading-relaxed">
              Zero escrita no banco do ERP, zero alteração de preço na bomba, respeito total aos lacres INMETRO e
              mascaramento automático LGPD nos logs.
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-1.5">
            <div className="font-bold text-emerald-400 text-sm">Regra de Ouro WhatsApp</div>
            <p className="text-slate-200 leading-relaxed">
              Atualize o CNPJ/Endereço real em <code>/conformidade</code>, use apenas para contatos contratuais e
              mantenha o Jitter + Opt-Out (<code>#parar</code>) ativos.
            </p>
          </div>
        </div>

        <div className="pt-2 flex flex-wrap items-center justify-between gap-3">
          <span className="inline-flex items-center gap-1.5 text-xs text-slate-300">
            <CheckCircle2 className="h-4 w-4 text-emerald-400" aria-hidden="true" />
            Para a tabela completa de Troubleshooting e Glossário, baixe o PDF de 20 páginas acima.
          </span>
          <Link href="/guia" className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-400 hover:underline">
            <BookOpen className="h-3.5 w-3.5" aria-hidden="true" /> Ver também o Guia Rápido Resumido (/guia)
          </Link>
        </div>
      </section>
    </div>
  );
}
