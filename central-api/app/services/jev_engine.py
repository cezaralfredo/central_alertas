import asyncio
import random
from typing import Any, Dict, Optional
import httpx
from sqlmodel import Session, select

from app.config import settings
from app.models import (
    JevConfig,
    JevInteractionLog,
    MonitoredSystemApp,
    Station,
    StationSentinelState,
    utcnow,
)
from app.services.rag_knowledge import search_knowledge_articles
from app.services.whatsapp_dispatcher import (
    get_or_create_whatsapp_config,
    normalize_br_phone,
    send_whatsapp_message,
)


def get_or_create_jev_config(session: Session) -> JevConfig:
    cfg = session.exec(select(JevConfig)).first()
    if not cfg:
        cfg = JevConfig(
            typesafe_api_key=settings.typesafe_api_key or "",
        )
        session.add(cfg)
        session.commit()
        session.refresh(cfg)
    return cfg


def _match_station_by_phone_or_text(session: Session, clean_phone: str, text: str) -> Optional[Station]:
    stations = list(session.exec(select(Station)).all())
    tail = clean_phone[-8:] if len(clean_phone) >= 8 else clean_phone
    text_low = text.lower()

    for st in stations:
        mgr_digits = normalize_br_phone(st.manager_phone)
        if tail and mgr_digits.endswith(tail):
            return st

    for st in stations:
        if st.neighborhood and st.neighborhood.lower() in text_low:
            return st
        if st.name.lower() in text_low or st.code.lower() in text_low:
            return st
    return None


def _build_station_live_telemetry_note(session: Session, station: Optional[Station]) -> str:
    if not station or station.id is None:
        return ""
    notes = []
    if not station.internet_online:
        notes.append(f"Link WAN ({station.isp_name}) consta OFFLINE neste momento")

    stopped_apps = session.exec(
        select(MonitoredSystemApp).where(
            MonitoredSystemApp.station_id == station.id,
            MonitoredSystemApp.status != "RUNNING",
        )
    ).all()
    if stopped_apps:
        names = ", ".join(a.app_name for a in stopped_apps)
        notes.append(f"Aplicativo(s) parado(s)/travado(s): {names}")

    sent = session.exec(
        select(StationSentinelState).where(StationSentinelState.station_id == station.id)
    ).first()
    if sent:
        if sent.clock_status != "OK":
            notes.append(f"Relógio Windows com desvio de {sent.clock_drift_seconds:.0f}s contra NTP.br")
        if sent.pinpad_status != "OK":
            notes.append(
                f"Pinpad USB esperado em {sent.pinpad_expected_port}, detectado em {sent.pinpad_detected_port or 'NENHUMA'}"
            )
        if sent.backup_status != "OK":
            notes.append(f"Backup local atrasado ({sent.backup_age_hours:.0f}h)")

    return " | ".join(notes)


async def _call_typesafe_jev_api_if_configured(
    api_key: str,
    state_payload: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    if not api_key:
        return None
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                "https://api.typesafe.ai/v1/systemone",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "jev-latest",
                    "state": state_payload,
                    "questions": {
                        "intent": {
                            "type": "choice",
                            "instructions": "Classify the gas station support message intent.",
                            "criteria": {
                                "SUPORTE_IMEX_PDV": "ERP, POS cashier, MetaPista, Pinpad USB/TEF, Global sync",
                                "FALHA_PISTA_BOMBA": "Physical fuel pump, nozzle, mechanical hardware, ATG gauge",
                                "FISCAL_SEFAZ_CERT": "NFC-e rejection, tax NCM/CFOP, digital certificate A1/A3, clock 704",
                                "INFRA_REDE_INTERNET": "Internet outage, Wi-Fi, router, switch, PC hardware",
                                "HANDOFF_HUMANO": "Explicit request for human agent, commercial complaint, urgent escalation",
                            },
                        },
                        "needs_human": {
                            "type": "noul",
                            "instructions": "Does this require immediate human intervention from the representative?",
                        },
                    },
                },
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        return None
    return None


def _evaluate_system_one_local(
    text: str,
    opt_out_keywords: str,
    telemetry_note: str,
    rag_snippet: str,
    station: Optional[Station],
) -> Dict[str, Any]:
    low = text.lower().strip()
    opt_words = [w.strip().lower() for w in opt_out_keywords.split(",") if w.strip()]

    if any(low == w or f" {w}" in f" {low}" for w in opt_words):
        is_human_req = "humano" in low or "atendente" in low
        return {
            "intent": "HANDOFF_HUMANO" if is_human_req else "OPT_OUT",
            "urgency_score": 85 if is_human_req else 10,
            "confidence": 0.99,
            "responsible_scope": "REPRESENTANTE",
            "handoff_to_human": True,
            "reply": (
                "Entendido! Já transferi seu atendimento diretamente para o representante QOS Tec assumir em instantes."
                if is_human_req
                else "Atendimento automático pausado para este número conforme solicitado."
            ),
        }

    st_label = f" no *{station.name}*" if station else ""
    tel_prefix = f"\n📡 *Diagnóstico em tempo real{st_label}:* {telemetry_note}.\n" if telemetry_note else ""

    if any(k in low for k in ["pinpad", "tef", "cartão", "cartao", "com3", "com6", "pos"]):
        return {
            "intent": "SUPORTE_IMEX_PDV",
            "urgency_score": 78,
            "confidence": 0.95,
            "responsible_scope": "REPRESENTANTE",
            "handoff_to_human": False,
            "reply": (
                f"Olá! Sou o assistente técnico *JEV • QOS Tec*.{tel_prefix}\n"
                "Para falha de Pinpad/TEF no caixa:\n"
                "1️⃣ Verifique se o cabo USB do Pinpad não foi trocado de porta USB (o que muda a porta `COM` no Windows);\n"
                "2️⃣ Confirme se o serviço `SiTefService` está ativo.\n"
                "Nossa central já registrou seu chamado para alinhamento remoto!"
            ),
        }

    if any(k in low for k in ["704", "horário", "horario", "relógio", "relogio", "sefaz", "contingência", "contingencia", "nfc-e", "nfce", "certificado"]):
        is_tax_rule = any(k in low for k in ["ncm", "cfop", "alíquota", "aliquota", "imposto", "cest"])
        return {
            "intent": "FISCAL_SEFAZ_CERT",
            "urgency_score": 82,
            "confidence": 0.94,
            "responsible_scope": "CONTADOR" if is_tax_rule else "REPRESENTANTE",
            "handoff_to_human": is_tax_rule,
            "reply": (
                f"Olá! Analisei sua solicitação fiscal{st_label}.{tel_prefix}\n"
                + (
                    "Como se trata de regra tributária de cadastro (NCM/CFOP/Alíquota), o ajuste deve ser validado junto à *Contabilidade* do posto para não gerar rejeição fiscal."
                    if is_tax_rule
                    else "Em caso de Rejeição 704 (data/hora atrasada) ou contingência SEFAZ-CE, nosso Agente Local pode ressincronizar o relógio com o `NTP.br` remotamente. Já sinalizei nossa equipe!"
                )
            ),
        }

    if any(k in low for k in ["bomba", "bico", "encerrante", "vazamento", "placa", "display apagado", "medidor", "tanque", "veeder"]):
        is_software_pista = any(k in low for k in ["metapista", "concentrador", "comunicação", "comunicacao"])
        return {
            "intent": "FALHA_PISTA_BOMBA",
            "urgency_score": 88,
            "confidence": 0.91,
            "responsible_scope": "REPRESENTANTE" if is_software_pista else "TECNICO_BOMBA",
            "handoff_to_human": True,
            "reply": (
                f"Olá! Recebemos o alerta de pista{st_label}.{tel_prefix}\n"
                + (
                    "Estamos verificando a comunicação do *MetaPista / Concentrador* remotamente e o representante já foi notificado."
                    if is_software_pista
                    else "Atenção: falha física/mecânica de bico, display ou bloco medidor na ilha exige *Assistência Técnica Credenciada de Bombas* (lacre INMETRO). Também notifiquei o representante QOS Tec!"
                )
            ),
        }

    if any(k in low for k in ["internet", "sem rede", "wi-fi", "wifi", "roteador", "brisanet", "vivo", "claro"]):
        return {
            "intent": "INFRA_REDE_INTERNET",
            "urgency_score": 72,
            "confidence": 0.93,
            "responsible_scope": "OPERADORA",
            "handoff_to_human": False,
            "reply": (
                f"Olá! Verificamos o status de conectividade{st_label}.{tel_prefix}\n"
                "Enquanto a operadora restabelece o link fibra (ou o 4G backup assume), o PDV segue emitindo em *Contingência Offline* (prazo de 24h na SEFAZ-CE para transmissão automática dos XMLs)."
            ),
        }

    # General support / RAG fallback
    base_tip = rag_snippet or "Nossa equipe técnica QOS Tec recebeu sua mensagem e já está verificando os serviços do posto."
    return {
        "intent": "SUPORTE_IMEX_PDV",
        "urgency_score": 60,
        "confidence": 0.86,
        "responsible_scope": "REPRESENTANTE",
        "handoff_to_human": True,
        "reply": f"Olá! Aqui é o *Assistente JEV • QOS Tec*.{tel_prefix}\n{base_tip}\n\nUm especialista já foi acionado para acompanhar seu atendimento.",
    }


async def process_inbound_whatsapp_with_jev(
    session: Session,
    sender_phone: str,
    sender_name: str,
    message_text: str,
    is_group: bool = False,
    from_me: bool = False,
    is_simulation: bool = False,
) -> Optional[JevInteractionLog]:
    if from_me or not (message_text or "").strip():
        return None

    jev_cfg = get_or_create_jev_config(session)
    if not jev_cfg.enabled or jev_cfg.mode == "DISABLED":
        return None

    if is_group and jev_cfg.ignore_groups:
        return None

    clean_phone = normalize_br_phone(sender_phone)
    station = _match_station_by_phone_or_text(session, clean_phone, message_text)
    telemetry_note = _build_station_live_telemetry_note(session, station)

    rag_hits = search_knowledge_articles(query=message_text, session=session, top_k=1)
    rag_snippet = ""
    if rag_hits:
        first_steps = rag_hits[0].solution_steps.strip().splitlines()[:2]
        rag_snippet = " ".join(first_steps)

    decision = _evaluate_system_one_local(
        text=message_text,
        opt_out_keywords=jev_cfg.opt_out_keywords,
        telemetry_note=telemetry_note,
        rag_snippet=rag_snippet,
        station=station,
    )
    engine_used = "JEV_HYBRID_LOCAL"

    api_key = (jev_cfg.typesafe_api_key or settings.typesafe_api_key or "").strip()
    if jev_cfg.engine_provider == "TYPESAFE_JEV_API" and api_key:
        ext = await _call_typesafe_jev_api_if_configured(
            api_key=api_key,
            state_payload={
                "message": message_text,
                "station": station.name if station else "Unknown",
                "telemetry": telemetry_note,
            },
        )
        if ext:
            engine_used = "TYPESAFE_JEV_CLOUD"
            choices = ext.get("choices") or {}
            nouls = ext.get("nouls") or {}
            if "intent" in choices and isinstance(choices["intent"], dict):
                decision["intent"] = choices["intent"].get("choice", decision["intent"])
            if "needs_human" in nouls and isinstance(nouls["needs_human"], dict):
                prob = float(nouls["needs_human"].get("probability", 0.5))
                decision["handoff_to_human"] = prob >= 0.65

    if jev_cfg.auto_handoff_on_critical and decision["urgency_score"] >= 85:
        decision["handoff_to_human"] = True

    auto_replied = False
    row_status = "HANDOFF_PENDING" if decision["handoff_to_human"] else "SUGGESTED"

    wa_cfg = get_or_create_whatsapp_config(session)

    if jev_cfg.mode == "AUTOPILOT" and decision["intent"] != "OPT_OUT" and not decision["handoff_to_human"]:
        if jev_cfg.anti_ban_jitter and not is_simulation:
            await asyncio.sleep(random.uniform(1.1, 2.4))
        ok, _, _ = await send_whatsapp_message(
            session=session,
            cfg=wa_cfg,
            phone=clean_phone,
            text=decision["reply"],
            recipient_role="JEV_AUTOPILOT",
            station_id=station.id if station else None,
        )
        if ok:
            auto_replied = True
            row_status = "AUTO_REPLIED"

    # Notify representative on critical human handoff
    if decision["handoff_to_human"] and decision["intent"] != "OPT_OUT" and wa_cfg.representative_phone:
        handoff_alert = (
            f"🔔 *Handoff Humano JEV — {station.name if station else sender_name or clean_phone}*\n"
            f"Remetente: `+{clean_phone}` ({sender_name or 'Contato'})\n"
            f"Intenção: `{decision['intent']}` | Urgência: *{decision['urgency_score']}/100*\n\n"
            f"💬 *Mensagem recebida:* _{message_text[:280]}_"
        )
        await send_whatsapp_message(
            session=session,
            cfg=wa_cfg,
            phone=wa_cfg.representative_phone,
            text=handoff_alert,
            recipient_role="REPRESENTANTE_HANDOFF",
            station_id=station.id if station else None,
        )

    log_entry = JevInteractionLog(
        station_id=station.id if station else None,
        sender_phone=clean_phone,
        sender_name=sender_name or (station.manager_name if station else "Contato WhatsApp"),
        inbound_text=message_text[:700],
        detected_intent=decision["intent"],
        urgency_score=int(decision["urgency_score"]),
        confidence=float(decision["confidence"]),
        responsible_scope=decision["responsible_scope"],
        handoff_to_human=bool(decision["handoff_to_human"]),
        suggested_reply=decision["reply"],
        auto_replied=auto_replied,
        engine_used=engine_used,
        status=row_status,
        created_at=utcnow(),
    )
    session.add(log_entry)
    session.commit()
    session.refresh(log_entry)
    return log_entry
