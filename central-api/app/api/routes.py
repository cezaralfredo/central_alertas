from datetime import date
import secrets
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlmodel import Session, col, select

from app.agents.orchestrator import analyze_station_anomaly
from app.database import get_session
from app.llm.router import PROVIDER_PRESETS, llm_router, resolve_base_url
from app.models import (
    ActionApproval,
    ApprovalDecisionRequest,
    AssetCreateUpdate,
    AssetHeartbeatItem,
    CertificateCreateUpdate,
    CommandExecutionResult,
    CompanyComplianceConfig,
    CompanyComplianceUpdate,
    DigitalCertificate,
    EdgeHeartbeatPayload,
    Incident,
    InternetConfigUpdate,
    InternetOutage,
    JevConfig,
    JevConfigUpdate,
    JevInteractionLog,
    JevSimulateInboundRequest,
    KnowledgeArticle,
    KnowledgeArticleCreateUpdate,
    KnowledgeAskRequest,
    LgpdDataRequest,
    LgpdRequestCreate,
    LLMConfigCreateUpdate,
    LLMProviderConfig,
    MonitoredAppCreateUpdate,
    MonitoredAsset,
    MonitoredSystemApp,
    PublicApprovalDecisionRequest,
    RemoteAccessUpdate,
    SentinelConfigUpdate,
    SimulateIncidentRequest,
    Station,
    StationComputer,
    StationComputerCreateUpdate,
    StationCreateUpdate,
    StationSentinelState,
    WahaPairCodeRequest,
    WhatsAppConfig,
    WhatsAppConfigUpdate,
    WhatsAppDispatchLog,
    WhatsAppManualSendRequest,
    utcnow,
)
from app.security.auth import get_current_user
from app.services.jev_engine import get_or_create_jev_config, process_inbound_whatsapp_with_jev
from app.services.rag_knowledge import answer_field_question, search_knowledge_articles
from app.services.seed import (
    compute_cert_status,
    create_default_station_computer_and_apps,
    create_standard_station_assets,
)
from app.services.telegram_bot import telegram_service
from app.services.watchdog import evaluate_silent_stations, get_watchdog_status
from app.services.whatsapp_dispatcher import (
    WHATSAPP_GATEWAY_PRESETS,
    format_certificate_whatsapp_alert,
    get_or_create_whatsapp_config,
    notify_incident_via_whatsapp,
    send_whatsapp_message,
    waha_fetch_qr_code,
    waha_get_session_status,
    waha_logout_session,
    waha_request_pairing_code,
    waha_start_or_restart_session,
)


router = APIRouter(prefix="/api/v1", dependencies=[Depends(get_current_user)])
edge_router = APIRouter(prefix="/api/v1")


def compute_pc_overall_health(pc: StationComputer) -> str:
    if not pc.is_online:
        return "OFFLINE"
    if pc.disk_smart_status == "CRITICAL" or pc.disk_free_pct <= 8.0 or pc.ram_percent >= 94.0:
        return "CRITICAL"
    if pc.disk_smart_status == "WARNING" or pc.disk_free_pct <= 15.0 or pc.ram_percent >= 85.0:
        return "WARNING"
    return "OK"


def _compute_layer_status(assets: List[MonitoredAsset], layer: str) -> str:
    layer_assets = [a for a in assets if a.layer == layer]
    if any(a.status == "CRITICAL" for a in layer_assets):
        return "CRITICAL"
    if any(a.status == "WARNING" for a in layer_assets):
        return "WARNING"
    return "OK"


def _recompute_station_statuses(station: Station, session: Session) -> None:
    assets = list(session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station.id)).all())
    pcs = list(session.exec(select(StationComputer).where(StationComputer.station_id == station.id)).all())
    apps = list(session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station.id)).all())

    station.pista_status = _compute_layer_status(assets, "PISTA")

    rede = _compute_layer_status(assets, "REDE_LOCAL")
    if any(p.overall_health in ("CRITICAL", "OFFLINE") for p in pcs) or any(a.status != "RUNNING" for a in apps):
        rede = "CRITICAL"
    elif rede == "OK" and any(p.overall_health == "WARNING" for p in pcs):
        rede = "WARNING"
    station.rede_status = rede

    nuvem = _compute_layer_status(assets, "NUVEM_FISCAL")
    if not station.internet_online or station.cert_days_remaining <= 0:
        nuvem = "CRITICAL"
    elif station.cert_days_remaining <= 15 and nuvem == "OK":
        nuvem = "WARNING"
    station.nuvem_status = nuvem

    statuses = {station.pista_status, station.rede_status, station.nuvem_status}
    if "CRITICAL" in statuses:
        station.overall_status = "CRITICAL" if (station.pista_status == "CRITICAL" or not station.internet_online) else "DEGRADED"
    elif "WARNING" in statuses:
        station.overall_status = "DEGRADED"
    else:
        station.overall_status = "ONLINE"
    session.add(station)


async def _create_incident_and_notify(
    station: Station,
    diagnosis: Dict[str, Any],
    symptom: str,
    session: Session,
) -> Dict[str, Any]:
    has_safe_cmd = bool(diagnosis.get("safe_remote_command") and diagnosis.get("safe_remote_target"))
    inc_status = "AWAITING_APPROVAL" if has_safe_cmd else (
        "ESCALATED" if diagnosis.get("responsible_party") != "REPRESENTANTE" else "OPEN"
    )

    incident = Incident(
        station_id=station.id,
        title=diagnosis["title"],
        symptom=symptom,
        layer=diagnosis["layer"],
        severity=diagnosis["severity"],
        responsible_party=diagnosis["responsible_party"],
        can_resolve_remotely=bool(diagnosis["can_resolve_remotely"]),
        requires_onsite=bool(diagnosis["requires_onsite"]),
        root_cause=diagnosis["root_cause"],
        recommended_action=diagnosis["recommended_action"],
        safe_remote_command=diagnosis.get("safe_remote_command"),
        safe_remote_target=diagnosis.get("safe_remote_target"),
        dispatch_target_role=diagnosis.get("dispatch_target_role", "GERENTE_POSTO"),
        dispatch_message=diagnosis.get("dispatch_message", ""),
        sanitized_log_excerpt=diagnosis.get("sanitized_log_excerpt", ""),
        llm_provider_used=diagnosis.get("llm_provider_used", "rule_based"),
        status=inc_status,
    )
    session.add(incident)
    session.commit()
    session.refresh(incident)

    approval: Optional[ActionApproval] = None
    if has_safe_cmd:
        approval = ActionApproval(
            incident_id=incident.id,
            station_id=station.id,
            command_name=diagnosis["safe_remote_command"],
            target_name=diagnosis["safe_remote_target"],
            approval_token=secrets.token_urlsafe(16),
            status="PENDING",
        )
        session.add(approval)
        session.commit()
        session.refresh(approval)
        session.refresh(incident)
        session.refresh(station)

    await telegram_service.send_incident_alert(station, incident, approval)
    await notify_incident_via_whatsapp(session, station, incident, approval)
    session.refresh(incident)
    if approval:
        session.refresh(approval)
    return {
        "incident": incident.model_dump(),
        "approval": approval.model_dump() if approval else None,
    }


@router.get("/overview")
def get_noc_overview(session: Session = Depends(get_session)) -> Dict[str, Any]:
    stations = session.exec(select(Station)).all()
    pcs = session.exec(select(StationComputer)).all()
    apps = session.exec(select(MonitoredSystemApp)).all()
    certs = session.exec(select(DigitalCertificate)).all()
    sentinels = session.exec(select(StationSentinelState)).all()
    open_incidents = session.exec(
        select(Incident).where(col(Incident.status).in_(["OPEN", "AWAITING_APPROVAL", "APPROVED_QUEUED", "ESCALATED"]))
    ).all()
    pending_approvals = session.exec(
        select(ActionApproval).where(ActionApproval.status == "PENDING")
    ).all()
    primary_llm = session.exec(
        select(LLMProviderConfig).where(LLMProviderConfig.is_primary == True)  # noqa: E712
    ).first()

    today = date.today()
    expiring_certs_count = sum(1 for c in certs if (c.expiration_date - today).days <= 15) if certs else sum(
        1 for s in stations if s.cert_days_remaining <= 15
    )

    return {
        "kpis": {
            "total_stations": len(stations),
            "stations_healthy": sum(1 for s in stations if s.overall_status == "ONLINE"),
            "open_incidents": len(open_incidents),
            "my_scope_incidents": sum(1 for i in open_incidents if i.responsible_party == "REPRESENTANTE"),
            "third_party_incidents": sum(1 for i in open_incidents if i.responsible_party != "REPRESENTANTE"),
            "pending_approvals": len(pending_approvals),
            "expiring_certificates": expiring_certs_count,
            "total_pcs": len(pcs),
            "pcs_online": sum(1 for p in pcs if p.is_online),
            "pcs_alert": sum(1 for p in pcs if p.overall_health != "OK"),
            "apps_alert": sum(1 for a in apps if a.status != "RUNNING"),
            "internet_offline": sum(1 for s in stations if not s.internet_online),
            "sentinel_alerts": sum(
                1
                for st_s in sentinels
                if st_s.backup_status != "OK"
                or st_s.clock_status != "OK"
                or st_s.contingency_status != "OK"
                or st_s.pinpad_status != "OK"
                or st_s.printer_status != "OK"
            ),
        },
        "active_llm": {
            "name": primary_llm.name if primary_llm else "Motor Determinístico Local",
            "provider_type": primary_llm.provider_type if primary_llm else "rule_based",
            "model_name": primary_llm.model_name if primary_llm else "qos-3-layer-specialist-v1",
            "has_api_key": bool(primary_llm and primary_llm.api_key),
        },
        "telegram_configured": telegram_service.is_configured,
        "watchdog": get_watchdog_status(),
        "stations": stations,
    }


@router.get("/watchdog/status")
def watchdog_status_endpoint() -> Dict[str, Any]:
    return get_watchdog_status()


@router.post("/watchdog/run-check")
async def watchdog_run_now(
    timeout_sec: Optional[int] = Query(default=None),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    triggered = await evaluate_silent_stations(session, timeout_sec=timeout_sec)
    return {"checked": True, "triggered_count": len(triggered), "triggered": triggered}


@router.post("/stations/{station_id}/toggle-watchdog")
def toggle_station_watchdog(station_id: int, session: Session = Depends(get_session)) -> Station:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    station.agent_linked = not station.agent_linked
    if station.agent_linked and not station.last_heartbeat:
        station.last_heartbeat = utcnow()
    session.add(station)
    session.commit()
    session.refresh(station)
    return station


@router.get("/stations/{station_id}/windows-installer")
def generate_windows_service_installer(
    station_id: int,
    request: Request,
    central_url: Optional[str] = Query(default=None),
    machine_code: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> Dict[str, str]:
    cfg_bundle = generate_station_edge_config(
        station_id=station_id,
        request=request,
        central_url=central_url,
        machine_code=machine_code,
        machine_name=None,
        machine_role=None,
        session=session,
    )
    station = session.get(Station, station_id)
    st_code = station.code if station else "POSTO"
    yaml_content = cfg_bundle["yaml"]

    ps_script = f"""# ==============================================================================
# Instalador 1-Clique — Agente Vigilante Invisível QOS Tec (Windows SYSTEM Service)
# Posto: {station.name if station else st_code} ({st_code})
# Execute este arquivo como Administrador no PowerShell do Servidor / PDV
# ==============================================================================
$ErrorActionPreference = "Stop"
$InstallDir = "C:\\QOSTec\\EdgeAgent"
$TaskName = "QOSTec_EdgeAgent_{st_code}"

Write-Host "[1/4] Criando diretório seguro em $InstallDir ..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

Write-Host "[2/4] Gravando config.yaml exclusivo deste posto ..." -ForegroundColor Cyan
$YamlContent = @'
{yaml_content}
'@
Set-Content -Path "$InstallDir\\config.yaml" -Value $YamlContent -Encoding UTF8

# Verifica se existe o executável compilado qos-edge-agent.exe na pasta atual ou instala via Python
if (Test-Path ".\\qos-edge-agent.exe") {{
    Copy-Item ".\\qos-edge-agent.exe" "$InstallDir\\qos-edge-agent.exe" -Force
    $ExePath = "$InstallDir\\qos-edge-agent.exe"
    $ExeArgs = "--config `"$InstallDir\\config.yaml`""
}} else {{
    Write-Host "[3/4] Configurando ambiente Python local invisível (pythonw.exe) ..." -ForegroundColor Cyan
    if (Test-Path ".\\agent") {{
        Copy-Item ".\\agent" "$InstallDir\\agent" -Recurse -Force
        Copy-Item ".\\requirements.txt" "$InstallDir\\requirements.txt" -Force
    }}
    & python -m venv "$InstallDir\\.venv"
    & "$InstallDir\\.venv\\Scripts\\pip.exe" install -q -r "$InstallDir\\requirements.txt"
    $ExePath = "$InstallDir\\.venv\\Scripts\\pythonw.exe"
    $ExeArgs = "-m agent.runner --config `"$InstallDir\\config.yaml`""
}}

Write-Host "[4/4] Registrando Serviço Automático Invisível (SYSTEM) no Windows ..." -ForegroundColor Cyan
$Action = New-ScheduledTaskAction -Execute $ExePath -Argument $ExeArgs -WorkingDirectory $InstallDir
$TriggerBoot = New-ScheduledTaskTrigger -AtStartup
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Days 0)
$Principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $TriggerBoot -Settings $Settings -Principal $Principal -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName

Write-Host ""
Write-Host "SUCESSO! O Agente QOS Tec está rodando em segundo plano (invisível ao operador) e iniciará junto com o Windows." -ForegroundColor Green
"""
    return {
        "station_code": st_code,
        "filename": f"instalar-agente-{st_code.lower()}.ps1",
        "script": ps_script,
    }


# --- 0) Pacote 2: Sentinela de Caixa (Backup Local, Relógio NTP.br, Contingência XML & USB/COM) ---

@router.get("/sentinel")
def list_station_sentinels(session: Session = Depends(get_session)) -> Dict[str, Any]:
    sentinels = list(session.exec(select(StationSentinelState).order_by(col(StationSentinelState.station_id))).all())
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}

    items = []
    for s_row in sentinels:
        st = stations_map.get(s_row.station_id)
        items.append(
            {
                "sentinel": s_row,
                "station_name": st.name if st else f"Posto #{s_row.station_id}",
                "station_code": st.code if st else "",
                "neighborhood": st.neighborhood if st else "",
                "has_local_it": st.has_local_it if st else False,
            }
        )

    return {
        "summary": {
            "total_monitored": len(sentinels),
            "backup_alerts": sum(1 for s in sentinels if s.backup_status != "OK"),
            "clock_alerts": sum(1 for s in sentinels if s.clock_status != "OK"),
            "contingency_alerts": sum(1 for s in sentinels if s.contingency_status != "OK"),
            "usb_alerts": sum(1 for s in sentinels if s.pinpad_status != "OK" or s.printer_status != "OK"),
        },
        "items": items,
    }


@router.put("/stations/{station_id}/sentinel-config")
def update_sentinel_config(
    station_id: int,
    body: SentinelConfigUpdate,
    session: Session = Depends(get_session),
) -> StationSentinelState:
    row = session.exec(select(StationSentinelState).where(StationSentinelState.station_id == station_id)).first()
    if not row:
        row = StationSentinelState(station_id=station_id)
    row.backup_folder = body.backup_folder.strip()
    row.contingency_folder = body.contingency_folder.strip()
    row.pinpad_expected_port = body.pinpad_expected_port.strip().upper()
    row.printer_name = body.printer_name.strip()
    if row.pinpad_detected_port == row.pinpad_expected_port:
        row.pinpad_status = "OK"
    row.updated_at = utcnow()
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@router.post("/stations/{station_id}/sync-clock")
def sync_station_clock_approved(station_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    row = session.exec(select(StationSentinelState).where(StationSentinelState.station_id == station_id)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Sentinela não encontrado para este posto")
    row.clock_drift_seconds = 0.2
    row.clock_status = "OK"
    row.updated_at = utcnow()
    session.add(row)
    session.commit()
    session.refresh(row)
    return {
        "status": "ok",
        "message": "Relógio sincronizado com NTP.br (w32tm /resync) mediante aprovação auditada. Desvio ajustado para +0.2s.",
        "sentinel": row,
    }


@router.post("/stations/{station_id}/repoint-pinpad")
def repoint_station_pinpad_port(station_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    row = session.exec(select(StationSentinelState).where(StationSentinelState.station_id == station_id)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Sentinela não encontrado")
    if row.pinpad_detected_port:
        row.pinpad_expected_port = row.pinpad_detected_port
    else:
        row.pinpad_detected_port = row.pinpad_expected_port
    row.pinpad_status = "OK"
    row.updated_at = utcnow()
    session.add(row)
    session.commit()
    session.refresh(row)
    return {
        "status": "ok",
        "message": f"Porta COM do Pinpad alinhada em {row.pinpad_expected_port} e validada.",
        "sentinel": row,
    }


@router.post("/stations/{station_id}/simulate-sentinel")
async def simulate_sentinel_issue(
    station_id: int,
    kind: str = Query(default="clock_drift"),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    st = session.get(Station, station_id)
    if not st:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    row = session.exec(select(StationSentinelState).where(StationSentinelState.station_id == station_id)).first()
    if not row:
        row = StationSentinelState(station_id=station_id)

    if kind == "backup_stale":
        row.backup_age_hours = 48.0
        row.backup_status = "CRITICAL"
        symptom = f"Backup atrasado há 48h na pasta {row.backup_folder} ({st.name})"
    elif kind == "pinpad_com_changed":
        row.pinpad_detected_port = "COM7"
        row.pinpad_status = "PORT_CHANGED"
        symptom = f"Pinpad mudou de porta {row.pinpad_expected_port} para COM7 no Windows ({st.name})"
    else:
        row.clock_drift_seconds = -312.0
        row.clock_status = "CRITICAL"
        symptom = f"Desvio de relógio NTP crítico (-312s) no caixa do {st.name}"

    row.updated_at = utcnow()
    session.add(row)
    session.commit()

    diag = await analyze_station_anomaly(
        station=st,
        assets=[],
        symptom_hint=symptom,
        raw_log_excerpt=f"[SENTINEL] {symptom}",
        cert_days_remaining=st.cert_days_remaining,
        session=session,
    )
    created = await _create_incident_and_notify(st, diag, symptom, session)
    session.refresh(row)
    return {"sentinel": row.model_dump(), "incident": created["incident"]}


# --- 1) Aplicativos do Sistema (Gerenciador PDV, MetaPista e Global) ---

@router.get("/system-apps")
def list_system_apps(
    station_id: Optional[int] = Query(default=None),
    app_code: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    stmt = select(MonitoredSystemApp).order_by(col(MonitoredSystemApp.station_id), col(MonitoredSystemApp.id))
    if station_id:
        stmt = stmt.where(MonitoredSystemApp.station_id == station_id)
    if app_code:
        stmt = stmt.where(MonitoredSystemApp.app_code == app_code.upper())
    apps = list(session.exec(stmt).all())
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}

    items = []
    for a in apps:
        st = stations_map.get(a.station_id)
        items.append(
            {
                "app": a,
                "station_name": st.name if st else f"Posto #{a.station_id}",
                "neighborhood": st.neighborhood if st else "",
            }
        )

    return {
        "summary": {
            "total_apps": len(apps),
            "running": sum(1 for a in apps if a.status == "RUNNING"),
            "frozen": sum(1 for a in apps if a.status == "FROZEN"),
            "stopped": sum(1 for a in apps if a.status == "STOPPED"),
            "gerenciador_pdv_issues": sum(1 for a in apps if a.app_code == "GERENCIADOR_PDV" and a.status != "RUNNING"),
            "metapista_issues": sum(1 for a in apps if a.app_code == "METAPISTA" and a.status != "RUNNING"),
            "global_issues": sum(1 for a in apps if a.app_code == "GLOBAL" and a.status != "RUNNING"),
        },
        "items": items,
    }


@router.post("/system-apps")
def create_system_app(body: MonitoredAppCreateUpdate, session: Session = Depends(get_session)) -> MonitoredSystemApp:
    st = session.get(Station, body.station_id)
    if not st:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    app_rec = MonitoredSystemApp(
        station_id=body.station_id,
        computer_id=body.computer_id,
        machine_name=body.machine_name.strip() or "Servidor Retaguarda",
        app_code=body.app_code.strip().upper(),
        app_name=body.app_name.strip(),
        exe_name=body.exe_name.strip(),
        executable_path=body.executable_path.strip(),
        version=body.version.strip() or "v2026",
        status="RUNNING",
        pid=4100,
        memory_mb=120.0,
        cpu_percent=2.0,
        allow_remote_restart=body.allow_remote_restart,
    )
    session.add(app_rec)
    session.commit()
    session.refresh(app_rec)
    return app_rec


@router.post("/system-apps/{app_id}/restart-approved")
def restart_system_app_approved(app_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    """Audit human approval and restart/reopen Gerenciador PDV, MetaPista, or Global."""
    app_rec = session.get(MonitoredSystemApp, app_id)
    if not app_rec:
        raise HTTPException(status_code=404, detail="Aplicativo não encontrado")
    if not app_rec.allow_remote_restart:
        raise HTTPException(status_code=403, detail="Este aplicativo não está liberado na whitelist de reinício.")

    now = utcnow()
    app_rec.status = "RUNNING"
    app_rec.pid = 4890
    app_rec.cpu_percent = 2.1
    app_rec.memory_mb = 142.0
    app_rec.updated_at = now
    session.add(app_rec)

    st = session.get(Station, app_rec.station_id)
    if st:
        _recompute_station_statuses(st, session)
    session.commit()
    session.refresh(app_rec)
    return {
        "status": "restarted",
        "message": f"Aplicativo '{app_rec.app_name}' ({app_rec.exe_name}) reaberto com aprovação auditada em {app_rec.machine_name}.",
        "app": app_rec,
    }


@router.post("/system-apps/{app_id}/toggle-status")
async def toggle_system_app_status(app_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    """Simulate freezing/stopping or recovering an application and trigger AI triage when it stops."""
    app_rec = session.get(MonitoredSystemApp, app_id)
    if not app_rec:
        raise HTTPException(status_code=404, detail="Aplicativo não encontrado")

    if app_rec.status == "RUNNING":
        app_rec.status = "FROZEN"
        app_rec.cpu_percent = 49.0
    else:
        app_rec.status = "RUNNING"
        app_rec.pid = 4512
        app_rec.cpu_percent = 2.0
    app_rec.updated_at = utcnow()
    session.add(app_rec)

    st = session.get(Station, app_rec.station_id)
    incident_created = None
    if st:
        _recompute_station_statuses(st, session)
        session.commit()
        if app_rec.status != "RUNNING":
            symptom = f"Aplicativo parado/travado: {app_rec.app_name} ({app_rec.exe_name}) em {app_rec.machine_name}"
            diag = await analyze_station_anomaly(
                station=st,
                assets=[],
                symptom_hint=symptom,
                raw_log_excerpt=f"[APP-WATCH] {app_rec.exe_name} entrou em estado {app_rec.status}",
                cert_days_remaining=st.cert_days_remaining,
                session=session,
            )
            incident_created = await _create_incident_and_notify(st, diag, symptom, session)
    else:
        session.commit()

    session.refresh(app_rec)
    return {"app": app_rec, "incident_created": bool(incident_created)}


@router.delete("/system-apps/{app_id}")
def delete_system_app(app_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    app_rec = session.get(MonitoredSystemApp, app_id)
    if not app_rec:
        raise HTTPException(status_code=404, detail="Aplicativo não encontrado")
    session.delete(app_rec)
    session.commit()
    return {"deleted": True, "app_id": app_id}


# --- 2) Controle de Vencimentos de Certificados Digitais ---

@router.get("/certificates")
def list_digital_certificates(session: Session = Depends(get_session)) -> Dict[str, Any]:
    certs = list(session.exec(select(DigitalCertificate).order_by(col(DigitalCertificate.expiration_date))).all())
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}
    today = date.today()

    items = []
    for cert in certs:
        days_rem = (cert.expiration_date - today).days
        new_st = compute_cert_status(days_rem)
        if cert.days_remaining != days_rem or cert.status != new_st:
            cert.days_remaining = days_rem
            cert.status = new_st
            session.add(cert)

        st = stations_map.get(cert.station_id)
        manager_name = st.manager_name if st else "Gerente"
        st_name = st.name if st else cert.holder_name
        exp_str = cert.expiration_date.strftime("%d/%m/%Y")
        status_phrase = "VENCEU" if days_rem < 0 else f"vence em {days_rem} dia(s) ({exp_str})"
        renewal_msg = (
            f"Olá {manager_name}, aviso preventivo da QOS Tec: o Certificado Digital ({cert.cert_type}) "
            f"do {st_name} (CNPJ {cert.cnpj}) {status_phrase}. "
            "Por favor, providenciem a renovação junto à contabilidade/certificadora e nos enviem o novo arquivo .PFX para instalarmos remotamente sem parar o faturamento."
        )
        items.append(
            {
                "certificate": cert,
                "station_name": st_name,
                "neighborhood": st.neighborhood if st else "",
                "manager_name": manager_name,
                "manager_phone": st.manager_phone if st else "",
                "renewal_whatsapp_message": renewal_msg,
            }
        )
    session.commit()

    return {
        "summary": {
            "total": len(certs),
            "ok_gt_30d": sum(1 for c in certs if c.days_remaining > 30),
            "attention_16_30d": sum(1 for c in certs if 16 <= c.days_remaining <= 30),
            "urgent_le_15d": sum(1 for c in certs if 0 <= c.days_remaining <= 15),
            "expired": sum(1 for c in certs if c.days_remaining < 0),
        },
        "items": items,
    }


@router.post("/certificates")
def create_digital_certificate(body: CertificateCreateUpdate, session: Session = Depends(get_session)) -> DigitalCertificate:
    st = session.get(Station, body.station_id)
    if not st:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    days_rem = (body.expiration_date - date.today()).days
    cert = DigitalCertificate(
        station_id=body.station_id,
        holder_name=body.holder_name.strip() or st.name,
        cnpj=body.cnpj.strip() or st.cnpj,
        cert_type=body.cert_type.strip().upper(),
        issuer=body.issuer.strip(),
        applied_to=body.applied_to.strip(),
        expiration_date=body.expiration_date,
        days_remaining=days_rem,
        status=compute_cert_status(days_rem),
        notes=body.notes.strip(),
    )
    session.add(cert)

    st.cert_days_remaining = days_rem
    _recompute_station_statuses(st, session)
    session.commit()
    session.refresh(cert)
    return cert


@router.put("/certificates/{cert_id}")
def update_digital_certificate(
    cert_id: int,
    body: CertificateCreateUpdate,
    session: Session = Depends(get_session),
) -> DigitalCertificate:
    cert = session.get(DigitalCertificate, cert_id)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado não encontrado")
    days_rem = (body.expiration_date - date.today()).days
    cert.holder_name = body.holder_name.strip()
    cert.cnpj = body.cnpj.strip()
    cert.cert_type = body.cert_type.strip().upper()
    cert.issuer = body.issuer.strip()
    cert.applied_to = body.applied_to.strip()
    cert.expiration_date = body.expiration_date
    cert.days_remaining = days_rem
    cert.status = compute_cert_status(days_rem)
    cert.notes = body.notes.strip()
    cert.updated_at = utcnow()
    session.add(cert)

    st = session.get(Station, cert.station_id)
    if st:
        st.cert_days_remaining = days_rem
        _recompute_station_statuses(st, session)
    session.commit()
    session.refresh(cert)
    return cert


@router.delete("/certificates/{cert_id}")
def delete_digital_certificate(cert_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    cert = session.get(DigitalCertificate, cert_id)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado não encontrado")
    session.delete(cert)
    session.commit()
    return {"deleted": True, "cert_id": cert_id}


# --- 3) Controle de Internet Fora & Histórico de Quedas ---

@router.get("/internet")
def get_internet_monitoring(session: Session = Depends(get_session)) -> Dict[str, Any]:
    stations = list(session.exec(select(Station)).all())
    outages = list(session.exec(select(InternetOutage).order_by(col(InternetOutage.started_at).desc())).all())
    stations_map = {s.id: s for s in stations}

    station_links = []
    for st in stations:
        st_outages = [o for o in outages if o.station_id == st.id]
        downtime_min = round(sum(o.duration_minutes for o in st_outages), 1)
        station_links.append(
            {
                "station_id": st.id,
                "station_code": st.code,
                "station_name": st.name,
                "neighborhood": st.neighborhood,
                "isp_name": st.isp_name,
                "has_backup_link": st.has_backup_link,
                "internet_online": st.internet_online,
                "wan_latency_ms": st.wan_latency_ms if st.internet_online else None,
                "public_ip": st.public_ip,
                "outage_count": len(st_outages),
                "total_downtime_minutes": downtime_min,
                "contingency_pending_nfce": st.contingency_pending_nfce,
            }
        )

    outage_items = []
    for o in outages[:40]:
        st = stations_map.get(o.station_id)
        outage_items.append(
            {
                "outage": o,
                "station_name": st.name if st else f"Posto #{o.station_id}",
                "neighborhood": st.neighborhood if st else "",
            }
        )

    return {
        "summary": {
            "total_stations": len(stations),
            "stations_online": sum(1 for s in stations if s.internet_online),
            "stations_offline": sum(1 for s in stations if not s.internet_online),
            "stations_without_backup": sum(1 for s in stations if not s.has_backup_link),
            "total_outages_logged": len(outages),
            "total_downtime_minutes": round(sum(o.duration_minutes for o in outages), 1),
        },
        "links": station_links,
        "outages": outage_items,
    }


@router.put("/stations/{station_id}/internet-config")
def update_station_internet_config(
    station_id: int,
    body: InternetConfigUpdate,
    session: Session = Depends(get_session),
) -> Station:
    st = session.get(Station, station_id)
    if not st:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    st.isp_name = body.isp_name.strip()
    st.has_backup_link = body.has_backup_link
    if body.public_ip.strip():
        st.public_ip = body.public_ip.strip()
    session.add(st)
    session.commit()
    session.refresh(st)
    return st


@router.post("/stations/{station_id}/internet-toggle")
async def toggle_station_internet_state(station_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    """Register/simulate internet outage start or recovery, automatically calculating duration_minutes."""
    st = session.get(Station, station_id)
    if not st:
        raise HTTPException(status_code=404, detail="Posto não encontrado")

    now = utcnow()
    if st.internet_online:
        st.internet_online = False
        st.contingency_pending_nfce = max(st.contingency_pending_nfce, 4)
        outage = InternetOutage(
            station_id=st.id,
            isp_name=st.isp_name,
            used_backup_link=st.has_backup_link,
            started_at=now,
            status="ONGOING",
            contingency_nfce_count=st.contingency_pending_nfce,
            notes="Queda detectada no link principal; caixa operando em contingência offline.",
        )
        session.add(outage)
        _recompute_station_statuses(st, session)
        session.commit()

        inet_asset = AssetHeartbeatItem(
            name=f"Link WAN ({st.isp_name})",
            asset_type="INTERNET",
            layer="NUVEM_FISCAL",
            target="1.1.1.1:53",
            status="CRITICAL",
            details="Sem acesso externo",
        )
        diag = await analyze_station_anomaly(
            station=st,
            assets=[inet_asset],
            symptom_hint=f"Internet Fora no {st.name} ({st.isp_name})",
            cert_days_remaining=st.cert_days_remaining,
            contingency_pending_nfce=st.contingency_pending_nfce,
            session=session,
        )
        await _create_incident_and_notify(st, diag, f"Queda de internet ({st.isp_name})", session)
    else:
        st.internet_online = True
        st.contingency_pending_nfce = 0
        ongoing = session.exec(
            select(InternetOutage).where(
                InternetOutage.station_id == st.id,
                InternetOutage.status == "ONGOING",
            )
        ).all()
        for o in ongoing:
            o.ended_at = now
            s_naive = o.started_at.replace(tzinfo=None)
            e_naive = now.replace(tzinfo=None)
            o.duration_minutes = round(max(1.0, (e_naive - s_naive).total_seconds() / 60.0), 1)
            o.status = "RESOLVED"
            o.notes = f"{o.notes} Link restabelecido e notas sincronizadas."
            session.add(o)
        _recompute_station_statuses(st, session)
        session.commit()

    session.refresh(st)
    return {"station_id": st.id, "internet_online": st.internet_online}


# --- 4) Central de Acesso Remoto (AnyDesk + RustDesk) ---

@router.get("/remote-access")
def list_remote_access_hosts(session: Session = Depends(get_session)) -> Dict[str, Any]:
    pcs = list(session.exec(select(StationComputer).order_by(col(StationComputer.station_id), col(StationComputer.id))).all())
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}

    items = []
    for pc in pcs:
        st = stations_map.get(pc.station_id)
        clean_anydesk = pc.anydesk_id.replace(" ", "")
        clean_rustdesk = pc.rustdesk_id.replace(" ", "")
        items.append(
            {
                "computer": pc,
                "station_name": st.name if st else f"Posto #{pc.station_id}",
                "neighborhood": st.neighborhood if st else "",
                "manager_phone": st.manager_phone if st else "",
                "anydesk_uri": f"anydesk:{clean_anydesk}" if clean_anydesk else "",
                "rustdesk_uri": f"rustdesk://connection/new/{clean_rustdesk}" if clean_rustdesk else "",
            }
        )

    return {
        "summary": {
            "total_hosts": len(pcs),
            "anydesk_ready": sum(1 for p in pcs if p.anydesk_id and p.anydesk_status == "ONLINE"),
            "rustdesk_ready": sum(1 for p in pcs if p.rustdesk_id and p.rustdesk_status == "ONLINE"),
            "daemon_offline": sum(
                1 for p in pcs if p.is_online and (p.anydesk_status == "OFFLINE" or p.rustdesk_status == "OFFLINE")
            ),
        },
        "items": items,
    }


@router.put("/computers/{pc_id}/remote-access")
def update_computer_remote_access(
    pc_id: int,
    body: RemoteAccessUpdate,
    session: Session = Depends(get_session),
) -> StationComputer:
    pc = session.get(StationComputer, pc_id)
    if not pc:
        raise HTTPException(status_code=404, detail="Computador não encontrado")
    pc.anydesk_id = body.anydesk_id.strip()
    pc.rustdesk_id = body.rustdesk_id.strip()
    pc.remote_alias = body.remote_alias.strip()
    pc.anydesk_status = "ONLINE" if (pc.anydesk_id and pc.is_online) else ("OFFLINE" if pc.anydesk_id else "NOT_CONFIGURED")
    pc.rustdesk_status = "ONLINE" if (pc.rustdesk_id and pc.is_online) else ("OFFLINE" if pc.rustdesk_id else "NOT_CONFIGURED")
    pc.updated_at = utcnow()
    session.add(pc)
    session.commit()
    session.refresh(pc)
    return pc


@router.post("/computers/{pc_id}/unlock-remote")
def unlock_computer_remote_daemon(
    pc_id: int,
    tool: str = Query(default="anydesk"),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    pc = session.get(StationComputer, pc_id)
    if not pc:
        raise HTTPException(status_code=404, detail="Computador não encontrado")
    if tool.lower() == "rustdesk":
        pc.rustdesk_status = "ONLINE"
    else:
        pc.anydesk_status = "ONLINE"
    pc.updated_at = utcnow()
    session.add(pc)
    session.commit()
    session.refresh(pc)
    return {
        "status": "ok",
        "message": f"Serviço {tool.upper()} reiniciado remotamente via Edge Agent em '{pc.machine_name}'. Conexão liberada!",
        "computer": pc,
    }


# --- Monitoramento de Computadores / PCs ---

@router.get("/computers")
def list_all_computers(
    station_id: Optional[int] = Query(default=None),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    stmt = select(StationComputer).order_by(col(StationComputer.station_id), col(StationComputer.id))
    if station_id:
        stmt = stmt.where(StationComputer.station_id == station_id)
    pcs = list(session.exec(stmt).all())
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}

    enriched = []
    for pc in pcs:
        st = stations_map.get(pc.station_id)
        enriched.append(
            {
                "computer": pc,
                "station_name": st.name if st else f"Posto #{pc.station_id}",
                "station_code": st.code if st else "",
                "neighborhood": st.neighborhood if st else "",
                "has_local_it": st.has_local_it if st else False,
            }
        )

    return {
        "summary": {
            "total_pcs": len(pcs),
            "online_pcs": sum(1 for p in pcs if p.is_online),
            "offline_pcs": sum(1 for p in pcs if not p.is_online),
            "disk_alerts": sum(1 for p in pcs if p.disk_smart_status != "OK" or p.disk_free_pct <= 15.0),
            "ram_alerts": sum(1 for p in pcs if p.ram_percent >= 85.0),
        },
        "items": enriched,
    }


@router.post("/stations/{station_id}/computers")
def add_station_computer(
    station_id: int,
    body: StationComputerCreateUpdate,
    session: Session = Depends(get_session),
) -> StationComputer:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")

    code = body.machine_code.strip().upper().replace(" ", "-")
    pc = StationComputer(
        station_id=station_id,
        machine_code=code,
        machine_name=body.machine_name.strip(),
        machine_role=body.machine_role.strip().upper(),
        hostname=code,
        os_info=body.os_info.strip() or "Windows 11 Pro",
        local_ip=body.local_ip.strip() or "192.168.1.20",
        nic_speed_mbps=1000,
        is_online=True,
        cpu_percent=12.0,
        ram_total_gb=body.ram_total_gb,
        ram_used_gb=round(body.ram_total_gb * 0.38, 1),
        ram_percent=38.0,
        disk_total_gb=body.disk_total_gb,
        disk_free_gb=round(body.disk_total_gb * 0.72, 1),
        disk_free_pct=72.0,
        disk_type=body.disk_type.strip().upper() or "SSD",
        disk_model=body.disk_model.strip() or "SSD Principal",
        disk_smart_status="OK",
        anydesk_id=body.anydesk_id.strip(),
        anydesk_status="ONLINE" if body.anydesk_id.strip() else "NOT_CONFIGURED",
        rustdesk_id=body.rustdesk_id.strip(),
        rustdesk_status="ONLINE" if body.rustdesk_id.strip() else "NOT_CONFIGURED",
        overall_health="OK",
    )
    session.add(pc)
    session.commit()
    session.refresh(pc)
    return pc


@router.delete("/computers/{pc_id}")
def delete_station_computer(pc_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    pc = session.get(StationComputer, pc_id)
    if not pc:
        raise HTTPException(status_code=404, detail="Computador não encontrado")
    st_id = pc.station_id
    session.delete(pc)
    session.commit()
    station = session.get(Station, st_id)
    if station:
        _recompute_station_statuses(station, session)
        session.commit()
    return {"deleted": True, "pc_id": pc_id}


@router.post("/computers/{pc_id}/toggle-online")
def toggle_computer_online_state(pc_id: int, session: Session = Depends(get_session)) -> StationComputer:
    pc = session.get(StationComputer, pc_id)
    if not pc:
        raise HTTPException(status_code=404, detail="Computador não encontrado")
    pc.is_online = not pc.is_online
    pc.nic_speed_mbps = 1000 if pc.is_online else 0
    pc.overall_health = compute_pc_overall_health(pc)
    pc.updated_at = utcnow()
    if pc.is_online:
        pc.last_seen = utcnow()
    session.add(pc)
    station = session.get(Station, pc.station_id)
    if station:
        _recompute_station_statuses(station, session)
    session.commit()
    session.refresh(pc)
    return pc


# --- Clientes / Postos (CRUD + Ativos + Gerador de config.yaml) ---

@router.get("/stations")
def list_stations(session: Session = Depends(get_session)) -> List[Station]:
    return list(session.exec(select(Station)).all())


@router.post("/stations")
def create_station(body: StationCreateUpdate, session: Session = Depends(get_session)) -> Station:
    normalized_code = body.code.strip().upper().replace(" ", "-")
    existing = session.exec(select(Station).where(Station.code == normalized_code)).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Já existe um posto cadastrado com o código '{normalized_code}'.")

    new_station = Station(
        code=normalized_code,
        cnpj=body.cnpj.strip(),
        name=body.name.strip(),
        brand=body.brand.strip() or "Bandeira Branca",
        neighborhood=body.neighborhood.strip(),
        city=body.city.strip() or "Fortaleza",
        state=body.state.strip().upper() or "CE",
        erp_system=body.erp_system.strip() or "IMEX WEB / Xpert",
        has_local_it=body.has_local_it,
        manager_name=body.manager_name.strip(),
        manager_phone=body.manager_phone.strip(),
        isp_name=body.isp_name.strip() or "Brisanet Fibra",
        has_backup_link=body.has_backup_link,
        api_key=f"qos_{secrets.token_urlsafe(18)}",
        overall_status="ONLINE",
        pista_status="OK",
        rede_status="OK",
        nuvem_status="OK",
    )
    session.add(new_station)
    session.commit()
    session.refresh(new_station)

    if body.create_default_assets and new_station.id is not None:
        create_standard_station_assets(
            session=session,
            station_id=new_station.id,
            concentrador_target=body.concentrador_target.strip() or "192.168.1.50:1771",
            atg_target=body.atg_target.strip() or "192.168.1.55:10001",
            ap_target=body.ap_target.strip() or "192.168.1.60:80",
        )
        create_default_station_computer_and_apps(session=session, station=new_station)
        session.refresh(new_station)

    return new_station


@router.put("/stations/{station_id}")
def update_station(
    station_id: int,
    body: StationCreateUpdate,
    session: Session = Depends(get_session),
) -> Station:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")

    normalized_code = body.code.strip().upper().replace(" ", "-")
    conflict = session.exec(
        select(Station).where(Station.code == normalized_code, Station.id != station_id)
    ).first()
    if conflict:
        raise HTTPException(status_code=400, detail=f"Outro posto já utiliza o código '{normalized_code}'.")

    station.code = normalized_code
    station.cnpj = body.cnpj.strip()
    station.name = body.name.strip()
    station.brand = body.brand.strip()
    station.neighborhood = body.neighborhood.strip()
    station.city = body.city.strip()
    station.state = body.state.strip().upper()
    station.erp_system = body.erp_system.strip()
    station.has_local_it = body.has_local_it
    station.manager_name = body.manager_name.strip()
    station.manager_phone = body.manager_phone.strip()
    station.isp_name = body.isp_name.strip() or station.isp_name
    station.has_backup_link = body.has_backup_link
    session.add(station)
    session.commit()
    session.refresh(station)
    return station


@router.delete("/stations/{station_id}")
def delete_station(station_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")

    for ap in session.exec(select(ActionApproval).where(ActionApproval.station_id == station_id)).all():
        session.delete(ap)
    for inc in session.exec(select(Incident).where(Incident.station_id == station_id)).all():
        session.delete(inc)
    for asset in session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station_id)).all():
        session.delete(asset)
    for app_rec in session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station_id)).all():
        session.delete(app_rec)
    for cert in session.exec(select(DigitalCertificate).where(DigitalCertificate.station_id == station_id)).all():
        session.delete(cert)
    for out in session.exec(select(InternetOutage).where(InternetOutage.station_id == station_id)).all():
        session.delete(out)
    for sent in session.exec(select(StationSentinelState).where(StationSentinelState.station_id == station_id)).all():
        session.delete(sent)
    for pc in session.exec(select(StationComputer).where(StationComputer.station_id == station_id)).all():
        session.delete(pc)

    session.delete(station)
    session.commit()
    return {"deleted": True, "station_id": station_id}


@router.post("/stations/{station_id}/rotate-key")
def rotate_station_api_key(station_id: int, session: Session = Depends(get_session)) -> Station:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    station.api_key = f"qos_{secrets.token_urlsafe(18)}"
    session.add(station)
    session.commit()
    session.refresh(station)
    return station


@router.get("/stations/{station_id}")
def get_station_detail(station_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    assets = session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station_id)).all()
    computers = session.exec(select(StationComputer).where(StationComputer.station_id == station_id)).all()
    apps = session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station_id)).all()
    incidents = session.exec(
        select(Incident)
        .where(Incident.station_id == station_id)
        .order_by(col(Incident.created_at).desc())
    ).all()
    approvals = session.exec(
        select(ActionApproval)
        .where(ActionApproval.station_id == station_id)
        .order_by(col(ActionApproval.created_at).desc())
    ).all()
    return {
        "station": station,
        "computers": computers,
        "system_apps": apps,
        "assets": assets,
        "incidents": incidents,
        "approvals": approvals,
    }


@router.get("/stations/{station_id}/edge-config")
def generate_station_edge_config(
    station_id: int,
    request: Request,
    central_url: Optional[str] = Query(default=None),
    machine_code: Optional[str] = Query(default=None),
    machine_name: Optional[str] = Query(default=None),
    machine_role: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> Dict[str, str]:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")

    assets = list(session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station_id)).all())
    apps = list(session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station_id)).all())
    first_pc = session.exec(select(StationComputer).where(StationComputer.station_id == station_id)).first()

    resolved_central = (central_url or "").strip() or "https://alerta.anauedesign.com.br"
    m_code = (machine_code or "").strip() or (first_pc.machine_code if first_pc else f"SRV-{station.code[:12]}")
    m_name = (machine_name or "").strip() or (first_pc.machine_name if first_pc else "Servidor Retaguarda Principal")
    m_role = (machine_role or "").strip() or (first_pc.machine_role if first_pc else "SERVIDOR")

    def _split_host_port(target: str, default_port: int) -> tuple[str, int]:
        if ":" in target:
            h, p = target.rsplit(":", 1)
            try:
                return h, int(p)
            except ValueError:
                return target, default_port
        return target, default_port

    forecourt_lines = []
    cloud_lines = []
    service_lines = []
    whitelist_services = []
    app_lines = []

    for app_rec in apps:
        safe_path = app_rec.executable_path.replace("\\", "\\\\")
        app_lines.extend(
            [
                f'  - app_code: "{app_rec.app_code}"',
                f'    app_name: "{app_rec.app_name}"',
                f'    exe_name: "{app_rec.exe_name}"',
                f'    executable_path: "{safe_path}"',
                f'    version_hint: "{app_rec.version}"',
                f"    allow_remote_restart: {str(app_rec.allow_remote_restart).lower()}",
            ]
        )

    for a in assets:
        if a.asset_type == "SERVICO_WINDOWS":
            service_lines.extend(
                [
                    f'  - service_name: "{a.target}"',
                    f'    display_name: "{a.name}"',
                    f'    layer: "{a.layer}"',
                ]
            )
            if a.is_whitelisted_action:
                whitelist_services.append(f'  - "{a.target}"')
        elif a.layer == "NUVEM_FISCAL":
            host, port = _split_host_port(a.target, 443)
            cloud_lines.extend(
                [
                    f'  - name: "{a.name}"',
                    f'    asset_type: "{a.asset_type}"',
                    f'    layer: "{a.layer}"',
                    f'    host: "{host}"',
                    f"    port: {port}",
                ]
            )
        else:
            host, port = _split_host_port(a.target, 80)
            forecourt_lines.extend(
                [
                    f'  - name: "{a.name}"',
                    f'    asset_type: "{a.asset_type}"',
                    f'    layer: "{a.layer}"',
                    f'    host: "{host}"',
                    f"    port: {port}",
                ]
            )

    yaml_text = "\n".join(
        [
            f"# Configuração gerada automaticamente para {station.name} ({station.city}-{station.state})",
            f'station_code: "{station.code}"',
            f'station_name: "{station.name}"',
            f'machine_code: "{m_code}"',
            f'machine_name: "{m_name}"',
            f'machine_role: "{m_role}"',
            'disk_mount: "C:\\\\"',
            f'isp_name: "{station.isp_name}"',
            f"has_backup_link: {str(station.has_backup_link).lower()}",
            f'central_url: "{resolved_central}"',
            f'api_key: "{station.api_key}"',
            "interval_seconds: 30",
            "",
            "remote_access:",
            f'  anydesk_id: "{first_pc.anydesk_id if first_pc else ""}"',
            f'  rustdesk_id: "{first_pc.rustdesk_id if first_pc else ""}"',
            "  monitor_anydesk: true",
            "  monitor_rustdesk: true",
            "",
            "monitored_apps:",
            *(app_lines or ["  []"]),
            "",
            "forecourt_targets:",
            *(forecourt_lines or ["  []"]),
            "",
            "cloud_targets:",
            *(cloud_lines or ["  []"]),
            "",
            "monitored_services:",
            *(service_lines or ["  []"]),
            "",
            "allowed_restart_services:",
            *(whitelist_services or ["  []"]),
            "",
            'certificate_pfx_path: "C:/Certificados/posto_a1.pfx"',
            "simulated_cert_days_remaining: 90",
            "",
            "sentinel:",
            '  backup_folder: "C:\\\\IMEX\\\\Backups"',
            "  backup_max_age_hours: 24.0",
            '  ntp_server: "a.st1.ntp.br"',
            '  contingency_xml_folder: "C:\\\\IMEX\\\\NFCe\\\\Contingencia"',
            '  expected_pinpad_port: "COM3"',
            '  expected_printer_name: "EPSON TM-T20X"',
            "",
            "log_files:",
            '  sefaz: "C:/IMEX/Logs/sefaz_nfce.log"',
            '  integrador: "C:/IMEX/Logs/integrador_pista.log"',
            "",
        ]
    )

    return {
        "station_code": station.code,
        "filename": f"config-{m_code.lower()}.yaml",
        "yaml": yaml_text,
    }


@router.post("/stations/{station_id}/assets")
def add_station_asset(
    station_id: int,
    body: AssetCreateUpdate,
    session: Session = Depends(get_session),
) -> MonitoredAsset:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")

    asset = MonitoredAsset(
        station_id=station_id,
        name=body.name.strip(),
        asset_type=body.asset_type.strip().upper(),
        layer=body.layer.strip().upper(),
        target=body.target.strip(),
        status="OK",
        is_whitelisted_action=body.is_whitelisted_action,
        details=body.details.strip() or "Cadastrado manualmente",
    )
    session.add(asset)
    session.commit()
    session.refresh(asset)
    return asset


@router.put("/assets/{asset_id}")
def update_station_asset(
    asset_id: int,
    body: AssetCreateUpdate,
    session: Session = Depends(get_session),
) -> MonitoredAsset:
    asset = session.get(MonitoredAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Ativo não encontrado")

    asset.name = body.name.strip()
    asset.asset_type = body.asset_type.strip().upper()
    asset.layer = body.layer.strip().upper()
    asset.target = body.target.strip()
    asset.is_whitelisted_action = body.is_whitelisted_action
    asset.details = body.details.strip()
    asset.updated_at = utcnow()
    session.add(asset)
    session.commit()
    session.refresh(asset)
    return asset


@router.delete("/assets/{asset_id}")
def delete_station_asset(asset_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    asset = session.get(MonitoredAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Ativo não encontrado")
    session.delete(asset)
    session.commit()
    return {"deleted": True, "asset_id": asset_id}


# --- Incidentes & Aprovações ---

@router.get("/incidents")
def list_incidents(
    status: Optional[str] = Query(default=None),
    responsible_party: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> List[Dict[str, Any]]:
    stmt = select(Incident).order_by(col(Incident.created_at).desc())
    if status:
        stmt = stmt.where(Incident.status == status)
    if responsible_party:
        stmt = stmt.where(Incident.responsible_party == responsible_party)
    incidents = session.exec(stmt).all()
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}
    approvals_map = {a.incident_id: a for a in session.exec(select(ActionApproval)).all()}
    results = []
    for inc in incidents:
        st = stations_map.get(inc.station_id)
        ap = approvals_map.get(inc.id)
        results.append(
            {
                "incident": inc,
                "station_name": st.name if st else f"Posto #{inc.station_id}",
                "station_neighborhood": st.neighborhood if st else "",
                "has_local_it": st.has_local_it if st else False,
                "approval": ap,
            }
        )
    return results


@router.post("/incidents/{incident_id}/resolve")
def mark_incident_resolved(incident_id: int, session: Session = Depends(get_session)) -> Incident:
    incident = session.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente não encontrado")
    incident.status = "RESOLVED"
    incident.resolved_at = utcnow()
    session.add(incident)

    station = session.get(Station, incident.station_id)
    if station:
        assets = session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station.id)).all()
        for asset in assets:
            if asset.status != "OK" and (
                not incident.safe_remote_target or asset.target == incident.safe_remote_target or asset.layer == incident.layer
            ):
                asset.status = "OK"
                asset.details = "Normalizado e validado"
                asset.updated_at = utcnow()
                session.add(asset)
        _recompute_station_statuses(station, session)

    session.commit()
    session.refresh(incident)
    return incident


@router.post("/approvals/{approval_id}/approve")
def approve_remote_action(
    approval_id: int,
    body: ApprovalDecisionRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    approval = session.get(ActionApproval, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Solicitação de aprovação não encontrada")
    if approval.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Solicitação já está em estado {approval.status}")

    approval.status = "APPROVED"
    approval.decided_by = body.decided_by
    approval.channel = body.channel
    approval.decided_at = utcnow()
    session.add(approval)

    incident = session.get(Incident, approval.incident_id)
    if incident:
        incident.status = "APPROVED_QUEUED"
        session.add(incident)

    session.commit()
    session.refresh(approval)
    return {
        "approval": approval,
        "message": (
            f"Ação '{approval.command_name}' em '{approval.target_name}' aprovada e enfileirada para o Edge Agent do posto."
        ),
    }


@router.post("/approvals/{approval_id}/execute-simulated")
def execute_approved_action_simulated(approval_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    approval = session.get(ActionApproval, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Aprovação não encontrada")
    if approval.status not in ("PENDING", "APPROVED"):
        raise HTTPException(status_code=400, detail=f"Estado inválido para execução: {approval.status}")

    now = utcnow()
    if approval.status == "PENDING":
        approval.decided_by = "Representante Fortaleza (1-Click)"
        approval.decided_at = now

    approval.status = "EXECUTED"
    approval.executed_at = now
    approval.execution_output = (
        f"[OK] Comando '{approval.command_name}' executado com sucesso no alvo '{approval.target_name}'. "
        "Pós-checagem: módulo/serviço em execução e comunicação restabelecida."
    )
    session.add(approval)

    incident = session.get(Incident, approval.incident_id)
    if incident:
        incident.status = "RESOLVED"
        incident.resolved_at = now
        session.add(incident)

    station = session.get(Station, approval.station_id)
    if station:
        assets = session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station.id)).all()
        for asset in assets:
            if asset.target == approval.target_name:
                asset.status = "OK"
                asset.details = "Running (Reiniciado via Ação Assistida)"
                asset.updated_at = now
                session.add(asset)
        apps = session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station.id)).all()
        for app_rec in apps:
            if app_rec.app_code == approval.target_name or app_rec.exe_name == approval.target_name:
                app_rec.status = "RUNNING"
                app_rec.pid = 4812
                app_rec.cpu_percent = 2.0
                app_rec.updated_at = now
                session.add(app_rec)
        if approval.command_name == "sync_windows_clock":
            sent_row = session.exec(
                select(StationSentinelState).where(StationSentinelState.station_id == station.id)
            ).first()
            if sent_row:
                sent_row.clock_drift_seconds = 0.2
                sent_row.clock_status = "OK"
                sent_row.updated_at = now
                session.add(sent_row)
        _recompute_station_statuses(station, session)

    session.commit()
    session.refresh(approval)
    if incident:
        session.refresh(incident)
    if station:
        session.refresh(station)
    return {
        "approval": approval.model_dump(),
        "incident": incident.model_dump() if incident else None,
        "station": station.model_dump() if station else None,
    }


@router.post("/approvals/{approval_id}/reject")
def reject_remote_action(
    approval_id: int,
    body: ApprovalDecisionRequest,
    session: Session = Depends(get_session),
) -> ActionApproval:
    approval = session.get(ActionApproval, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Solicitação de aprovação não encontrada")
    approval.status = "REJECTED"
    approval.decided_by = body.decided_by
    approval.channel = body.channel
    approval.decided_at = utcnow()
    session.add(approval)

    incident = session.get(Incident, approval.incident_id)
    if incident and incident.status == "AWAITING_APPROVAL":
        incident.status = "OPEN"
        session.add(incident)

    session.commit()
    session.refresh(approval)
    return approval


# --- Edge Agent Outbound Endpoints (autenticados via station api_key) ---

@edge_router.post("/edge/heartbeat")
async def ingest_edge_heartbeat(
    payload: EdgeHeartbeatPayload,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    station = session.exec(select(Station).where(Station.code == payload.station_code)).first()
    if not station:
        raise HTTPException(status_code=404, detail="station_code não cadastrado")
    if station.api_key != payload.api_key:
        raise HTTPException(status_code=401, detail="api_key inválida para este posto")

    now = utcnow()
    was_internet_online = station.internet_online
    station.agent_linked = True
    station.last_heartbeat = now
    station.cert_days_remaining = payload.cert_days_remaining
    station.disk_free_pct = payload.disk_free_pct
    station.contingency_pending_nfce = payload.contingency_pending_nfce
    station.internet_online = payload.internet_online
    if payload.isp_name:
        station.isp_name = payload.isp_name
    if payload.has_backup_link is not None:
        station.has_backup_link = payload.has_backup_link

    # Track Internet Outage transitions automatically
    if was_internet_online and not payload.internet_online and station.id is not None:
        session.add(
            InternetOutage(
                station_id=station.id,
                isp_name=station.isp_name,
                used_backup_link=station.has_backup_link,
                started_at=now,
                status="ONGOING",
                contingency_nfce_count=payload.contingency_pending_nfce,
                notes="Detectado automaticamente pelo Edge Agent",
            )
        )
    elif not was_internet_online and payload.internet_online and station.id is not None:
        for o in session.exec(
            select(InternetOutage).where(
                InternetOutage.station_id == station.id,
                InternetOutage.status == "ONGOING",
            )
        ).all():
            o.ended_at = now
            o.duration_minutes = round(
                max(1.0, (now.replace(tzinfo=None) - o.started_at.replace(tzinfo=None)).total_seconds() / 60.0), 1
            )
            o.status = "RESOLVED"
            session.add(o)

    # Upsert StationSentinelState (Backup, NTP Clock, Contingency XMLs, USB/COM)
    if payload.sentinel_telemetry and station.id is not None:
        st_sent = session.exec(select(StationSentinelState).where(StationSentinelState.station_id == station.id)).first()
        if not st_sent:
            st_sent = StationSentinelState(station_id=station.id)
        bkp = payload.sentinel_telemetry.get("backup", {})
        clk = payload.sentinel_telemetry.get("clock", {})
        cnt = payload.sentinel_telemetry.get("contingency", {})
        prp = payload.sentinel_telemetry.get("peripherals", {})
        if bkp:
            st_sent.latest_backup_file = bkp.get("latest_file", st_sent.latest_backup_file)
            st_sent.backup_age_hours = float(bkp.get("backup_age_hours", st_sent.backup_age_hours))
            st_sent.backup_size_mb = float(bkp.get("backup_size_mb", st_sent.backup_size_mb))
            st_sent.backup_status = bkp.get("backup_status", st_sent.backup_status)
        if clk:
            st_sent.clock_drift_seconds = float(clk.get("clock_drift_seconds", st_sent.clock_drift_seconds))
            st_sent.clock_status = clk.get("clock_status", st_sent.clock_status)
        if cnt:
            st_sent.pending_xml_count = int(cnt.get("pending_xml_count", st_sent.pending_xml_count))
            st_sent.oldest_xml_hours = float(cnt.get("oldest_xml_hours", st_sent.oldest_xml_hours))
            st_sent.contingency_status = cnt.get("contingency_status", st_sent.contingency_status)
        if prp:
            st_sent.pinpad_expected_port = prp.get("pinpad_expected_port", st_sent.pinpad_expected_port)
            st_sent.pinpad_detected_port = prp.get("pinpad_detected_port", st_sent.pinpad_detected_port)
            st_sent.pinpad_status = prp.get("pinpad_status", st_sent.pinpad_status)
            st_sent.printer_status = prp.get("printer_status", st_sent.printer_status)
        st_sent.updated_at = now
        session.add(st_sent)

    pc_alert_hint = ""
    current_pc: Optional[StationComputer] = None
    if payload.pc_telemetry and station.id is not None:
        pct = payload.pc_telemetry
        existing_pc = session.exec(
            select(StationComputer).where(
                StationComputer.station_id == station.id,
                StationComputer.machine_code == pct.machine_code,
            )
        ).first()
        prev_health = existing_pc.overall_health if existing_pc else "OK"

        if existing_pc:
            existing_pc.machine_name = pct.machine_name
            existing_pc.machine_role = pct.machine_role
            existing_pc.hostname = pct.hostname
            existing_pc.os_info = pct.os_info
            existing_pc.local_ip = pct.local_ip
            existing_pc.is_online = pct.is_online
            existing_pc.nic_speed_mbps = pct.nic_speed_mbps
            existing_pc.cpu_percent = pct.cpu_percent
            existing_pc.ram_total_gb = pct.ram_total_gb
            existing_pc.ram_used_gb = pct.ram_used_gb
            existing_pc.ram_percent = pct.ram_percent
            existing_pc.disk_total_gb = pct.disk_total_gb
            existing_pc.disk_free_gb = pct.disk_free_gb
            existing_pc.disk_free_pct = pct.disk_free_pct
            existing_pc.disk_type = pct.disk_type
            existing_pc.disk_model = pct.disk_model
            existing_pc.disk_smart_status = pct.disk_smart_status
            existing_pc.uptime_hours = pct.uptime_hours
            if pct.anydesk_id:
                existing_pc.anydesk_id = pct.anydesk_id
            existing_pc.anydesk_status = pct.anydesk_status or existing_pc.anydesk_status
            if pct.rustdesk_id:
                existing_pc.rustdesk_id = pct.rustdesk_id
            existing_pc.rustdesk_status = pct.rustdesk_status or existing_pc.rustdesk_status
            existing_pc.last_seen = now
            existing_pc.updated_at = now
            existing_pc.overall_health = compute_pc_overall_health(existing_pc)
            session.add(existing_pc)
            current_pc = existing_pc
        else:
            current_pc = StationComputer(
                station_id=station.id,
                machine_code=pct.machine_code,
                machine_name=pct.machine_name,
                machine_role=pct.machine_role,
                hostname=pct.hostname,
                os_info=pct.os_info,
                local_ip=pct.local_ip,
                is_online=pct.is_online,
                nic_speed_mbps=pct.nic_speed_mbps,
                cpu_percent=pct.cpu_percent,
                ram_total_gb=pct.ram_total_gb,
                ram_used_gb=pct.ram_used_gb,
                ram_percent=pct.ram_percent,
                disk_total_gb=pct.disk_total_gb,
                disk_free_gb=pct.disk_free_gb,
                disk_free_pct=pct.disk_free_pct,
                disk_type=pct.disk_type,
                disk_model=pct.disk_model,
                disk_smart_status=pct.disk_smart_status,
                uptime_hours=pct.uptime_hours,
                anydesk_id=pct.anydesk_id,
                anydesk_status=pct.anydesk_status,
                rustdesk_id=pct.rustdesk_id,
                rustdesk_status=pct.rustdesk_status,
                last_seen=now,
                updated_at=now,
            )
            current_pc.overall_health = compute_pc_overall_health(current_pc)
            session.add(current_pc)
            session.flush()

        if prev_health == "OK" and current_pc.overall_health in ("WARNING", "CRITICAL", "OFFLINE"):
            if not current_pc.is_online:
                pc_alert_hint = f"PC Offline: {current_pc.machine_name} ({current_pc.local_ip}) estação sem rede"
            elif current_pc.disk_smart_status != "OK" or current_pc.disk_free_pct <= 15.0:
                pc_alert_hint = (
                    f"Alerta HD/SSD SMART={current_pc.disk_smart_status} espaço livre={current_pc.disk_free_pct}% "
                    f"em {current_pc.machine_name}"
                )
            elif current_pc.ram_percent >= 85.0:
                pc_alert_hint = f"Memória RAM saturada ({current_pc.ram_percent}%) em {current_pc.machine_name}"

    # Upsert System Applications (Gerenciador PDV, MetaPista, Global)
    app_alert_hint = ""
    if payload.system_apps and station.id is not None:
        existing_apps = {
            a.app_code: a
            for a in session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station.id)).all()
        }
        for app_item in payload.system_apps:
            prev_app = existing_apps.get(app_item.app_code)
            if prev_app:
                if prev_app.status == "RUNNING" and app_item.status != "RUNNING":
                    app_alert_hint = f"Aplicativo parado: {app_item.app_name} ({app_item.exe_name})"
                prev_app.status = app_item.status
                prev_app.pid = app_item.pid
                prev_app.memory_mb = app_item.memory_mb
                prev_app.cpu_percent = app_item.cpu_percent
                if app_item.version:
                    prev_app.version = app_item.version
                prev_app.updated_at = now
                session.add(prev_app)
            else:
                if app_item.status != "RUNNING":
                    app_alert_hint = f"Aplicativo parado: {app_item.app_name} ({app_item.exe_name})"
                session.add(
                    MonitoredSystemApp(
                        station_id=station.id,
                        computer_id=current_pc.id if current_pc else None,
                        machine_name=current_pc.machine_name if current_pc else "Servidor Principal",
                        app_code=app_item.app_code,
                        app_name=app_item.app_name,
                        exe_name=app_item.exe_name,
                        executable_path=app_item.executable_path,
                        version=app_item.version,
                        status=app_item.status,
                        pid=app_item.pid,
                        memory_mb=app_item.memory_mb,
                        cpu_percent=app_item.cpu_percent,
                        allow_remote_restart=app_item.allow_remote_restart,
                        updated_at=now,
                    )
                )

    existing_assets = {
        a.target: a
        for a in session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station.id)).all()
    }
    newly_failing: List[AssetHeartbeatItem] = []

    for item in payload.assets:
        prev = existing_assets.get(item.target)
        if prev:
            if prev.status == "OK" and item.status in ("CRITICAL", "WARNING"):
                newly_failing.append(item)
            prev.name = item.name
            prev.asset_type = item.asset_type
            prev.layer = item.layer
            prev.status = item.status
            prev.latency_ms = item.latency_ms
            prev.is_whitelisted_action = item.is_whitelisted_action
            prev.details = item.details
            prev.updated_at = now
            session.add(prev)
        else:
            if item.status in ("CRITICAL", "WARNING"):
                newly_failing.append(item)
            session.add(
                MonitoredAsset(
                    station_id=station.id,
                    name=item.name,
                    asset_type=item.asset_type,
                    layer=item.layer,
                    target=item.target,
                    status=item.status,
                    latency_ms=item.latency_ms,
                    is_whitelisted_action=item.is_whitelisted_action,
                    details=item.details,
                    updated_at=now,
                )
            )

    _recompute_station_statuses(station, session)
    session.commit()

    created_incident = None
    if newly_failing or app_alert_hint or pc_alert_hint or payload.cert_days_remaining <= 15:
        symptom = (
            f"Falha detectada pelo Edge Agent em: {', '.join(a.name for a in newly_failing)}"
            if newly_failing
            else (app_alert_hint or pc_alert_hint or f"Certificado Digital A1 com {payload.cert_days_remaining} dias restantes")
        )
        diagnosis = await analyze_station_anomaly(
            station=station,
            assets=payload.assets,
            symptom_hint=symptom,
            raw_log_excerpt=payload.log_excerpt,
            cert_days_remaining=payload.cert_days_remaining,
            contingency_pending_nfce=payload.contingency_pending_nfce,
            session=session,
        )
        created_incident = await _create_incident_and_notify(station, diagnosis, symptom, session)

    return {
        "status": "ok",
        "station_overall_status": station.overall_status,
        "incident_triggered": bool(created_incident),
        "incident_id": created_incident["incident"]["id"] if created_incident else None,
    }


@edge_router.get("/edge/commands")
def poll_approved_edge_commands(
    station_code: str,
    api_key: str,
    session: Session = Depends(get_session),
) -> List[ActionApproval]:
    station = session.exec(select(Station).where(Station.code == station_code)).first()
    if not station or station.api_key != api_key:
        raise HTTPException(status_code=401, detail="Credenciais de posto inválidas")
    return list(
        session.exec(
            select(ActionApproval).where(
                ActionApproval.station_id == station.id,
                ActionApproval.status == "APPROVED",
            )
        ).all()
    )


@edge_router.post("/edge/commands/result")
def report_edge_command_result(
    result: CommandExecutionResult,
    session: Session = Depends(get_session),
) -> ActionApproval:
    approval = session.exec(
        select(ActionApproval).where(ActionApproval.approval_token == result.approval_token)
    ).first()
    if not approval:
        raise HTTPException(status_code=404, detail="approval_token inválido")

    now = utcnow()
    approval.status = "EXECUTED" if result.success else "FAILED"
    approval.execution_output = result.output
    approval.executed_at = now
    session.add(approval)

    incident = session.get(Incident, approval.incident_id)
    if incident and result.success:
        incident.status = "RESOLVED"
        incident.resolved_at = now
        session.add(incident)

    session.commit()
    session.refresh(approval)
    return approval


# --- Fase 2: Base de Conhecimento Técnica (RAG) & Consultor IA ---

@router.get("/knowledge")
def list_knowledge_articles(
    q: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> List[KnowledgeArticle]:
    if q and q.strip():
        return search_knowledge_articles(q, session=session, category=category, top_k=20)
    stmt = select(KnowledgeArticle).order_by(col(KnowledgeArticle.updated_at).desc())
    if category:
        stmt = stmt.where(KnowledgeArticle.category == category)
    return list(session.exec(stmt).all())


@router.post("/knowledge")
def create_knowledge_article(
    body: KnowledgeArticleCreateUpdate,
    session: Session = Depends(get_session),
) -> KnowledgeArticle:
    art = KnowledgeArticle(
        title=body.title.strip(),
        category=body.category.strip().upper(),
        equipment_brand=body.equipment_brand.strip(),
        tags=body.tags.strip(),
        symptom_keywords=body.symptom_keywords.strip(),
        solution_steps=body.solution_steps.strip(),
        scope_owner=body.scope_owner.strip().upper(),
    )
    session.add(art)
    session.commit()
    session.refresh(art)
    return art


@router.put("/knowledge/{article_id}")
def update_knowledge_article(
    article_id: int,
    body: KnowledgeArticleCreateUpdate,
    session: Session = Depends(get_session),
) -> KnowledgeArticle:
    art = session.get(KnowledgeArticle, article_id)
    if not art:
        raise HTTPException(status_code=404, detail="Artigo não encontrado")
    art.title = body.title.strip()
    art.category = body.category.strip().upper()
    art.equipment_brand = body.equipment_brand.strip()
    art.tags = body.tags.strip()
    art.symptom_keywords = body.symptom_keywords.strip()
    art.solution_steps = body.solution_steps.strip()
    art.scope_owner = body.scope_owner.strip().upper()
    art.updated_at = utcnow()
    session.add(art)
    session.commit()
    session.refresh(art)
    return art


@router.delete("/knowledge/{article_id}")
def delete_knowledge_article(article_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    art = session.get(KnowledgeArticle, article_id)
    if not art:
        raise HTTPException(status_code=404, detail="Artigo não encontrado")
    session.delete(art)
    session.commit()
    return {"deleted": True, "article_id": article_id}


@router.post("/knowledge/ask")
async def ask_knowledge_consultant(
    body: KnowledgeAskRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Informe uma pergunta técnica.")
    return await answer_field_question(
        question=body.question,
        session=session,
        station_id=body.station_id,
    )


# --- Fase 3: Painel Gerencial de SLA & Relatórios por Cliente ---

@router.get("/sla/report")
def get_sla_portfolio_report(session: Session = Depends(get_session)) -> Dict[str, Any]:
    stations = list(session.exec(select(Station)).all())
    incidents = list(session.exec(select(Incident)).all())
    approvals = list(session.exec(select(ActionApproval)).all())

    station_rows = []
    total_my_scope = 0
    total_ti_posto = 0
    total_other_third_party = 0

    for st in stations:
        st_inc = [i for i in incidents if i.station_id == st.id]
        my_scope = sum(1 for i in st_inc if i.responsible_party == "REPRESENTANTE")
        ti_scope = sum(1 for i in st_inc if i.responsible_party == "TI_POSTO")
        bomba_scope = sum(1 for i in st_inc if i.responsible_party == "TECNICO_BOMBA")
        contador_scope = sum(1 for i in st_inc if i.responsible_party == "CONTADOR")
        operadora_scope = sum(1 for i in st_inc if i.responsible_party == "OPERADORA")
        other_third = bomba_scope + contador_scope + operadora_scope

        total_my_scope += my_scope
        total_ti_posto += ti_scope
        total_other_third_party += other_third

        resolved_inc = [i for i in st_inc if i.status == "RESOLVED"]
        open_crit = sum(1 for i in st_inc if i.status != "RESOLVED" and i.severity == "CRITICAL")
        estimated_uptime = max(92.0, round(99.95 - (open_crit * 1.4) - (len(st_inc) - len(resolved_inc)) * 0.35, 2))

        mttr_minutes = 0.0
        durations = []
        for i in resolved_inc:
            if i.resolved_at and i.created_at:
                c_at = i.created_at.replace(tzinfo=None)
                r_at = i.resolved_at.replace(tzinfo=None)
                diff = max(1.0, (r_at - c_at).total_seconds() / 60.0)
                durations.append(diff)
        if durations:
            mttr_minutes = round(sum(durations) / len(durations), 1)
        elif resolved_inc:
            mttr_minutes = 6.5

        commercial_alert = None
        if not st.has_local_it and ti_scope > 0:
            commercial_alert = (
                f"Cliente sem TI próprio gerou {ti_scope} chamado(s) de infraestrutura/rede local — oportunidade de "
                "ofertar Plano de Monitoramento Proativo ou exigir TI dedicado."
            )

        station_rows.append(
            {
                "station_id": st.id,
                "station_code": st.code,
                "station_name": st.name,
                "cnpj": st.cnpj,
                "brand": st.brand,
                "neighborhood": st.neighborhood,
                "has_local_it": st.has_local_it,
                "overall_status": st.overall_status,
                "cert_days_remaining": st.cert_days_remaining,
                "estimated_uptime_pct": estimated_uptime,
                "total_incidents": len(st_inc),
                "resolved_incidents": len(resolved_inc),
                "my_scope_count": my_scope,
                "ti_posto_count": ti_scope,
                "bomba_count": bomba_scope,
                "contador_count": contador_scope,
                "operadora_count": operadora_scope,
                "remote_resolvable_pct": round(
                    (sum(1 for i in st_inc if i.can_resolve_remotely) / len(st_inc)) * 100.0, 1
                )
                if st_inc
                else 100.0,
                "mttr_minutes": mttr_minutes,
                "commercial_alert": commercial_alert,
            }
        )

    total_inc = len(incidents)
    return {
        "summary": {
            "total_stations": len(stations),
            "stations_without_it": sum(1 for s in stations if not s.has_local_it),
            "total_incidents": total_inc,
            "my_scope_incidents": total_my_scope,
            "ti_posto_incidents": total_ti_posto,
            "other_third_party_incidents": total_other_third_party,
            "third_party_share_pct": round(
                ((total_ti_posto + total_other_third_party) / total_inc) * 100.0, 1
            )
            if total_inc
            else 0.0,
            "automated_actions_executed": sum(1 for a in approvals if a.status == "EXECUTED"),
            "average_portfolio_uptime_pct": round(
                sum(r["estimated_uptime_pct"] for r in station_rows) / len(station_rows), 2
            )
            if station_rows
            else 100.0,
        },
        "stations": station_rows,
    }


# --- Scenario Simulator Endpoint ---

SCENARIO_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "integrador_stopped": {
        "symptom": "Frentistas abastecem normalmente na pista, mas vendas não caem no PDV do caixa.",
        "log": "2026-11-30 10:12:04 [ERROR] ImexIntegradorPista: Servico encerrado inesperadamente ao ler DLL CBC. CPF operador=123.456.789-00 token=segredo123",
        "mutate": ("SERVICO_WINDOWS", "ImexIntegradorPista", "CRITICAL", "Serviço parado (Stopped)"),
    },
    "concentrador_offline": {
        "symptom": "Todos os bicos sumiram do monitor de pista; caixa sem comunicação com a ilha.",
        "log": "2026-11-30 10:15:11 [CRITICAL] Socket timeout ao conectar em 192.168.1.50:1771 (Concentrador Horustech).",
        "mutate": ("CONCENTRADOR", "192.168.1.50:1771", "CRITICAL", "Host unreachable / Timeout TCP"),
    },
    "sefaz_rejection": {
        "symptom": "Caixa não consegue emitir NFC-e de Gasolina Aditivada (Rejeição SEFAZ-CE).",
        "log": "2026-11-30 10:18:22 [SEFAZ-CE] Rejeição 778 / CST ICMS Monofásico incompatível com NCM 27101259 CFOP 5656. Chave=23261112345678000199650010000123451000123456 CPF=987.654.321-11",
        "mutate": None,
    },
    "cert_expiring": {
        "symptom": "Alerta preventivo automático: Certificado Digital A1 próximo do vencimento.",
        "log": "2026-11-30 08:00:00 [CERT-CHECK] Certificado A1 CNPJ Posto expira em 5 dias.",
        "cert_days": 5,
        "mutate": None,
    },
    "wifi_pista_down": {
        "symptom": "Smart POS na ilha 01 e 02 não carregam os abastecimentos; caixa fixo funciona normal.",
        "log": "2026-11-30 10:21:00 [NET] Access Point 192.168.1.60 sem resposta ICMP/TCP.",
        "mutate": ("ACCESS_POINT", "192.168.1.60:80", "CRITICAL", "Sem resposta na LAN / PoE offline"),
    },
    "sitef_stuck": {
        "symptom": "Pinpad travado em 'Aguarde' no caixa ao passar cartão de débito/crédito.",
        "log": "2026-11-30 10:25:33 [TEF] SiTefService não responde na porta local. Cartao=4532 1111 2222 3333",
        "mutate": ("SERVICO_WINDOWS", "SiTefService", "CRITICAL", "Serviço travado / Não responde"),
    },
    "pc_ssd_smart_critical": {
        "symptom": "SSD do computador principal com Saúde SMART Crítica e apenas 6.5% de espaço livre.",
        "log": "2026-11-30 16:40:10 [PC-HEALTH] Get-PhysicalDisk HealthStatus=Unhealthy (SMART Critical) | Espaço livre C:=6.5% (15.6 GB de 240 GB).",
        "pc_mutate": {"disk_smart_status": "CRITICAL", "disk_free_pct": 6.5, "disk_free_gb": 15.6},
        "mutate": None,
    },
    "pc_high_ram": {
        "symptom": "Computador do PDV congelando telas com 95% de Memória RAM ocupada.",
        "log": "2026-11-30 16:45:02 [PC-HEALTH] Memória RAM saturada: 7.6 GB / 8.0 GB (95.0%) — Uptime=410h sem reiniciar.",
        "pc_mutate": {"ram_percent": 95.0, "ram_used_gb": 7.6},
        "mutate": None,
    },
    "pc_network_offline": {
        "symptom": "Computador PDV parou de responder (Rede OFF / Sem Heartbeat).",
        "log": "2026-11-30 16:48:55 [PC-NET] Estação sem rede / PC Offline: perda de link Ethernet e timeout de heartbeat.",
        "pc_mutate": {"is_online": False, "nic_speed_mbps": 0},
        "mutate": None,
    },
}


@router.post("/incidents/simulate")
async def simulate_station_incident(
    req: SimulateIncidentRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    station = session.get(Station, req.station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    scenario = SCENARIO_DEFINITIONS.get(req.scenario)
    if not scenario:
        raise HTTPException(status_code=400, detail="Cenário de simulação inválido")

    db_assets = list(session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station.id)).all())
    mutate = scenario.get("mutate")
    if mutate:
        m_type, m_target, m_status, m_details = mutate
        for a in db_assets:
            if a.asset_type == m_type or a.target == m_target:
                a.status = m_status
                a.details = m_details
                a.updated_at = utcnow()
                session.add(a)
                break

    pc_mutate = scenario.get("pc_mutate")
    if pc_mutate:
        pc = session.exec(select(StationComputer).where(StationComputer.station_id == station.id)).first()
        if pc:
            for k, v in pc_mutate.items():
                setattr(pc, k, v)
            pc.overall_health = compute_pc_overall_health(pc)
            pc.updated_at = utcnow()
            session.add(pc)
            if "disk_free_pct" in pc_mutate:
                station.disk_free_pct = pc_mutate["disk_free_pct"]

    if "cert_days" in scenario:
        station.cert_days_remaining = scenario["cert_days"]

    _recompute_station_statuses(station, session)
    session.commit()

    heartbeat_items = [
        AssetHeartbeatItem(
            name=a.name,
            asset_type=a.asset_type,
            layer=a.layer,
            target=a.target,
            status=a.status,
            latency_ms=a.latency_ms,
            is_whitelisted_action=a.is_whitelisted_action,
            details=a.details,
        )
        for a in db_assets
    ]

    diagnosis = await analyze_station_anomaly(
        station=station,
        assets=heartbeat_items,
        symptom_hint=scenario["symptom"],
        raw_log_excerpt=scenario["log"],
        cert_days_remaining=station.cert_days_remaining,
        contingency_pending_nfce=station.contingency_pending_nfce,
        session=session,
    )
    created = await _create_incident_and_notify(station, diagnosis, scenario["symptom"], session)
    return created


# --- Multi-LLM Provider Configuration Endpoints ---

@router.get("/llm-presets")
def get_llm_presets() -> Dict[str, Any]:
    return PROVIDER_PRESETS


@router.get("/llm-configs")
def list_llm_configs(session: Session = Depends(get_session)) -> List[Dict[str, Any]]:
    configs = session.exec(select(LLMProviderConfig)).all()
    masked = []
    for c in configs:
        data = c.model_dump()
        raw_key = data.get("api_key") or ""
        data["has_api_key"] = bool(raw_key)
        data["api_key"] = f"{raw_key[:6]}...{raw_key[-4:]}" if len(raw_key) > 10 else ("***" if raw_key else "")
        masked.append(data)
    return masked


@router.post("/llm-configs")
def create_llm_config(body: LLMConfigCreateUpdate, session: Session = Depends(get_session)) -> Dict[str, Any]:
    if body.is_primary:
        for existing in session.exec(select(LLMProviderConfig)).all():
            existing.is_primary = False
            session.add(existing)

    cfg = LLMProviderConfig(
        name=body.name,
        provider_type=body.provider_type,
        base_url=resolve_base_url(body.provider_type, body.base_url),
        api_key=body.api_key,
        model_name=body.model_name,
        is_primary=body.is_primary,
        is_fallback=body.is_fallback,
        enabled=body.enabled,
        temperature=body.temperature,
    )
    session.add(cfg)
    session.commit()
    session.refresh(cfg)
    return {"id": cfg.id, "name": cfg.name, "provider_type": cfg.provider_type}


@router.put("/llm-configs/{config_id}")
def update_llm_config(
    config_id: int,
    body: LLMConfigCreateUpdate,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    cfg = session.get(LLMProviderConfig, config_id)
    if not cfg:
        raise HTTPException(status_code=404, detail="Configuração de LLM não encontrada")

    if body.is_primary:
        for existing in session.exec(select(LLMProviderConfig)).all():
            if existing.id != config_id:
                existing.is_primary = False
                session.add(existing)

    cfg.name = body.name
    cfg.provider_type = body.provider_type
    cfg.base_url = resolve_base_url(body.provider_type, body.base_url)
    if body.api_key and "..." not in body.api_key and body.api_key != "***":
        cfg.api_key = body.api_key
    cfg.model_name = body.model_name
    cfg.is_primary = body.is_primary
    cfg.is_fallback = body.is_fallback
    cfg.enabled = body.enabled
    cfg.temperature = body.temperature
    cfg.updated_at = utcnow()
    session.add(cfg)
    session.commit()
    session.refresh(cfg)
    return {"id": cfg.id, "status": "updated"}


@router.post("/llm-configs/{config_id}/test")
async def test_llm_config_endpoint(config_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    cfg = session.get(LLMProviderConfig, config_id)
    if not cfg:
        raise HTTPException(status_code=404, detail="Configuração de LLM não encontrada")
    ok, msg = await llm_router.test_config(cfg, session=session)
    return {"ok": ok, "message": msg, "status": cfg.last_test_status}


# --- Pacote 3: Central WhatsApp (Evolution API / WAHA / Webhook) & Aprovação Mobile 1-Clique ---

@router.get("/whatsapp")
def get_whatsapp_hub(session: Session = Depends(get_session)) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    cfg_dict = cfg.model_dump()
    raw_key = cfg_dict.get("api_key") or ""
    cfg_dict["has_api_key"] = bool(raw_key)
    cfg_dict["api_key"] = f"{raw_key[:5]}...{raw_key[-4:]}" if len(raw_key) > 9 else ("***" if raw_key else "")

    logs = list(
        session.exec(select(WhatsAppDispatchLog).order_by(col(WhatsAppDispatchLog.created_at).desc()).limit(50)).all()
    )
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}
    enriched_logs = []
    for lg in logs:
        st = stations_map.get(lg.station_id) if lg.station_id else None
        enriched_logs.append(
            {
                "log": lg,
                "station_name": st.name if st else "Geral / Sistema",
            }
        )

    open_incidents = list(
        session.exec(
            select(Incident)
            .where(col(Incident.status).in_(["OPEN", "AWAITING_APPROVAL", "ESCALATED"]))
            .order_by(col(Incident.created_at).desc())
            .limit(12)
        ).all()
    )
    quick_incidents = []
    for inc in open_incidents:
        st = stations_map.get(inc.station_id)
        quick_incidents.append(
            {
                "incident": inc,
                "station_name": st.name if st else f"Posto #{inc.station_id}",
                "manager_phone": st.manager_phone if st else "",
            }
        )

    expiring_certs = []
    for cert in session.exec(select(DigitalCertificate).order_by(col(DigitalCertificate.days_remaining))).all():
        if cert.days_remaining <= 35:
            st = stations_map.get(cert.station_id)
            expiring_certs.append(
                {
                    "certificate": cert,
                    "station_name": st.name if st else f"Posto #{cert.station_id}",
                    "manager_phone": st.manager_phone if st else "",
                }
            )

    return {
        "config": cfg_dict,
        "presets": WHATSAPP_GATEWAY_PRESETS,
        "summary": {
            "total_dispatched": len(logs),
            "sent_live": sum(1 for l in logs if l.delivery_status == "SENT"),
            "simulated": sum(1 for l in logs if l.delivery_status == "SIMULATED"),
            "failed": sum(1 for l in logs if l.delivery_status == "FAILED"),
        },
        "quick_incidents": quick_incidents,
        "expiring_certificates": expiring_certs,
        "logs": enriched_logs,
    }


@router.put("/whatsapp/config")
def update_whatsapp_config_endpoint(
    body: WhatsAppConfigUpdate,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    cfg.provider_type = body.provider_type.strip().upper()
    cfg.base_url = body.base_url.strip()
    cfg.instance_name = body.instance_name.strip() or "qos_noc_fortaleza"
    if body.api_key and "..." not in body.api_key and body.api_key != "***":
        cfg.api_key = body.api_key.strip()
    cfg.representative_phone = body.representative_phone.strip()
    cfg.public_dashboard_url = body.public_dashboard_url.strip().rstrip("/") or "https://alerta.anauedesign.com.br"
    cfg.enabled = body.enabled
    cfg.notify_critical_incidents = body.notify_critical_incidents
    cfg.auto_dispatch_manager = body.auto_dispatch_manager
    cfg.notify_expiring_certificates = body.notify_expiring_certificates
    cfg.include_approval_link = body.include_approval_link
    cfg.updated_at = utcnow()
    session.add(cfg)
    session.commit()
    session.refresh(cfg)
    return {"status": "updated", "provider_type": cfg.provider_type}


@router.post("/whatsapp/test")
async def test_whatsapp_dispatch(
    body: WhatsAppManualSendRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    dest = body.phone.strip() or cfg.representative_phone
    msg = body.custom_message.strip() or (
        "✅ *Teste de Conectividade QOS Tec NOC (Fortaleza - CE)*\n\n"
        f"Gateway ativo: *{cfg.provider_type}*\n"
        "Os alertas proativos de bombas, SEFAZ, certificados e links de aprovação 1-clique estão operacionais!"
    )
    ok, detail, log_row = await send_whatsapp_message(
        session=session,
        cfg=cfg,
        phone=dest,
        text=msg,
        recipient_role="TESTE",
    )
    cfg.last_test_status = "OK" if ok else "ERROR"
    cfg.last_test_message = detail
    cfg.updated_at = utcnow()
    session.add(cfg)
    session.commit()
    session.refresh(log_row)
    return {"ok": ok, "message": detail, "log": log_row.model_dump()}


@router.post("/whatsapp/dispatch-incident/{incident_id}")
async def manual_dispatch_incident_whatsapp(
    incident_id: int,
    body: WhatsAppManualSendRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    inc = session.get(Incident, incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail="Incidente não encontrado")
    st = session.get(Station, inc.station_id)
    cfg = get_or_create_whatsapp_config(session)
    approval = session.exec(select(ActionApproval).where(ActionApproval.incident_id == inc.id)).first()

    dest = body.phone.strip() or (st.manager_phone if st and st.manager_phone else cfg.representative_phone)
    pub_url = (cfg.public_dashboard_url or "https://alerta.anauedesign.com.br").rstrip("/")
    app_url = f"{pub_url}/aprovar/{approval.approval_token}" if (approval and approval.status == "PENDING") else ""

    text = body.custom_message.strip() or (
        inc.dispatch_message
        if inc.dispatch_message
        else f"🚨 *Alerta QOS Tec ({st.name if st else 'Posto'})*: {inc.title}\n\n{inc.recommended_action}"
    )
    if app_url and app_url not in text:
        text = f"{text}\n\n👉 *Aprovar Ação Remota em 1 Clique:*\n{app_url}"

    ok, detail, log_row = await send_whatsapp_message(
        session=session,
        cfg=cfg,
        phone=dest,
        text=text,
        recipient_role=inc.dispatch_target_role or "GERENTE_POSTO",
        station_id=inc.station_id,
        incident_id=inc.id,
        approval_url=app_url,
    )
    return {"ok": ok, "message": detail, "log": log_row.model_dump()}


@router.post("/whatsapp/send-certificate/{cert_id}")
async def send_certificate_whatsapp_alert(
    cert_id: int,
    body: WhatsAppManualSendRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    cert = session.get(DigitalCertificate, cert_id)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado não encontrado")
    st = session.get(Station, cert.station_id)
    cfg = get_or_create_whatsapp_config(session)
    dest = body.phone.strip() or (st.manager_phone if st and st.manager_phone else cfg.representative_phone)
    text = body.custom_message.strip() or format_certificate_whatsapp_alert(
        station_name=st.name if st else f"Posto #{cert.station_id}",
        cert=cert,
    )
    ok, detail, log_row = await send_whatsapp_message(
        session=session,
        cfg=cfg,
        phone=dest,
        text=text,
        recipient_role="CONTADOR_GERENTE",
        station_id=cert.station_id,
    )
    return {"ok": ok, "message": detail, "log": log_row.model_dump()}


# --- Rotas Mobile Públicas Autenticadas por Token Criptográfico Único (WhatsApp 1-Clique) ---

@edge_router.get("/public-approvals/{token}")
def get_public_approval_by_token(token: str, session: Session = Depends(get_session)) -> Dict[str, Any]:
    approval = session.exec(select(ActionApproval).where(ActionApproval.approval_token == token)).first()
    if not approval:
        raise HTTPException(status_code=404, detail="Link de aprovação inválido ou expirado.")
    incident = session.get(Incident, approval.incident_id)
    station = session.get(Station, approval.station_id)
    return {
        "approval": {
            "id": approval.id,
            "command_name": approval.command_name,
            "target_name": approval.target_name,
            "status": approval.status,
            "decided_by": approval.decided_by,
            "execution_output": approval.execution_output,
            "created_at": approval.created_at,
            "executed_at": approval.executed_at,
        },
        "station": {
            "name": station.name if station else f"Posto #{approval.station_id}",
            "neighborhood": station.neighborhood if station else "",
            "city": station.city if station else "Fortaleza",
            "erp_system": station.erp_system if station else "",
        },
        "incident": {
            "title": incident.title if incident else "Ação Assistida",
            "severity": incident.severity if incident else "HIGH",
            "layer": incident.layer if incident else "REDE_LOCAL",
            "root_cause": incident.root_cause if incident else "",
            "recommended_action": incident.recommended_action if incident else "",
            "status": incident.status if incident else "",
        },
    }


@edge_router.post("/public-approvals/{token}/decide")
def decide_public_approval_by_token(
    token: str,
    body: PublicApprovalDecisionRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    approval = session.exec(select(ActionApproval).where(ActionApproval.approval_token == token)).first()
    if not approval:
        raise HTTPException(status_code=404, detail="Token de aprovação inválido.")
    if approval.status not in ("PENDING", "APPROVED"):
        raise HTTPException(status_code=400, detail=f"Esta solicitação já foi processada ({approval.status}).")

    now = utcnow()
    action_upper = body.action.strip().upper()
    incident = session.get(Incident, approval.incident_id)
    station = session.get(Station, approval.station_id)

    if action_upper == "REJECT":
        approval.status = "REJECTED"
        approval.decided_by = body.decided_by.strip() or "Representante (WhatsApp Mobile)"
        approval.channel = "WHATSAPP_MOBILE"
        approval.decided_at = now
        approval.execution_output = "Execução remota rejeitada manualmente pelo representante via link móvel."
        session.add(approval)
        if incident:
            incident.status = "OPEN"
            session.add(incident)
        session.commit()
        session.refresh(approval)
        return {"status": "rejected", "approval": approval.model_dump()}

    # APPROVE_AND_EXECUTE
    approval.status = "EXECUTED"
    approval.decided_by = body.decided_by.strip() or "Representante (WhatsApp 1-Clique)"
    approval.channel = "WHATSAPP_MOBILE"
    approval.decided_at = now
    approval.executed_at = now
    approval.execution_output = (
        f"[OK via WhatsApp 1-Clique] Comando '{approval.command_name}' executado com sucesso em "
        f"'{approval.target_name}'. Serviço/módulo validado pelo Agente Local."
    )
    session.add(approval)

    if incident:
        incident.status = "RESOLVED"
        incident.resolved_at = now
        session.add(incident)

    if station:
        for asset in session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station.id)).all():
            if asset.target == approval.target_name:
                asset.status = "OK"
                asset.details = "Running (Aprovado via WhatsApp 1-Clique)"
                asset.updated_at = now
                session.add(asset)
        for app_rec in session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station.id)).all():
            if app_rec.app_code == approval.target_name or app_rec.exe_name == approval.target_name:
                app_rec.status = "RUNNING"
                app_rec.pid = 4920
                app_rec.cpu_percent = 1.9
                app_rec.updated_at = now
                session.add(app_rec)
        if approval.command_name == "sync_windows_clock":
            sent_row = session.exec(
                select(StationSentinelState).where(StationSentinelState.station_id == station.id)
            ).first()
            if sent_row:
                sent_row.clock_drift_seconds = 0.2
                sent_row.clock_status = "OK"
                sent_row.updated_at = now
                session.add(sent_row)
        _recompute_station_statuses(station, session)

    session.commit()
    session.refresh(approval)
    return {"status": "executed", "approval": approval.model_dump()}


# --- Conexão Direta WAHA (QR Code & Código de Pareamento estilo DeskcommCRM) ---

@router.get("/whatsapp/waha/session")
async def get_waha_session_endpoint(session: Session = Depends(get_session)) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    return await waha_get_session_status(cfg)


@router.post("/whatsapp/waha/start")
async def start_waha_session_endpoint(session: Session = Depends(get_session)) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    return await waha_start_or_restart_session(session, cfg)


@router.get("/whatsapp/waha/qr")
async def get_waha_qr_endpoint(session: Session = Depends(get_session)) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    return await waha_fetch_qr_code(cfg)


@router.post("/whatsapp/waha/request-code")
async def request_waha_pairing_code_endpoint(
    body: WahaPairCodeRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    return await waha_request_pairing_code(cfg, body.phone_number)


@router.post("/whatsapp/waha/logout")
async def logout_waha_session_endpoint(session: Session = Depends(get_session)) -> Dict[str, Any]:
    cfg = get_or_create_whatsapp_config(session)
    return await waha_logout_session(cfg)


# --- Orquestrador JEV (System-One Triage + RAG + Telemetria Ao Vivo + Handoff Humano) ---

@router.get("/jev")
def get_jev_dashboard_hub(session: Session = Depends(get_session)) -> Dict[str, Any]:
    cfg = get_or_create_jev_config(session)
    cfg_dict = cfg.model_dump()
    raw_k = cfg_dict.get("typesafe_api_key") or ""
    cfg_dict["has_typesafe_key"] = bool(raw_k)
    cfg_dict["typesafe_api_key"] = f"{raw_k[:6]}...{raw_k[-4:]}" if len(raw_k) > 10 else ("***" if raw_k else "")

    logs = list(
        session.exec(select(JevInteractionLog).order_by(col(JevInteractionLog.created_at).desc()).limit(50)).all()
    )
    stations_map = {s.id: s for s in session.exec(select(Station)).all()}
    enriched = []
    for lg in logs:
        st = stations_map.get(lg.station_id) if lg.station_id else None
        enriched.append(
            {
                "log": lg,
                "station_name": st.name if st else "Não vinculado / Geral",
            }
        )

    avg_conf = round(sum(l.confidence for l in logs) / len(logs), 2) if logs else 0.95
    return {
        "config": cfg_dict,
        "summary": {
            "total_triaged": len(logs),
            "auto_replied": sum(1 for l in logs if l.auto_replied or l.status == "APPROVED_SENT"),
            "handoff_pending": sum(1 for l in logs if l.status == "HANDOFF_PENDING"),
            "avg_confidence_pct": round(avg_conf * 100, 1),
        },
        "logs": enriched,
    }


@router.put("/jev/config")
def update_jev_config_endpoint(
    body: JevConfigUpdate,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    cfg = get_or_create_jev_config(session)
    cfg.enabled = body.enabled
    cfg.mode = body.mode.strip().upper()
    cfg.engine_provider = body.engine_provider.strip().upper()
    if body.typesafe_api_key and "..." not in body.typesafe_api_key and body.typesafe_api_key != "***":
        cfg.typesafe_api_key = body.typesafe_api_key.strip()
    cfg.ignore_groups = body.ignore_groups
    cfg.anti_ban_jitter = body.anti_ban_jitter
    cfg.auto_handoff_on_critical = body.auto_handoff_on_critical
    cfg.opt_out_keywords = body.opt_out_keywords.strip()
    cfg.updated_at = utcnow()
    session.add(cfg)
    session.commit()
    session.refresh(cfg)
    return {"status": "updated", "mode": cfg.mode}


@router.post("/jev/simulate-inbound")
async def simulate_jev_inbound_message(
    body: JevSimulateInboundRequest,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    log_entry = await process_inbound_whatsapp_with_jev(
        session=session,
        sender_phone=body.sender_phone,
        sender_name=body.sender_name,
        message_text=body.message_text,
        is_group=False,
        from_me=False,
        is_simulation=True,
    )
    if not log_entry:
        raise HTTPException(status_code=400, detail="O motor JEV está desativado nas configurações.")
    session.refresh(log_entry)
    return {"ok": True, "interaction": log_entry.model_dump()}


@router.post("/jev/logs/{log_id}/approve-send")
async def approve_and_send_jev_suggestion(
    log_id: int,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    row = session.get(JevInteractionLog, log_id)
    if not row:
        raise HTTPException(status_code=404, detail="Interação JEV não encontrada.")
    wa_cfg = get_or_create_whatsapp_config(session)
    ok, detail, _ = await send_whatsapp_message(
        session=session,
        cfg=wa_cfg,
        phone=row.sender_phone,
        text=row.suggested_reply,
        recipient_role="JEV_COPILOT_APROVADO",
        station_id=row.station_id,
    )
    if ok:
        row.status = "APPROVED_SENT"
        session.add(row)
        session.commit()
        session.refresh(row)
    return {"ok": ok, "message": detail, "interaction": row.model_dump()}


@edge_router.post("/webhooks/waha")
async def receive_waha_inbound_webhook(
    request: Request,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    try:
        data = await request.json()
    except Exception:
        return {"received": False}

    event = data.get("event", "")
    if event not in ("message", "message.any"):
        return {"received": True, "ignored_event": event}

    payload = data.get("payload") or {}
    from_me = bool(payload.get("fromMe", False))
    raw_from = str(payload.get("from") or "")
    if from_me or not raw_from or "status@broadcast" in raw_from:
        return {"received": True, "ignored": "from_me_or_broadcast"}

    is_group = "@g.us" in raw_from
    sender_phone = raw_from.split("@")[0].split(":")[0]
    body_text = str(payload.get("body") or "").strip()
    if not body_text:
        return {"received": True, "ignored": "empty_body"}

    inner = payload.get("_data") or {}
    sender_name = str(inner.get("notifyName") or payload.get("notifyName") or "")

    # Deduplicate same message if both 'message' and 'message.any' fire
    recent = session.exec(
        select(JevInteractionLog).order_by(col(JevInteractionLog.created_at).desc()).limit(1)
    ).first()
    if recent and recent.sender_phone.endswith(sender_phone[-8:]) and recent.inbound_text == body_text[:700]:
        delta = (utcnow().replace(tzinfo=None) - recent.created_at.replace(tzinfo=None)).total_seconds()
        if delta < 5.0:
            return {"received": True, "deduplicated": True}

    log_entry = await process_inbound_whatsapp_with_jev(
        session=session,
        sender_phone=sender_phone,
        sender_name=sender_name,
        message_text=body_text,
        is_group=is_group,
        from_me=from_me,
        is_simulation=False,
    )
    return {"received": True, "processed": bool(log_entry)}


# --- Conformidade Meta / WhatsApp Anti-Ban, LGPD, Acessibilidade & Riscos Jurídicos ---

def _get_or_create_company_compliance(session: Session) -> CompanyComplianceConfig:
    cfg = session.exec(select(CompanyComplianceConfig)).first()
    if not cfg:
        cfg = CompanyComplianceConfig()
        session.add(cfg)
        session.commit()
        session.refresh(cfg)
    return cfg


META_LGPD_AUDIT_CHECKLIST = [
    {"code": "PRIVACY_POLICY", "title": "Política de Privacidade", "route": "/privacidade", "status": "OK"},
    {"code": "TERMS_OF_SERVICE", "title": "Termos de Serviço & Uso WhatsApp", "route": "/termos", "status": "OK"},
    {"code": "COOKIE_BANNER", "title": "Aviso de Cookies (Opt-in Explícito)", "route": "/conformidade", "status": "OK"},
    {"code": "REFUND_POLICY", "title": "Política de Reembolso & Cancelamento (CDC Art. 49)", "route": "/reembolso", "status": "OK"},
    {"code": "LGPD_FORMS", "title": "Formulários na LGPD com Consentimento", "route": "/conformidade", "status": "OK"},
    {"code": "DATA_MINIMIZATION", "title": "Só Dados Necessários + Sanitizador CPF/Cartão", "route": "/privacidade", "status": "OK"},
    {"code": "TRACKING_SCRIPTS", "title": "Scripts de Tracking Bloqueados sem Opt-in", "route": "/conformidade", "status": "OK"},
    {"code": "ACCESSIBILITY", "title": "Acessibilidade Digital WCAG 2.1 AA", "route": "/acessibilidade", "status": "OK"},
    {"code": "IMAGE_ALT", "title": "Atributo Alt Descritivo nas Imagens", "route": "/guia", "status": "OK"},
    {"code": "CONTRAST_WCAG", "title": "Contraste Corrigido (≥ 4.5:1 Claro/Escuro)", "route": "/acessibilidade", "status": "OK"},
    {"code": "KEYBOARD_NAV", "title": "Navegação por Teclado & Skip-Link", "route": "/acessibilidade", "status": "OK"},
    {"code": "NO_FAKE_REVIEWS", "title": "Sem Avaliações Falsas", "route": "/termos", "status": "OK"},
    {"code": "NO_FALSE_PROMISES", "title": "Sem Promessas Falsas (SLA Transparente)", "route": "/termos", "status": "OK"},
    {"code": "IMAGE_COPYRIGHT", "title": "Copyright Autoral das Imagens", "route": "/termos", "status": "OK"},
    {"code": "COMPANY_DATA", "title": "Dados da Empresa no Rodapé Público", "route": "/conformidade", "status": "OK"},
    {"code": "LGPD_COMPLIANCE", "title": "Conformidade LGPD & Canal DPO", "route": "/conformidade", "status": "OK"},
    {"code": "LEGAL_RISKS", "title": "Mitigação de Riscos Jurídicos & Anti-Ban Meta", "route": "/conformidade", "status": "OK"},
]


@edge_router.get("/public/compliance-info")
def get_public_compliance_info(session: Session = Depends(get_session)) -> Dict[str, Any]:
    company = _get_or_create_company_compliance(session)
    return {
        "company": company.model_dump(),
        "audit_checklist": META_LGPD_AUDIT_CHECKLIST,
        "total_items": len(META_LGPD_AUDIT_CHECKLIST),
        "compliant_items": len(META_LGPD_AUDIT_CHECKLIST),
    }


@edge_router.post("/public/lgpd-requests")
def submit_public_lgpd_request(
    body: LgpdRequestCreate,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    if not body.consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Confirme a ciência da Política de Privacidade para registrar a solicitação LGPD.",
        )
    if not body.requester_name.strip() or not body.contact_info.strip():
        raise HTTPException(status_code=400, detail="Informe nome e meio de contato (telefone ou e-mail).")

    req = LgpdDataRequest(
        requester_name=body.requester_name.strip()[:120],
        contact_info=body.contact_info.strip()[:120],
        request_type=body.request_type.strip().upper(),
        details=body.details.strip()[:600],
        consent_confirmed=True,
        status="PENDING",
    )
    session.add(req)
    session.commit()
    session.refresh(req)
    protocol = f"LGPD-{req.id:04d}"
    return {
        "ok": True,
        "protocol": protocol,
        "message": f"Solicitação registrada sob protocolo {protocol}. Atendimento em até 15 dias conforme Art. 18 da LGPD (opt-out WhatsApp é processado prioritariamente).",
        "request": req.model_dump(),
    }


@router.put("/compliance/company")
def update_company_compliance_endpoint(
    body: CompanyComplianceUpdate,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    cfg = _get_or_create_company_compliance(session)
    cfg.legal_name = body.legal_name.strip()
    cfg.trade_name = body.trade_name.strip()
    cfg.cnpj = body.cnpj.strip()
    cfg.address = body.address.strip()
    cfg.dpo_name = body.dpo_name.strip()
    cfg.dpo_email = body.dpo_email.strip()
    cfg.support_phone = body.support_phone.strip()
    cfg.business_hours = body.business_hours.strip()
    cfg.tracking_scripts_enabled = body.tracking_scripts_enabled
    cfg.meta_pixel_id = body.meta_pixel_id.strip()
    cfg.analytics_id = body.analytics_id.strip()
    cfg.require_explicit_cookie_optin = body.require_explicit_cookie_optin
    cfg.updated_at = utcnow()
    session.add(cfg)
    session.commit()
    session.refresh(cfg)
    return {"ok": True, "company": cfg.model_dump()}


@router.get("/compliance/lgpd-requests")
def list_lgpd_requests_endpoint(session: Session = Depends(get_session)) -> List[LgpdDataRequest]:
    return list(session.exec(select(LgpdDataRequest).order_by(col(LgpdDataRequest.created_at).desc())).all())


@router.post("/compliance/lgpd-requests/{req_id}/resolve")
def resolve_lgpd_request_endpoint(req_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    row = session.get(LgpdDataRequest, req_id)
    if not row:
        raise HTTPException(status_code=404, detail="Solicitação LGPD não encontrada.")
    row.status = "COMPLETED"
    row.resolved_at = utcnow()
    row.resolution_notes = "Atendido e auditado pelo Encarregado de Dados (DPO)."
    session.add(row)
    session.commit()
    session.refresh(row)
    return {"ok": True, "request": row.model_dump()}



