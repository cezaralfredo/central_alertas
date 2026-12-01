import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List
from sqlmodel import Session, select

from app.agents.orchestrator import analyze_station_anomaly
from app.config import settings
from app.database import engine
from app.models import (
    AssetHeartbeatItem,
    Incident,
    InternetOutage,
    Station,
    StationComputer,
    utcnow,
)
from app.services.telegram_bot import telegram_service


last_watchdog_run: datetime | None = None
watchdog_detections_count: int = 0


async def evaluate_silent_stations(session: Session, timeout_sec: int | None = None) -> List[Dict[str, Any]]:
    """Detect active stations ('agent_linked == True') that stopped sending heartbeats beyond threshold."""
    global last_watchdog_run, watchdog_detections_count
    now = utcnow()
    last_watchdog_run = now
    limit = timeout_sec if timeout_sec is not None else settings.watchdog_timeout_seconds

    stations = list(
        session.exec(select(Station).where(Station.agent_linked == True)).all()  # noqa: E712
    )
    triggered: List[Dict[str, Any]] = []

    for st in stations:
        if not st.last_heartbeat or st.id is None:
            continue
        hb_naive = st.last_heartbeat.replace(tzinfo=None)
        now_naive = now.replace(tzinfo=None)
        silence_seconds = (now_naive - hb_naive).total_seconds()

        if silence_seconds > limit and st.internet_online:
            st.internet_online = False
            st.nuvem_status = "CRITICAL"
            st.rede_status = "CRITICAL"
            st.overall_status = "CRITICAL"
            session.add(st)

            # Mark station computers offline
            for pc in session.exec(select(StationComputer).where(StationComputer.station_id == st.id)).all():
                pc.is_online = False
                pc.nic_speed_mbps = 0
                pc.overall_health = "OFFLINE"
                pc.updated_at = now
                session.add(pc)

            # Open InternetOutage log
            session.add(
                InternetOutage(
                    station_id=st.id,
                    isp_name=st.isp_name,
                    used_backup_link=st.has_backup_link,
                    started_at=now,
                    status="ONGOING",
                    contingency_nfce_count=st.contingency_pending_nfce,
                    notes=f"Watchdog de Silêncio: sem heartbeat há {int(silence_seconds)}s (queda geral de energia ou modem).",
                )
            )
            session.commit()

            symptom = (
                f"Watchdog de Silêncio: {st.name} parou de enviar sinais há {int(silence_seconds // 60)} min "
                "(possível falta de energia geral ou perda total de link WAN)."
            )
            inet_asset = AssetHeartbeatItem(
                name=f"Heartbeat / Link WAN ({st.isp_name})",
                asset_type="INTERNET",
                layer="NUVEM_FISCAL",
                target="watchdog://heartbeat",
                status="CRITICAL",
                details=f"Silêncio de {int(silence_seconds)}s",
            )
            diag = await analyze_station_anomaly(
                station=st,
                assets=[inet_asset],
                symptom_hint=symptom,
                raw_log_excerpt=f"[WATCHDOG] Último pacote recebido há {int(silence_seconds)} segundos.",
                cert_days_remaining=st.cert_days_remaining,
                session=session,
            )

            inc = Incident(
                station_id=st.id,
                title=f"Silêncio Total no Posto ({int(silence_seconds // 60)} min sem comunicação)",
                symptom=symptom,
                layer="NUVEM_FISCAL",
                severity="CRITICAL",
                responsible_party=diag["responsible_party"],
                can_resolve_remotely=False,
                requires_onsite=True,
                root_cause=(
                    f"O servidor do {st.name} interrompeu completamente os heartbeats por {int(silence_seconds)}s. "
                    "Indica queda geral de energia elétrica/nobreak desarmado ou perda total do modem de internet."
                ),
                recommended_action=(
                    "Ligar para o gerente do posto imediatamente para confirmar se houve queda de energia da concessionária (Enel) "
                    "ou se apenas o modem de internet travou."
                ),
                dispatch_target_role="GERENTE_POSTO",
                dispatch_message=(
                    f"Olá {st.manager_name or 'Gerente'}, nosso Watchdog 24h detectou perda total de sinal do {st.name} agora. "
                    "Consegue confirmar se faltou energia elétrica no posto ou se apenas a internet caiu?"
                ),
                sanitized_log_excerpt=diag.get("sanitized_log_excerpt", ""),
                llm_provider_used=diag.get("llm_provider_used", "rule_based"),
                status="ESCALATED",
            )
            session.add(inc)
            session.commit()
            session.refresh(inc)
            await telegram_service.send_incident_alert(st, inc, None)

            watchdog_detections_count += 1
            triggered.append({"station_code": st.code, "incident_id": inc.id, "silence_seconds": round(silence_seconds, 1)})

    return triggered


def get_watchdog_status() -> Dict[str, Any]:
    return {
        "enabled": True,
        "timeout_seconds": settings.watchdog_timeout_seconds,
        "interval_seconds": settings.watchdog_interval_seconds,
        "last_run": last_watchdog_run.isoformat() if last_watchdog_run else None,
        "detections_count": watchdog_detections_count,
    }


async def background_watchdog_loop() -> None:
    while True:
        try:
            with Session(engine) as session:
                await evaluate_silent_stations(session)
        except Exception:
            pass
        await asyncio.sleep(settings.watchdog_interval_seconds)
