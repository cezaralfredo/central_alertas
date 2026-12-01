from datetime import date, datetime, timezone
from typing import List, Optional
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Station(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(index=True, unique=True)
    cnpj: str = ""
    name: str
    brand: str = "Bandeira Branca"
    neighborhood: str = "Aldeota"
    city: str = "Fortaleza"
    state: str = "CE"
    erp_system: str = "IMEX WEB / Xpert"
    has_local_it: bool = False
    manager_name: str = ""
    manager_phone: str = ""
    isp_name: str = "Brisanet Fibra"
    has_backup_link: bool = False
    internet_online: bool = True
    wan_latency_ms: float = 18.0
    public_ip: str = ""
    agent_linked: bool = False
    api_key: str = "qos-demo-key"
    overall_status: str = "ONLINE"
    pista_status: str = "OK"
    rede_status: str = "OK"
    nuvem_status: str = "OK"
    cert_days_remaining: int = 90
    disk_free_pct: float = 65.0
    contingency_pending_nfce: int = 0
    last_heartbeat: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utcnow)


class StationComputer(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    machine_code: str = Field(index=True)
    machine_name: str
    machine_role: str = "SERVIDOR"
    hostname: str = ""
    os_info: str = "Windows 11 Pro"
    local_ip: str = "192.168.1.10"
    nic_speed_mbps: int = 1000
    is_online: bool = True
    cpu_percent: float = 18.0
    ram_total_gb: float = 8.0
    ram_used_gb: float = 3.6
    ram_percent: float = 45.0
    disk_total_gb: float = 240.0
    disk_free_gb: float = 156.0
    disk_free_pct: float = 65.0
    disk_type: str = "SSD"
    disk_model: str = "Kingston SSD 240GB"
    disk_smart_status: str = "OK"
    uptime_hours: float = 72.0
    anydesk_id: str = ""
    anydesk_status: str = "ONLINE"  # ONLINE | OFFLINE | NOT_CONFIGURED
    rustdesk_id: str = ""
    rustdesk_status: str = "ONLINE"  # ONLINE | OFFLINE | NOT_CONFIGURED
    remote_alias: str = ""
    overall_health: str = "OK"
    last_seen: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class MonitoredSystemApp(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    computer_id: Optional[int] = Field(default=None, index=True)
    machine_name: str = "Servidor Retaguarda"
    app_code: str = "GERENCIADOR_PDV"  # GERENCIADOR_PDV | METAPISTA | GLOBAL | CUSTOM
    app_name: str = "Gerenciador PDV"
    exe_name: str = "GerenciadorPDV.exe"
    executable_path: str = "C:\\IMEX\\GerenciadorPDV.exe"
    version: str = "4.12.0"
    status: str = "RUNNING"  # RUNNING | FROZEN | STOPPED
    pid: Optional[int] = 4120
    memory_mb: float = 142.0
    cpu_percent: float = 2.5
    allow_remote_restart: bool = True
    updated_at: datetime = Field(default_factory=utcnow)


class DigitalCertificate(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    holder_name: str
    cnpj: str = ""
    cert_type: str = "A1_PFX"  # A1_PFX | A3_TOKEN
    issuer: str = "Soluti / ICP-Brasil"
    applied_to: str = "Servidor Fiscal (NFC-e / NFe)"
    expiration_date: date
    days_remaining: int = 90
    status: str = "OK"  # OK | ATTENTION | CRITICAL | EXPIRED
    notes: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class InternetOutage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    isp_name: str = "Brisanet Fibra"
    used_backup_link: bool = False
    started_at: datetime = Field(default_factory=utcnow)
    ended_at: Optional[datetime] = None
    duration_minutes: float = 0.0
    status: str = "ONGOING"  # ONGOING | RESOLVED
    contingency_nfce_count: int = 0
    notes: str = ""


class StationSentinelState(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, unique=True, foreign_key="station.id")
    backup_folder: str = "C:\\IMEX\\Backups"
    latest_backup_file: str = "backup_diario.gbk"
    backup_age_hours: float = 5.0
    backup_size_mb: float = 410.0
    backup_status: str = "OK"  # OK | WARNING | CRITICAL
    ntp_server: str = "a.st1.ntp.br"
    clock_drift_seconds: float = 0.8
    clock_status: str = "OK"  # OK | WARNING | CRITICAL
    contingency_folder: str = "C:\\IMEX\\NFCe\\Contingencia"
    pending_xml_count: int = 0
    oldest_xml_hours: float = 0.0
    contingency_status: str = "OK"  # OK | WARNING | CRITICAL
    pinpad_expected_port: str = "COM3"
    pinpad_detected_port: str = "COM3"
    pinpad_status: str = "OK"  # OK | PORT_CHANGED | DISCONNECTED
    printer_name: str = "EPSON TM-T20X"
    printer_status: str = "OK"  # OK | OFFLINE
    updated_at: datetime = Field(default_factory=utcnow)


class MonitoredAsset(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    name: str
    asset_type: str
    layer: str
    target: str
    status: str = "OK"
    latency_ms: Optional[float] = None
    is_whitelisted_action: bool = False
    details: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class Incident(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    title: str
    symptom: str
    layer: str
    severity: str
    responsible_party: str
    can_resolve_remotely: bool = True
    requires_onsite: bool = False
    root_cause: str = ""
    recommended_action: str = ""
    safe_remote_command: Optional[str] = None
    safe_remote_target: Optional[str] = None
    dispatch_target_role: str = "GERENTE_POSTO"
    dispatch_message: str = ""
    sanitized_log_excerpt: str = ""
    llm_provider_used: str = "rule_based"
    status: str = "OPEN"
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: Optional[datetime] = None


class ActionApproval(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    incident_id: int = Field(index=True, foreign_key="incident.id")
    station_id: int = Field(index=True, foreign_key="station.id")
    command_name: str
    target_name: str
    approval_token: str = Field(index=True, unique=True)
    status: str = "PENDING"
    requested_by: str = "Agente NOC IA"
    decided_by: Optional[str] = None
    channel: str = "DASHBOARD"
    execution_output: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    decided_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None


class LLMProviderConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    provider_type: str
    base_url: str
    api_key: str = ""
    model_name: str
    is_primary: bool = False
    is_fallback: bool = False
    enabled: bool = True
    temperature: float = 0.1
    last_test_status: str = "UNTESTED"
    last_test_message: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class KnowledgeArticle(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    category: str = "IMEX_SISTEMA"
    equipment_brand: str = "IMEX / Geral"
    tags: str = ""
    symptom_keywords: str = ""
    solution_steps: str
    scope_owner: str = "REPRESENTANTE"
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class UserAccount(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    full_name: str
    password_hash: str
    role: str = "ADMIN"  # ADMIN | VIEWER
    station_id: Optional[int] = Field(default=None, index=True)
    is_active: bool = True
    last_login: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utcnow)


class WhatsAppConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    provider_type: str = "SIMULATED_LOG"  # EVOLUTION_API | WAHA | GENERIC_WEBHOOK | SIMULATED_LOG
    base_url: str = "http://evolution_api:8080"
    instance_name: str = "qos_noc_fortaleza"
    api_key: str = ""
    representative_phone: str = "5585999990000"
    public_dashboard_url: str = "https://alerta.anauedesign.com.br"
    enabled: bool = True
    notify_critical_incidents: bool = True
    auto_dispatch_manager: bool = False
    notify_expiring_certificates: bool = True
    include_approval_link: bool = True
    last_test_status: str = "READY_SIMULATED"
    last_test_message: str = "Auditoria local ativa. Conecte Evolution API, WAHA ou Webhook quando desejar envio real."
    updated_at: datetime = Field(default_factory=utcnow)


class WhatsAppDispatchLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: Optional[int] = Field(default=None, index=True)
    incident_id: Optional[int] = Field(default=None, index=True)
    recipient_role: str = "REPRESENTANTE"
    recipient_phone: str = ""
    provider_used: str = "SIMULATED_LOG"
    message_preview: str = ""
    delivery_status: str = "SIMULATED"  # SENT | SIMULATED | FAILED
    error_detail: str = ""
    approval_url: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class JevConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    enabled: bool = True
    mode: str = "COPILOT"  # DISABLED | COPILOT | AUTOPILOT
    engine_provider: str = "HYBRID_SYSTEM_ONE"  # HYBRID_SYSTEM_ONE | TYPESAFE_JEV_API
    typesafe_api_key: str = ""
    ignore_groups: bool = True
    anti_ban_jitter: bool = True
    auto_handoff_on_critical: bool = True
    opt_out_keywords: str = "#parar,parar,#humano,atendente"
    updated_at: datetime = Field(default_factory=utcnow)


class JevInteractionLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: Optional[int] = Field(default=None, index=True)
    sender_phone: str = ""
    sender_name: str = ""
    inbound_text: str = ""
    detected_intent: str = "SUPORTE_IMEX_PDV"
    urgency_score: int = 50
    confidence: float = 0.90
    responsible_scope: str = "REPRESENTANTE"
    handoff_to_human: bool = False
    suggested_reply: str = ""
    auto_replied: bool = False
    engine_used: str = "JEV_SYSTEM_ONE"
    status: str = "SUGGESTED"  # AUTO_REPLIED | SUGGESTED | HANDOFF_PENDING | APPROVED_SENT | IGNORED
    created_at: datetime = Field(default_factory=utcnow)


class CompanyComplianceConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    legal_name: str = "QOS Tecnologia e Automação Comercial Ltda."
    trade_name: str = "QOS Tec • Automação & NOC para Postos"
    cnpj: str = "00.000.000/0001-00 (Atualize no Painel de Conformidade)"
    address: str = "Fortaleza - CE, Brasil (Atendimento Técnico Regional)"
    dpo_name: str = "Encarregado de Proteção de Dados (DPO) — QOS Tec"
    dpo_email: str = "privacidade@anauedesign.com.br"
    support_phone: str = "+55 (85) 99999-0000"
    business_hours: str = "Segunda a Sexta, 08h às 18h (Monitoramento automatizado 24x7)"
    tracking_scripts_enabled: bool = False
    meta_pixel_id: str = ""
    analytics_id: str = ""
    require_explicit_cookie_optin: bool = True
    updated_at: datetime = Field(default_factory=utcnow)


class LgpdDataRequest(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    requester_name: str
    contact_info: str  # Only phone or email needed (Data Minimization)
    request_type: str = "OPT_OUT_WHATSAPP"  # ACESSO_DADOS | CORRECAO | EXCLUSAO | OPT_OUT_WHATSAPP
    details: str = ""
    consent_confirmed: bool = True
    status: str = "PENDING"  # PENDING | COMPLETED
    resolution_notes: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: Optional[datetime] = None


class LoginRequest(SQLModel):
    username: str
    password: str


class PasswordChangeRequest(SQLModel):
    current_password: str
    new_password: str


class UserCreateRequest(SQLModel):
    username: str
    full_name: str
    password: str
    role: str = "ADMIN"
    station_id: Optional[int] = None


# --- API Payloads ---

class StationCreateUpdate(SQLModel):
    code: str
    cnpj: str = ""
    name: str
    brand: str = "Bandeira Branca"
    neighborhood: str = ""
    city: str = "Fortaleza"
    state: str = "CE"
    erp_system: str = "IMEX WEB / Xpert"
    has_local_it: bool = False
    manager_name: str = ""
    manager_phone: str = ""
    isp_name: str = "Brisanet Fibra"
    has_backup_link: bool = False
    concentrador_target: str = "192.168.1.50:1771"
    atg_target: str = "192.168.1.55:10001"
    ap_target: str = "192.168.1.60:80"
    create_default_assets: bool = True


class StationComputerCreateUpdate(SQLModel):
    machine_code: str
    machine_name: str
    machine_role: str = "PDV_CAIXA"
    local_ip: str = "192.168.1.20"
    os_info: str = "Windows 11 Pro"
    ram_total_gb: float = 8.0
    disk_total_gb: float = 240.0
    disk_type: str = "SSD"
    disk_model: str = "SSD 240GB"
    anydesk_id: str = ""
    rustdesk_id: str = ""


class RemoteAccessUpdate(SQLModel):
    anydesk_id: str = ""
    rustdesk_id: str = ""
    remote_alias: str = ""


class MonitoredAppCreateUpdate(SQLModel):
    station_id: int
    computer_id: Optional[int] = None
    machine_name: str = "Servidor Retaguarda"
    app_code: str = "GERENCIADOR_PDV"
    app_name: str = "Gerenciador PDV"
    exe_name: str = "GerenciadorPDV.exe"
    executable_path: str = "C:\\IMEX\\GerenciadorPDV.exe"
    version: str = "4.12.0"
    allow_remote_restart: bool = True


class CertificateCreateUpdate(SQLModel):
    station_id: int
    holder_name: str
    cnpj: str = ""
    cert_type: str = "A1_PFX"
    issuer: str = "Soluti / ICP-Brasil"
    applied_to: str = "Servidor Fiscal (NFC-e / NFe)"
    expiration_date: date
    notes: str = ""


class InternetConfigUpdate(SQLModel):
    isp_name: str
    has_backup_link: bool = False
    public_ip: str = ""


class SentinelConfigUpdate(SQLModel):
    backup_folder: str = "C:\\IMEX\\Backups"
    contingency_folder: str = "C:\\IMEX\\NFCe\\Contingencia"
    pinpad_expected_port: str = "COM3"
    printer_name: str = "EPSON TM-T20X"


class WhatsAppConfigUpdate(SQLModel):
    provider_type: str = "SIMULATED_LOG"
    base_url: str = "http://evolution_api:8080"
    instance_name: str = "qos_noc_fortaleza"
    api_key: str = ""
    representative_phone: str = "5585999990000"
    public_dashboard_url: str = "https://alerta.anauedesign.com.br"
    enabled: bool = True
    notify_critical_incidents: bool = True
    auto_dispatch_manager: bool = False
    notify_expiring_certificates: bool = True
    include_approval_link: bool = True


class WhatsAppManualSendRequest(SQLModel):
    phone: str = ""
    custom_message: str = ""


class PublicApprovalDecisionRequest(SQLModel):
    action: str = "APPROVE_AND_EXECUTE"  # APPROVE_AND_EXECUTE | REJECT
    decided_by: str = "Representante (WhatsApp 1-Clique)"


class WahaPairCodeRequest(SQLModel):
    phone_number: str


class JevConfigUpdate(SQLModel):
    enabled: bool = True
    mode: str = "COPILOT"
    engine_provider: str = "HYBRID_SYSTEM_ONE"
    typesafe_api_key: str = ""
    ignore_groups: bool = True
    anti_ban_jitter: bool = True
    auto_handoff_on_critical: bool = True
    opt_out_keywords: str = "#parar,parar,#humano,atendente"


class JevSimulateInboundRequest(SQLModel):
    sender_phone: str = "5585988112233"
    sender_name: str = "Gerente Posto Messejana"
    message_text: str = "Cezar, o caixa 01 parou de passar cartão no Pinpad e a NFC-e deu erro de horário!"


class CompanyComplianceUpdate(SQLModel):
    legal_name: str
    trade_name: str
    cnpj: str
    address: str
    dpo_name: str
    dpo_email: str
    support_phone: str
    business_hours: str = "Segunda a Sexta, 08h às 18h (Monitoramento automatizado 24x7)"
    tracking_scripts_enabled: bool = False
    meta_pixel_id: str = ""
    analytics_id: str = ""
    require_explicit_cookie_optin: bool = True


class LgpdRequestCreate(SQLModel):
    requester_name: str
    contact_info: str
    request_type: str = "OPT_OUT_WHATSAPP"
    details: str = ""
    consent_confirmed: bool = True


class PCTelemetryPayload(SQLModel):
    machine_code: str = "SRV-PRINCIPAL"
    machine_name: str = "Servidor Principal"
    machine_role: str = "SERVIDOR"
    hostname: str = ""
    os_info: str = "Windows"
    local_ip: str = "127.0.0.1"
    is_online: bool = True
    nic_speed_mbps: int = 1000
    cpu_percent: float = 10.0
    ram_total_gb: float = 8.0
    ram_used_gb: float = 3.2
    ram_percent: float = 40.0
    disk_total_gb: float = 240.0
    disk_free_gb: float = 150.0
    disk_free_pct: float = 62.5
    disk_type: str = "SSD"
    disk_model: str = "SSD Principal"
    disk_smart_status: str = "OK"
    uptime_hours: float = 24.0
    anydesk_id: str = ""
    anydesk_status: str = "ONLINE"
    rustdesk_id: str = ""
    rustdesk_status: str = "ONLINE"


class SystemAppHeartbeatItem(SQLModel):
    app_code: str
    app_name: str
    exe_name: str
    executable_path: str = ""
    version: str = ""
    status: str = "RUNNING"
    pid: Optional[int] = None
    memory_mb: float = 0.0
    cpu_percent: float = 0.0
    allow_remote_restart: bool = True


class AssetCreateUpdate(SQLModel):
    name: str
    asset_type: str
    layer: str
    target: str
    is_whitelisted_action: bool = False
    details: str = ""


class KnowledgeArticleCreateUpdate(SQLModel):
    title: str
    category: str = "IMEX_SISTEMA"
    equipment_brand: str = "IMEX / Geral"
    tags: str = ""
    symptom_keywords: str = ""
    solution_steps: str
    scope_owner: str = "REPRESENTANTE"


class KnowledgeAskRequest(SQLModel):
    question: str
    station_id: Optional[int] = None


class AssetHeartbeatItem(SQLModel):
    name: str
    asset_type: str
    layer: str
    target: str
    status: str
    latency_ms: Optional[float] = None
    is_whitelisted_action: bool = False
    details: str = ""


class EdgeHeartbeatPayload(SQLModel):
    station_code: str
    api_key: str
    cert_days_remaining: int = 90
    disk_free_pct: float = 65.0
    contingency_pending_nfce: int = 0
    internet_online: bool = True
    isp_name: Optional[str] = None
    has_backup_link: Optional[bool] = None
    sentinel_telemetry: Optional[dict] = None
    pc_telemetry: Optional[PCTelemetryPayload] = None
    system_apps: List[SystemAppHeartbeatItem] = []
    assets: List[AssetHeartbeatItem] = []
    log_excerpt: str = ""


class SimulateIncidentRequest(SQLModel):
    station_id: int
    scenario: str


class LLMConfigCreateUpdate(SQLModel):
    name: str
    provider_type: str
    base_url: str = ""
    api_key: str = ""
    model_name: str
    is_primary: bool = False
    is_fallback: bool = False
    enabled: bool = True
    temperature: float = 0.1


class ApprovalDecisionRequest(SQLModel):
    decided_by: str = "Representante Fortaleza"
    channel: str = "DASHBOARD"


class CommandExecutionResult(SQLModel):
    approval_token: str
    success: bool
    output: str
