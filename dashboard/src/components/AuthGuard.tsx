"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getStoredToken } from "@/lib/api";

const PUBLIC_PATHS = [
  "/login",
  "/guia",
  "/manual",
  "/aprovar",
  "/privacidade",
  "/termos",
  "/reembolso",
  "/acessibilidade",
  "/conformidade",
];

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [checked, setChecked] = useState(false);

  const isPublic = PUBLIC_PATHS.some((p) => pathname === p || pathname.startsWith(`${p}/`));

  useEffect(() => {
    if (isPublic) {
      setChecked(true);
      return;
    }
    const token = getStoredToken();
    if (!token) {
      router.replace("/login");
    } else {
      setChecked(true);
    }
  }, [pathname, isPublic, router]);

  if (!isPublic && !checked) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center text-xs text-slate-400">
        Validando sessão segura QOS Tec...
      </div>
    );
  }

  return <>{children}</>;
}
