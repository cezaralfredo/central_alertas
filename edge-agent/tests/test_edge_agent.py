import pytest

from agent.collectors.log_sanitizer import sanitize_log_text
from agent.config import load_edge_config
from agent.mcp_server import (
    check_station_sentinel,
    check_system_applications,
    configure_mcp_runtime,
    restart_allowed_service,
    restart_system_application,
    run_three_layer_diagnostics,
    sync_windows_clock,
)


def test_edge_config_loads_example():
    cfg = load_edge_config()
    assert cfg.station_code == "POSTO-ALDEOTA-01"
    assert "ImexIntegradorPista" in cfg.allowed_restart_services


def test_three_layer_diagnostics_in_simulator_mode():
    cfg = load_edge_config()
    configure_mcp_runtime(cfg, simulate=True)

    healthy = run_three_layer_diagnostics()
    assert healthy["three_layer_summary"]["test_1_pista"] == "OK"
    assert healthy["three_layer_summary"]["test_2_rede_local"] == "OK"
    assert healthy["three_layer_summary"]["test_3_nuvem_sefaz"] == "OK"
    assert healthy["health"]["disk_smart_status"] == "OK"
    assert healthy["health"]["network_online"] is True
    assert healthy["health"]["ram_total_gb"] > 0
    assert healthy["health"]["disk_free_gb"] >= 0

    degraded = run_three_layer_diagnostics(
        simulated_failures=["CONCENTRADOR"],
        simulated_stopped_services=["ImexIntegradorPista"],
    )
    assert degraded["three_layer_summary"]["test_1_pista"] == "FAILURE"
    assert degraded["three_layer_summary"]["test_2_rede_local"] == "FAILURE"


def test_mcp_whitelist_and_approval_token_guardrails():
    cfg = load_edge_config()
    configure_mcp_runtime(cfg, simulate=True)

    # Reject missing/short approval token
    with pytest.raises(PermissionError):
        restart_allowed_service("ImexIntegradorPista", approval_token="")

    # Reject service outside whitelist (e.g., Windows Defender or SQL Server)
    with pytest.raises(PermissionError):
        restart_allowed_service("MSSQLSERVER", approval_token="valid-approval-token-12345")

    # Allow whitelisted service with valid approval token
    out = restart_allowed_service("ImexIntegradorPista", approval_token="valid-approval-token-12345")
    assert "reiniciado" in out.lower()


def test_edge_log_sanitizer():
    masked = sanitize_log_text("CPF=012.345.678-99 api_key=minhachavesecreta")
    assert "012.345.678-99" not in masked
    assert "minhachavesecreta" not in masked


def test_monitored_apps_and_remote_access_mcp():
    cfg = load_edge_config()
    configure_mcp_runtime(cfg, simulate=True)
    bundle = check_system_applications()
    codes = {a["app_code"] for a in bundle["apps"]}
    assert {"GERENCIADOR_PDV", "METAPISTA", "GLOBAL"}.issubset(codes)
    assert bundle["remote_access"]["anydesk_status"] == "ONLINE"

    res = restart_system_application("METAPISTA", approval_token="valid-token-99999")
    assert "MetaPista" in res


def test_sentinel_collectors_and_clock_sync():
    cfg = load_edge_config()
    configure_mcp_runtime(cfg, simulate=True)

    sent = check_station_sentinel()
    assert sent["backup"]["backup_status"] == "OK"
    assert sent["clock"]["clock_status"] == "OK"
    assert sent["contingency"]["contingency_status"] == "OK"
    assert sent["peripherals"]["pinpad_status"] == "OK"

    with pytest.raises(PermissionError):
        sync_windows_clock(approval_token="")

    out = sync_windows_clock(approval_token="approved-token-clock-123")
    assert "ntp.br" in out.lower() or "w32tm" in out.lower()


