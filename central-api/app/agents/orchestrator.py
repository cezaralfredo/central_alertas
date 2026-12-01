import json
from typing import Any, Dict, List, Optional
from sqlmodel import Session

from app.llm.router import llm_router
from app.models import AssetHeartbeatItem, Station
from app.security.sanitizer import sanitize_lgpd_text
from app.services.rag_knowledge import search_knowledge_articles


ALLOWED_SAFE_COMMANDS = {
    "restart_allowed_service",
    "clear_print_spooler",
    "run_three_layer_diagnostics",
    "restart_system_application",
    "unlock_remote_access_daemon",
    "sync_windows_clock",
}

SYSTEM_PROMPT_NOC = """Você é o Orquestrador de Agentes de IA da QOS Tec em Fortaleza - CE, especialista em automação de postos de combustíveis (ecossistema IMEX / Xpert / MetaPosto, concentradores Companytec / Horustech, consoles Veeder-Root ATG, TEF/SiTef e NFC-e SEFAZ-CE).

Sua missão é aplicar rigorosamente a REGRA DOS 3 TESTES:
1. Camada PISTA: Concentrador de bombas, bicos, leitores RFID e console ATG Veeder-Root.
2. Camada REDE_LOCAL: LAN, IPs fixos, Wi-Fi da pista (Smart POS), Serviços Windows (Integrador DLL, SiTef, Spooler), cabos USB/seriais.
3. Camada NUVEM_FISCAL: Link de internet, Webservice SEFAZ-CE, Certificado Digital A1, Sincronizador IMEX WEB e APIs de fidelidade.

Classifique SEMPRE o responsável principal em exatamente um destes valores:
- REPRESENTANTE (funcionalidade do sistema, serviços integradores, parâmetros fiscais técnicos, sincronizador)
- TI_POSTO (rede local, switch, DHCP/IP, Wi-Fi da pista, Windows, cabos, nobreak/energia, portas USB)
- TECNICO_BOMBA (hardware de bomba lacrada INMETRO, cabo RS-485/Current Loop rompido na pista, sondas físicas de tanque)
- CONTADOR (regras tributárias NCM, CEST, CFOP, alíquotas monofásicas ICMS na SEFAZ-CE)
- OPERADORA (queda de fibra/link WAN ou instabilidade externa de adquirente)

REGRA DE SEGURANÇA ESTRITA:
- Nunca sugira alterar banco de dados do ERP, preços de bombas ou liberar bicos remotamente.
- Só preencha safe_remote_command com "restart_allowed_service" ou "clear_print_spooler" se o ativo afetado estiver explicitamente marcado com is_whitelisted_action=true. Caso contrário, retorne null.

Responda ESTRITAMENTE em JSON válido com as chaves:
{
  "title": "string curta",
  "layer": "PISTA | REDE_LOCAL | NUVEM_FISCAL",
  "severity": "LOW | MEDIUM | HIGH | CRITICAL",
  "responsible_party": "REPRESENTANTE | TI_POSTO | TECNICO_BOMBA | CONTADOR | OPERADORA",
  "can_resolve_remotely": boolean,
  "requires_onsite": boolean,
  "root_cause": "explicação técnica clara",
  "recommended_action": "passo a passo objetivo",
  "safe_remote_command": "restart_allowed_service | clear_print_spooler | null",
  "safe_remote_target": "nome do serviço ou null",
  "dispatch_target_role": "GERENTE_POSTO | TI_POSTO | TECNICO_BOMBA | CONTADOR",
  "dispatch_message": "mensagem pronta e educada para enviar no WhatsApp do responsável"
}"""


def _deterministic_specialist_triage(
    station: Station,
    assets: List[AssetHeartbeatItem],
    symptom_hint: str,
    sanitized_logs: str,
    cert_days_remaining: int,
    contingency_pending_nfce: int,
) -> Dict[str, Any]:
    """Domain-accurate specialist rule engine (Regra dos 3 Testes) used as baseline and instant fallback."""
    critical_assets = [a for a in assets if a.status in ("CRITICAL", "WARNING")]
    by_type = {a.asset_type: a for a in critical_assets}
    lower_logs = (sanitized_logs + " " + symptom_hint).lower()

    # 1. Total internet outage check
    if "INTERNET" in by_type and by_type["INTERNET"].status == "CRITICAL":
        return {
            "title": "Queda do Link de Internet (Posto em Contingência Offline)",
            "layer": "NUVEM_FISCAL",
            "severity": "HIGH",
            "responsible_party": "OPERADORA",
            "can_resolve_remotely": False,
            "requires_onsite": True,
            "root_cause": (
                "O servidor local perdeu conectividade WAN com a internet pública. O PDV deve operar em contingência "
                "offline até o restabelecimento do link para subida das NFC-e pendentes."
            ),
            "recommended_action": (
                "Orientar o gerente a verificar modem/ONT da operadora ou ativar link 4G/backup. Após retorno, "
                "validar subida automática da fila no Sincronizador."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'Gerente'}, detectamos queda de internet no {station.name}. "
                "O caixa segue operando em contingência, mas recomendamos reiniciar o modem da operadora ou acionar o suporte do link."
            ),
        }

    # 2. Concentrator unreachable on LAN
    if "CONCENTRADOR" in by_type and by_type["CONCENTRADOR"].status == "CRITICAL":
        conc = by_type["CONCENTRADOR"]
        return {
            "title": f"Concentrador de Pista Sem Comunicação ({conc.target})",
            "layer": "PISTA",
            "severity": "CRITICAL",
            "responsible_party": "TI_POSTO",
            "can_resolve_remotely": False,
            "requires_onsite": True,
            "root_cause": (
                f"Teste 1 falhou: o concentrador ({conc.name} em {conc.target}) não responde a ping/socket TCP na rede local. "
                "Causas prováveis: concentrador sem energia, switch travado, mudança de IP por DHCP ou conector RJ45 oxidado pela maresia."
            ),
            "recommended_action": (
                "Verificar no local se o concentrador está ligado no nobreak e se o cabo de rede/switch exibe link ativo. "
                "Confirmar reserva de IP fixo no roteador."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "TI_POSTO" if station.has_local_it else "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'equipe'}, nosso monitoramento detectou que o Concentrador de Bombas ({conc.target}) "
                f"no {station.name} perdeu conexão física na rede local. Por favor, verifiquem a energia/nobreak do concentrador e o cabo de rede no switch."
            ),
        }

    # 3. Windows service stopped (Integrador, SiTef, CloudSync, Spooler)
    stopped_services = [a for a in critical_assets if a.asset_type == "SERVICO_WINDOWS"]
    if stopped_services:
        svc = stopped_services[0]
        can_restart = svc.is_whitelisted_action
        is_spooler = svc.target.lower() == "spooler"
        cmd = ("clear_print_spooler" if is_spooler else "restart_allowed_service") if can_restart else None
        return {
            "title": f"Serviço Crítico Parado: {svc.name}",
            "layer": svc.layer,
            "severity": "CRITICAL" if "integrador" in svc.target.lower() or "sitef" in svc.target.lower() else "HIGH",
            "responsible_party": "REPRESENTANTE",
            "can_resolve_remotely": True,
            "requires_onsite": False,
            "root_cause": (
                f"Concentrador e rede local respondem normalmente, porém o serviço Windows '{svc.target}' ({svc.name}) "
                "encontra-se parado/travado no servidor do posto."
            ),
            "recommended_action": (
                f"Autorizar o reinício remoto seguro do serviço '{svc.target}' e validar retorno imediato da comunicação no PDV."
            ),
            "safe_remote_command": cmd,
            "safe_remote_target": svc.target if can_restart else None,
            "dispatch_target_role": "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'Gerente'}, identificamos instabilidade no serviço '{svc.name}' do {station.name} "
                "e já estamos atuando remotamente para restabelecer em instantes."
            ),
        }

    # 4. SEFAZ-CE fiscal rejection in logs
    if "rejeição" in lower_logs or "rejeicao" in lower_logs or "ncm" in lower_logs or "cfop" in lower_logs or "monofas" in lower_logs:
        is_tax_rule = any(k in lower_logs for k in ("ncm", "cfop", "cest", "aliquota", "monofas", "cst", "778", "382"))
        if is_tax_rule:
            return {
                "title": "Rejeição Fiscal NFC-e na SEFAZ-CE (Cadastro Tributário)",
                "layer": "NUVEM_FISCAL",
                "severity": "HIGH",
                "responsible_party": "CONTADOR",
                "can_resolve_remotely": True,
                "requires_onsite": False,
                "root_cause": (
                    "A SEFAZ-CE rejeitou a emissão de NFC-e por divergência de parâmetro fiscal no cadastro do produto "
                    "(NCM/CFOP/CST ou tributação monofásica de combustíveis)."
                ),
                "recommended_action": (
                    "Encaminhar o código de rejeição ao contador do posto para validação do CST/CFOP/NCM correto e atualizar o cadastro na retaguarda IMEX WEB."
                ),
                "safe_remote_command": None,
                "safe_remote_target": None,
                "dispatch_target_role": "CONTADOR",
                "dispatch_message": (
                    f"Olá! O sistema fiscal do {station.name} registrou rejeição na SEFAZ-CE relacionada à parametrização tributária "
                    "de item comercializado. Segue trecho técnico para validação contábil do NCM/CFOP/CST correto."
                ),
            }

    # 5. Digital Certificate A1 expiring soon or expired
    if cert_days_remaining <= 15:
        expired = cert_days_remaining <= 0
        return {
            "title": "Certificado Digital A1 Vencido!" if expired else f"Alerta Preventivo: Certificado A1 vence em {cert_days_remaining} dias",
            "layer": "NUVEM_FISCAL",
            "severity": "CRITICAL" if expired else "MEDIUM",
            "responsible_party": "REPRESENTANTE",
            "can_resolve_remotely": True,
            "requires_onsite": False,
            "root_cause": (
                f"O Certificado Digital A1 instalado no servidor do {station.name} possui {cert_days_remaining} dia(s) de validade restante."
            ),
            "recommended_action": (
                "Solicitar o novo arquivo .PFX e senha à administração/contabilidade do posto e importar remotamente no emissor fiscal antes do bloqueio de NFC-e."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'Gerente'}, aviso preventivo da QOS Tec: o Certificado Digital A1 do {station.name} "
                f"{'venceu' if expired else f'vence em {cert_days_remaining} dias'}. Assim que emitirem o novo arquivo .PFX, nos envie para atualizarmos remotamente sem parar o caixa."
            ),
        }

    # 6. Forecourt Wi-Fi / Access Point down (affecting Smart POS)
    if "ACCESS_POINT" in by_type:
        ap = by_type["ACCESS_POINT"]
        return {
            "title": f"Queda do Wi-Fi na Pista ({ap.name})",
            "layer": "REDE_LOCAL",
            "severity": "MEDIUM",
            "responsible_party": "TI_POSTO",
            "can_resolve_remotely": False,
            "requires_onsite": True,
            "root_cause": (
                f"O Access Point '{ap.name}' ({ap.target}) parou de responder na LAN, deixando os terminais Smart POS na pista sem conexão Wi-Fi."
            ),
            "recommended_action": (
                "Verificar fonte injetora PoE e cabo de rede do Access Point na cobertura da pista. Enquanto isso, operar via 4G nos Smart POS ou fechar no PDV fixo."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "TI_POSTO" if station.has_local_it else "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'equipe'}, o ponto de Wi-Fi da pista ({ap.name}) no {station.name} ficou offline. "
                "Por favor, verifiquem a fonte PoE/cabo de rede para normalizar os Smart POS na ilha."
            ),
        }

    # 7. ATG / Veeder-Root tank gauge warning/offline
    if "ATG" in by_type:
        atg = by_type["ATG"]
        return {
            "title": f"Falha/Alerta no Console de Medição de Tanques ({atg.name})",
            "layer": "PISTA",
            "severity": "HIGH",
            "responsible_party": "TECNICO_BOMBA",
            "can_resolve_remotely": False,
            "requires_onsite": True,
            "root_cause": (
                f"Console ATG ({atg.target}) reportou falha de comunicação ou alerta físico de sonda/tanque ({atg.details or 'sem leitura atualizada'})."
            ),
            "recommended_action": (
                "Checar painel físico do console Veeder-Root no posto; se exibir alarme de sonda ou sensor intersticial, acionar manutenção especializada de tanques."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "TECNICO_BOMBA",
            "dispatch_message": (
                f"Olá {station.manager_name or 'Gerente'}, identificamos alerta no Console de Medição de Tanques ({atg.name}) do {station.name}. "
                "Recomendamos verificar o visor do equipamento no local e, havendo alarme físico de sonda, acionar a assistência técnica de tanques."
            ),
        }

    # 8. PC Hardware & Network Health (SSD SMART / Free Disk / RAM / PC Offline)
    if "smart" in lower_logs or "ssd" in lower_logs or "disco crítico" in lower_logs or "espaço livre" in lower_logs:
        return {
            "title": "Risco Crítico em HD/SSD do Computador (Saúde SMART / Espaço Livre)",
            "layer": "REDE_LOCAL",
            "severity": "CRITICAL",
            "responsible_party": "TI_POSTO",
            "can_resolve_remotely": False,
            "requires_onsite": True,
            "root_cause": (
                "O monitoramento de hardware detectou degradação física SMART no HD/SSD ou esgotamento crítico de espaço em disco (< 10% livre), "
                "com risco iminente de corromper arquivos ou travar a emissão de XML de NFC-e."
            ),
            "recommended_action": (
                "Realizar backup imediato e acionar o TI do posto para substituição preventiva do SSD e limpeza de arquivos temporários do Windows."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "TI_POSTO" if station.has_local_it else "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'equipe'}, nosso alerta preditivo detectou falha de saúde SMART / disco cheio em computador do {station.name}. "
                "Recomendamos acionar o técnico de informática com urgência para troca preventiva do SSD antes que o caixa pare."
            ),
        }

    if "memória ram" in lower_logs or "memoria ram" in lower_logs or "ram saturada" in lower_logs:
        return {
            "title": "Saturação de Memória RAM em Estação / PDV (> 90%)",
            "layer": "REDE_LOCAL",
            "severity": "HIGH",
            "responsible_party": "TI_POSTO",
            "can_resolve_remotely": True,
            "requires_onsite": False,
            "root_cause": (
                "Uso excessivo de memória RAM (> 90%) na máquina do posto, causando lentidão no PDV, travamentos de tela e demora no TEF."
            ),
            "recommended_action": (
                "Orientar o TI do posto a fechar processos desnecessários do Windows, agendar reinicialização fora do pico e avaliar upgrade de memória RAM."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "TI_POSTO" if station.has_local_it else "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'equipe'}, detectamos consumo elevado de memória RAM (> 90%) em um computador do {station.name}, "
                "o que pode causar lentidão no atendimento. Recomendamos reinício programado da máquina na troca de turno e revisão pelo TI."
            ),
        }

    if "pc offline" in lower_logs or "computador offline" in lower_logs or "estação sem rede" in lower_logs:
        return {
            "title": "Computador / PDV Offline na Rede Local",
            "layer": "REDE_LOCAL",
            "severity": "HIGH",
            "responsible_party": "TI_POSTO",
            "can_resolve_remotely": False,
            "requires_onsite": True,
            "root_cause": (
                "O computador parou de enviar sinais de vida (heartbeat) e perdeu conexão com a rede local/internet. "
                "Causas prováveis: PC desligado, cabo de rede desconectado/oxidado ou queda de nobreak na estação."
            ),
            "recommended_action": (
                "Confirmar no local se o computador está ligado, se o LED da placa de rede/switch está aceso e se há acesso à rede local."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "TI_POSTO" if station.has_local_it else "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'equipe'}, identificamos que um dos computadores do {station.name} ficou OFFLINE na rede. "
                "Por favor, verifiquem se a máquina está ligada e se o cabo de rede está bem conectado."
            ),
        }

    if "gerenciador pdv" in lower_logs or "metapista" in lower_logs or "global.exe" in lower_logs or "aplicativo parado" in lower_logs:
        target_app = (
            "METAPISTA"
            if "metapista" in lower_logs
            else ("GLOBAL" if "global" in lower_logs else "GERENCIADOR_PDV")
        )
        return {
            "title": f"Aplicativo Crítico Fechado/Travado ({target_app})",
            "layer": "REDE_LOCAL",
            "severity": "CRITICAL",
            "responsible_party": "REPRESENTANTE",
            "can_resolve_remotely": True,
            "requires_onsite": False,
            "root_cause": (
                f"O executável do módulo {target_app} encerrou ou congelou ('Não está respondendo') na sessão do Windows do posto, "
                "interrompendo a comunicação operacional."
            ),
            "recommended_action": (
                f"Autorizar a reabertura remota assistida do aplicativo '{target_app}' via MCP e confirmar retorno imediato."
            ),
            "safe_remote_command": "restart_system_application",
            "safe_remote_target": target_app,
            "dispatch_target_role": "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'Gerente'}, detectamos que o módulo {target_app} fechou/travou no {station.name} "
                "e já estamos reabrindo remotamente para normalizar a operação."
            ),
        }

    if "backup atrasado" in lower_logs or "backup crítico" in lower_logs or "sem backup" in lower_logs:
        return {
            "title": "Rotina de Backup Local do Banco Atrasada (> 24h) ou Inválida",
            "layer": "REDE_LOCAL",
            "severity": "HIGH",
            "responsible_party": "REPRESENTANTE",
            "can_resolve_remotely": True,
            "requires_onsite": False,
            "root_cause": (
                "O Sentinela detectou que a pasta local de backups do posto não recebeu um arquivo íntegro (.gbk/.bak/.zip) "
                "dentro da janela segura de 24 horas."
            ),
            "recommended_action": (
                "Acessar remotamente o servidor, verificar o agendador de backup local e validar sincronismo com o IMEX WEB."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'Gerente'}, identificamos atraso preventivo na rotina de backup local do {station.name} "
                "e já estamos regularizando remotamente."
            ),
        }

    if "desvio de relógio" in lower_logs or "ntp" in lower_logs or "horário atrasado" in lower_logs:
        return {
            "title": "Desvio Crítico de Relógio no Caixa (Risco de Rejeição NFC-e SEFAZ-CE)",
            "layer": "NUVEM_FISCAL",
            "severity": "CRITICAL",
            "responsible_party": "REPRESENTANTE",
            "can_resolve_remotely": True,
            "requires_onsite": False,
            "root_cause": (
                "O relógio do Windows divergiu em mais de 4 minutos da Hora Oficial de Brasília (NTP.br). "
                "Acima de 5 minutos, a SEFAZ-CE rejeita 100% das emissões de NFC-e (possível bateria CMOS fraca na placa-mãe)."
            ),
            "recommended_action": (
                "Autorizar a ressincronização imediata do relógio via comando 'sync_windows_clock' (w32tm /resync) e orientar o TI do posto a revisar a bateria CMOS."
            ),
            "safe_remote_command": "sync_windows_clock",
            "safe_remote_target": "w32tm",
            "dispatch_target_role": "TI_POSTO" if station.has_local_it else "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'equipe'}, o relógio do servidor/caixa no {station.name} atrasou e já ajustamos remotamente "
                "para evitar rejeição de notas na SEFAZ-CE. Recomendamos pedir ao técnico de informática para trocar a bateria CR2032 da placa-mãe."
            ),
        }

    if "pinpad" in lower_logs and ("mudou de porta" in lower_logs or "port_changed" in lower_logs or "desconectado" in lower_logs):
        disconnected = "desconectado" in lower_logs or "disconnected" in lower_logs
        return {
            "title": "Pinpad USB Desconectado no Caixa" if disconnected else "Pinpad USB Mudou de Porta COM no Windows",
            "layer": "REDE_LOCAL",
            "severity": "HIGH",
            "responsible_party": "TI_POSTO" if disconnected else "REPRESENTANTE",
            "can_resolve_remotely": not disconnected,
            "requires_onsite": disconnected,
            "root_cause": (
                "O cabo USB do Pinpad sofreu desconexão física no caixa."
                if disconnected
                else "O Windows reatribuiu o Pinpad para outra porta COM (ex: após reconectar USB), divergindo do parâmetro configurado no SiTef/TEF."
            ),
            "recommended_action": (
                "Solicitar ao operador/gerente reconectar firmemente o cabo USB do Pinpad na porta traseira do PC."
                if disconnected
                else "Reapontar remotamente a nova porta COM detectada na configuração do SiTef/PDV ou atualizar o Sentinela."
            ),
            "safe_remote_command": None,
            "safe_remote_target": None,
            "dispatch_target_role": "GERENTE_POSTO",
            "dispatch_message": (
                f"Olá {station.manager_name or 'Gerente'}, o Pinpad de cartões do {station.name} aparece desconectado da porta USB do caixa. "
                "Podem verificar se o cabo USB dele esbarrou ou soltou atrás do computador?"
            ),
        }

    # Default fallback
    return {
        "title": symptom_hint or "Anomalia Operacional Detectada",
        "layer": "REDE_LOCAL",
        "severity": "MEDIUM",
        "responsible_party": "REPRESENTANTE",
        "can_resolve_remotely": True,
        "requires_onsite": False,
        "root_cause": f"Evento reportado pela telemetria do posto ({contingency_pending_nfce} NFC-e pendentes em contingência).",
        "recommended_action": "Executar diagnóstico remoto das 3 camadas e insionar logs recentes do servidor.",
        "safe_remote_command": None,
        "safe_remote_target": None,
        "dispatch_target_role": "GERENTE_POSTO",
        "dispatch_message": f"Olá {station.manager_name or 'Gerente'}, estamos analisando preventivamente um alerta técnico no {station.name}.",
    }


async def analyze_station_anomaly(
    station: Station,
    assets: List[AssetHeartbeatItem],
    symptom_hint: str = "",
    raw_log_excerpt: str = "",
    cert_days_remaining: int = 90,
    contingency_pending_nfce: int = 0,
    session: Optional[Session] = None,
) -> Dict[str, Any]:
    """Run LGPD sanitization, deterministic baseline triage, and optional Multi-LLM enrichment with strict safety guardrails."""
    sanitized_logs = sanitize_lgpd_text(raw_log_excerpt)
    baseline = _deterministic_specialist_triage(
        station=station,
        assets=assets,
        symptom_hint=symptom_hint,
        sanitized_logs=sanitized_logs,
        cert_days_remaining=cert_days_remaining,
        contingency_pending_nfce=contingency_pending_nfce,
    )

    whitelisted_targets = {a.target for a in assets if a.is_whitelisted_action}
    rag_snippets = []
    if session is not None:
        kb_hits = search_knowledge_articles(f"{symptom_hint} {sanitized_logs}", session=session, top_k=2)
        rag_snippets = [
            {"title": k.title, "scope_owner": k.scope_owner, "solution_steps": k.solution_steps}
            for k in kb_hits
        ]

    user_context = {
        "station": {
            "code": station.code,
            "name": station.name,
            "city": f"{station.city}-{station.state}",
            "erp": station.erp_system,
            "has_local_it": station.has_local_it,
            "manager_name": station.manager_name,
            "cert_days_remaining": cert_days_remaining,
            "contingency_pending_nfce": contingency_pending_nfce,
        },
        "symptom_hint": symptom_hint,
        "assets": [a.model_dump() for a in assets],
        "sanitized_logs": sanitized_logs,
        "knowledge_base_references": rag_snippets,
        "baseline_suggestion": baseline,
    }

    llm_result, provider_used = await llm_router.complete_json(
        system_prompt=SYSTEM_PROMPT_NOC,
        user_prompt=json.dumps(user_context, ensure_ascii=False),
        session=session,
    )

    final = dict(baseline)
    if llm_result and isinstance(llm_result, dict):
        for key in (
            "title",
            "layer",
            "severity",
            "responsible_party",
            "can_resolve_remotely",
            "requires_onsite",
            "root_cause",
            "recommended_action",
            "safe_remote_command",
            "safe_remote_target",
            "dispatch_target_role",
            "dispatch_message",
        ):
            if key in llm_result and llm_result[key] is not None:
                final[key] = llm_result[key]

    # Enforce strict whitelist safety guardrail regardless of what the LLM outputs
    cmd = final.get("safe_remote_command")
    target = final.get("safe_remote_target")
    if cmd not in ALLOWED_SAFE_COMMANDS:
        final["safe_remote_command"] = None
        final["safe_remote_target"] = None
    elif cmd == "restart_allowed_service" and target not in whitelisted_targets:
        final["safe_remote_command"] = None
        final["safe_remote_target"] = None

    final["sanitized_log_excerpt"] = sanitized_logs
    final["llm_provider_used"] = provider_used
    return final
