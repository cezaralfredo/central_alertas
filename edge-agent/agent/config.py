from pathlib import Path
from typing import Dict, List, Optional
import yaml
from pydantic import BaseModel, Field


class NetworkTarget(BaseModel):
    name: str
    asset_type: str
    layer: str
    host: str
    port: int


class MonitoredServiceTarget(BaseModel):
    service_name: str
    display_name: str
    layer: str = "REDE_LOCAL"


class EdgeAgentConfig(BaseModel):
    station_code: str = "POSTO-ALDEOTA-01"
    station_name: str = "Posto Aldeota Matriz"
    machine_code: str = "SRV-ALDEOTA-01"
    machine_name: str = "Servidor Retaguarda Principal"
    machine_role: str = "SERVIDOR"  # SERVIDOR | PDV_CAIXA | CONVENIENCIA | ESCRITORIO
    disk_mount: str = "C:\\"
    central_url: str = "http://localhost:8000"
    api_key: str = "qos-demo-aldeota-key"
    interval_seconds: int = 30
    forecourt_targets: List[NetworkTarget] = Field(default_factory=list)
    cloud_targets: List[NetworkTarget] = Field(default_factory=list)
    monitored_services: List[MonitoredServiceTarget] = Field(default_factory=list)
    allowed_restart_services: List[str] = Field(default_factory=list)
    certificate_pfx_path: str = ""
    simulated_cert_days_remaining: int = 42
    log_files: Dict[str, str] = Field(default_factory=dict)


def load_edge_config(path: Optional[str] = None) -> EdgeAgentConfig:
    if path and Path(path).exists():
        with open(path, "r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        return EdgeAgentConfig(**raw)

    example_path = Path(__file__).resolve().parents[1] / "config.example.yaml"
    if example_path.exists():
        with open(example_path, "r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        return EdgeAgentConfig(**raw)

    return EdgeAgentConfig()
