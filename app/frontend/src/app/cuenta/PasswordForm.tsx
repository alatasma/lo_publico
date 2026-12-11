"use client";

import { useState } from "react";

export default function PasswordForm({ first }: { first: boolean }) {
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    if (fd.get("new") !== fd.get("repeat")) return setMsg({ ok: false, text: "Las contraseñas nuevas no coinciden." });
    const r = await fetch("/api/v1/auth/password", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ current: fd.get("current"), new: fd.get("new") }),
    });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) return setMsg({ ok: false, text: body?.error ?? "No se pudo cambiar la contraseña." });
    setMsg({ ok: true, text: "Contraseña cambiada. Las demás sesiones se han cerrado." });
    if (first) window.location.assign("/");
  }
  return (
    <form onSubmit={onSubmit} className="mt-4 grid max-w-sm gap-3" data-testid="password-form">
      <label className="text-sm"><span className="eyebrow block">Contraseña actual</span>
        <input name="current" type="password" autoComplete="current-password" required className="field mt-1 w-full" /></label>
      <label className="text-sm"><span className="eyebrow block">Nueva contraseña (mínimo 12 caracteres)</span>
        <input name="new" type="password" autoComplete="new-password" minLength={12} required className="field mt-1 w-full" /></label>
      <label className="text-sm"><span className="eyebrow block">Repita la nueva contraseña</span>
        <input name="repeat" type="password" autoComplete="new-password" minLength={12} required className="field mt-1 w-full" /></label>
      {msg && <p className={msg.ok ? "callout-info text-sm" : "callout text-sm"} role="status">{msg.text}</p>}
      <button type="submit" className="btn">Cambiar contraseña</button>
    </form>
  );
}
