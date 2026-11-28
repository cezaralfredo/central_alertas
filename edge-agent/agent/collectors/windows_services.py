import subprocess
import sys
from typing import Any, Dict, List, Optional
import psutil

from agent.config import MonitoredServiceTarget


def check_service_status(
    svc: MonitoredServiceTarget,
    allowed_whitelist: List[str],
    simulate: bool = False,
    simulated_stopped: Optional[List[str]] = None,
) -> Dict[str, Any]:
    is_whitelisted = svc.service_name in set(allowed_whitelist)
    if simulate:
        stopped = set(simulated_stopped or [])
        running = svc.service_name not in stopped
        return {
            "name": svc.display_name,
            "asset_type": "SERVICO_WINDOWS",
            "layer": svc.layer,
            "target": svc.service_name,
            "status": "OK" if running else "CRITICAL",
            "latency_ms": None,
            "is_whitelisted_action": is_whitelisted,
            "details": "Running (Simulado)" if running else "Stopped (Simulado)",
        }

    if sys.platform == "win32" and hasattr(psutil, "win_service_get"):
        try:
            win_svc = psutil.win_service_get(svc.service_name)
            info = win_svc.as_dict()
            state = info.get("status", "unknown")
            ok = state == "running"
            return {
                "name": svc.display_name,
                "asset_type": "SERVICO_WINDOWS",
                "layer": svc.layer,
                "target": svc.service_name,
                "status": "OK" if ok else "CRITICAL",
                "latency_ms": None,
                "is_whitelisted_action": is_whitelisted,
                "details": f"Windows status: {state}",
            }
        except Exception as exc:
            return {
                "name": svc.display_name,
                "asset_type": "SERVICO_WINDOWS",
                "layer": svc.layer,
                "target": svc.service_name,
                "status": "WARNING",
                "latency_ms": None,
                "is_whitelisted_action": is_whitelisted,
                "details": f"Serviço não instalado neste host ({exc})",
            }

    return {
        "name": svc.display_name,
        "asset_type": "SERVICO_WINDOWS",
        "layer": svc.layer,
        "target": svc.service_name,
        "status": "WARNING",
        "latency_ms": None,
        "is_whitelisted_action": is_whitelisted,
        "details": "Host não-Windows",
    }


def restart_whitelisted_service(
    service_name: str,
    allowed_whitelist: List[str],
    approval_token: str,
    simulate: bool = False,
) -> str:
    """Safely restart ONLY services explicitly present in allowed_whitelist and backed by a non-empty approval_token."""
    if not approval_token or len(approval_token.strip()) < 6:
        raise PermissionError("Execução negada: token de aprovação humana ausente ou inválido.")
    if service_name not in set(allowed_whitelist):
        raise PermissionError(
            f"Execução bloqueada pela política de segurança: o serviço '{service_name}' não consta na whitelist autorizada."
        )

    if simulate:
        return f"[SIMULADOR] Serviço '{service_name}' reiniciado e validado com sucesso (token auditado)."

    stop_proc = subprocess.run(["net", "stop", service_name], capture_output=True, text=True, timeout=30)
    start_proc = subprocess.run(["net", "start", service_name], capture_output=True, text=True, timeout=30)
    if start_proc.returncode != 0:
        raise RuntimeError(
            f"Falha ao iniciar '{service_name}': {start_proc.stderr.strip() or start_proc.stdout.strip()}"
        )
    return f"Serviço '{service_name}' reiniciado com sucesso (stop rc={stop_proc.returncode}, start rc=0)."


def clear_print_spooler_safe(allowed_whitelist: List[str], approval_token: str, simulate: bool = False) -> str:
    return restart_whitelisted_service(
        service_name="Spooler",
        allowed_whitelist=allowed_whitelist,
        approval_token=approval_token,
        simulate=simulate,
    )
