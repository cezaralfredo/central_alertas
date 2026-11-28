export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Station {
  id: number;
  code: string;
  name: string;
  brand: string;
  neighborhood: string;
  city: string;
  state: string;
  erp_system: string;
  has_local_it: boolean;
  manager_name: string;
  manager_phone: string;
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

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}
