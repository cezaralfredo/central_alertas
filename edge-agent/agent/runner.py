import argparse
import asyncio
from typing import Any, Dict
import httpx

from agent.collectors.log_sanitizer import read_sanitized_log_tail
from agent.config import EdgeAgentConfig, load_edge_config
from agent.mcp_server import (
    check_station_sentinel,
    check_system_applications,
    clear_print_spooler,
    configure_mcp_runtime,
    restart_allowed_service,
    restart_system_application,
    run_three_layer_diagnostics,
    sync_windows_clock,
    unlock_remote_access_daemon,
)


async def send_heartbeat_and_process_commands(config: EdgeAgentConfig, simulate: bool = True) -> Dict[str, Any]:
    configure_mcp_runtime(config, simulate=simulate)
    diag = run_three_layer_diagnostics()
    health = diag["health"]
    apps_bundle = check_system_applications()
    sentinel_bundle = check_station_sentinel()
    sefaz_log = read_sanitized_log_tail(config.log_files.get("sefaz", ""), simulate=simulate)

    payload = {
        "station_code": config.station_code,
        "api_key": config.api_key,
        "cert_days_remaining": health["cert_days_remaining"],
        "disk_free_pct": health["disk_free_pct"],
        "contingency_pending_nfce": sentinel_bundle["contingency"]["pending_xml_count"],
        "internet_online": health.get("internet_online", True),
        "isp_name": config.isp_name,
        "has_backup_link": config.has_backup_link,
        "sentinel_telemetry": sentinel_bundle,
        "pc_telemetry": {
            "machine_code": config.machine_code,
            "machine_name": config.machine_name,
            "machine_role": config.machine_role,
            "hostname": health["hostname"],
            "os_info": health["os_info"],
            "local_ip": health["local_ip"],
            "is_online": health["network_online"],
            "nic_speed_mbps": health["nic_speed_mbps"],
            "cpu_percent": health["cpu_percent"],
            "ram_total_gb": health["ram_total_gb"],
            "ram_used_gb": health["ram_used_gb"],
            "ram_percent": health["ram_percent"],
            "disk_total_gb": health["disk_total_gb"],
            "disk_free_gb": health["disk_free_gb"],
            "disk_free_pct": health["disk_free_pct"],
            "disk_type": health["disk_type"],
            "disk_model": health["disk_model"],
            "disk_smart_status": health["disk_smart_status"],
            "uptime_hours": health["uptime_hours"],
            "anydesk_id": apps_bundle["remote_access"]["anydesk_id"],
            "anydesk_status": apps_bundle["remote_access"]["anydesk_status"],
            "rustdesk_id": apps_bundle["remote_access"]["rustdesk_id"],
            "rustdesk_status": apps_bundle["remote_access"]["rustdesk_status"],
        },
        "system_apps": apps_bundle["apps"],
        "assets": diag["assets"],
        "log_excerpt": sefaz_log,
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        hb_resp = await client.post(f"{config.central_url}/api/v1/edge/heartbeat", json=payload)
        hb_resp.raise_for_status()
        hb_data = hb_resp.json()

        cmd_resp = await client.get(
            f"{config.central_url}/api/v1/edge/commands",
            params={"station_code": config.station_code, "api_key": config.api_key},
        )
        cmd_resp.raise_for_status()
        commands = cmd_resp.json()

        executed = []
        for cmd in commands:
            token = cmd["approval_token"]
            name = cmd["command_name"]
            target = cmd["target_name"]
            try:
                if name == "restart_allowed_service":
                    output = restart_allowed_service(service_name=target, approval_token=token)
                elif name == "restart_system_application":
                    output = restart_system_application(app_code=target, approval_token=token)
                elif name == "unlock_remote_access_daemon":
                    output = unlock_remote_access_daemon(tool_name=target, approval_token=token)
                elif name == "sync_windows_clock":
                    output = sync_windows_clock(approval_token=token)
                elif name == "clear_print_spooler":
                    output = clear_print_spooler(approval_token=token)
                else:
                    output = str(run_three_layer_diagnostics())
                success = True
            except Exception as exc:
                output = f"Erro ao executar comando: {exc}"
                success = False

            await client.post(
                f"{config.central_url}/api/v1/edge/commands/result",
                json={"approval_token": token, "success": success, "output": output},
            )
            executed.append({"command": name, "target": target, "success": success})

        return {"heartbeat": hb_data, "executed_commands": executed}


async def main_loop(config_path: str, simulate: bool, once: bool) -> None:
    config = load_edge_config(config_path)
    print(
        f"[QOS Tec Edge Agent] Posto={config.station_code} | PC={config.machine_code} ({config.machine_role}) | Simulate={simulate}"
    )
    while True:
        try:
            result = await send_heartbeat_and_process_commands(config, simulate=simulate)
            print(f"[Heartbeat OK] {result}")
        except Exception as exc:
            print(f"[Aviso] Falha na comunicação com a Central: {exc}")
        if once:
            break
        await asyncio.sleep(config.interval_seconds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Runner do Edge Agent QOS Tec")
    parser.add_argument("--config", default="", help="Caminho para config.yaml")
    parser.add_argument("--simulate", action="store_true", help="Executar em modo simulador")
    parser.add_argument("--once", action="store_true", help="Enviar um único ciclo e encerrar")
    args = parser.parse_args()
    asyncio.run(main_loop(args.config, args.simulate, args.once))
