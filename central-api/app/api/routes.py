import secrets
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, col, select

from app.agents.orchestrator import analyze_station_anomaly
from app.database import get_session
from app.llm.router import PROVIDER_PRESETS, llm_router, resolve_base_url
from app.models import (
    ActionApproval,
    ApprovalDecisionRequest,
    AssetHeartbeatItem,
    CommandExecutionResult,
    EdgeHeartbeatPayload,
    Incident,
    LLMConfigCreateUpdate,
    LLMProviderConfig,
    MonitoredAsset,
    SimulateIncidentRequest,
    Station,
    utcnow,
)
from app.services.telegram_bot import telegram_service


router = APIRouter(prefix="/api/v1")


def _compute_layer_status(assets: List[MonitoredAsset], layer: str) -> str:
    layer_assets = [a for a in assets if a.layer == layer]
    if any(a.status == "CRITICAL" for a in layer_assets):
        return "CRITICAL"
    if any(a.status == "WARNING" for a in layer_assets):
        return "WARNING"
    return "OK"


def _recompute_station_statuses(station: Station, session: Session) -> None:
    assets = list(session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station.id)).all())
    station.pista_status = _compute_layer_status(assets, "PISTA")
    station.rede_status = _compute_layer_status(assets, "REDE_LOCAL")
    station.nuvem_status = _compute_layer_status(assets, "NUVEM_FISCAL")
    if station.cert_days_remaining <= 0:
        station.nuvem_status = "CRITICAL"
    elif station.cert_days_remaining <= 15 and station.nuvem_status == "OK":
        station.nuvem_status = "WARNING"

    statuses = {station.pista_status, station.rede_status, station.nuvem_status}
    if "CRITICAL" in statuses:
        station.overall_status = "CRITICAL" if station.pista_status == "CRITICAL" else "DEGRADED"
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
    return {
        "incident": incident.model_dump(),
        "approval": approval.model_dump() if approval else None,
    }


@router.get("/overview")
def get_noc_overview(session: Session = Depends(get_session)) -> Dict[str, Any]:
    stations = session.exec(select(Station)).all()
    open_incidents = session.exec(
        select(Incident).where(col(Incident.status).in_(["OPEN", "AWAITING_APPROVAL", "APPROVED_QUEUED", "ESCALATED"]))
    ).all()
    pending_approvals = session.exec(
        select(ActionApproval).where(ActionApproval.status == "PENDING")
    ).all()
    expiring_certs = [s for s in stations if s.cert_days_remaining <= 15]
    primary_llm = session.exec(
        select(LLMProviderConfig).where(LLMProviderConfig.is_primary == True)  # noqa: E712
    ).first()

    return {
        "kpis": {
            "total_stations": len(stations),
            "stations_healthy": sum(1 for s in stations if s.overall_status == "ONLINE"),
            "open_incidents": len(open_incidents),
            "my_scope_incidents": sum(1 for i in open_incidents if i.responsible_party == "REPRESENTANTE"),
            "third_party_incidents": sum(1 for i in open_incidents if i.responsible_party != "REPRESENTANTE"),
            "pending_approvals": len(pending_approvals),
            "expiring_certificates": len(expiring_certs),
        },
        "active_llm": {
            "name": primary_llm.name if primary_llm else "Motor Determinístico Local",
            "provider_type": primary_llm.provider_type if primary_llm else "rule_based",
            "model_name": primary_llm.model_name if primary_llm else "qos-3-layer-specialist-v1",
            "has_api_key": bool(primary_llm and primary_llm.api_key),
        },
        "telegram_configured": telegram_service.is_configured,
        "stations": stations,
    }


@router.get("/stations")
def list_stations(session: Session = Depends(get_session)) -> List[Station]:
    return list(session.exec(select(Station)).all())


@router.get("/stations/{station_id}")
def get_station_detail(station_id: int, session: Session = Depends(get_session)) -> Dict[str, Any]:
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Posto não encontrado")
    assets = session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == station_id)).all()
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
        "assets": assets,
        "incidents": incidents,
        "approvals": approvals,
    }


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
    approvals_map = {
        a.incident_id: a
        for a in session.exec(select(ActionApproval)).all()
    }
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

    # Restore affected asset in demo/state if applicable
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
    """Allow immediate simulated execution from Dashboard when Edge Agent is not actively polling."""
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
        "Pós-checagem: serviço Running e comunicação com PDV restabelecida."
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


# --- Edge Agent Outbound Endpoints ---

@router.post("/edge/heartbeat")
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
    station.last_heartbeat = now
    station.cert_days_remaining = payload.cert_days_remaining
    station.disk_free_pct = payload.disk_free_pct
    station.contingency_pending_nfce = payload.contingency_pending_nfce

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
    if newly_failing or payload.cert_days_remaining <= 15:
        symptom = (
            f"Falha detectada pelo Edge Agent em: {', '.join(a.name for a in newly_failing)}"
            if newly_failing
            else f"Certificado Digital A1 com {payload.cert_days_remaining} dias restantes"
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


@router.get("/edge/commands")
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


@router.post("/edge/commands/result")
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


# --- Scenario Simulator Endpoint ---

SCENARIO_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "integrador_stopped": {
        "symptom": "Frentistas abastecem normalmente na pista, mas vendas não caem no PDV do caixa.",
        "log": "2026-11-28 10:12:04 [ERROR] ImexIntegradorPista: Servico encerrado inesperadamente ao ler DLL CBC. CPF operador=123.456.789-00 token=segredo123",
        "mutate": ("SERVICO_WINDOWS", "ImexIntegradorPista", "CRITICAL", "Serviço parado (Stopped)"),
    },
    "concentrador_offline": {
        "symptom": "Todos os bicos sumiram do monitor de pista; caixa sem comunicação com a ilha.",
        "log": "2026-11-28 10:15:11 [CRITICAL] Socket timeout ao conectar em 192.168.1.50:1771 (Concentrador Horustech).",
        "mutate": ("CONCENTRADOR", "192.168.1.50:1771", "CRITICAL", "Host unreachable / Timeout TCP"),
    },
    "sefaz_rejection": {
        "symptom": "Caixa não consegue emitir NFC-e de Gasolina Aditivada (Rejeição SEFAZ-CE).",
        "log": "2026-11-28 10:18:22 [SEFAZ-CE] Rejeição 778 / CST ICMS Monofásico incompatível com NCM 27101259 CFOP 5656. Chave=23261112345678000199650010000123451000123456 CPF=987.654.321-11",
        "mutate": None,
    },
    "cert_expiring": {
        "symptom": "Alerta preventivo automático: Certificado Digital A1 próximo do vencimento.",
        "log": "2026-11-28 08:00:00 [CERT-CHECK] Certificado A1 CNPJ Posto expira em 5 dias.",
        "cert_days": 5,
        "mutate": None,
    },
    "wifi_pista_down": {
        "symptom": "Smart POS na ilha 01 e 02 não carregam os abastecimentos; caixa fixo funciona normal.",
        "log": "2026-11-28 10:21:00 [NET] Access Point 192.168.1.60 sem resposta ICMP/TCP.",
        "mutate": ("ACCESS_POINT", "192.168.1.60:80", "CRITICAL", "Sem resposta na LAN / PoE offline"),
    },
    "sitef_stuck": {
        "symptom": "Pinpad travado em 'Aguarde' no caixa ao passar cartão de débito/crédito.",
        "log": "2026-11-28 10:25:33 [TEF] SiTefService não responde na porta local. Cartao=4532 1111 2222 3333",
        "mutate": ("SERVICO_WINDOWS", "SiTefService", "CRITICAL", "Serviço travado / Não responde"),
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
