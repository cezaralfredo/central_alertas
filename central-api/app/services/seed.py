import secrets
from sqlmodel import Session, select

from app.llm.router import PROVIDER_PRESETS
from app.models import (
    ActionApproval,
    Incident,
    KnowledgeArticle,
    LLMProviderConfig,
    MonitoredAsset,
    Station,
    StationComputer,
    utcnow,
)


def _seed_knowledge_articles(session: Session) -> None:
    if session.exec(select(KnowledgeArticle)).first():
        return

    articles = [
        KnowledgeArticle(
            title="Concentrador Companytec / Horustech — Bico não sobe abastecimento ou sem resposta",
            category="CONCENTRADOR",
            equipment_brand="Companytec / Horustech",
            tags="horustech, cbc, companytec, bico, rs-485, loop de corrente, icom, manual",
            symptom_keywords="bico nao libera abastecimento nao sobe concentrador offline timeout 1771",
            scope_owner="TI_POSTO",
            solution_steps=(
                "1. Teste ping e socket TCP no IP fixo do concentrador (ex: 192.168.1.50 porta 1771).\n"
                "2. Se NÃO responder ping: falha física/LAN — peça ao TI/gerente do posto para checar nobreak, switch e cabo RJ45 (oxidação por maresia é comum em Fortaleza).\n"
                "3. Se responder ping mas todos os bicos falharem no PDV: verifique e reinicie o serviço 'ImexIntegradorPista' (DLL) no servidor (Escopo Representante).\n"
                "4. Se apenas 1 bico/bomba não responde no concentrador: verifique se a chave da bomba foi virada para 'Manual' ou acione a Assistência Técnica Credenciada de Bombas (lacre INMETRO / placa ICOM / RS-485)."
            ),
        ),
        KnowledgeArticle(
            title="Identificador de Frentista RFID (Identfid / EZID) — Cartão não libera bomba",
            category="CONCENTRADOR",
            equipment_brand="Companytec Identfid / Geral",
            tags="rfid, frentista, cartao, tag, identfid, bloqueio bomba",
            symptom_keywords="frentista encosta cartao tag rfid bomba nao libera bloqueada",
            scope_owner="REPRESENTANTE",
            solution_steps=(
                "1. Peça para testar outro cartão RFID sabidamente ativo na mesma bomba.\n"
                "2. Se outro cartão funcionar: o problema é apenas de cadastro/turno ou tag danificado — confira no IMEX WEB / Retaguarda se o frentista está ativo e reenvie a carga de cartões para a memória do concentrador.\n"
                "3. Se NENHUM cartão ler naquela ilha: falha física no leitor RFID da bomba ou cabeamento RS-485 — escale para manutenção de pista/bombas."
            ),
        ),
        KnowledgeArticle(
            title="Medidor de Tanques Veeder-Root (TLS-350 / TLS-450) — Sem leitura ou Alarme Ambiental",
            category="ATG_TANQUES",
            equipment_brand="Gilbarco Veeder-Root",
            tags="veeder-root, tls-350, tls-450, atg, tanque, lmc, porta 10001, sonda, agua",
            symptom_keywords="tanque sem leitura veeder root atg alarme vazamento agua lmc divergencia",
            scope_owner="TECNICO_BOMBA",
            solution_steps=(
                "1. Teste conectividade TCP na porta do console (geralmente IP fixo porta 10001).\n"
                "2. Se a porta TCP responder: confira o mapeamento de tanques no sistema IMEX para geração do LMC (Escopo Representante).\n"
                "3. Se o visor físico do Veeder-Root exibir alarme de Sonda, Água Alta ou Sensor Intersticial: NÃO altere calibração — acione imediatamente a equipe especializada de manutenção de tanques/ATG."
            ),
        ),
        KnowledgeArticle(
            title="SEFAZ-CE NFC-e — Rejeições Tributárias de Combustíveis (ICMS Monofásico, NCM e CFOP)",
            category="SEFAZ_CE",
            equipment_brand="SEFAZ-CE / IMEX Fiscal",
            tags="sefaz-ce, nfce, rejeicao, 778, icms monofasico, cst 61, cfop 5656, ncm, certificado a1",
            symptom_keywords="rejeicao sefaz nfce ncm cfop cst monofasico gasolina diesel etanol certificado vencido",
            scope_owner="CONTADOR",
            solution_steps=(
                "1. Verifique o código exato da rejeição no XML/log sanitizado.\n"
                "2. Se for erro de Certificado Digital expirado ou relógio do Windows adiantado/atrasado (>5 min): ajuste NTP/horário ou importe o novo arquivo .PFX (Escopo Representante / TI).\n"
                "3. Se for rejeição de NCM (ex: 27101259 Gasolina, 27101921 Diesel), CFOP (ex: 5656 venda de combustível a consumidor final) ou CST de ICMS Monofásico (CST 61): encaminhe ao Contador do posto para validar a parametrização tributária vigente antes de alterar o cadastro."
            ),
        ),
        KnowledgeArticle(
            title="TEF / SiTef e Smart POS na Pista — Pinpad Travado vs Queda de Wi-Fi na Cobertura",
            category="TEF_PAGAMENTOS",
            equipment_brand="Fiserv SiTef / PayGo / Smart POS",
            tags="tef, sitef, paygo, pinpad, smart pos, smart pay, wifi pista, porta com",
            symptom_keywords="pinpad travado aguarde sitef erro smart pos lento sem sinal wifi ilha",
            scope_owner="REPRESENTANTE",
            solution_steps=(
                "1. Caixa Fixo (Pinpad): verifique no Gerenciador de Dispositivos se a porta COM mudou por mau contato USB. Se a porta estiver OK, autorize o reinício do serviço 'SiTefService'.\n"
                "2. Smart POS na Pista (Smart Pay): confira se o abastecimento aparece normalmente no PDV fixo do caixa.\n"
                "3. Se aparece no caixa e falha só no Smart POS: verifique se o Access Point Wi-Fi da cobertura da pista está respondendo ping — cobertura metálica exige AP dedicado (Escopo TI do Posto)."
            ),
        ),
        KnowledgeArticle(
            title="IMEX WEB / Xpert / MetaPosto — Contingência Offline e Fechamento de Turno",
            category="IMEX_SISTEMA",
            equipment_brand="IMEX / Xpert / MetaPosto",
            tags="imex web, xpert, metaposto, contingencia, offline, sincronizador, encerrante, turno",
            symptom_keywords="contingencia fila notas presas sincronizador nuvem diferenca encerrante fechamento turno",
            scope_owner="REPRESENTANTE",
            solution_steps=(
                "1. Após retorno de queda de internet, verifique se o serviço 'ImexCloudSync' está em execução.\n"
                "2. Caso existam NFC-e presas em contingência há mais de 15 min com SEFAZ-CE online, reinicie o sincronizador ou dispare a transmissão do lote pendente.\n"
                "3. Em divergência de encerrante no fechamento de turno: valide no log do concentrador se houve abastecimento em modo 'Manual' (fora da automação) durante manutenção na pista."
            ),
        ),
    ]
    for art in articles:
        session.add(art)
    session.commit()


def create_standard_station_assets(
    session: Session,
    station_id: int,
    concentrador_target: str = "192.168.1.50:1771",
    atg_target: str = "192.168.1.55:10001",
    ap_target: str = "192.168.1.60:80",
    concentrador_status: str = "OK",
    integrador_status: str = "OK",
) -> None:
    base_assets = [
        MonitoredAsset(
            station_id=station_id,
            name="Concentrador Horustech Pista",
            asset_type="CONCENTRADOR",
            layer="PISTA",
            target=concentrador_target,
            status=concentrador_status,
            latency_ms=None if concentrador_status != "OK" else 2.4,
            details="Timeout TCP na LAN (verificar RJ45/energia)" if concentrador_status != "OK" else "Online - Bicos sincronizados",
        ),
        MonitoredAsset(
            station_id=station_id,
            name="Console ATG Veeder-Root TLS-350",
            asset_type="ATG",
            layer="PISTA",
            target=atg_target,
            status="OK",
            latency_ms=3.1,
            details="Tanques monitorados sem alarmes",
        ),
        MonitoredAsset(
            station_id=station_id,
            name="Serviço Integrador Concentrador (DLL)",
            asset_type="SERVICO_WINDOWS",
            layer="REDE_LOCAL",
            target="ImexIntegradorPista",
            status=integrador_status,
            is_whitelisted_action=True,
            details="Serviço parado (Stopped)" if integrador_status != "OK" else "Running",
        ),
        MonitoredAsset(
            station_id=station_id,
            name="Gerenciador TEF / SiTef",
            asset_type="SERVICO_WINDOWS",
            layer="REDE_LOCAL",
            target="SiTefService",
            status="OK",
            is_whitelisted_action=True,
            details="Running",
        ),
        MonitoredAsset(
            station_id=station_id,
            name="Access Point Wi-Fi Cobertura Pista",
            asset_type="ACCESS_POINT",
            layer="REDE_LOCAL",
            target=ap_target,
            status="OK",
            latency_ms=1.8,
            details="Smart POS conectados",
        ),
        MonitoredAsset(
            station_id=station_id,
            name="Sincronizador Nuvem IMEX WEB",
            asset_type="SERVICO_WINDOWS",
            layer="NUVEM_FISCAL",
            target="ImexCloudSync",
            status="OK",
            is_whitelisted_action=True,
            details="Sincronizado",
        ),
        MonitoredAsset(
            station_id=station_id,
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


def create_default_station_computer(session: Session, station: Station) -> None:
    existing = session.exec(select(StationComputer).where(StationComputer.station_id == station.id)).first()
    if existing or station.id is None:
        return
    pc = StationComputer(
        station_id=station.id,
        machine_code=f"SRV-{station.code[:12]}",
        machine_name="Servidor Retaguarda / Caixa Principal",
        machine_role="SERVIDOR",
        hostname=f"WIN-{station.code[:10]}",
        os_info="Windows 11 Pro",
        local_ip="192.168.1.10",
        nic_speed_mbps=1000,
        is_online=True,
        cpu_percent=16.5,
        ram_total_gb=8.0,
        ram_used_gb=3.4,
        ram_percent=42.5,
        disk_total_gb=240.0,
        disk_free_gb=168.0,
        disk_free_pct=70.0,
        disk_type="SSD",
        disk_model="Kingston A400 240GB",
        disk_smart_status="OK",
        uptime_hours=48.0,
        overall_health="OK",
    )
    session.add(pc)
    session.commit()


def _seed_demo_computers_if_empty(session: Session) -> None:
    if session.exec(select(StationComputer)).first():
        return
    all_stations = list(session.exec(select(Station)).all())
    for st in all_stations:
        if st.id is None:
            continue
        if st.code == "POSTO-BEIRAMAR-02":
            session.add(
                StationComputer(
                    station_id=st.id,
                    machine_code="SRV-BEIRAMAR-01",
                    machine_name="Servidor Retaguarda Beira Mar",
                    machine_role="SERVIDOR",
                    hostname="SRV-BEIRAMAR",
                    os_info="Windows 10 Pro",
                    local_ip="192.168.1.10",
                    nic_speed_mbps=1000,
                    is_online=True,
                    cpu_percent=34.0,
                    ram_total_gb=8.0,
                    ram_used_gb=5.8,
                    ram_percent=72.5,
                    disk_total_gb=240.0,
                    disk_free_gb=26.4,
                    disk_free_pct=11.0,
                    disk_type="SSD",
                    disk_model="WD Green SSD 240GB",
                    disk_smart_status="WARNING",
                    uptime_hours=312.0,
                    overall_health="WARNING",
                )
            )
            session.add(
                StationComputer(
                    station_id=st.id,
                    machine_code="PDV-BEIRAMAR-CX1",
                    machine_name="PDV Caixa Pista 01",
                    machine_role="PDV_CAIXA",
                    hostname="PDV-BM-01",
                    os_info="Windows 10 IoT",
                    local_ip="192.168.1.21",
                    nic_speed_mbps=100,
                    is_online=True,
                    cpu_percent=61.0,
                    ram_total_gb=4.0,
                    ram_used_gb=3.6,
                    ram_percent=90.0,
                    disk_total_gb=120.0,
                    disk_free_gb=54.0,
                    disk_free_pct=45.0,
                    disk_type="SSD",
                    disk_model="Kingston SSD 120GB",
                    disk_smart_status="OK",
                    uptime_hours=190.0,
                    overall_health="WARNING",
                )
            )
        elif st.code == "POSTO-MESSEJANA-03":
            session.add(
                StationComputer(
                    station_id=st.id,
                    machine_code="SRV-MESSEJANA-01",
                    machine_name="Servidor Principal BR-116",
                    machine_role="SERVIDOR",
                    hostname="SRV-MESS-01",
                    os_info="Windows 11 Pro",
                    local_ip="192.168.1.10",
                    nic_speed_mbps=1000,
                    is_online=True,
                    cpu_percent=22.0,
                    ram_total_gb=16.0,
                    ram_used_gb=6.1,
                    ram_percent=38.1,
                    disk_total_gb=480.0,
                    disk_free_gb=298.0,
                    disk_free_pct=62.0,
                    disk_type="NVME",
                    disk_model="Samsung NVMe 480GB",
                    disk_smart_status="OK",
                    uptime_hours=120.0,
                    overall_health="OK",
                )
            )
            session.add(
                StationComputer(
                    station_id=st.id,
                    machine_code="PDV-MESSEJANA-CONV",
                    machine_name="PDV Loja de Conveniência",
                    machine_role="CONVENIENCIA",
                    hostname="PDV-CONV-02",
                    os_info="Windows 10 Pro",
                    local_ip="192.168.1.25",
                    nic_speed_mbps=0,
                    is_online=False,
                    cpu_percent=0.0,
                    ram_total_gb=8.0,
                    ram_used_gb=0.0,
                    ram_percent=0.0,
                    disk_total_gb=240.0,
                    disk_free_gb=140.0,
                    disk_free_pct=58.3,
                    disk_type="SSD",
                    disk_model="Crucial BX500 240GB",
                    disk_smart_status="OK",
                    uptime_hours=0.0,
                    overall_health="OFFLINE",
                )
            )
        else:
            create_default_station_computer(session, st)
    session.commit()


def seed_initial_data(session: Session) -> None:
    """Populate LLM provider presets, RAG Knowledge Base articles, demo stations, and PCs on first run."""
    _seed_knowledge_articles(session)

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
        _seed_demo_computers_if_empty(session)
        return

    stations = [
        Station(
            code="POSTO-ALDEOTA-01",
            cnpj="12.345.678/0001-10",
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
            cnpj="23.456.789/0001-22",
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
            cnpj="34.567.890/0001-33",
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
            cnpj="45.678.901/0001-44",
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
        create_standard_station_assets(
            session=session,
            station_id=st.id,
            concentrador_status="CRITICAL" if st.code == "POSTO-MESSEJANA-03" else "OK",
            integrador_status="CRITICAL" if st.code == "POSTO-BEIRAMAR-02" else "OK",
        )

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
    _seed_demo_computers_if_empty(session)
