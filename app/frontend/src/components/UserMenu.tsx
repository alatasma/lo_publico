"use client";

import type { SessionUser } from "@/lib/types";

export default function UserMenu({ user }: { user: SessionUser }) {
  async function logout() {
    await fetch("/api/v1/auth/logout", { method: "POST", credentials: "same-origin" }).catch(() => null);
    window.location.assign("/acceso");
  }
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs" data-testid="user-menu">
      <span><strong>{user.name}</strong> <span className="text-ink-soft">· {user.role_label}</span></span>
      <a href="/cuenta">Mi cuenta</a>
      {user.role === "admin" && <a href="/admin" data-testid="admin-link">Administración</a>}
      <button type="button" onClick={logout} className="underline" data-testid="logout">Cerrar sesión</button>
    </div>
  );
}
