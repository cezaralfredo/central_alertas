from pathlib import Path
import subprocess
import sys
from typing import Any, Dict, List, Optional
import psutil

from agent.config import MonitoredAppTarget, RemoteAccessConfig


def check_monitored_apps(
    targets: List[MonitoredAppTarget],
    simulate: bool = False,
    simulated_states: Optional[Dict[str, str]] = None,
) -> List[Dict[str, Any]]:
    """Inspect whether Gerenciador PDV, MetaPista, Global (or custom .exe apps) are RUNNING, FROZEN, or STOPPED."""
    sim_map = simulated_states or {}
    if simulate:
        results = []
        for t in targets:
            st = sim_map.get(t.app_code, "RUNNING")
            results.append(
                {
                    "app_code": t.app_code,
                    "app_name": t.app_name,
                    "exe_name": t.exe_name,
                    "executable_path": t.executable_path,
                    "version": t.version_hint,
                    "status": st,
                    "pid": 4120 if st != "STOPPED" else None,
                    "memory_mb": 148.5 if st != "STOPPED" else 0.0,
                    "cpu_percent": 3.2 if st == "RUNNING" else (0.0 if st == "STOPPED" else 48.0),
                    "allow_remote_restart": t.allow_remote_restart,
                }
            )
        return results

    running_by_name: Dict[str, psutil.Process] = {}
    for proc in psutil.process_iter(["pid", "name", "status"]):
        try:
            pname = (proc.info.get("name") or "").lower()
            if pname:
                running_by_name[pname] = proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    results = []
    for t in targets:
        proc = running_by_name.get(t.exe_name.lower())
        if not proc:
            results.append(
                {
                    "app_code": t.app_code,
                    "app_name": t.app_name,
                    "exe_name": t.exe_name,
                    "executable_path": t.executable_path,
                    "version": t.version_hint,
                    "status": "STOPPED",
                    "pid": None,
                    "memory_mb": 0.0,
                    "cpu_percent": 0.0,
                    "allow_remote_restart": t.allow_remote_restart,
                }
            )
            continue

        try:
            pstatus = proc.status()
            mem_mb = round(proc.memory_info().rss / (1024 * 1024), 1)
            cpu_pct = round(proc.cpu_percent(interval=0.02), 1)
            app_status = "FROZEN" if pstatus in (psutil.STATUS_STOPPED, psutil.STATUS_ZOMBIE, psutil.STATUS_DEAD) else "RUNNING"
            results.append(
                {
                    "app_code": t.app_code,
                    "app_name": t.app_name,
                    "exe_name": t.exe_name,
                    "executable_path": t.executable_path,
                    "version": t.version_hint,
                    "status": app_status,
                    "pid": proc.pid,
                    "memory_mb": mem_mb,
                    "cpu_percent": cpu_pct,
                    "allow_remote_restart": t.allow_remote_restart,
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            results.append(
                {
                    "app_code": t.app_code,
                    "app_name": t.app_name,
                    "exe_name": t.exe_name,
                    "executable_path": t.executable_path,
                    "version": t.version_hint,
                    "status": "STOPPED",
                    "pid": None,
                    "memory_mb": 0.0,
                    "cpu_percent": 0.0,
                    "allow_remote_restart": t.allow_remote_restart,
                }
            )
    return results


def check_remote_access_daemons(cfg: RemoteAccessConfig, simulate: bool = False) -> Dict[str, Any]:
    """Check whether AnyDesk and RustDesk daemons are active on this PC."""
    if simulate:
        return {
            "anydesk_id": cfg.anydesk_id,
            "anydesk_status": "ONLINE" if cfg.anydesk_id else "NOT_CONFIGURED",
            "rustdesk_id": cfg.rustdesk_id,
            "rustdesk_status": "ONLINE" if cfg.rustdesk_id else "NOT_CONFIGURED",
        }

    names = set()
    for proc in psutil.process_iter(["name"]):
        try:
            if proc.info.get("name"):
                names.add(proc.info["name"].lower())
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    anydesk_up = any("anydesk" in n for n in names)
    rustdesk_up = any("rustdesk" in n for n in names)
    return {
        "anydesk_id": cfg.anydesk_id,
        "anydesk_status": "ONLINE" if anydesk_up else ("OFFLINE" if cfg.anydesk_id else "NOT_CONFIGURED"),
        "rustdesk_id": cfg.rustdesk_id,
        "rustdesk_status": "ONLINE" if rustdesk_up else ("OFFLINE" if cfg.rustdesk_id else "NOT_CONFIGURED"),
    }


def restart_whitelisted_app(
    app_code: str,
    targets: List[MonitoredAppTarget],
    approval_token: str,
    simulate: bool = False,
) -> str:
    """Terminate hung/stopped instance and relaunch whitelisted system application (.exe) upon human approval."""
    if not approval_token or len(approval_token.strip()) < 6:
        raise PermissionError("Execução negada: token de aprovação humana ausente ou inválido.")

    matched = next((t for t in targets if t.app_code.upper() == app_code.upper() or t.exe_name.lower() == app_code.lower()), None)
    if not matched or not matched.allow_remote_restart:
        raise PermissionError(f"O aplicativo '{app_code}' não está autorizado para reabertura remota na whitelist.")

    if simulate:
        return f"[SIMULADOR] Aplicativo '{matched.app_name}' ({matched.exe_name}) reaberto e validado em execução."

    for proc in psutil.process_iter(["pid", "name"]):
        try:
            if (proc.info.get("name") or "").lower() == matched.exe_name.lower():
                proc.terminate()
                proc.wait(timeout=5)
        except Exception:
            continue

    exe_path = Path(matched.executable_path)
    if not exe_path.exists():
        raise FileNotFoundError(f"Executável não encontrado no caminho configurado: {matched.executable_path}")

    creation_flags = subprocess.DETACHED_PROCESS if sys.platform == "win32" else 0
    subprocess.Popen([str(exe_path)], cwd=str(exe_path.parent), creationflags=creation_flags)
    return f"Aplicativo '{matched.app_name}' ({matched.exe_name}) reiniciado com sucesso."


def restart_remote_access_tool(tool_name: str, approval_token: str, simulate: bool = False) -> str:
    """Restart AnyDesk or RustDesk service/daemon so the technician can establish remote session."""
    if not approval_token or len(approval_token.strip()) < 6:
        raise PermissionError("Token de aprovação humana inválido.")
    normalized = tool_name.strip().lower()
    if normalized not in ("anydesk", "rustdesk"):
        raise PermissionError("Apenas AnyDesk ou RustDesk são suportados para destravamento remoto.")

    if simulate:
        return f"[SIMULADOR] Serviço de acesso remoto '{tool_name}' reiniciado e pronto para conexão."

    svc_name = "AnyDesk" if normalized == "anydesk" else "RustDesk"
    subprocess.run(["net", "stop", svc_name], capture_output=True, text=True, timeout=20)
    start = subprocess.run(["net", "start", svc_name], capture_output=True, text=True, timeout=20)
    if start.returncode != 0:
        raise RuntimeError(f"Não foi possível iniciar o serviço {svc_name}: {start.stderr.strip()}")
    return f"Serviço de acesso remoto {svc_name} reiniciado com sucesso."
