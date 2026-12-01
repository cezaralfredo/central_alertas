from datetime import date, timedelta
import secrets
from sqlmodel import Session, select

from app.config import settings
from app.llm.router import PROVIDER_PRESETS
from app.models import (
    ActionApproval,
    DigitalCertificate,
    Incident,
    InternetOutage,
    KnowledgeArticle,
    LLMProviderConfig,
    MonitoredAsset,
    MonitoredSystemApp,
    Station,
    StationComputer,
    StationSentinelState,
    UserAccount,
    WhatsAppConfig,
    WhatsAppDispatchLog,
    JevConfig,
    JevInteractionLog,
    CompanyComplianceConfig,
    utcnow,
)
from app.security.auth import hash_password


def compute_cert_status(days_rem: int) -> str:
    if days_rem < 0:
        return "EXPIRED"
    if days_rem <= 15:
        return "CRITICAL"
    if days_rem <= 30:
        return "ATTENTION"
    return "OK"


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
                "3. Se responder ping mas todos os bicos falharem no PDV: verifique se o MetaPista / Serviço Integrador está aberto e em execução (Escopo Representante).\n"
                "4. Se apenas 1 bico/bomba não responde no concentrador: verifique se a chave da bomba foi virada para 'Manual' ou acione a Assistência Técnica Credenciada de Bombas."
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
                "2. Se outro cartão funcionar: o problema é apenas de cadastro/turno ou tag danificado — confira na Retaguarda / Global se o frentista está ativo e reenvie a carga de cartões.\n"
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
                "2. Se a porta TCP responder: confira o mapeamento de tanques no sistema para geração do LMC (Escopo Representante).\n"
                "3. Se o visor físico do Veeder-Root exibir alarme de Sonda, Água Alta ou Sensor Intersticial: NÃO altere calibração — acione imediatamente a manutenção de tanques/ATG."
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
                "2. Se for erro de Certificado Digital expirado ou relógio do Windows desajustado (>5 min): ajuste horário ou importe o novo arquivo .PFX na tela /certificados.\n"
                "3. Se for rejeição de NCM (27101259 Gasolina, 27101921 Diesel), CFOP (5656) ou CST de ICMS Monofásico (CST 61): encaminhe ao Contador do posto."
            ),
        ),
        KnowledgeArticle(
            title="Aplicativos Gerenciador PDV, MetaPista e Global — Fechamento ou Congelamento",
            category="IMEX_SISTEMA",
            equipment_brand="IMEX / MetaPosto / Xpert",
            tags="gerenciador pdv, metapista, global, travado, nao esta respondendo, exe",
            symptom_keywords="gerenciador pdv fechado metapista travado global sincronismo parou",
            scope_owner="REPRESENTANTE",
            solution_steps=(
                "1. Acesse o menu 'Aplicativos Sistema' (/aplicativos) para verificar qual dos 3 módulos (Gerenciador PDV, MetaPista ou Global) está STOPPED ou FROZEN.\n"
                "2. Clique em 'Reabrir / Reiniciar com Aprovação' para encerrar a instância travada e subir novamente o executável no PC correto.\n"
                "3. Se precisar ver a tela do operador, acesse 'Acesso Remoto' (/acesso-remoto) e conecte em 1 clique via AnyDesk ou RustDesk."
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
                "1. Caixa Fixo (Pinpad): verifique no Gerenciador de Dispositivos se a porta COM mudou por mau contato USB. Se a porta estiver OK, autorize o reinício do 'SiTefService'.\n"
                "2. Smart POS na Pista: confira se o abastecimento aparece normalmente no PDV fixo do caixa. Se falhar só no Smart POS, cheque o Access Point Wi-Fi da cobertura."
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


def create_default_station_computer_and_apps(session: Session, station: Station) -> None:
    if station.id is None:
        return
    pc = session.exec(select(StationComputer).where(StationComputer.station_id == station.id)).first()
    if not pc:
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
            anydesk_id=f"{810 + (station.id * 17)} 442 {190 + station.id}",
            anydesk_status="ONLINE",
            rustdesk_id=f"{190 + (station.id * 13)} 881 {310 + station.id}",
            rustdesk_status="ONLINE",
            overall_health="OK",
        )
        session.add(pc)
        session.commit()
        session.refresh(pc)

    existing_app = session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == station.id)).first()
    if not existing_app:
        default_apps = [
            MonitoredSystemApp(
                station_id=station.id,
                computer_id=pc.id,
                machine_name=pc.machine_name,
                app_code="GERENCIADOR_PDV",
                app_name="Gerenciador PDV",
                exe_name="GerenciadorPDV.exe",
                executable_path="C:\\IMEX\\GerenciadorPDV.exe",
                version="4.12.0",
                status="RUNNING",
                pid=4120,
                memory_mb=156.0,
                cpu_percent=3.1,
            ),
            MonitoredSystemApp(
                station_id=station.id,
                computer_id=pc.id,
                machine_name=pc.machine_name,
                app_code="METAPISTA",
                app_name="MetaPista (Comunicação Concentrador)",
                exe_name="MetaPista.exe",
                executable_path="C:\\IMEX\\MetaPista.exe",
                version="3.8.5",
                status="RUNNING",
                pid=3892,
                memory_mb=84.5,
                cpu_percent=1.8,
            ),
            MonitoredSystemApp(
                station_id=station.id,
                computer_id=pc.id,
                machine_name=pc.machine_name,
                app_code="GLOBAL",
                app_name="Global (Retaguarda & Sincronismo)",
                exe_name="Global.exe",
                executable_path="C:\\IMEX\\Global.exe",
                version="5.2.1",
                status="RUNNING",
                pid=5014,
                memory_mb=210.0,
                cpu_percent=2.4,
            ),
        ]
        for app_item in default_apps:
            session.add(app_item)

    existing_cert = session.exec(select(DigitalCertificate).where(DigitalCertificate.station_id == station.id)).first()
    if not existing_cert:
        exp = date.today() + timedelta(days=station.cert_days_remaining or 90)
        days_rem = (exp - date.today()).days
        session.add(
            DigitalCertificate(
                station_id=station.id,
                holder_name=station.name,
                cnpj=station.cnpj or "00.000.000/0001-00",
                cert_type="A1_PFX",
                issuer="Soluti / ICP-Brasil",
                applied_to="Servidor Fiscal (NFC-e / SEFAZ-CE)",
                expiration_date=exp,
                days_remaining=days_rem,
                status=compute_cert_status(days_rem),
            )
        )

    existing_sentinel = session.exec(
        select(StationSentinelState).where(StationSentinelState.station_id == station.id)
    ).first()
    if not existing_sentinel:
        session.add(StationSentinelState(station_id=station.id))
    session.commit()


def _seed_extended_modules_if_empty(session: Session) -> None:
    all_stations = list(session.exec(select(Station)).all())
    if not all_stations:
        return

    # 1. Seed PCs if empty + backfill AnyDesk/RustDesk IDs on existing PCs
    if not session.exec(select(StationComputer)).first():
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
                        anydesk_id="892 310 554",
                        anydesk_status="ONLINE",
                        rustdesk_id="210 994 118",
                        rustdesk_status="ONLINE",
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
                        anydesk_id="892 310 991",
                        anydesk_status="OFFLINE",
                        rustdesk_id="210 994 772",
                        rustdesk_status="ONLINE",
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
                        anydesk_id="741 605 228",
                        anydesk_status="ONLINE",
                        rustdesk_id="305 412 889",
                        rustdesk_status="ONLINE",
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
                        anydesk_id="741 605 802",
                        anydesk_status="OFFLINE",
                        rustdesk_id="305 412 904",
                        rustdesk_status="OFFLINE",
                        overall_health="OFFLINE",
                    )
                )
            else:
                create_default_station_computer_and_apps(session, st)
        session.commit()

    # Backfill AnyDesk / RustDesk IDs if upgrading from older DB
    for idx, pc in enumerate(session.exec(select(StationComputer)).all(), start=1):
        changed = False
        if not pc.anydesk_id:
            pc.anydesk_id = f"{820 + idx * 11} {310 + idx * 7} {400 + idx}"
            pc.anydesk_status = "ONLINE" if pc.is_online else "OFFLINE"
            changed = True
        if not pc.rustdesk_id:
            pc.rustdesk_id = f"{190 + idx * 9} {520 + idx * 5} {710 + idx}"
            pc.rustdesk_status = "ONLINE" if pc.is_online else "OFFLINE"
            changed = True
        if changed:
            session.add(pc)
    session.commit()

    # Backfill ISP info on demo stations
    isp_defaults = {
        "POSTO-ALDEOTA-01": ("Brisanet Fibra 600Mb", True, "177.37.140.22"),
        "POSTO-BEIRAMAR-02": ("Vivo Fibra Empresas", False, "189.44.210.88"),
        "POSTO-MESSEJANA-03": ("Oi Fibra / Nio", False, "200.165.92.14"),
        "POSTO-MARAPONGA-04": ("Alares Fibra", True, "179.154.33.101"),
    }
    for st in all_stations:
        if st.code in isp_defaults and (not st.public_ip or st.isp_name == "Brisanet Fibra"):
            isp, bkp, pip = isp_defaults[st.code]
            st.isp_name = isp
            st.has_backup_link = bkp
            st.public_ip = pip
            session.add(st)
    session.commit()

    # 2. Seed MonitoredSystemApp (Gerenciador PDV, MetaPista, Global) per station if missing
    for st in all_stations:
        if session.exec(select(MonitoredSystemApp).where(MonitoredSystemApp.station_id == st.id)).first():
            continue
        pcs = list(session.exec(select(StationComputer).where(StationComputer.station_id == st.id)).all())
        srv = pcs[0] if pcs else None
        pdv = pcs[1] if len(pcs) > 1 else srv
        is_beiramar = st.code == "POSTO-BEIRAMAR-02"
        is_messejana = st.code == "POSTO-MESSEJANA-03"

        session.add(
            MonitoredSystemApp(
                station_id=st.id,
                computer_id=pdv.id if pdv else None,
                machine_name=pdv.machine_name if pdv else "PDV Caixa 01",
                app_code="GERENCIADOR_PDV",
                app_name="Gerenciador PDV",
                exe_name="GerenciadorPDV.exe",
                executable_path="C:\\IMEX\\GerenciadorPDV.exe",
                version="4.12.0",
                status="STOPPED" if is_messejana else "RUNNING",
                pid=None if is_messejana else 4412,
                memory_mb=0.0 if is_messejana else 164.2,
                cpu_percent=0.0 if is_messejana else 3.8,
            )
        )
        session.add(
            MonitoredSystemApp(
                station_id=st.id,
                computer_id=srv.id if srv else None,
                machine_name=srv.machine_name if srv else "Servidor Retaguarda",
                app_code="METAPISTA",
                app_name="MetaPista (Automação de Bombas)",
                exe_name="MetaPista.exe",
                executable_path="C:\\IMEX\\MetaPista.exe",
                version="3.8.5",
                status="FROZEN" if is_beiramar else "RUNNING",
                pid=3908,
                memory_mb=192.4 if is_beiramar else 86.0,
                cpu_percent=49.5 if is_beiramar else 1.9,
            )
        )
        session.add(
            MonitoredSystemApp(
                station_id=st.id,
                computer_id=srv.id if srv else None,
                machine_name=srv.machine_name if srv else "Servidor Retaguarda",
                app_code="GLOBAL",
                app_name="Global (Retaguarda & Sincronismo)",
                exe_name="Global.exe",
                executable_path="C:\\IMEX\\Global.exe",
                version="5.2.1",
                status="RUNNING",
                pid=5110,
                memory_mb=218.0,
                cpu_percent=2.2,
            )
        )
    session.commit()

    # 3. Seed DigitalCertificate per station if missing
    today = date.today()
    cert_specs = {
        "POSTO-ALDEOTA-01": (84, "A1_PFX", "Soluti / ICP-Brasil", "12.345.678/0001-10"),
        "POSTO-BEIRAMAR-02": (12, "A1_PFX", "Certisign / ICP-Brasil", "23.456.789/0001-22"),
        "POSTO-MESSEJANA-03": (24, "A1_PFX", "Serasa Experian", "34.567.890/0001-33"),
        "POSTO-MARAPONGA-04": (210, "A1_PFX", "Soluti / ICP-Brasil", "45.678.901/0001-44"),
    }
    for st in all_stations:
        if session.exec(select(DigitalCertificate).where(DigitalCertificate.station_id == st.id)).first():
            continue
        days_rem, ctype, issuer, cnpj_val = cert_specs.get(
            st.code, (st.cert_days_remaining or 90, "A1_PFX", "Soluti", st.cnpj or "00.000.000/0001-00")
        )
        exp = today + timedelta(days=days_rem)
        session.add(
            DigitalCertificate(
                station_id=st.id,
                holder_name=st.name,
                cnpj=st.cnpj or cnpj_val,
                cert_type=ctype,
                issuer=issuer,
                applied_to="Emissor NFC-e / SEFAZ-CE & IMEX WEB",
                expiration_date=exp,
                days_remaining=days_rem,
                status=compute_cert_status(days_rem),
                notes="Monitorado automaticamente pelo Edge Agent" if ctype == "A1_PFX" else "Token físico no caixa",
            )
        )
    session.commit()

    # 4. Seed InternetOutage history if empty
    if not session.exec(select(InternetOutage)).first():
        now = utcnow()
        for st in all_stations:
            if st.code == "POSTO-BEIRAMAR-02":
                session.add(
                    InternetOutage(
                        station_id=st.id,
                        isp_name=st.isp_name,
                        used_backup_link=False,
                        started_at=now - timedelta(days=2, hours=4),
                        ended_at=now - timedelta(days=2, hours=3, minutes=18),
                        duration_minutes=42.0,
                        status="RESOLVED",
                        contingency_nfce_count=19,
                        notes="Rompimento externo na Av. Abolição; PDV operou em contingência e subiu 19 NFC-e no retorno.",
                    )
                )
            elif st.code == "POSTO-MESSEJANA-03":
                session.add(
                    InternetOutage(
                        station_id=st.id,
                        isp_name=st.isp_name,
                        used_backup_link=False,
                        started_at=now - timedelta(days=5, hours=2),
                        ended_at=now - timedelta(days=5, hours=1, minutes=5),
                        duration_minutes=55.0,
                        status="RESOLVED",
                        contingency_nfce_count=27,
                        notes="Oscilação de fibra na BR-116; recomendação de instalar chip 4G de failover.",
                    )
                )
            elif st.code == "POSTO-ALDEOTA-01":
                session.add(
                    InternetOutage(
                        station_id=st.id,
                        isp_name=st.isp_name,
                        used_backup_link=True,
                        started_at=now - timedelta(days=9, hours=6),
                        ended_at=now - timedelta(days=9, hours=5, minutes=46),
                        duration_minutes=14.0,
                        status="RESOLVED",
                        contingency_nfce_count=0,
                        notes="Failover automático 4G assumiu sem gerar contingência no caixa.",
                    )
                )
        session.commit()

    # 5. Seed StationSentinelState per station if missing
    for st in all_stations:
        if session.exec(select(StationSentinelState).where(StationSentinelState.station_id == st.id)).first():
            continue
        if st.code == "POSTO-BEIRAMAR-02":
            session.add(
                StationSentinelState(
                    station_id=st.id,
                    backup_folder="C:\\IMEX\\Backups",
                    latest_backup_file="IMEX_BEIRAMAR_20261129.gbk",
                    backup_age_hours=41.5,
                    backup_size_mb=512.4,
                    backup_status="CRITICAL",
                    ntp_server="a.st1.ntp.br",
                    clock_drift_seconds=1.2,
                    clock_status="OK",
                    contingency_folder="C:\\IMEX\\NFCe\\Contingencia",
                    pending_xml_count=8,
                    oldest_xml_hours=14.2,
                    contingency_status="WARNING",
                    pinpad_expected_port="COM3",
                    pinpad_detected_port="COM3",
                    pinpad_status="OK",
                    printer_name="EPSON TM-T20X",
                    printer_status="OK",
                )
            )
        elif st.code == "POSTO-MESSEJANA-03":
            session.add(
                StationSentinelState(
                    station_id=st.id,
                    backup_folder="C:\\MetaPosto\\Backups",
                    latest_backup_file="META_MESSEJANA_DIARIO.fbk",
                    backup_age_hours=9.4,
                    backup_size_mb=388.0,
                    backup_status="OK",
                    ntp_server="a.st1.ntp.br",
                    clock_drift_seconds=-285.0,
                    clock_status="CRITICAL",
                    contingency_folder="C:\\MetaPosto\\NFCe\\Contingencia",
                    pending_xml_count=2,
                    oldest_xml_hours=3.1,
                    contingency_status="WARNING",
                    pinpad_expected_port="COM3",
                    pinpad_detected_port="COM6",
                    pinpad_status="PORT_CHANGED",
                    printer_name="BEMATECH MP-4200 TH",
                    printer_status="OK",
                )
            )
        else:
            session.add(
                StationSentinelState(
                    station_id=st.id,
                    backup_folder="C:\\IMEX\\Backups",
                    latest_backup_file=f"BKP_{st.code.replace('-', '_')}.gbk",
                    backup_age_hours=5.2,
                    backup_size_mb=425.8,
                    backup_status="OK",
                    ntp_server="a.st1.ntp.br",
                    clock_drift_seconds=0.6,
                    clock_status="OK",
                    contingency_folder="C:\\IMEX\\NFCe\\Contingencia",
                    pending_xml_count=0,
                    oldest_xml_hours=0.0,
                    contingency_status="OK",
                    pinpad_expected_port="COM3",
                    pinpad_detected_port="COM3",
                    pinpad_status="OK",
                    printer_name="EPSON TM-T20X",
                    printer_status="OK",
                )
            )
    session.commit()

    # 6. Seed WhatsAppConfig and sample dispatch logs if empty
    if not session.exec(select(WhatsAppConfig)).first():
        session.add(
            WhatsAppConfig(
                provider_type="SIMULATED_LOG",
                base_url="http://evolution_api:8080",
                instance_name="qos_noc_fortaleza",
                representative_phone="5585999990000",
                public_dashboard_url="https://alerta.anauedesign.com.br",
                enabled=True,
                notify_critical_incidents=True,
                auto_dispatch_manager=False,
                notify_expiring_certificates=True,
                include_approval_link=True,
            )
        )
        session.commit()

    if not session.exec(select(WhatsAppDispatchLog)).first() and all_stations:
        first_inc = session.exec(select(Incident)).first()
        first_app = session.exec(select(ActionApproval)).first()
        app_url = (
            f"https://alerta.anauedesign.com.br/aprovar/{first_app.approval_token}"
            if first_app
            else ""
        )
        st_ref = all_stations[1] if len(all_stations) > 1 else all_stations[0]
        session.add(
            WhatsAppDispatchLog(
                station_id=st_ref.id,
                incident_id=first_inc.id if first_inc else None,
                recipient_role="REPRESENTANTE",
                recipient_phone="5585999990000",
                provider_used="SIMULATED_LOG",
                message_preview=(
                    f"🚨 *NOC QOS TEC — {st_ref.name}*\n"
                    "Serviço integrador parado ou anomalia detectada. "
                    "Clique no link seguro para aprovar/executar remotamente em 1 clique."
                ),
                delivery_status="SIMULATED",
                approval_url=app_url,
            )
        )
        session.commit()

    # 7. Seed JEV Orchestrator config and realistic triage examples if empty
    if not session.exec(select(JevConfig)).first():
        session.add(
            JevConfig(
                enabled=True,
                mode="COPILOT",
                engine_provider="HYBRID_SYSTEM_ONE",
                ignore_groups=True,
                anti_ban_jitter=True,
                auto_handoff_on_critical=True,
            )
        )
        session.commit()

    if not session.exec(select(JevInteractionLog)).first() and all_stations:
        st_m = next((s for s in all_stations if "MESSEJANA" in s.code), all_stations[0])
        st_b = next((s for s in all_stations if "BEIRAMAR" in s.code), all_stations[0])
        session.add(
            JevInteractionLog(
                station_id=st_m.id,
                sender_phone="5585987654321",
                sender_name=st_m.manager_name or "Gerente Messejana",
                inbound_text="Bom dia! O caixa 01 não está reconhecendo o Pinpad USB no TEF e deu rejeição 704 de horário na NFC-e.",
                detected_intent="SUPORTE_IMEX_PDV",
                urgency_score=78,
                confidence=0.96,
                responsible_scope="REPRESENTANTE",
                handoff_to_human=False,
                suggested_reply=(
                    f"Olá! Sou o assistente técnico *JEV • QOS Tec*.\n"
                    f"📡 *Diagnóstico em tempo real no {st_m.name}:* Relógio Windows com desvio de -285s contra NTP.br | Pinpad USB esperado em COM3, detectado em COM6.\n\n"
                    "Nossa central já identificou a troca de porta USB e o atraso do relógio, encaminhando o ajuste remoto imediato!"
                ),
                auto_replied=False,
                engine_used="JEV_HYBRID_LOCAL",
                status="SUGGESTED",
            )
        )
        session.add(
            JevInteractionLog(
                station_id=st_b.id,
                sender_phone="5585991122334",
                sender_name=st_b.manager_name or "Gerente Beira Mar",
                inbound_text="A bomba 02 da ilha principal travou o bico mecânico e apagou o display lateral.",
                detected_intent="FALHA_PISTA_BOMBA",
                urgency_score=88,
                confidence=0.93,
                responsible_scope="TECNICO_BOMBA",
                handoff_to_human=True,
                suggested_reply=(
                    f"Olá! Recebemos o alerta de pista no *{st_b.name}*.\n"
                    "Atenção: falha física/mecânica de bico ou display na ilha exige *Assistência Técnica Credenciada de Bombas* (lacre INMETRO). Também notifiquei o representante QOS Tec!"
                ),
                auto_replied=False,
                engine_used="JEV_HYBRID_LOCAL",
                status="HANDOFF_PENDING",
            )
        )
        session.commit()

    # 8. Seed CompanyComplianceConfig if empty
    if not session.exec(select(CompanyComplianceConfig)).first():
        session.add(
            CompanyComplianceConfig(
                legal_name="QOS Tecnologia e Automação Comercial Ltda.",
                trade_name="QOS Tec • Automação & NOC para Postos",
                cnpj="00.000.000/0001-00 (Editável em Conformidade & LGPD)",
                address="Av. Santos Dumont, Aldeota — Fortaleza - CE, CEP 60150-160",
                dpo_name="Encarregado de Dados (DPO) — QOS Tec",
                dpo_email="privacidade@anauedesign.com.br",
                support_phone="+55 (85) 99999-0000",
                business_hours="Seg a Sex, 08h às 18h (NOC Automatizado 24x7)",
                tracking_scripts_enabled=False,
                require_explicit_cookie_optin=True,
            )
        )
        session.commit()


def _seed_default_admin(session: Session) -> None:
    if session.exec(select(UserAccount)).first():
        return
    admin = UserAccount(
        username=settings.default_admin_username.strip().lower(),
        full_name="Administrador QOS Tec (Fortaleza)",
        password_hash=hash_password(settings.default_admin_password),
        role="ADMIN",
        is_active=True,
    )
    session.add(admin)
    session.commit()


def seed_initial_data(session: Session) -> None:
    """Populate Admin user, LLM presets, RAG KB, demo stations, PCs, Apps, Certificates, and Internet Outages."""
    _seed_default_admin(session)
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
        _seed_extended_modules_if_empty(session)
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
            isp_name="Brisanet Fibra 600Mb",
            has_backup_link=True,
            public_ip="177.37.140.22",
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
            isp_name="Vivo Fibra Empresas",
            has_backup_link=False,
            public_ip="189.44.210.88",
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
            isp_name="Oi Fibra / Nio",
            has_backup_link=False,
            public_ip="200.165.92.14",
            api_key="qos-demo-messejana-key",
            overall_status="CRITICAL",
            pista_status="CRITICAL",
            rede_status="OK",
            nuvem_status="OK",
            cert_days_remaining=24,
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
            isp_name="Alares Fibra",
            has_backup_link=True,
            public_ip="179.154.33.101",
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
    _seed_extended_modules_if_empty(session)
