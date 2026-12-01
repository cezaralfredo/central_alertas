export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

export interface Station {
  id: number;
  code: string;
  cnpj: string;
  name: string;
  brand: string;
  neighborhood: string;
  city: string;
  state: string;
  erp_system: string;
  has_local_it: boolean;
  manager_name: string;
  manager_phone: string;
  isp_name?: string;
  has_backup_link?: boolean;
  internet_online?: boolean;
  agent_linked?: boolean;
  api_key: string;
  overall_status: string;
  pista_status: string;
  rede_status: string;
  nuvem_status: string;
  cert_days_remaining: number;
  disk_free_pct: number;
  contingency_pending_nfce: number;
  last_heartbeat: string | null;
}

export interface MonitoredAsset {
  id: number;
  station_id: number;
  name: string;
  asset_type: string;
  layer: string;
  target: string;
  status: string;
  latency_ms: number | null;
  is_whitelisted_action: boolean;
  details: string;
  updated_at: string;
}

export interface StationComputer {
  id: number;
  station_id: number;
  machine_code: string;
  machine_name: string;
  machine_role: string;
  hostname: string;
  os_info: string;
  local_ip: string;
  nic_speed_mbps: number;
  is_online: boolean;
  cpu_percent: number;
  ram_total_gb: number;
  ram_used_gb: number;
  ram_percent: number;
  disk_total_gb: number;
  disk_free_gb: number;
  disk_free_pct: number;
  disk_type: string;
  disk_model: string;
  disk_smart_status: string;
  uptime_hours: number;
  anydesk_id?: string;
  anydesk_status?: string;
  rustdesk_id?: string;
  rustdesk_status?: string;
  remote_alias?: string;
  overall_health: string;
  last_seen: string;
  updated_at: string;
}

export interface MonitoredSystemApp {
  id: number;
  station_id: number;
  computer_id: number | null;
  machine_name: string;
  app_code: string;
  app_name: string;
  exe_name: string;
  executable_path: string;
  version: string;
  status: string;
  pid: number | null;
  memory_mb: number;
  cpu_percent: number;
  allow_remote_restart: boolean;
  updated_at: string;
}

export interface SystemAppsResponse {
  summary: {
    total_apps: number;
    running: number;
    frozen: number;
    stopped: number;
    gerenciador_pdv_issues: number;
    metapista_issues: number;
    global_issues: number;
  };
  items: {
    app: MonitoredSystemApp;
    station_name: string;
    neighborhood: string;
  }[];
}

export interface DigitalCertificate {
  id: number;
  station_id: number;
  holder_name: string;
  cnpj: string;
  cert_type: string;
  issuer: string;
  applied_to: string;
  expiration_date: string;
  days_remaining: number;
  status: string;
  notes: string;
  updated_at: string;
}

export interface CertificatesResponse {
  summary: {
    total: number;
    ok_gt_30d: number;
    attention_16_30d: number;
    urgent_le_15d: number;
    expired: number;
  };
  items: {
    certificate: DigitalCertificate;
    station_name: string;
    neighborhood: string;
    manager_name: string;
    manager_phone: string;
    renewal_whatsapp_message: string;
  }[];
}

export interface InternetMonitoringResponse {
  summary: {
    total_stations: number;
    stations_online: number;
    stations_offline: number;
    stations_without_backup: number;
    total_outages_logged: number;
    total_downtime_minutes: number;
  };
  links: {
    station_id: number;
    station_code: string;
    station_name: string;
    neighborhood: string;
    isp_name: string;
    has_backup_link: boolean;
    internet_online: boolean;
    wan_latency_ms: number | null;
    public_ip: string;
    outage_count: number;
    total_downtime_minutes: number;
    contingency_pending_nfce: number;
  }[];
  outages: {
    outage: {
      id: number;
      station_id: number;
      isp_name: string;
      used_backup_link: boolean;
      started_at: string;
      ended_at: string | null;
      duration_minutes: number;
      status: string;
      contingency_nfce_count: number;
      notes: string;
    };
    station_name: string;
    neighborhood: string;
  }[];
}

export interface RemoteAccessResponse {
  summary: {
    total_hosts: number;
    anydesk_ready: number;
    rustdesk_ready: number;
    daemon_offline: number;
  };
  items: {
    computer: StationComputer;
    station_name: string;
    neighborhood: string;
    manager_phone: string;
    anydesk_uri: string;
    rustdesk_uri: string;
  }[];
}

export interface ComputersFleetResponse {
  summary: {
    total_pcs: number;
    online_pcs: number;
    offline_pcs: number;
    disk_alerts: number;
    ram_alerts: number;
  };
  items: {
    computer: StationComputer;
    station_name: string;
    station_code: string;
    neighborhood: string;
    has_local_it: boolean;
  }[];
}

export interface Incident {
  id: number;
  station_id: number;
  title: string;
  symptom: string;
  layer: string;
  severity: string;
  responsible_party: string;
  can_resolve_remotely: boolean;
  requires_onsite: boolean;
  root_cause: string;
  recommended_action: string;
  safe_remote_command: string | null;
  safe_remote_target: string | null;
  dispatch_target_role: string;
  dispatch_message: string;
  sanitized_log_excerpt: string;
  llm_provider_used: string;
  status: string;
  created_at: string;
}

export interface ActionApproval {
  id: number;
  incident_id: number;
  station_id: number;
  command_name: string;
  target_name: string;
  approval_token: string;
  status: string;
  decided_by: string | null;
  channel: string;
  execution_output: string;
  created_at: string;
}

export interface IncidentWithContext {
  incident: Incident;
  station_name: string;
  station_neighborhood: string;
  has_local_it: boolean;
  approval: ActionApproval | null;
}

export interface LLMConfigItem {
  id: number;
  name: string;
  provider_type: string;
  base_url: string;
  api_key: string;
  has_api_key: boolean;
  model_name: string;
  is_primary: boolean;
  is_fallback: boolean;
  enabled: boolean;
  temperature: number;
  last_test_status: string;
  last_test_message: string;
}

export interface KnowledgeArticle {
  id: number;
  title: string;
  category: string;
  equipment_brand: string;
  tags: string;
  symptom_keywords: string;
  solution_steps: string;
  scope_owner: string;
  updated_at: string;
}

export interface KnowledgeAskResponse {
  answer: string;
  layer: string;
  scope_owner: string;
  checklist: string[];
  provider_used: string;
  sources: { id: number; title: string; category: string; scope_owner: string }[];
}

export interface SLAReportResponse {
  summary: {
    total_stations: number;
    stations_without_it: number;
    total_incidents: number;
    my_scope_incidents: number;
    ti_posto_incidents: number;
    other_third_party_incidents: number;
    third_party_share_pct: number;
    automated_actions_executed: number;
    average_portfolio_uptime_pct: number;
  };
  stations: {
    station_id: number;
    station_code: string;
    station_name: string;
    cnpj: string;
    brand: string;
    neighborhood: string;
    has_local_it: boolean;
    overall_status: string;
    cert_days_remaining: number;
    estimated_uptime_pct: number;
    total_incidents: number;
    resolved_incidents: number;
    my_scope_count: number;
    ti_posto_count: number;
    bomba_count: number;
    contador_count: number;
    operadora_count: number;
    remote_resolvable_pct: number;
    mttr_minutes: number;
    commercial_alert: string | null;
  }[];
}

export interface StationSentinelState {
  id: number;
  station_id: number;
  backup_folder: string;
  latest_backup_file: string;
  backup_age_hours: number;
  backup_size_mb: number;
  backup_status: string;
  ntp_server: string;
  clock_drift_seconds: number;
  clock_status: string;
  contingency_folder: string;
  pending_xml_count: number;
  oldest_xml_hours: number;
  contingency_status: string;
  pinpad_expected_port: string;
  pinpad_detected_port: string;
  pinpad_status: string;
  printer_name: string;
  printer_status: string;
  updated_at: string;
}

export interface SentinelResponse {
  summary: {
    total_monitored: number;
    backup_alerts: number;
    clock_alerts: number;
    contingency_alerts: number;
    usb_alerts: number;
  };
  items: {
    sentinel: StationSentinelState;
    station_name: string;
    station_code: string;
    neighborhood: string;
    has_local_it: boolean;
  }[];
}

export interface AuthUser {
  id: number;
  username: string;
  full_name: string;
  role: string;
  station_id: number | null;
}

export function getStoredToken(): string {
  if (typeof window === "undefined") return "";
  return window.localStorage.getItem("qos_auth_token") || "";
}

export function getStoredUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem("qos_auth_user");
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function clearAuthSession(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem("qos_auth_token");
  window.localStorage.removeItem("qos_auth_user");
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getStoredToken();
  const authHeaders: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
      ...((init?.headers as Record<string, string>) || {}),
    },
    cache: "no-store",
  });

  if (res.status === 401 && typeof window !== "undefined") {
    const cur = window.location.pathname;
    const pubRoutes = ["/login", "/guia", "/manual", "/aprovar", "/privacidade", "/termos", "/reembolso", "/acessibilidade", "/conformidade"];
    const isPub = pubRoutes.some((p) => cur === p || cur.startsWith(`${p}/`));
    if (!isPub && !path.includes("/auth/login")) {
      clearAuthSession();
      window.location.href = "/login";
    }
  }

  if (!res.ok) {
    let errMsg = `HTTP ${res.status}`;
    try {
      const errJson = await res.json();
      errMsg = errJson.detail || JSON.stringify(errJson);
    } catch {
      const txt = await res.text();
      if (txt) errMsg = txt;
    }
    throw new Error(errMsg);
  }
  return res.json() as Promise<T>;
}
