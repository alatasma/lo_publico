"use client";

import { useState } from "react";
import type { AdminUser } from "@/lib/types";
import { fmtStamp } from "@/lib/format";

async function call(method: string, url: string, body?: unknown) {
  const r = await fetch(url, { method, credentials: "same-origin", headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j?.error ?? `Error ${r.status}`);
  return j;
}

export default function UserAdmin({ users, roles, me }: { users: AdminUser[]; roles: Record<string, { label: string }>; me: string }) {
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const done = (text: string) => { setMsg({ ok: true, text }); setTimeout(() => window.location.reload(), 600); };
  const fail = (e: unknown) => setMsg({ ok: false, text: e instanceof Error ? e.message : "Error" });
  async function create(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await call("POST", "/api/v1/admin/users", { username: fd.get("username"), name: fd.get("name"), role: fd.get("role"), password: fd.get("password") });
      done("Usuario creado. Deberá cambiar la contraseña en su primer acceso.");
    } catch (err) { fail(err); }
  }
  async function patch(u: string, body: Record<string, unknown>, text: string) {
    try { await call("PATCH", `/api/v1/admin/users/${encodeURIComponent(u)}`, body); done(text); } catch (err) { fail(err); }
  }
  async function del(u: string) {
    if (!window.confirm(`¿Eliminar definitivamente el usuario ${u}? Su historial de auditoría se conserva.`)) return;
    try { await call("DELETE", `/api/v1/admin/users/${encodeURIComponent(u)}`); done("Usuario eliminado."); } catch (err) { fail(err); }
  }
  async function reset(u: string) {
    const p = window.prompt(`Nueva contraseña provisional para ${u} (mínimo 12 caracteres). Deberá cambiarla al entrar:`);
    if (p) await patch(u, { password: p }, "Contraseña restablecida; sus sesiones se han cerrado.");
  }
  return (
    <div>
      {msg && <p className={`${msg.ok ? "callout-info" : "callout"} mb-4 text-sm`} role="status" data-testid="admin-msg">{msg.text}</p>}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[52rem] text-sm" data-testid="users-table">
          <thead><tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
            <th className="py-1.5 pr-3">Usuario</th><th className="py-1.5 pr-3">Nombre</th><th className="py-1.5 pr-3">Perfil</th>
            <th className="py-1.5 pr-3">Estado</th><th className="py-1.5 pr-3">Último acceso</th><th className="py-1.5">Acciones</th></tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.username} className="border-b border-rule align-top" data-testid="user-row" data-user={u.username}>
                <td className="py-1.5 pr-3 font-mono">{u.username}</td>
                <td className="py-1.5 pr-3">{u.name}</td>
                <td className="py-1.5 pr-3">
                  <select defaultValue={u.role} aria-label={`Perfil de ${u.username}`} className="border border-ink bg-white px-1 py-0.5"
                    onChange={(e) => patch(u.username, { role: e.target.value }, "Perfil actualizado; sus sesiones se han cerrado.")}>
                    {Object.entries(roles).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
                  </select>
                </td>
                <td className="py-1.5 pr-3">{u.active ? "activo" : "desactivado"}{u.locked && " · bloqueado"}{u.must_change && " · debe cambiar contraseña"}</td>
                <td className="py-1.5 pr-3 text-xs">{fmtStamp(u.last_login)}</td>
                <td className="py-1.5 text-xs">
                  <span className="flex flex-wrap gap-2">
                    {u.active
                      ? <button type="button" className="underline" disabled={u.username === me} onClick={() => patch(u.username, { active: false }, "Usuario desactivado.")}>Desactivar</button>
                      : <button type="button" className="underline" onClick={() => patch(u.username, { active: true }, "Usuario activado.")}>Activar</button>}
                    {u.locked && <button type="button" className="underline" onClick={() => patch(u.username, { active: true }, "Usuario desbloqueado.")}>Desbloquear</button>}
                    <button type="button" className="underline" onClick={() => reset(u.username)}>Restablecer contraseña</button>
                    {u.username !== me && <button type="button" className="underline text-warn" onClick={() => del(u.username)}>Eliminar</button>}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3 className="mt-8 text-base">Crear usuario</h3>
      <form onSubmit={create} className="mt-2 flex flex-wrap items-end gap-3 text-sm" data-testid="create-user-form">
        <label><span className="eyebrow block">Usuario</span><input name="username" required pattern="[a-z0-9][a-z0-9._-]{2,31}" className="field mt-1" /></label>
        <label><span className="eyebrow block">Nombre</span><input name="name" className="field mt-1" /></label>
        <label><span className="eyebrow block">Perfil</span>
          <select name="role" defaultValue="analista" className="mt-1 border border-ink bg-white px-2 py-1.5">
            {Object.entries(roles).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}</select></label>
        <label><span className="eyebrow block">Contraseña provisional</span><input name="password" type="password" minLength={12} required className="field mt-1" autoComplete="new-password" /></label>
        <button type="submit" className="btn">Crear</button>
      </form>
    </div>
  );
}
