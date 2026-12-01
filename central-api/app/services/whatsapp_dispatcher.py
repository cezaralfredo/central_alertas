import re
from typing import Any, Dict, Optional, Tuple
import httpx
from sqlmodel import Session, select

from app.models import (
    ActionApproval,
    DigitalCertificate,
    Incident,
    Station,
    WhatsAppConfig,
    WhatsAppDispatchLog,
    utcnow,
)
from app.services.telegram_bot import RESPONSIBLE_LABELS


WHATSAPP_GATEWAY_PRESETS: Dict[str, Dict[str, str]] = {
    "EVOLUTION_API": {
        "label": "Evolution API (v1 / v2)",
        "default_url": "http://evolution_api:8080",
        "hint": "POST /message/sendText/{instance} com header apikey.",
    },
    "WAHA": {
        "label": "WAHA (WhatsApp HTTP API)",
        "default_url": "http://waha:3000",
        "hint": "POST /api/sendText com header X-Api-Key e chatId @c.us.",
    },
    "GENERIC_WEBHOOK": {
        "label": "Webhook Externo (n8n / Make / Z-API)",
        "default_url": "https://n8n.seudominio.com.br/webhook/qos-alerta",
        "hint": "Envia payload JSON padronizado {phone, text, instance, approval_url}.",
    },
    "SIMULATED_LOG": {
        "label": "Modo Simulado / Auditoria no Painel",
        "default_url": "local://simulated",
        "hint": "Registra todas as mensagens e links 1-clique na fila auditada sem chamada externa.",
    },
}


def normalize_br_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D+", "", raw_phone or "")
    if not digits:
        return ""
    if len(digits) in (10, 11) and not digits.startswith("55"):
        return f"55{digits}"
    return digits


def get_or_create_whatsapp_config(session: Session) -> WhatsAppConfig:
    cfg = session.exec(select(WhatsAppConfig)).first()
    if not cfg:
        cfg = WhatsAppConfig()
        session.add(cfg)
        session.commit()
        session.refresh(cfg)
    return cfg


def format_whatsapp_incident_text(
    station: Station,
    incident: Incident,
    approval: Optional[ActionApproval] = None,
    approval_url: str = "",
) -> str:
    resp_label = RESPONSIBLE_LABELS.get(incident.responsible_party, incident.responsible_party)
    mode_label = "Remoto" if incident.can_resolve_remotely else "Presencial"
    lines = [
        f"🚨 *NOC QOS TEC — {station.name}*",
        f"📍 {station.neighborhood or station.city} ({station.city}-{station.state}) | _{station.erp_system}_",
        "",
        f"*Incidente:* {incident.title}",
        f"*Camada:* {incident.layer} | *Severidade:* {incident.severity}",
        f"*Escopo:* {resp_label} ({mode_label})",
        "",
        f"🔎 *Causa Raiz:* {incident.root_cause}",
        f"🛠 *Ação Recomendada:* {incident.recommended_action}",
    ]
    if approval and approval_url:
        lines.extend(
            [
                "",
                f"⚡ *Ação Segura Disponível:* `{approval.command_name}` → `{approval.target_name}`",
                f"👉 *Aprovar/Executar em 1 Clique no Celular:*",
                approval_url,
            ]
        )
    elif incident.dispatch_message:
        lines.extend(
            [
                "",
                f"📲 *Orientação ({incident.dispatch_target_role}):*",
                f"_{incident.dispatch_message}_",
            ]
        )
    return "\n".join(lines)


async def send_whatsapp_message(
    session: Session,
    cfg: WhatsAppConfig,
    phone: str,
    text: str,
    recipient_role: str = "REPRESENTANTE",
    station_id: Optional[int] = None,
    incident_id: Optional[int] = None,
    approval_url: str = "",
) -> Tuple[bool, str, WhatsAppDispatchLog]:
    clean_phone = normalize_br_phone(phone)
    if not clean_phone:
        log_row = WhatsAppDispatchLog(
            station_id=station_id,
            incident_id=incident_id,
            recipient_role=recipient_role,
            recipient_phone=phone or "(vazio)",
            provider_used=cfg.provider_type,
            message_preview=text[:700],
            delivery_status="FAILED",
            error_detail="Telefone de destino vazio ou inválido.",
            approval_url=approval_url,
        )
        session.add(log_row)
        session.commit()
        session.refresh(log_row)
        return False, "Telefone de destino inválido", log_row

    provider = (cfg.provider_type or "SIMULATED_LOG").upper()
    base = (cfg.base_url or "").rstrip("/")

    if provider == "SIMULATED_LOG" or not base or base.startswith("local://"):
        log_row = WhatsAppDispatchLog(
            station_id=station_id,
            incident_id=incident_id,
            recipient_role=recipient_role,
            recipient_phone=clean_phone,
            provider_used="SIMULATED_LOG",
            message_preview=text[:700],
            delivery_status="SIMULATED",
            error_detail="",
            approval_url=approval_url,
        )
        session.add(log_row)
        session.commit()
        session.refresh(log_row)
        return True, f"Mensagem registrada em modo simulado para +{clean_phone}.", log_row

    ok = False
    detail_msg = ""
    try:
        async with httpx.AsyncClient(timeout=12.0, verify=False) as client:
            if provider == "EVOLUTION_API":
                inst = cfg.instance_name.strip() or "default"
                url = f"{base}/message/sendText/{inst}"
                headers = {"Content-Type": "application/json"}
                if cfg.api_key:
                    headers["apikey"] = cfg.api_key
                resp = await client.post(url, headers=headers, json={"number": clean_phone, "text": text})
                if resp.status_code == 400:
                    # Fallback for Evolution API v1 schema
                    resp = await client.post(
                        url,
                        headers=headers,
                        json={"number": clean_phone, "textMessage": {"text": text}},
                    )
                ok = 200 <= resp.status_code < 300
                detail_msg = f"HTTP {resp.status_code}" if ok else f"HTTP {resp.status_code}: {resp.text[:180]}"

            elif provider == "WAHA":
                url = f"{base}/api/sendText"
                headers = {"Content-Type": "application/json"}
                if cfg.api_key:
                    headers["X-Api-Key"] = cfg.api_key
                payload = {
                    "session": cfg.instance_name.strip() or "default",
                    "chatId": f"{clean_phone}@c.us",
                    "text": text,
                }
                resp = await client.post(url, headers=headers, json=payload)
                ok = 200 <= resp.status_code < 300
                detail_msg = f"HTTP {resp.status_code}" if ok else f"HTTP {resp.status_code}: {resp.text[:180]}"

            else:
                # GENERIC_WEBHOOK (n8n, Make, Z-API, etc.)
                headers = {"Content-Type": "application/json"}
                if cfg.api_key:
                    headers["Authorization"] = f"Bearer {cfg.api_key}"
                    headers["X-API-Key"] = cfg.api_key
                payload = {
                    "source": "qos-tec-noc",
                    "instance": cfg.instance_name,
                    "phone": clean_phone,
                    "recipient_role": recipient_role,
                    "text": text,
                    "approval_url": approval_url,
                    "station_id": station_id,
                    "incident_id": incident_id,
                }
                resp = await client.post(base, headers=headers, json=payload)
                ok = 200 <= resp.status_code < 300
                detail_msg = f"HTTP {resp.status_code}" if ok else f"HTTP {resp.status_code}: {resp.text[:180]}"
    except Exception as exc:
        ok = False
        detail_msg = f"Erro de conexão: {str(exc)[:180]}"

    log_row = WhatsAppDispatchLog(
        station_id=station_id,
        incident_id=incident_id,
        recipient_role=recipient_role,
        recipient_phone=clean_phone,
        provider_used=provider,
        message_preview=text[:700],
        delivery_status="SENT" if ok else "FAILED",
        error_detail="" if ok else detail_msg,
        approval_url=approval_url,
    )
    session.add(log_row)
    session.commit()
    session.refresh(log_row)
    return ok, detail_msg, log_row


async def notify_incident_via_whatsapp(
    session: Session,
    station: Station,
    incident: Incident,
    approval: Optional[ActionApproval] = None,
) -> None:
    cfg = get_or_create_whatsapp_config(session)
    if not cfg.enabled:
        return

    public_base = (cfg.public_dashboard_url or "https://alerta.anauedesign.com.br").rstrip("/")
    approval_url = (
        f"{public_base}/aprovar/{approval.approval_token}"
        if (approval and cfg.include_approval_link)
        else ""
    )

    if cfg.notify_critical_incidents and cfg.representative_phone.strip():
        alert_text = format_whatsapp_incident_text(
            station=station,
            incident=incident,
            approval=approval,
            approval_url=approval_url,
        )
        await send_whatsapp_message(
            session=session,
            cfg=cfg,
            phone=cfg.representative_phone,
            text=alert_text,
            recipient_role="REPRESENTANTE",
            station_id=station.id,
            incident_id=incident.id,
            approval_url=approval_url,
        )

    if cfg.auto_dispatch_manager and station.manager_phone.strip() and incident.dispatch_message.strip():
        mgr_text = (
            f"Olá {station.manager_name or 'Gestor'}, aqui é a Central Automática *QOS Tec* ({station.name}):\n\n"
            f"{incident.dispatch_message}"
        )
        await send_whatsapp_message(
            session=session,
            cfg=cfg,
            phone=station.manager_phone,
            text=mgr_text,
            recipient_role=incident.dispatch_target_role or "GERENTE_POSTO",
            station_id=station.id,
            incident_id=incident.id,
        )


def format_certificate_whatsapp_alert(station_name: str, cert: DigitalCertificate) -> str:
    exp_str = cert.expiration_date.strftime("%d/%m/%Y")
    return (
        f"⚠️ *Aviso Preventivo QOS Tec — Certificado Digital*\n\n"
        f"Posto: *{station_name}*\n"
        f"CNPJ: `{cert.cnpj}` | Tipo: *{cert.cert_type}*\n"
        f"Vencimento: *{exp_str}* (*{cert.days_remaining} dia(s)* restantes)\n\n"
        f"Providencie a renovação antecipada junto à certificadora/contabilidade para evitar parada total de emissão de NFC-e no caixa."
    )
