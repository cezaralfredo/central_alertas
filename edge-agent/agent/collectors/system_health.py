from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import sys
import time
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


def probe_disk_smart_windows(simulate: bool = False) -> Dict[str, str]:
    """Query physical disk media type (SSD/NVMe/HDD) and SMART health via Windows Storage API."""
    if simulate:
        return {
            "disk_type": "SSD",
            "disk_model": "Kingston SSD 240GB (Simulado)",
            "disk_smart_status": "OK",
        }

    if sys.platform == "win32":
        try:
            proc = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Get-PhysicalDisk | Select-Object -First 1 FriendlyName,MediaType,HealthStatus | ConvertTo-Json -Compress",
                ],
                capture_output=True,
                text=True,
                timeout=5.0,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                info = json.loads(proc.stdout.strip())
                if isinstance(info, list) and info:
                    info = info[0]
                health_raw = str(info.get("HealthStatus", "Healthy")).lower()
                if "unhealthy" in health_raw or "critical" in health_raw:
                    smart = "CRITICAL"
                elif "warning" in health_raw:
                    smart = "WARNING"
                else:
                    smart = "OK"

                media_raw = str(info.get("MediaType", "SSD")).upper()
                media = media_raw if media_raw in ("SSD", "HDD", "NVME", "SCM") else "SSD"
                model = str(info.get("FriendlyName", "Disco Principal Windows")).strip()
                return {
                    "disk_type": media,
                    "disk_model": model,
                    "disk_smart_status": smart,
                }
        except Exception:
            pass

    return {
        "disk_type": "SSD",
        "disk_model": "Disco Principal",
        "disk_smart_status": "OK",
    }


def probe_local_network_interface(simulate: bool = False) -> Dict[str, Any]:
    """Check local NIC state (ON/OFF), link speed (Mbps), local IP, and internet reachability."""
    if simulate:
        return {
            "local_ip": "192.168.1.10",
            "nic_up": True,
            "nic_speed_mbps": 1000,
            "internet_online": True,
            "network_online": True,
        }

    local_ip = "127.0.0.1"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("1.1.1.1", 80))
            local_ip = s.getsockname()[0]
    except OSError:
        pass

    nic_up = False
    nic_speed_mbps = 0
    try:
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()
        for iface_name, iface_stat in stats.items():
            if not iface_stat.isup or "loopback" in iface_name.lower():
                continue
            nic_up = True
            if iface_stat.speed > nic_speed_mbps:
                nic_speed_mbps = iface_stat.speed
            for addr in addrs.get(iface_name, []):
                if addr.family == socket.AF_INET and addr.address == local_ip:
                    nic_speed_mbps = iface_stat.speed or nic_speed_mbps
                    break
    except Exception:
        nic_up = local_ip != "127.0.0.1"

    internet_online = False
    try:
        with socket.create_connection(("1.1.1.1", 53), timeout=1.5):
            internet_online = True
    except OSError:
        internet_online = False

    return {
        "local_ip": local_ip,
        "nic_up": nic_up,
        "nic_speed_mbps": nic_speed_mbps,
        "internet_online": internet_online,
        "network_online": nic_up,
    }


def collect_host_health(
    pfx_path: str = "",
    disk_mount: str = "",
    simulate: bool = False,
    simulated_cert_days: int = 42,
) -> Dict[str, Any]:
    target_mount = disk_mount if (disk_mount and os.path.exists(disk_mount)) else ("C:\\" if os.name == "nt" else "/")
    disk = psutil.disk_usage(target_mount)
    mem = psutil.virtual_memory()
    cpu_pct = round(psutil.cpu_percent(interval=0.05), 1)

    disk_total_gb = round(disk.total / (1024 ** 3), 1)
    disk_free_gb = round(disk.free / (1024 ** 3), 1)
    disk_free_pct = round((disk.free / disk.total) * 100.0, 1) if disk.total else 0.0

    ram_total_gb = round(mem.total / (1024 ** 3), 1)
    ram_used_gb = round((mem.total - mem.available) / (1024 ** 3), 1)
    ram_pct = round(mem.percent, 1)

    uptime_hours = round(max(0.1, (time.time() - psutil.boot_time()) / 3600.0), 1)
    smart_info = probe_disk_smart_windows(simulate=simulate)
    net_info = probe_local_network_interface(simulate=simulate)

    cert_days = check_certificate_days_remaining(
        pfx_path=pfx_path,
        simulate=simulate,
        simulated_days=simulated_cert_days,
    )
    return {
        "hostname": "SRV-POSTO-SIM" if simulate else platform.node(),
        "os_info": f"{platform.system()} {platform.release()}",
        "local_ip": net_info["local_ip"],
        "network_online": net_info["network_online"],
        "internet_online": net_info["internet_online"],
        "nic_speed_mbps": net_info["nic_speed_mbps"],
        "cpu_percent": cpu_pct,
        "ram_total_gb": ram_total_gb,
        "ram_used_gb": ram_used_gb,
        "ram_percent": ram_pct,
        "disk_total_gb": disk_total_gb,
        "disk_free_gb": disk_free_gb,
        "disk_free_pct": disk_free_pct,
        "disk_type": smart_info["disk_type"],
        "disk_model": smart_info["disk_model"],
        "disk_smart_status": smart_info["disk_smart_status"],
        "uptime_hours": uptime_hours,
        "cert_days_remaining": cert_days,
    }
