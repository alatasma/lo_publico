"use client";

import { useState } from "react";

export default function LoginForm({ next }: { next: string }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const fd = new FormData(e.currentTarget);
    try {
      const r = await fetch("/api/v1/auth/login", {
        method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
        body: JSON.stringify({ username: fd.get("username"), password: fd.get("password") }),
      });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) {
        setError(body?.error ?? "No se pudo iniciar la sesión.");
        setBusy(false);
        return;
      }
      window.location.assign(body?.user?.must_change ? "/cuenta?primera=1" : next);
    } catch {
      setError("No se pudo conectar con el servidor. Compruebe que la aplicación está en marcha (scripts/app.sh status).");
      setBusy(false);
    }
  }
  return (
    <form onSubmit={onSubmit} className="mt-6 grid max-w-sm gap-4" data-testid="login-form">
      <label className="text-sm"><span className="eyebrow block">Usuario</span>
        <input name="username" autoComplete="username" required className="field mt-1 w-full" autoFocus /></label>
      <label className="text-sm"><span className="eyebrow block">Contraseña</span>
        <input name="password" type="password" autoComplete="current-password" required className="field mt-1 w-full" /></label>
      {error && <p className="callout text-sm" role="alert" data-testid="login-error">{error}</p>}
      <button type="submit" className="btn" disabled={busy}>{busy ? "Entrando…" : "Entrar"}</button>
    </form>
  );
}
