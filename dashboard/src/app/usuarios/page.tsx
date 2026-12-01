"use client";

import { useEffect, useState } from "react";
import { KeyRound, Plus, Radio, Shield, Trash2, Users } from "lucide-react";
import { apiFetch, Station } from "@/lib/api";

interface UserRow {
  id: number;
  username: string;
  full_name: string;
  role: string;
  station_id: number | null;
  station_name: string;
  last_login: string | null;
}

interface WatchdogStatus {
  enabled: boolean;
  timeout_seconds: number;
  interval_seconds: number;
  last_run: string | null;
  detections_count: number;
}

export default function UsersAndSecurityPage() {
  const [users, setUsers] = useState<UserRow[]>([]);
  const [stations, setStations] = useState<Station[]>([]);
  const [watchdog, setWatchdog] = useState<WatchdogStatus | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [pwdForm, setPwdForm] = useState({ current_password: "", new_password: "" });
  const [newUser, setNewUser] = useState({
    username: "",
    full_name: "",
    password: "",
    role: "ADMIN",
    station_id: "",
  });

  const load = async () => {
    const [uRes, sRes, wRes] = await Promise.all([
      apiFetch<UserRow[]>("/api/v1/users"),
      apiFetch<Station[]>("/api/v1/stations"),
      apiFetch<WatchdogStatus>("/api/v1/watchdog/status"),
    ]);
    setUsers(uRes);
    setStations(sRes);
    setWatchdog(wRes);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      const res = await apiFetch<{ message: string }>("/api/v1/auth/change-password", {
        method: "POST",
        body: JSON.stringify(pwdForm),
      });
      setFeedback(res.message);
      setPwdForm({ current_password: "", new_password: "" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao alterar senha");
    }
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      await apiFetch("/api/v1/users", {
        method: "POST",
        body: JSON.stringify({
          username: newUser.username,
          full_name: newUser.full_name,
          password: newUser.password,
          role: newUser.role,
          station_id: newUser.role === "VIEWER" && newUser.station_id ? Number(newUser.station_id) : null,
        }),
      });
      setFeedback(`Usuário '${newUser.username}' criado com sucesso.`);
      setNewUser({ username: "", full_name: "", password: "", role: "ADMIN", station_id: "" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao criar usuário");
    }
  };

  const handleDeleteUser = async (id: number, uname: string) => {
    if (!window.confirm(`Remover o usuário '${uname}'?`)) return;
    try {
      await apiFetch(`/api/v1/users/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao remover usuário");
    }
  };

  const handleRunWatchdogNow = async () => {
    const res = await apiFetch<{ triggered_count: number }>("/api/v1/watchdog/run-check", { method: "POST" });
    setFeedback(`Varredura Watchdog executada: ${res.triggered_count} posto(s) silencioso(s) detectado(s).`);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Users className="h-6 w-6 text-emerald-400" /> Segurança, Acessos &amp; Watchdog 24h
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Gerencie senhas, crie acessos para sua equipe ou visualizadores de postos e acompanhe o Detector de Silêncio (Watchdog).
        </p>
      </div>

      {feedback && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/25 p-3.5 text-xs text-emerald-300 font-semibold">
          {feedback}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-3.5 text-xs text-rose-300 font-semibold">
          {error}
        </div>
      )}

      {/* Watchdog Status Card */}
      {watchdog && (
        <div className="rounded-xl border border-emerald-500/30 bg-slate-900/75 p-5 flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="font-bold text-sm text-emerald-300 flex items-center gap-2">
              <Radio className="h-4 w-4 animate-pulse" /> Watchdog Ativo na Nuvem (&ldquo;Detector de Silêncio&rdquo;)
            </div>
            <p className="text-xs text-slate-300">
              Verifica todos os postos conectados a cada <strong>{watchdog.interval_seconds}s</strong>. Se um posto parar de enviar sinal por mais de{" "}
              <strong>{watchdog.timeout_seconds}s (3 min)</strong>, marca queda geral e dispara alerta automático.
            </p>
            <div className="text-[11px] text-slate-400">
              Detecções acumuladas: <strong>{watchdog.detections_count}</strong> • Última varredura:{" "}
              {watchdog.last_run ? new Date(watchdog.last_run).toLocaleTimeString("pt-BR") : "Aguardando ciclo"}
            </div>
          </div>

          <button
            onClick={handleRunWatchdogNow}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white"
          >
            Testar Varredura Agora
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Change My Password */}
        <form onSubmit={handleChangePassword} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 space-y-3 text-xs">
          <div className="font-bold text-sm text-white flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-amber-400" /> Alterar Minha Senha
          </div>
          <input
            required
            type="password"
            placeholder="Senha atual"
            value={pwdForm.current_password}
            onChange={(e) => setPwdForm({ ...pwdForm, current_password: e.target.value })}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
          />
          <input
            required
            type="password"
            placeholder="Nova senha (mínimo 6 caracteres)"
            value={pwdForm.new_password}
            onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
          />
          <button type="submit" className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 font-bold text-white">
            Atualizar Senha
          </button>
        </form>

        {/* Create User */}
        <form onSubmit={handleCreateUser} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 space-y-3 text-xs">
          <div className="font-bold text-sm text-white flex items-center gap-2">
            <Plus className="h-4 w-4 text-emerald-400" /> Novo Usuário (Equipe ou Cliente)
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            <input
              required
              placeholder="Login (ex: gerente.aldeota)"
              value={newUser.username}
              onChange={(e) => setNewUser({ ...newUser, username: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <input
              required
              placeholder="Nome completo"
              value={newUser.full_name}
              onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <input
              required
              type="password"
              placeholder="Senha inicial"
              value={newUser.password}
              onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            />
            <select
              value={newUser.role}
              onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="ADMIN">ADMIN (Acesso Total)</option>
              <option value="VIEWER">VIEWER (Somente Leitura Cliente)</option>
            </select>
          </div>
          {newUser.role === "VIEWER" && (
            <select
              value={newUser.station_id}
              onChange={(e) => setNewUser({ ...newUser, station_id: e.target.value })}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
            >
              <option value="">Selecione o Posto vinculado ao Cliente...</option>
              {stations.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          )}
          <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white">
            Criar Usuário
          </button>
        </form>
      </div>

      {/* Users Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Usuário</th>
                <th className="py-3 px-4">Perfil</th>
                <th className="py-3 px-4">Escopo Vinculado</th>
                <th className="py-3 px-4">Último Acesso</th>
                <th className="py-3 px-4 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4">
                    <div className="font-bold text-white">{u.full_name}</div>
                    <div className="font-mono text-[11px] text-slate-400">{u.username}</div>
                  </td>
                  <td className="py-3 px-4">
                    <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-bold text-[10px]">
                      {u.role}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-300">{u.station_name}</td>
                  <td className="py-3 px-4 text-slate-400">
                    {u.last_login ? new Date(u.last_login).toLocaleString("pt-BR") : "Nunca"}
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => handleDeleteUser(u.id, u.username)}
                      className="p-1.5 rounded bg-rose-950/40 hover:bg-rose-900/50 text-rose-300 border border-rose-500/30"
                      title="Excluir usuário"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
