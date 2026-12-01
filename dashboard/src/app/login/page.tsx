"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { BookOpen, Lock, ShieldCheck, User } from "lucide-react";
import { apiFetch, AuthUser } from "@/lib/api";

interface LoginResponse {
  access_token: string;
  user: AuthUser;
}

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<LoginResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      window.localStorage.setItem("qos_auth_token", res.access_token);
      window.localStorage.setItem("qos_auth_user", JSON.stringify(res.user));
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha na autenticação");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[82vh] flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/90 p-7 shadow-2xl space-y-6">
        <div className="text-center space-y-2">
          <div className="mx-auto h-12 w-12 rounded-xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <h1 className="text-xl font-extrabold text-white">QOS TEC • NOC POSTOS</h1>
          <p className="text-xs text-slate-400">
            Acesso restrito ao Painel de Monitoramento 24h &amp; Agentes de IA
          </p>
        </div>

        {error && (
          <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-3 text-xs text-rose-300 text-center">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4 text-xs sm:text-sm">
          <div>
            <label className="block text-slate-400 text-xs font-medium mb-1">Usuário</label>
            <div className="relative">
              <User className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
              <input
                required
                autoFocus
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-400 text-xs font-medium mb-1">Senha</label>
            <div className="relative">
              <Lock className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
              <input
                required
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Digite sua senha..."
                className="w-full bg-slate-950 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-white"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white transition disabled:opacity-50"
          >
            {loading ? "Autenticando..." : "Entrar na Central"}
          </button>
        </form>

        <div className="pt-3 border-t border-slate-800 text-center">
          <Link
            href="/guia"
            className="inline-flex items-center gap-1.5 text-xs text-emerald-400 hover:underline font-medium"
          >
            <BookOpen className="h-3.5 w-3.5" /> Acessar Guia Visual Público (Sem Login)
          </Link>
        </div>
      </div>
    </div>
  );
}
