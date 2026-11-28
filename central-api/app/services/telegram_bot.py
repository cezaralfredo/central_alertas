from typing import Optional
import httpx

from app.config import settings
from app.models import ActionApproval, Incident, Station


RESPONSIBLE_LABELS = {
    "REPRESENTANTE": "Representante (Seu Escopo)",
    "TI_POSTO": "TI do Posto (Infraestrutura)",
    "TECNICO_BOMBA": "Assistência Técnica de Bombas/ATG",
    "CONTADOR": "Contabilidade / Fiscal",
    "OPERADORA": "Operadora de Internet / Adquirente",
}


def format_telegram_alert_text(
    station: Station,
    incident: Incident,
    approval: Optional[ActionApproval] = None,
) -> str:
    resp_label = RESPONSIBLE_LABELS.get(incident.responsible_party, incident.responsible_party)
    mode_label = "Remoto" if incident.can_resolve_remotely else "Presencial no Local"
    lines = [
        f"🚨 *ALERTA QOS TEC — {station.name}*",
        f"📍 *{station.neighborhood}, {station.city}-{station.state}* | `{station.erp_system}`",
        "",
        f"• *Incidente:* {incident.title}",
        f"• *Camada:* `{incident.layer}` | *Severidade:* `{incident.severity}`",
        f"• *Responsabilidade:* *{resp_label}* ({mode_label})",
        "",
        f"🔎 *Causa Raiz:* {incident.root_cause}",
        f"🛠 *Ação Recomendada:* {incident.recommended_action}",
    ]
    if approval:
        lines.extend(
            [
                "",
                f"⚡ *Ação Assistida Disponível:* `{approval.command_name}` em `{approval.target_name}`",
                "Use os botões abaixo para autorizar ou rejeitar a execução remota.",
            ]
        )
    elif incident.dispatch_message:
        lines.extend(
            [
                "",
                f"📲 *Mensagem pronta ({incident.dispatch_target_role}):*",
                f"_{incident.dispatch_message}_",
            ]
        )
    return "\n".join(lines)


class TelegramAlertService:
    """Async Telegram notifier with inline Human-in-the-loop approval buttons."""

    def __init__(self) -> None:
        self.bot_token = settings.telegram_bot_token

    @property
    def is_configured(self) -> bool:
        return bool(self.bot_token and settings.allowed_telegram_chats)

    async def send_incident_alert(
        self,
        station: Station,
        incident: Incident,
        approval: Optional[ActionApproval] = None,
    ) -> bool:
        if not self.is_configured:
            return False

        text = format_telegram_alert_text(station, incident, approval)
        reply_markup = None
        if approval:
            reply_markup = {
                "inline_keyboard": [
                    [
                        {"text": "✅ Autorizar Ação", "callback_data": f"approve:{approval.approval_token}"},
                        {"text": "❌ Rejeitar / Ignorar", "callback_data": f"reject:{approval.approval_token}"},
                    ]
                ]
            }

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        sent_any = False
        async with httpx.AsyncClient(timeout=10.0) as client:
            for chat_id in settings.allowed_telegram_chats:
                payload = {
                    "chat_id": chat_id,
                    "text": text,
                    "parse_mode": "Markdown",
                }
                if reply_markup:
                    payload["reply_markup"] = reply_markup
                try:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        sent_any = True
                except Exception:
                    continue
        return sent_any


telegram_service = TelegramAlertService()
