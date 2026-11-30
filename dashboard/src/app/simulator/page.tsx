"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, Flame, Radio, ShieldCheck } from "lucide-react";
import { apiFetch, Station } from "@/lib/api";

const SCENARIOS = [
  {
    id: "integrador_stopped",
    title: "1. Serviço Integrador de Pista (DLL) Travado",
    layer: "Camada 2 (Rede Local / Servidor)",
    expectedScope: "SEU ESCOPO (Remoto + Botão de Aprovação MCP)",
    desc: "Concentrador Horustech continua respondendo ping na LAN, mas o serviço Windows da DLL parou e os abastecimentos não caem no PDV.",
  },
  {
    id: "concentrador_offline",
    title: "2. Concentrador Horustech Offline na Rede",
    layer: "Camada 1 (Pista / Campo)",
    expectedScope: "TI DO POSTO / ELÉTRICA (Presencial no Local)",
    desc: "Perda total de socket TCP em 192.168.1.50:1771 (cabo RJ45 oxidado pela maresia, switch travado ou concentrador desligado).",
  },
  {
    id: "sefaz_rejection",
    title: "3. Rejeição Fiscal NFC-e na SEFAZ-CE (Tributação)",
    layer: "Camada 3 (Nuvem / Fiscal)",
    expectedScope: "CONTABILIDADE (Regra Tributária NCM/CFOP Monofásico)",
    desc: "SEFAZ-CE rejeita emissão de Gasolina Aditivada por incompatibilidade de CST/CFOP; sanitizador mascara CPF e chave de 44 dígitos no log.",
  },
  {
    id: "cert_expiring",
    title: "4. Alerta Preventivo: Certificado Digital A1 (5 dias)",
    layer: "Camada 3 (Nuvem / Fiscal)",
    expectedScope: "SEU ESCOPO PREVENTIVO (Importação remota do novo .PFX)",
    desc: "Dispara aviso antes de vencer para evitar parada de emissão de NFC-e no caixa.",
  },
  {
    id: "wifi_pista_down",
    title: "5. Queda do Access Point Wi-Fi na Cobertura da Pista",
    layer: "Camada 2 (Rede Local / Ilha)",
    expectedScope: "TI DO POSTO (Presencial — PoE / Cabeamento)",
    desc: "Smart POS na mão dos frentistas perdem conexão com a fila de abastecimentos enquanto o PDV fixo segue normal.",
  },
  {
    id: "sitef_stuck",
    title: "6. Gerenciador TEF / SiTef Travado no Caixa",
    layer: "Camada 2 (Rede Local / Pagamentos)",
    expectedScope: "SEU ESCOPO (Remoto + Aprovação de Reinício SiTefService)",
    desc: "Pinpad preso em 'Aguarde'; sanitizador oculta número de cartão presente no log antes de acionar a IA.",
  },
  {
    id: "pc_ssd_smart_critical",
    title: "7. HD/SSD com Saúde Física SMART Crítica + Pouco Espaço",
    layer: "Camada 2 (Hardware do PC / Servidor)",
    expectedScope: "TI DO POSTO (Presencial — Backup Imediato e Troca Preventiva de SSD)",
    desc: "Get-PhysicalDisk reporta SSD 'Unhealthy' (SMART Critical) com apenas 6,5% de espaço livre antes de corromper o sistema.",
  },
  {
    id: "pc_high_ram",
    title: "8. Saturação de Memória RAM (95%) no Computador PDV",
    layer: "Camada 2 (Hardware / Sistema Operacional)",
    expectedScope: "TI DO POSTO (Otimização / Reinício Programado / Upgrade RAM)",
    desc: "Máquina ligada há mais de 15 dias atinge 95% de memória RAM ocupada, causando congelamento de tela no caixa.",
  },
  {
    id: "pc_network_offline",
    title: "9. Computador / PDV Ficou OFFLINE (Rede OFF)",
    layer: "Camada 2 (Rede Local / Energia da Estação)",
    expectedScope: "TI DO POSTO (Presencial — Cabo RJ45, Switch ou PC Desligado)",
    desc: "Estação de trabalho para de enviar heartbeat e muda automaticamente para REDE OFF no painel /pcs.",
  },
];

export default function SimulatorPage() {
  const router = useRouter();
  const [stations, setStations] = useState<Station[]>([]);
  const [selectedStation, setSelectedStation] = useState<number>(1);
  const [runningScenario, setRunningScenario] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Station[]>("/api/v1/stations").then((list) => {
      setStations(list);
      if (list.length > 0) setSelectedStation(list[0].id);
    });
  }, []);

  const triggerScenario = async (scenarioId: string) => {
    setRunningScenario(scenarioId);
    try {
      await apiFetch("/api/v1/incidents/simulate", {
        method: "POST",
        body: JSON.stringify({ station_id: selectedStation, scenario: scenarioId }),
      });
      router.push("/incidents");
    } finally {
      setRunningScenario(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Radio className="h-6 w-6 text-emerald-400" /> Simulador de Falhas Reais de Postos
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Teste toda a inteligência de triagem dos Agentes de IA (usando o provedor LLM configurado) e o envio de alertas no Telegram sem precisar parar um posto real.
        </p>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex flex-wrap items-center gap-4">
        <label className="text-sm font-medium text-slate-300">Posto Alvo da Simulação:</label>
        <select
          value={selectedStation}
          onChange={(e) => setSelectedStation(Number(e.target.value))}
          className="bg-slate-950 border border-slate-700 rounded-lg px-3.5 py-2 text-sm text-white"
        >
          {stations.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name} ({s.neighborhood} — {s.has_local_it ? "Com TI" : "Sem TI Fixo"})
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {SCENARIOS.map((sc) => (
          <div key={sc.id} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 flex flex-col justify-between gap-4">
            <div>
              <div className="text-[11px] font-semibold text-emerald-400 mb-1">{sc.layer}</div>
              <h2 className="font-bold text-base text-white">{sc.title}</h2>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{sc.desc}</p>
              <div className="mt-3 text-[11px] text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded px-2.5 py-1 inline-block">
                Classificação esperada: <strong>{sc.expectedScope}</strong>
              </div>
            </div>

            <button
              disabled={runningScenario !== null}
              onClick={() => triggerScenario(sc.id)}
              className="w-full py-2.5 rounded-lg bg-rose-600/90 hover:bg-rose-500 text-xs font-bold text-white flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <Flame className="h-4 w-4" />
              {runningScenario === sc.id ? "Executando Triagem com Agentes de IA..." : "Disparar Cenário Agora"}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
