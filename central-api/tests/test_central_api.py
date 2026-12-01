import os
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

os.environ["DATABASE_URL"] = "sqlite://"

from app.database import get_session
from app.llm.router import PROVIDER_PRESETS, extract_json_object
from app.main import app
from app.security.sanitizer import sanitize_lgpd_text
from app.services.seed import seed_initial_data


@pytest.fixture()
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        seed_initial_data(session)

    def override_session():
        with Session(test_engine) as s:
            yield s

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as tc:
        # Verify unauthenticated requests are blocked (401)
        unauth = tc.get("/api/v1/overview")
        assert unauth.status_code == 401

        # Authenticate default admin and set Bearer token for the session
        login_res = tc.post("/api/v1/auth/login", json={"username": "admin", "password": "qos@2026"})
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
        tc.headers["Authorization"] = f"Bearer {token}"
        yield tc
    app.dependency_overrides.clear()


def test_lgpd_sanitizer_masks_sensitive_fields():
    raw = (
        "Cliente CPF 123.456.789-00 pagou com cartao 4532 1111 2222 3333 "
        "Chave=23261112345678000199650010000123451000123456 token=supersecret999"
    )
    sanitized = sanitize_lgpd_text(raw)
    assert "123.456.789-00" not in sanitized
    assert "***.***.***-**" in sanitized
    assert "4532 1111 2222 3333" not in sanitized
    assert "[CARTAO_MASCARADO]" in sanitized
    assert "supersecret999" not in sanitized
    assert "[CHAVE_MASCARADA]" in sanitized


def test_multi_llm_presets_and_json_extractor():
    for required in ("openrouter", "nvidia", "opencode", "gemini", "openai", "custom"):
        assert required in PROVIDER_PRESETS
    fenced = 'Aqui está:\n```json\n{"status": "ok", "layer": "PISTA"}\n```'
    parsed = extract_json_object(fenced)
    assert parsed["status"] == "ok"
    assert parsed["layer"] == "PISTA"


def test_overview_and_stations_seeded(client: TestClient):
    resp = client.get("/api/v1/overview")
    assert resp.status_code == 200
    body = resp.json()
    assert body["kpis"]["total_stations"] == 4
    assert body["kpis"]["pending_approvals"] >= 1


def test_simulator_and_human_in_the_loop_approval_flow(client: TestClient):
    stations = client.get("/api/v1/stations").json()
    aldeota = next(s for s in stations if s["code"] == "POSTO-ALDEOTA-01")

    # 1) Simulate Integrador stopped (should belong to REPRESENTANTE and create PENDING approval)
    sim_resp = client.post(
        "/api/v1/incidents/simulate",
        json={"station_id": aldeota["id"], "scenario": "integrador_stopped"},
    )
    assert sim_resp.status_code == 200
    sim_data = sim_resp.json()
    assert sim_data["incident"]["responsible_party"] == "REPRESENTANTE"
    assert sim_data["incident"]["layer"] == "REDE_LOCAL"
    assert "123.456.789-00" not in sim_data["incident"]["sanitized_log_excerpt"]
    assert sim_data["approval"] is not None
    approval_id = sim_data["approval"]["id"]

    # 2) Approve action
    ap_resp = client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        json={"decided_by": "Gerânio (Fortaleza)", "channel": "DASHBOARD"},
    )
    assert ap_resp.status_code == 200
    assert ap_resp.json()["approval"]["status"] == "APPROVED"

    # 3) Edge agent polls pending command and reports execution result
    cmds = client.get(
        "/api/v1/edge/commands",
        params={"station_code": "POSTO-ALDEOTA-01", "api_key": "qos-demo-aldeota-key"},
    ).json()
    assert len(cmds) == 1
    token = cmds[0]["approval_token"]

    res_resp = client.post(
        "/api/v1/edge/commands/result",
        json={"approval_token": token, "success": True, "output": "Serviço reiniciado com sucesso."},
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "EXECUTED"


def test_sefaz_tax_rejection_classified_to_accountant(client: TestClient):
    stations = client.get("/api/v1/stations").json()
    maraponga = next(s for s in stations if s["code"] == "POSTO-MARAPONGA-04")
    sim_resp = client.post(
        "/api/v1/incidents/simulate",
        json={"station_id": maraponga["id"], "scenario": "sefaz_rejection"},
    )
    assert sim_resp.status_code == 200
    inc = sim_resp.json()["incident"]
    assert inc["responsible_party"] == "CONTADOR"
    assert inc["layer"] == "NUVEM_FISCAL"
    assert sim_resp.json()["approval"] is None


def test_edge_heartbeat_triggers_incident_on_new_failure(client: TestClient):
    hb_resp = client.post(
        "/api/v1/edge/heartbeat",
        json={
            "station_code": "POSTO-ALDEOTA-01",
            "api_key": "qos-demo-aldeota-key",
            "cert_days_remaining": 60,
            "disk_free_pct": 70.0,
            "contingency_pending_nfce": 0,
            "assets": [
                {
                    "name": "Concentrador Horustech Pista",
                    "asset_type": "CONCENTRADOR",
                    "layer": "PISTA",
                    "target": "192.168.1.50:1771",
                    "status": "CRITICAL",
                    "latency_ms": None,
                    "is_whitelisted_action": False,
                    "details": "Timeout TCP",
                }
            ],
            "log_excerpt": "Falha ao conectar concentrador CPF=111.222.333-44",
        },
    )
    assert hb_resp.status_code == 200
    data = hb_resp.json()
    assert data["incident_triggered"] is True
    assert data["incident_id"] is not None


def test_station_crud_and_edge_yaml_generator(client: TestClient):
    create_resp = client.post(
        "/api/v1/stations",
        json={
            "code": "POSTO-COCO-05",
            "cnpj": "55.666.777/0001-88",
            "name": "Posto Cocó Sul",
            "brand": "Ipiranga",
            "neighborhood": "Cocó",
            "city": "Fortaleza",
            "state": "CE",
            "erp_system": "IMEX WEB",
            "has_local_it": False,
            "manager_name": "Marcos Vieira",
            "manager_phone": "(85) 99988-7766",
            "concentrador_target": "192.168.10.50:1771",
            "create_default_assets": True,
        },
    )
    assert create_resp.status_code == 200
    st = create_resp.json()
    assert st["code"] == "POSTO-COCO-05"
    assert st["api_key"].startswith("qos_")

    cfg_resp = client.get(f"/api/v1/stations/{st['id']}/edge-config?central_url=https://alerta.anauedesign.com.br")
    assert cfg_resp.status_code == 200
    yaml_body = cfg_resp.json()["yaml"]
    assert 'station_code: "POSTO-COCO-05"' in yaml_body
    assert "192.168.10.50" in yaml_body
    assert 'central_url: "https://alerta.anauedesign.com.br"' in yaml_body

    del_resp = client.delete(f"/api/v1/stations/{st['id']}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True


def test_phase2_knowledge_rag_and_phase3_sla_report(client: TestClient):
    kb_list = client.get("/api/v1/knowledge").json()
    assert len(kb_list) >= 6

    ask_resp = client.post(
        "/api/v1/knowledge/ask",
        json={"question": "frentista encosta cartao rfid e bomba nao libera"},
    )
    assert ask_resp.status_code == 200
    ask_data = ask_resp.json()
    assert len(ask_data["sources"]) >= 1
    assert "RFID" in ask_data["answer"] or "cartão" in ask_data["answer"].lower()

    sla_resp = client.get("/api/v1/sla/report")
    assert sla_resp.status_code == 200
    sla = sla_resp.json()
    assert sla["summary"]["total_stations"] >= 4
    assert len(sla["stations"]) >= 4


def test_pc_hardware_and_network_monitoring(client: TestClient):
    fleet = client.get("/api/v1/computers").json()
    assert fleet["summary"]["total_pcs"] >= 4
    assert fleet["summary"]["offline_pcs"] >= 1
    assert fleet["summary"]["disk_alerts"] >= 1

    stations = client.get("/api/v1/stations").json()
    aldeota = next(s for s in stations if s["code"] == "POSTO-ALDEOTA-01")

    # Add a new PDV PC
    add_pc = client.post(
        f"/api/v1/stations/{aldeota['id']}/computers",
        json={
            "machine_code": "PDV-ALDEOTA-CX2",
            "machine_name": "PDV Caixa 02",
            "machine_role": "PDV_CAIXA",
            "local_ip": "192.168.1.22",
            "ram_total_gb": 8.0,
            "disk_total_gb": 240.0,
            "disk_type": "SSD",
        },
    )
    assert add_pc.status_code == 200
    pc_id = add_pc.json()["id"]

    # Toggle REDE ON -> REDE OFF
    toggled = client.post(f"/api/v1/computers/{pc_id}/toggle-online").json()
    assert toggled["is_online"] is False
    assert toggled["overall_health"] == "OFFLINE"

    # Simulate SSD SMART Critical incident -> classified as TI_POSTO
    sim_ssd = client.post(
        "/api/v1/incidents/simulate",
        json={"station_id": aldeota["id"], "scenario": "pc_ssd_smart_critical"},
    )
    assert sim_ssd.status_code == 200
    assert sim_ssd.json()["incident"]["responsible_party"] == "TI_POSTO"


def test_apps_certificates_internet_and_remote_access_modules(client: TestClient):
    # 1) System Apps (Gerenciador PDV, MetaPista, Global)
    apps = client.get("/api/v1/system-apps").json()
    assert apps["summary"]["total_apps"] >= 12
    frozen_app = next(i["app"] for i in apps["items"] if i["app"]["status"] != "RUNNING")
    restarted = client.post(f"/api/v1/system-apps/{frozen_app['id']}/restart-approved")
    assert restarted.status_code == 200
    assert restarted.json()["app"]["status"] == "RUNNING"

    # 2) Digital Certificates
    certs = client.get("/api/v1/certificates").json()
    assert certs["summary"]["total"] >= 4
    assert "Certificado Digital" in certs["items"][0]["renewal_whatsapp_message"]

    # 3) Internet Outages tracking
    inet = client.get("/api/v1/internet").json()
    assert inet["summary"]["total_stations"] >= 4
    first_st_id = inet["links"][0]["station_id"]
    drop_resp = client.post(f"/api/v1/stations/{first_st_id}/internet-toggle")
    assert drop_resp.status_code == 200
    assert drop_resp.json()["internet_online"] is False
    rec_resp = client.post(f"/api/v1/stations/{first_st_id}/internet-toggle")
    assert rec_resp.status_code == 200
    assert rec_resp.json()["internet_online"] is True

    # 4) Remote Access (AnyDesk + RustDesk)
    rem = client.get("/api/v1/remote-access").json()
    assert rem["summary"]["total_hosts"] >= 4
    assert rem["items"][0]["anydesk_uri"].startswith("anydesk:")


def test_auth_users_watchdog_and_windows_installer(client: TestClient):
    # Invalid login rejected
    bad = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401

    # Create VIEWER user scoped to station 1
    stations = client.get("/api/v1/stations").json()
    st_id = stations[0]["id"]
    u_resp = client.post(
        "/api/v1/users",
        json={
            "username": "cliente.aldeota",
            "full_name": "Cliente Aldeota",
            "password": "cliente123",
            "role": "VIEWER",
            "station_id": st_id,
        },
    )
    assert u_resp.status_code == 200
    assert u_resp.json()["role"] == "VIEWER"

    # Generate 1-click Windows Service PowerShell installer
    inst = client.get(f"/api/v1/stations/{st_id}/windows-installer").json()
    assert inst["filename"].endswith(".ps1")
    assert "Register-ScheduledTask" in inst["script"]

    # Activate Watchdog on station and run check with 0s timeout to detect silence
    client.post(f"/api/v1/stations/{st_id}/toggle-watchdog")
    wd = client.post("/api/v1/watchdog/run-check?timeout_sec=0").json()
    assert wd["checked"] is True
    assert wd["triggered_count"] >= 1


def test_station_sentinel_backup_clock_and_usb(client: TestClient):
    sent = client.get("/api/v1/sentinel").json()
    assert sent["summary"]["total_monitored"] >= 4
    assert sent["summary"]["backup_alerts"] >= 1
    assert sent["summary"]["clock_alerts"] >= 1
    assert sent["summary"]["usb_alerts"] >= 1

    first_st_id = sent["items"][0]["sentinel"]["station_id"]

    # Simulate clock drift and verify AI triage assigns sync_windows_clock safe command
    sim = client.post(f"/api/v1/stations/{first_st_id}/simulate-sentinel?kind=clock_drift")
    assert sim.status_code == 200
    assert sim.json()["sentinel"]["clock_status"] == "CRITICAL"
    assert sim.json()["incident"]["safe_remote_command"] == "sync_windows_clock"

    # Sync clock back to NTP.br
    synced = client.post(f"/api/v1/stations/{first_st_id}/sync-clock")
    assert synced.status_code == 200
    assert synced.json()["sentinel"]["clock_status"] == "OK"

    # Simulate COM port change and repoint Pinpad
    sim_usb = client.post(f"/api/v1/stations/{first_st_id}/simulate-sentinel?kind=pinpad_com_changed")
    assert sim_usb.status_code == 200
    assert sim_usb.json()["sentinel"]["pinpad_status"] == "PORT_CHANGED"
    repointed = client.post(f"/api/v1/stations/{first_st_id}/repoint-pinpad")
    assert repointed.status_code == 200
    assert repointed.json()["sentinel"]["pinpad_status"] == "OK"


def test_whatsapp_dispatch_and_public_mobile_one_click_approval(client: TestClient):
    hub = client.get("/api/v1/whatsapp").json()
    assert hub["config"]["provider_type"] == "SIMULATED_LOG"
    assert "EVOLUTION_API" in hub["presets"]
    assert "WAHA" in hub["presets"]

    # Send test message
    tst = client.post("/api/v1/whatsapp/test", json={"phone": "(85) 99988-7766"})
    assert tst.status_code == 200
    assert tst.json()["ok"] is True
    assert tst.json()["log"]["recipient_phone"] == "5585999887766"

    # Trigger simulated incident that creates a pending ActionApproval + WhatsApp 1-click link
    stations = client.get("/api/v1/stations").json()
    st_id = stations[0]["id"]
    sim = client.post(f"/api/v1/stations/{st_id}/simulate-sentinel?kind=clock_drift").json()
    inc_id = sim["incident"]["id"]

    hub_after = client.get("/api/v1/whatsapp").json()
    latest_log = next(
        l["log"] for l in hub_after["logs"] if l["log"]["incident_id"] == inc_id and l["log"]["approval_url"]
    )
    token = latest_log["approval_url"].split("/aprovar/")[1]

    # Public mobile token inspection & 1-click execution (even without JWT header)
    pub_get = client.get(f"/api/v1/public-approvals/{token}", headers={"Authorization": ""})
    assert pub_get.status_code == 200
    assert pub_get.json()["approval"]["command_name"] == "sync_windows_clock"

    pub_exec = client.post(
        f"/api/v1/public-approvals/{token}/decide",
        json={"action": "APPROVE_AND_EXECUTE", "decided_by": "Representante Celular"},
        headers={"Authorization": ""},
    )
    assert pub_exec.status_code == 200
    assert pub_exec.json()["approval"]["status"] == "EXECUTED"

    # Send certificate renewal alert via WhatsApp hub
    certs = client.get("/api/v1/certificates").json()
    cert_id = certs["items"][0]["certificate"]["id"]
    cert_send = client.post(f"/api/v1/whatsapp/send-certificate/{cert_id}", json={})
    assert cert_send.status_code == 200
    assert cert_send.json()["ok"] is True


def test_waha_qr_endpoints_and_jev_orchestrator_webhook(client: TestClient):
    # 1) WAHA session endpoint responds gracefully even when local container is offline in unit test
    waha_st = client.get("/api/v1/whatsapp/waha/session")
    assert waha_st.status_code == 200
    assert "status" in waha_st.json()

    # 2) JEV dashboard seeded and simulator cross-checks live Messejana telemetry
    jev = client.get("/api/v1/jev").json()
    assert jev["config"]["mode"] == "COPILOT"
    assert jev["summary"]["total_triaged"] >= 2

    sim = client.post(
        "/api/v1/jev/simulate-inbound",
        json={
            "sender_phone": "5585988112233",
            "sender_name": "Gerente Messejana",
            "message_text": "No Posto Messejana o Pinpad USB parou e a NFC-e deu erro 704!",
        },
    )
    assert sim.status_code == 200
    inter = sim.json()["interaction"]
    assert inter["detected_intent"] == "SUPORTE_IMEX_PDV"
    assert "Messejana" in inter["suggested_reply"]

    # Switch WhatsApp back to SIMULATED_LOG and approve-send JEV suggestion
    client.put(
        "/api/v1/whatsapp/config",
        json={
            "provider_type": "SIMULATED_LOG",
            "base_url": "local://simulated",
            "instance_name": "default",
            "representative_phone": "5585999990000",
            "public_dashboard_url": "https://alerta.anauedesign.com.br",
        },
    )
    approved = client.post(f"/api/v1/jev/logs/{inter['id']}/approve-send")
    assert approved.status_code == 200
    assert approved.json()["interaction"]["status"] == "APPROVED_SENT"

    # 3) Inbound WAHA webhook ignores groups & fromMe, processes real inbound customer message
    ignored_grp = client.post(
        "/api/v1/webhooks/waha",
        json={
            "event": "message",
            "payload": {"from": "120363000000@g.us", "fromMe": False, "body": "Bom dia grupo"},
        },
        headers={"Authorization": ""},
    )
    assert ignored_grp.status_code == 200
    assert ignored_grp.json()["processed"] is False

    real_msg = client.post(
        "/api/v1/webhooks/waha",
        json={
            "event": "message.any",
            "payload": {
                "from": "5585997776655@c.us",
                "fromMe": False,
                "body": "Preciso falar com um atendente #humano urgente",
                "_data": {"notifyName": "Caixa Posto Aldeota"},
            },
        },
        headers={"Authorization": ""},
    )
    assert real_msg.status_code == 200
    assert real_msg.json()["processed"] is True


def test_meta_lgpd_compliance_and_public_endpoints(client: TestClient):
    # 1) Public compliance endpoint works without JWT (for Meta crawlers & visitors)
    pub = client.get("/api/v1/public/compliance-info", headers={"Authorization": ""})
    assert pub.status_code == 200
    assert pub.json()["total_items"] == 17
    assert pub.json()["compliant_items"] == 17
    assert pub.json()["company"]["tracking_scripts_enabled"] is False

    # 2) Public LGPD form requires explicit consent checkbox
    no_consent = client.post(
        "/api/v1/public/lgpd-requests",
        json={
            "requester_name": "João Titular",
            "contact_info": "85999887766",
            "request_type": "OPT_OUT_WHATSAPP",
            "consent_confirmed": False,
        },
        headers={"Authorization": ""},
    )
    assert no_consent.status_code == 400

    valid_req = client.post(
        "/api/v1/public/lgpd-requests",
        json={
            "requester_name": "João Titular",
            "contact_info": "85999887766",
            "request_type": "OPT_OUT_WHATSAPP",
            "consent_confirmed": True,
        },
        headers={"Authorization": ""},
    )
    assert valid_req.status_code == 200
    assert valid_req.json()["protocol"].startswith("LGPD-")
    req_id = valid_req.json()["request"]["id"]

    # 3) Admin updates company CNPJ/address and resolves LGPD ticket
    upd = client.put(
        "/api/v1/compliance/company",
        json={
            "legal_name": "QOS Tecnologia Fortaleza Ltda.",
            "trade_name": "QOS Tec NOC",
            "cnpj": "12.345.678/0001-99",
            "address": "Av. Santos Dumont, Fortaleza - CE",
            "dpo_name": "DPO QOS",
            "dpo_email": "dpo@anauedesign.com.br",
            "support_phone": "+55 85 99999-0000",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["company"]["cnpj"] == "12.345.678/0001-99"

    res_ticket = client.post(f"/api/v1/compliance/lgpd-requests/{req_id}/resolve")
    assert res_ticket.status_code == 200
    assert res_ticket.json()["request"]["status"] == "COMPLETED"









