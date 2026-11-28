import socket
import time
from typing import Any, Dict, List, Optional

from agent.config import NetworkTarget


def probe_tcp_target(
    target: NetworkTarget,
    timeout_sec: float = 2.0,
    simulate: bool = False,
    simulated_failures: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Check TCP reachability of forecourt (Concentrator/ATG/AP/Printer) or cloud endpoints."""
    addr = f"{target.host}:{target.port}"
    if simulate:
        failing = set(simulated_failures or [])
        if target.asset_type in failing or target.host in failing or addr in failing:
            return {
                "name": target.name,
                "asset_type": target.asset_type,
                "layer": target.layer,
                "target": addr,
                "status": "CRITICAL",
                "latency_ms": None,
                "is_whitelisted_action": False,
                "details": "Simulado: Timeout de conexão TCP",
            }
        return {
            "name": target.name,
            "asset_type": target.asset_type,
            "layer": target.layer,
            "target": addr,
            "status": "OK",
            "latency_ms": 2.3 if target.layer != "NUVEM_FISCAL" else 24.8,
            "is_whitelisted_action": False,
            "details": "Online (Modo Simulador)",
        }

    start = time.perf_counter()
    try:
        with socket.create_connection((target.host, target.port), timeout=timeout_sec):
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return {
                "name": target.name,
                "asset_type": target.asset_type,
                "layer": target.layer,
                "target": addr,
                "status": "OK",
                "latency_ms": elapsed_ms,
                "is_whitelisted_action": False,
                "details": f"Conectado em {elapsed_ms}ms",
            }
    except OSError as exc:
        return {
            "name": target.name,
            "asset_type": target.asset_type,
            "layer": target.layer,
            "target": addr,
            "status": "CRITICAL",
            "latency_ms": None,
            "is_whitelisted_action": False,
            "details": f"Falha TCP: {exc}",
        }
