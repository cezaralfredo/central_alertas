import secrets
from sqlmodel import Session, select

from app.llm.router import PROVIDER_PRESETS
from app.models import ActionApproval, Incident, LLMProviderConfig, MonitoredAsset, Station, utcnow


def seed_initial_data(session: Session) -> None:
    """Populate realistic Fortaleza-CE gas stations, LLM provider presets, and demo incidents on first run."""
    existing_llm = session.exec(select(LLMProviderConfig)).first()
    if not existing_llm:
        default_providers = [
            LLMProviderConfig(
                name="OpenRouter (Multi-Modelos)",
                provider_type="openrouter",
                base_url=PROVIDER_PRESETS["openrouter"]["base_url"],
                model_name="meta-llama/llama-3.3-70b-instruct",
                is_primary=True,
                enabled=True,
            ),
            LLMProviderConfig(
                name="NVIDIA NIM (Inference Microservices)",
                provider_type="nvidia",
                base_url=PROVIDER_PRESETS["nvidia"]["base_url"],
                model_name="meta/llama-3.1-70b-instruct",
                is_fallback=True,
                enabled=True,
            ),
            LLMProviderConfig(
                name="OpenCode (Zen / OpenAI-Compatible)",
                provider_type="opencode",
                base_url=PROVIDER_PRESETS["opencode"]["base_url"],
                model_name="claude-3-5-sonnet",
                enabled=True,
            ),
            LLMProviderConfig(
                name="Google Gemini API",
                provider_type="gemini",
                base_url=PROVIDER_PRESETS["gemini"]["base_url"],
                model_name="gemini-2.5-flash",
                enabled=True,
            ),
            LLMProviderConfig(
                name="OpenAI Oficial",
                provider_type="openai",
                base_url=PROVIDER_PRESETS["openai"]["base_url"],
                model_name="gpt-4o-mini",
                enabled=True,
            ),
            LLMProviderConfig(
                name="Motor Especialista Determinístico (Offline/Contingência)",
                provider_type="rule_based",
                base_url="local://rule-engine",
                model_name="qos-3-layer-specialist-v1",
                enabled=True,
                last_test_status="OK",
                last_test_message="Ativo nativamente como fallback imediato sem custo de API.",
            ),
        ]
        for cfg in default_providers:
            session.add(cfg)
        session.commit()

    existing_station = session.exec(select(Station)).first()
    if existing_station:
        return

    stations = [
        Station(
            code="POSTO-ALDEOTA-01",
            name="Posto Aldeota Matriz",
            brand="Petrobras",
            neighborhood="Aldeota",
            city="Fortaleza",
            state="CE",
            erp_system="IMEX WEB / Xpert",
            has_local_it=True,
            manager_name="Carlos Eduardo",
            manager_phone="(85) 99911-2233",
            api_key="qos-demo-aldeota-key",
            overall_status="ONLINE",
            pista_status="OK",
            rede_status="OK",
            nuvem_status="OK",
            cert_days_remaining=84,
            disk_free_pct=71.5,
            last_heartbeat=utcnow(),
        ),
        Station(
            code="POSTO-BEIRAMAR-02",
            name="Posto Beira Mar Sul",
            brand="Ipiranga",
            neighborhood="Meireles",
            city="Fortaleza",
            state="CE",
            erp_system="IMEX WEB / MetaPosto",
            has_local_it=False,
            manager_name="Fernanda Lima",
            manager_phone="(85) 99822-4455",
            api_key="qos-demo-beiramar-key",
            overall_status="DEGRADED",
            pista_status="OK",
            rede_status="CRITICAL",
            nuvem_status="OK",
            cert_days_remaining=12,
            disk_free_pct=54.0,
            last_heartbeat=utcnow(),
        ),
        Station(
            code="POSTO-MESSEJANA-03",
            name="Auto Posto Messejana BR-116",
            brand="Shell",
            neighborhood="Messejana",
            city="Fortaleza",
            state="CE",
            erp_system="IMEX WEB / Xpert",
            has_local_it=False,
            manager_name="Roberto Alves",
            manager_phone="(85) 99733-6677",
            api_key="qos-demo-messejana-key",
            overall_status="CRITICAL",
            pista_status="CRITICAL",
            rede_status="OK",
            nuvem_status="OK",
            cert_days_remaining=140,
            disk_free_pct=62.0,
            last_heartbeat=utcnow(),
        ),
        Station(
            code="POSTO-MARAPONGA-04",
            name="Posto Maraponga Eco",
            brand="Bandeira Branca",
            neighborhood="Maraponga",
            city="Fortaleza",
            state="CE",
            erp_system="IMEX WEB",
            has_local_it=True,
            manager_name="Juliana Rocha",
            manager_phone="(85) 99644-8899",
            api_key="qos-demo-maraponga-key",
            overall_status="ONLINE",
            pista_status="OK",
            rede_status="OK",
            nuvem_status="OK",
            cert_days_remaining=210,
            disk_free_pct=78.2,
            last_heartbeat=utcnow(),
        ),
    ]

    for st in stations:
        session.add(st)
    session.commit()
    for st in stations:
        session.refresh(st)

    # Seed standard 3-layer assets per station
    for st in stations:
        is_beiramar = st.code == "POSTO-BEIRAMAR-02"
        is_messejana = st.code == "POSTO-MESSEJANA-03"
        base_assets = [
            MonitoredAsset(
                station_id=st.id,
                name="Concentrador Horustech Pista",
                asset_type="CONCENTRADOR",
                layer="PISTA",
                target="192.168.1.50:1771",
                status="CRITICAL" if is_messejana else "OK",
                latency_ms=None if is_messejana else 2.4,
                details="Timeout TCP na LAN (verificar RJ45/energia)" if is_messejana else "Online - 12 bicos sincronizados",
            ),
            MonitoredAsset(
                station_id=st.id,
                name="Console ATG Veeder-Root TLS-350",
                asset_type="ATG",
                layer="PISTA",
                target="192.168.1.55:10001",
                status="OK",
                latency_ms=3.1,
                details="4 tanques monitorados sem alarmes",
            ),
            MonitoredAsset(
                station_id=st.id,
                name="Serviço Integrador Concentrador (DLL)",
                asset_type="SERVICO_WINDOWS",
                layer="REDE_LOCAL",
                target="ImexIntegradorPista",
                status="CRITICAL" if is_beiramar else "OK",
                is_whitelisted_action=True,
                details="Serviço parado (Stopped)" if is_beiramar else "Running",
            ),
            MonitoredAsset(
                station_id=st.id,
                name="Gerenciador TEF / SiTef",
                asset_type="SERVICO_WINDOWS",
                layer="REDE_LOCAL",
                target="SiTefService",
                status="OK",
                is_whitelisted_action=True,
                details="Running",
            ),
            MonitoredAsset(
                station_id=st.id,
                name="Access Point Wi-Fi Cobertura Pista",
                asset_type="ACCESS_POINT",
                layer="REDE_LOCAL",
                target="192.168.1.60:80",
                status="OK",
                latency_ms=1.8,
                details="Smart POS conectados",
            ),
            MonitoredAsset(
                station_id=st.id,
                name="Sincronizador Nuvem IMEX WEB",
                asset_type="SERVICO_WINDOWS",
                layer="NUVEM_FISCAL",
                target="ImexCloudSync",
                status="OK",
                is_whitelisted_action=True,
                details="Sincronizado há 20s",
            ),
            MonitoredAsset(
                station_id=st.id,
                name="Webservice NFC-e SEFAZ-CE",
                asset_type="SEFAZ",
                layer="NUVEM_FISCAL",
                target="nfce.sefaz.ce.gov.br:443",
                status="OK",
                latency_ms=28.5,
                details="SEFAZ-CE Operacional",
            ),
        ]
        for asset in base_assets:
            session.add(asset)
    session.commit()

    # Demo Incident 1: Remote solvable with Human-in-the-loop approval pending (Beira Mar)
    beiramar = next(s for s in stations if s.code == "POSTO-BEIRAMAR-02")
    inc1 = Incident(
        station_id=beiramar.id,
        title="Serviço Crítico Parado: Serviço Integrador Concentrador (DLL)",
        symptom="Abastecimentos realizados na pista não sobem para a tela do PDV.",
        layer="REDE_LOCAL",
        severity="CRITICAL",
        responsible_party="REPRESENTANTE",
        can_resolve_remotely=True,
        requires_onsite=False,
        root_cause=(
            "Teste 1 OK (Concentrador Horustech 192.168.1.50 responde em 2.4ms), porém Teste 2 falhou: "
            "o serviço Windows 'ImexIntegradorPista' parou no servidor local."
        ),
        recommended_action="Autorizar o reinício remoto seguro do serviço 'ImexIntegradorPista' (presente na whitelist) e validar fila do PDV.",
        safe_remote_command="restart_allowed_service",
        safe_remote_target="ImexIntegradorPista",
        dispatch_target_role="GERENTE_POSTO",
        dispatch_message=(
            "Olá Fernanda Lima, identificamos parada no serviço integrador de pista do Posto Beira Mar Sul "
            "e já estamos restabelecendo remotamente."
        ),
        llm_provider_used="rule_based",
        status="AWAITING_APPROVAL",
    )
    session.add(inc1)
    session.commit()
    session.refresh(inc1)

    ap1 = ActionApproval(
        incident_id=inc1.id,
        station_id=beiramar.id,
        command_name="restart_allowed_service",
        target_name="ImexIntegradorPista",
        approval_token=secrets.token_urlsafe(16),
        status="PENDING",
    )
    session.add(ap1)

    # Demo Incident 2: Onsite hardware/LAN issue belonging to TI do Posto (Messejana)
    messejana = next(s for s in stations if s.code == "POSTO-MESSEJANA-03")
    inc2 = Incident(
        station_id=messejana.id,
        title="Concentrador de Pista Sem Comunicação (192.168.1.50:1771)",
        symptom="Perda total de leitura de bicos no caixa; servidor e internet operacionais.",
        layer="PISTA",
        severity="CRITICAL",
        responsible_party="TI_POSTO",
        can_resolve_remotely=False,
        requires_onsite=True,
        root_cause=(
            "Teste 1 falhou: o concentrador Horustech (192.168.1.50) não responde a ping/TCP na LAN. "
            "Provável queda de energia no concentrador, porta de switch travada ou cabo RJ45 oxidado."
        ),
        recommended_action="Acionar gerente/TI no local para verificar nobreak do concentrador e cabo de rede no switch.",
        dispatch_target_role="GERENTE_POSTO",
        dispatch_message=(
            "Olá Roberto Alves, nosso monitoramento detectou que o Concentrador de Bombas (192.168.1.50) "
            "no Auto Posto Messejana BR-116 perdeu conexão física na rede local. Por favor, verifiquem a energia do concentrador e o cabo no switch."
        ),
        llm_provider_used="rule_based",
        status="ESCALATED",
    )
    session.add(inc2)
    session.commit()
