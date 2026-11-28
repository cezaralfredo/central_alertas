from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
import psutil
from cryptography.hazmat.primitives.serialization import pkcs12


def check_certificate_days_remaining(
    pfx_path: str = "",
    pfx_password: Optional[str] = None,
    simulate: bool = False,
    simulated_days: int = 42,
) -> int:
    if simulate or not pfx_path:
        return simulated_days

    path = Path(pfx_path)
    if not path.exists():
        return simulated_days

    raw_bytes = path.read_bytes()
    pwd_bytes = pfx_password.encode("utf-8") if pfx_password else None
    _, cert, _ = pkcs12.load_key_and_certificates(raw_bytes, pwd_bytes)
    if cert is None:
        return simulated_days
    delta = cert.not_valid_after_utc - datetime.now(timezone.utc)
    return delta.days


def collect_host_health(
    pfx_path: str = "",
    simulate: bool = False,
    simulated_cert_days: int = 42,
) -> Dict[str, Any]:
    disk = psutil.disk_usage("/")
    mem = psutil.virtual_memory()
    cpu_pct = psutil.cpu_percent(interval=0.05)
    disk_free_pct = round(100.0 - disk.percent, 1)
    cert_days = check_certificate_days_remaining(
        pfx_path=pfx_path,
        simulate=simulate,
        simulated_days=simulated_cert_days,
    )
    return {
        "cpu_percent": cpu_pct,
        "ram_percent": mem.percent,
        "disk_free_pct": disk_free_pct,
        "cert_days_remaining": cert_days,
    }
