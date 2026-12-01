import argparse
from typing import Any, Dict, List, Optional
try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[no-redef]

from agent.collectors.log_sanitizer import read_sanitized_log_tail
from agent.collectors.network import probe_tcp_target
from agent.collectors.system_apps import (
    check_monitored_apps,
    check_remote_access_daemons,
    restart_remote_access_tool,
    restart_whitelisted_app,
)
from agent.collectors.station_sentinel import (
    check_contingency_xml_folder,
    check_local_backup_folder,
    check_ntp_clock_drift,
    check_usb_pos_peripherals,
    sync_windows_ntp_clock_safe,
)
from agent.collectors.system_health import collect_host_health
from agent.collectors.windows_services import (
    check_service_status,
    clear_print_spooler_safe,
    restart_whitelisted_service,
)
from agent.config import EdgeAgentConfig, load_edge_config


class GasStationMCPContext:
    def __init__(self, config: EdgeAgentConfig, simulate: bool = True) -> None:
        self.config = config
        self.simulate = simulate


_ctx = GasStationMCPContext(load_edge_config(), simulate=True)
mcp = MCPServer("QOS-Tec-Posto-Edge-MCP")


def configure_mcp_runtime(config: EdgeAgentConfig, simulate: bool = True) -> None:
    global _ctx
    _ctx = GasStationMCPContext(config=config, simulate=simulate)


@mcp.tool()
def check_forecourt_connectivity(simulated_failures: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Testa conectividade TCP dos ativos de pista e rede local (Concentrador, ATG Veeder-Root, AP Wi-Fi, Impressoras)."""
    return [
        probe_tcp_target(t, simulate=_ctx.simulate, simulated_failures=simulated_failures)
        for t in _ctx.config.forecourt_targets
    ]


@mcp.tool()
def check_windows_services(simulated_stopped: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Consulta o status dos serviços críticos do Windows (Integrador DLL, SiTef, CloudSync e Spooler)."""
    return [
        check_service_status(
            svc,
            allowed_whitelist=_ctx.config.allowed_restart_services,
            simulate=_ctx.simulate,
            simulated_stopped=simulated_stopped,
        )
        for svc in _ctx.config.monitored_services
    ]


@mcp.tool()
def check_system_health() -> Dict[str, Any]:
    """Retorna saúde completa do PC (HD/SSD SMART e GB livre, Memória RAM, CPU, Rede ON/OFF, IP local e Certificado A1)."""
    health = collect_host_health(
        pfx_path=_ctx.config.certificate_pfx_path,
        disk_mount=_ctx.config.disk_mount,
        simulate=_ctx.simulate,
        simulated_cert_days=_ctx.config.simulated_cert_days_remaining,
    )
    health["machine_code"] = _ctx.config.machine_code
    health["machine_name"] = _ctx.config.machine_name
    health["machine_role"] = _ctx.config.machine_role
    return health


@mcp.tool()
def read_sanitized_logs(source: str = "sefaz", max_lines: int = 25) -> str:
    """Lê as últimas linhas de log (ex: 'sefaz' ou 'integrador') aplicando máscara automática LGPD."""
    log_path = _ctx.config.log_files.get(source, "")
    return read_sanitized_log_tail(log_path, max_lines=max_lines, simulate=_ctx.simulate)


@mcp.tool()
def run_three_layer_diagnostics(
    simulated_failures: Optional[List[str]] = None,
    simulated_stopped_services: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Executa a Regra dos 3 Testes completa (Pista -> Rede Local -> Nuvem/SEFAZ-CE) e consolida o diagnóstico + hardware do PC."""
    forecourt = check_forecourt_connectivity(simulated_failures=simulated_failures)
    services = check_windows_services(simulated_stopped=simulated_stopped_services)
    cloud = [
        probe_tcp_target(t, simulate=_ctx.simulate, simulated_failures=simulated_failures)
        for t in _ctx.config.cloud_targets
    ]
    health = check_system_health()
    all_assets = forecourt + services + cloud

    pista_ok = all(a["status"] == "OK" for a in all_assets if a["layer"] == "PISTA")
    rede_ok = all(a["status"] == "OK" for a in all_assets if a["layer"] == "REDE_LOCAL")
    nuvem_ok = all(a["status"] == "OK" for a in all_assets if a["layer"] == "NUVEM_FISCAL")

    return {
        "station_code": _ctx.config.station_code,
        "station_name": _ctx.config.station_name,
        "simulate_mode": _ctx.simulate,
        "three_layer_summary": {
            "test_1_pista": "OK" if pista_ok else "FAILURE",
            "test_2_rede_local": "OK" if rede_ok else "FAILURE",
            "test_3_nuvem_sefaz": "OK" if nuvem_ok else "FAILURE",
        },
        "health": health,
        "assets": all_assets,
    }


@mcp.tool()
def restart_allowed_service(service_name: str, approval_token: str) -> str:
    """Reinicia um serviço Windows APENAS se constar na whitelist do posto e possuir token de aprovação humana válido."""
    return restart_whitelisted_service(
        service_name=service_name,
        allowed_whitelist=_ctx.config.allowed_restart_services,
        approval_token=approval_token,
        simulate=_ctx.simulate,
    )


@mcp.tool()
def clear_print_spooler(approval_token: str) -> str:
    """Reinicia/limpa o Spooler de Impressão do Windows mediante token de aprovação humana."""
    return clear_print_spooler_safe(
        allowed_whitelist=_ctx.config.allowed_restart_services,
        approval_token=approval_token,
        simulate=_ctx.simulate,
    )


@mcp.tool()
def check_system_applications() -> Dict[str, Any]:
    """Verifica o estado dos aplicativos do sistema (Gerenciador PDV, MetaPista, Global) e agentes AnyDesk/RustDesk."""
    return {
        "apps": check_monitored_apps(_ctx.config.monitored_apps, simulate=_ctx.simulate),
        "remote_access": check_remote_access_daemons(_ctx.config.remote_access, simulate=_ctx.simulate),
    }


@mcp.tool()
def restart_system_application(app_code: str, approval_token: str) -> str:
    """Reabre/reinicia um aplicativo do sistema (Gerenciador PDV, MetaPista ou Global) mediante token de aprovação."""
    return restart_whitelisted_app(
        app_code=app_code,
        targets=_ctx.config.monitored_apps,
        approval_token=approval_token,
        simulate=_ctx.simulate,
    )


@mcp.tool()
def unlock_remote_access_daemon(tool_name: str, approval_token: str) -> str:
    """Reinicia o serviço do AnyDesk ou RustDesk no PC do posto mediante token de aprovação humana."""
    return restart_remote_access_tool(tool_name=tool_name, approval_token=approval_token, simulate=_ctx.simulate)


@mcp.tool()
def check_station_sentinel() -> Dict[str, Any]:
    """Executa o Sentinela de Caixa: Backup local do banco, Relógio Oficial NTP.br, XMLs em Contingência e USB/COM Pinpad."""
    s_cfg = _ctx.config.sentinel
    return {
        "backup": check_local_backup_folder(
            backup_dir=s_cfg.backup_folder,
            max_age_hours=s_cfg.backup_max_age_hours,
            simulate=_ctx.simulate,
        ),
        "clock": check_ntp_clock_drift(ntp_host=s_cfg.ntp_server, simulate=_ctx.simulate),
        "contingency": check_contingency_xml_folder(
            contingency_dir=s_cfg.contingency_xml_folder,
            simulate=_ctx.simulate,
        ),
        "peripherals": check_usb_pos_peripherals(
            expected_pinpad_port=s_cfg.expected_pinpad_port,
            expected_printer_name=s_cfg.expected_printer_name,
            simulate=_ctx.simulate,
        ),
    }


@mcp.tool()
def sync_windows_clock(approval_token: str) -> str:
    """Ressincroniza o relógio do Windows com a Hora Oficial do Brasil (w32tm /resync) mediante aprovação humana."""
    return sync_windows_ntp_clock_safe(approval_token=approval_token, simulate=_ctx.simulate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor MCP Local QOS Tec para Postos")
    parser.add_argument("--config", default="", help="Caminho do config.yaml")
    parser.add_argument("--simulate", action="store_true", help="Ativar modo simulador seguro")
    args = parser.parse_args()
    cfg = load_edge_config(args.config)
    configure_mcp_runtime(cfg, simulate=args.simulate)
    mcp.run()
