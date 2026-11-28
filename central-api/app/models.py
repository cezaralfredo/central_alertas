from datetime import datetime, timezone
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
    api_key: str = "qos-demo-key"
    overall_status: str = "ONLINE"  # ONLINE | DEGRADED | CRITICAL | OFFLINE
    pista_status: str = "OK"        # OK | WARNING | CRITICAL
    rede_status: str = "OK"         # OK | WARNING | CRITICAL
    nuvem_status: str = "OK"        # OK | WARNING | CRITICAL
    cert_days_remaining: int = 90
    disk_free_pct: float = 65.0
    contingency_pending_nfce: int = 0
    last_heartbeat: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utcnow)


class MonitoredAsset(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    name: str
    asset_type: str  # CONCENTRADOR | ATG | ACCESS_POINT | IMPRESSORA | SERVICO_WINDOWS | SEFAZ | INTERNET
    layer: str       # PISTA | REDE_LOCAL | NUVEM_FISCAL
    target: str      # IP:port or Windows service name
    status: str = "OK"  # OK | WARNING | CRITICAL
    latency_ms: Optional[float] = None
    is_whitelisted_action: bool = False
    details: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class Incident(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    station_id: int = Field(index=True, foreign_key="station.id")
    title: str
    symptom: str
    layer: str              # PISTA | REDE_LOCAL | NUVEM_FISCAL
    severity: str           # LOW | MEDIUM | HIGH | CRITICAL
    responsible_party: str  # REPRESENTANTE | TI_POSTO | TECNICO_BOMBA | CONTADOR | OPERADORA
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
    status: str = "OPEN"  # OPEN | AWAITING_APPROVAL | APPROVED_QUEUED | RESOLVED | ESCALATED
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: Optional[datetime] = None


class ActionApproval(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    incident_id: int = Field(index=True, foreign_key="incident.id")
    station_id: int = Field(index=True, foreign_key="station.id")
    command_name: str
    target_name: str
    approval_token: str = Field(index=True, unique=True)
    status: str = "PENDING"  # PENDING | APPROVED | REJECTED | EXECUTED | FAILED
    requested_by: str = "Agente NOC IA"
    decided_by: Optional[str] = None
    channel: str = "DASHBOARD"  # DASHBOARD | TELEGRAM
    execution_output: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    decided_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None


class LLMProviderConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    provider_type: str  # openrouter | nvidia | opencode | gemini | openai | custom | rule_based
    base_url: str
    api_key: str = ""
    model_name: str
    is_primary: bool = False
    is_fallback: bool = False
    enabled: bool = True
    temperature: float = 0.1
    last_test_status: str = "UNTESTED"  # UNTESTED | OK | ERROR
    last_test_message: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class KnowledgeArticle(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    category: str = "IMEX_SISTEMA"  # CONCENTRADOR | ATG_TANQUES | SEFAZ_CE | TEF_PAGAMENTOS | IMEX_SISTEMA | REDE_INFRA
    equipment_brand: str = "IMEX / Geral"
    tags: str = ""
    symptom_keywords: str = ""
    solution_steps: str
    scope_owner: str = "REPRESENTANTE"  # REPRESENTANTE | TI_POSTO | TECNICO_BOMBA | CONTADOR
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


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
    concentrador_target: str = "192.168.1.50:1771"
    atg_target: str = "192.168.1.55:10001"
    ap_target: str = "192.168.1.60:80"
    create_default_assets: bool = True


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
