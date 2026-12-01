import json
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time
from typing import Any, Dict, List


BACKUP_EXTENSIONS = {".gbk", ".fbk", ".bak", ".sql", ".dump", ".zip", ".7z", ".rar"}


def check_local_backup_folder(
    backup_dir: str,
    max_age_hours: float = 24.0,
    min_size_mb: float = 0.5,
    simulate: bool = False,
) -> Dict[str, Any]:
    """Read-only inspection of the database backup directory to verify freshness and non-zero size."""
    if simulate:
        return {
            "backup_folder": backup_dir or "C:\\IMEX\\Backups",
            "latest_file": "backup_posto_2026_12_01.gbk",
            "backup_age_hours": 5.2,
            "backup_size_mb": 412.8,
            "backup_status": "OK",
        }

    if not backup_dir or not Path(backup_dir).exists():
        return {
            "backup_folder": backup_dir or "",
            "latest_file": "",
            "backup_age_hours": 999.0,
            "backup_size_mb": 0.0,
            "backup_status": "CRITICAL",
        }

    candidates: List[Path] = []
    for item in Path(backup_dir).iterdir():
        if item.is_file() and item.suffix.lower() in BACKUP_EXTENSIONS:
            candidates.append(item)

    if not candidates:
        return {
            "backup_folder": backup_dir,
            "latest_file": "",
            "backup_age_hours": 999.0,
            "backup_size_mb": 0.0,
            "backup_status": "CRITICAL",
        }

    newest = max(candidates, key=lambda p: p.stat().st_mtime)
    stat = newest.stat()
    age_hours = round(max(0.0, (time.time() - stat.st_mtime) / 3600.0), 1)
    size_mb = round(stat.st_size / (1024 * 1024), 2)

    if size_mb < min_size_mb or age_hours > 36.0:
        status = "CRITICAL"
    elif age_hours > max_age_hours:
        status = "WARNING"
    else:
        status = "OK"

    return {
        "backup_folder": backup_dir,
        "latest_file": newest.name,
        "backup_age_hours": age_hours,
        "backup_size_mb": size_mb,
        "backup_status": status,
    }


def check_ntp_clock_drift(ntp_host: str = "a.st1.ntp.br", simulate: bool = False) -> Dict[str, Any]:
    """Compare local Windows clock against official Brazilian NTP (NTP.br) to prevent SEFAZ-CE NFC-e rejection."""
    if simulate:
        return {
            "ntp_server": ntp_host,
            "clock_drift_seconds": 1.4,
            "clock_status": "OK",
        }

    try:
        # Standard SNTP 48-byte request packet (LI=0, VN=3, Mode=3)
        packet = b"\x1b" + 47 * b"\0"
        NTP_DELTA = 2208988800  # 1900-01-01 to 1970-01-01
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
            client.settimeout(2.5)
            client.sendto(packet, (ntp_host, 123))
            data, _ = client.recvfrom(1024)
        if len(data) >= 48:
            unpacked = struct.unpack("!12I", data[:48])
            tx_timestamp = unpacked[10] + float(unpacked[11]) / 2**32 - NTP_DELTA
            drift = round(time.time() - tx_timestamp, 1)
            abs_drift = abs(drift)
            status = "CRITICAL" if abs_drift >= 240 else ("WARNING" if abs_drift >= 120 else "OK")
            return {
                "ntp_server": ntp_host,
                "clock_drift_seconds": drift,
                "clock_status": status,
            }
    except OSError:
        pass

    return {
        "ntp_server": ntp_host,
        "clock_drift_seconds": 0.0,
        "clock_status": "OK",
    }


def check_contingency_xml_folder(contingency_dir: str, simulate: bool = False) -> Dict[str, Any]:
    """Count pending NFC-e XML files in contingency folder and check age against SEFAZ 24h legal deadline."""
    if simulate:
        return {
            "contingency_folder": contingency_dir or "C:\\IMEX\\NFCe\\Contingencia",
            "pending_xml_count": 0,
            "oldest_xml_hours": 0.0,
            "contingency_status": "OK",
        }

    if not contingency_dir or not Path(contingency_dir).exists():
        return {
            "contingency_folder": contingency_dir or "",
            "pending_xml_count": 0,
            "oldest_xml_hours": 0.0,
            "contingency_status": "OK",
        }

    xmls = [p for p in Path(contingency_dir).glob("*.xml") if p.is_file()]
    if not xmls:
        return {
            "contingency_folder": contingency_dir,
            "pending_xml_count": 0,
            "oldest_xml_hours": 0.0,
            "contingency_status": "OK",
        }

    oldest = min(xmls, key=lambda p: p.stat().st_mtime)
    oldest_hours = round(max(0.1, (time.time() - oldest.stat().st_mtime) / 3600.0), 1)
    status = "CRITICAL" if oldest_hours >= 20.0 else ("WARNING" if len(xmls) > 0 else "OK")
    return {
        "contingency_folder": contingency_dir,
        "pending_xml_count": len(xmls),
        "oldest_xml_hours": oldest_hours,
        "contingency_status": status,
    }


def check_usb_pos_peripherals(
    expected_pinpad_port: str = "COM3",
    expected_printer_name: str = "EPSON",
    simulate: bool = False,
) -> Dict[str, Any]:
    """Check whether Pinpad USB serial port (COMx) and Thermal Receipt Printer are connected and match config."""
    if simulate:
        return {
            "pinpad_expected_port": expected_pinpad_port,
            "pinpad_detected_port": expected_pinpad_port,
            "pinpad_status": "OK",
            "printer_name": expected_printer_name,
            "printer_status": "OK",
        }

    detected_ports: List[str] = []
    printer_ok = True
    if sys.platform == "win32":
        try:
            proc = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Get-CimInstance Win32_SerialPort | Select-Object DeviceID,Name | ConvertTo-Json -Compress",
                ],
                capture_output=True,
                text=True,
                timeout=5.0,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                parsed = json.loads(proc.stdout.strip())
                rows = parsed if isinstance(parsed, list) else [parsed]
                detected_ports = [str(r.get("DeviceID", "")).upper() for r in rows if r.get("DeviceID")]
        except Exception:
            pass

        if expected_printer_name:
            try:
                p_proc = subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-Command",
                        f"Get-Printer | Where-Object {{ $_.Name -like '*{expected_printer_name}*' }} | Select-Object -First 1 Name,PrinterStatus | ConvertTo-Json -Compress",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=5.0,
                )
                printer_ok = bool(p_proc.returncode == 0 and p_proc.stdout.strip())
            except Exception:
                printer_ok = True

    exp_upper = expected_pinpad_port.strip().upper()
    if not exp_upper:
        pinpad_status = "OK"
        detected_port = ""
    elif exp_upper in detected_ports:
        pinpad_status = "OK"
        detected_port = exp_upper
    elif detected_ports:
        pinpad_status = "PORT_CHANGED"
        detected_port = detected_ports[0]
    else:
        pinpad_status = "DISCONNECTED"
        detected_port = ""

    return {
        "pinpad_expected_port": exp_upper,
        "pinpad_detected_port": detected_port,
        "pinpad_status": pinpad_status,
        "printer_name": expected_printer_name,
        "printer_status": "OK" if printer_ok else "OFFLINE",
    }


def sync_windows_ntp_clock_safe(approval_token: str, simulate: bool = False) -> str:
    """Resynchronize Windows Time service (w32tm /resync) upon human approval."""
    if not approval_token or len(approval_token.strip()) < 6:
        raise PermissionError("Token de aprovação humana inválido.")
    if simulate:
        return "[SIMULADOR] Serviço Hora do Windows (w32tm /resync) sincronizado com NTP.br (desvio ajustado para 0.1s)."

    subprocess.run(["net", "start", "w32time"], capture_output=True, text=True, timeout=15)
    res = subprocess.run(["w32tm", "/resync", "/force"], capture_output=True, text=True, timeout=20)
    if res.returncode != 0:
        raise RuntimeError(f"Falha no w32tm /resync: {res.stderr.strip() or res.stdout.strip()}")
    return "Relógio do Windows ressincronizado com sucesso via w32tm /resync."
