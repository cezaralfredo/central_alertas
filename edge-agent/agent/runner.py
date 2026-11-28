import argparse
import asyncio
from typing import Any, Dict
import httpx

from agent.collectors.log_sanitizer import read_sanitized_log_tail
from agent.config import EdgeAgentConfig, load_edge_config
from agent.mcp_server import (
    clear_print_spooler,
    configure_mcp_runtime,
    restart_allowed_service,
    run_three_layer_diagnostics,
)


async def send_heartbeat_and_process_commands(config: EdgeAgentConfig, simulate: bool = True) -> Dict[str, Any]:
    configure_mcp_runtime(config, simulate=simulate)
    diag = run_three_layer_diagnostics()
    sefaz_log = read_sanitized_log_tail(config.log_files.get("sefaz", ""), simulate=simulate)

    payload = {
        "station_code": config.station_code,
        "api_key": config.api_key,
        "cert_days_remaining": diag["health"]["cert_days_remaining"],
        "disk_free_pct": diag["health"]["disk_free_pct"],
        "contingency_pending_nfce": 0,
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
    print(f"[QOS Tec Edge Agent] Posto={config.station_code} | Simulate={simulate} | Central={config.central_url}")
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
