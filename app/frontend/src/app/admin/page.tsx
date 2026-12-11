import { redirect } from "next/navigation";
import { api, can, getMe, safe } from "@/lib/api";
import { fmtStamp } from "@/lib/format";
import UserAdmin from "./UserAdmin";

export const metadata = { title: "Administración" };

type SP = Record<string, string | string[] | undefined>;
const one = (sp: SP, k: string) => ((Array.isArray(sp[k]) ? sp[k]?.[0] : sp[k]) as string | undefined)?.trim() ?? "";
const STATUS_CLS = { ok: "border-ink", aviso: "border-warn text-warn", fallo: "border-warn bg-warn-soft text-warn" } as const;
const EVENT_LABELS: Record<string, string> = {
  acceso: "Acceso", login: "Inicio de sesión", login_fallido: "Inicio fallido", logout: "Cierre de sesión", denegado: "Acceso denegado",
  sin_sesion: "Sin sesión", exportacion: "Exportación", usuario_creado: "Usuario creado", usuario_modificado: "Usuario modificado",
  usuario_eliminado: "Usuario eliminado", cambio_contrasena: "Cambio de contraseña", cambio_contrasena_fallido: "Cambio de contraseña fallido",
  csrf_rechazado: "Origen rechazado", error_interno: "Error interno", copia_seguridad: "Copia de seguridad", restauracion: "Restauración",
};

export default async function Admin({ searchParams }: { searchParams: Promise<SP> }) {
  const me = await getMe();
  if (!me) redirect("/acceso?next=/admin");
  if (!can(me, "admin")) return <div className="callout-info mt-8" role="note">Esta sección es solo para el perfil Administrador.</div>;
  const sp = await searchParams;
  const fUser = one(sp, "user"), fEvent = one(sp, "event");
  const [status, users, aud, ver] = await Promise.all([
    safe(api.adminStatus()), safe(api.adminUsers()),
    safe(api.adminAudit({ limit: 200, user: fUser || undefined, event: fEvent || undefined })), safe(api.adminAuditVerify()),
  ]);
  return (
    <div>
      <p className="eyebrow">Piloto controlado</p>
      <h1 className="mt-2">Administración</h1>

      <section className="mt-8" aria-labelledby="estado" data-testid="admin-status">
        <h2 id="estado" className="text-xl">Estado del servicio {status && <span className="text-base">· {status.overall === "ok" ? "todo correcto" : status.overall === "aviso" ? "con avisos" : "con fallos"}</span>}</h2>
        {status ? (
          <>
            <ul className="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
              {status.checks.map((c) => (
                <li key={c.name} className={`border-l-4 bg-white px-3 py-2 text-sm ${STATUS_CLS[c.status]}`} data-check={c.name} data-status={c.status}>
                  <strong>{c.name}</strong> · {c.status}<span className="block text-xs text-ink-soft">{c.detail}</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-ink-soft">
              API {status.version} · política {status.policy_version} · metodología {status.methodology_version} · IRC {status.irc_publication_status} ·
              ejecución {status.run_id} · usuarios activos {status.users.active} de {status.users.total} · sesiones abiertas {status.active_sessions} ·
              exportaciones hoy {status.exports_today}
            </p>
          </>
        ) : <p className="callout mt-3 text-sm">No se pudo obtener el estado del servicio.</p>}
      </section>

      <section className="mt-12" aria-labelledby="usuarios">
        <h2 id="usuarios" className="text-xl">Usuarios y perfiles</h2>
        {users && (
          <ul className="mt-2 text-xs text-ink-soft">
            {Object.entries(users.roles).map(([k, r]) => <li key={k}><strong>{r.label}</strong>: {r.permissions.map((p) => users.permission_labels[p] ?? p).join(" · ")}</li>)}
          </ul>
        )}
        <div className="mt-4">{users ? <UserAdmin users={users.items} roles={users.roles} me={me.user.username} /> : <p className="callout text-sm">No se pudo cargar la lista de usuarios.</p>}</div>
      </section>

      <section className="mt-12" aria-labelledby="auditoria" data-testid="audit-section">
        <h2 id="auditoria" className="text-xl">Registro de auditoría</h2>
        <p className="mt-1 text-sm" data-testid="audit-verify">
          {ver ? (ver.ok ? `Cadena de huellas íntegra · ${ver.entries} entradas.` : `ATENCIÓN: la cadena está rota en ${ver.first_error}.`) : "No se pudo verificar."}
        </p>
        <form method="get" action="/admin" className="mt-3 flex flex-wrap items-end gap-3 text-sm">
          <label><span className="eyebrow block">Usuario</span><input name="user" defaultValue={fUser} className="field mt-1" /></label>
          <label><span className="eyebrow block">Tipo</span>
            <select name="event" defaultValue={fEvent} className="mt-1 border border-ink bg-white px-2 py-1.5"><option value="">Todos</option>
              {Object.entries(EVENT_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <button className="btn" type="submit">Filtrar</button>
        </form>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[60rem] text-xs" data-testid="audit-table">
            <thead><tr className="border-b-2 border-ink text-left text-ink-soft">
              <th className="py-1 pr-2">Fecha</th><th className="py-1 pr-2">Evento</th><th className="py-1 pr-2">Usuario</th><th className="py-1 pr-2">Detalle</th>
              <th className="py-1 pr-2">Estado</th><th className="py-1">Ref.</th></tr></thead>
            <tbody>
              {(aud?.items ?? []).map((e, i) => (
                <tr key={i} className="border-b border-rule align-top" data-event={e.event}>
                  <td className="py-1 pr-2 whitespace-nowrap">{fmtStamp(e.ts)}</td>
                  <td className="py-1 pr-2">{EVENT_LABELS[e.event] ?? e.event}</td>
                  <td className="py-1 pr-2">{e.user ?? "—"}</td>
                  <td className="py-1 pr-2 break-all">{[e.method, e.route, e.query, e.target && `→ ${e.target}`, e.export_id, e.code].filter(Boolean).join(" ")}</td>
                  <td className="py-1 pr-2">{e.status ?? ""}{e.ms !== undefined && ` · ${e.ms} ms`}</td>
                  <td className="py-1 font-mono">{e.rid ?? ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-xs text-ink-soft">Últimas 200 entradas que cumplen el filtro. Sin contraseñas, tokens ni datos de proveedores.</p>
      </section>
    </div>
  );
}
