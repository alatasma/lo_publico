import { redirect } from "next/navigation";
import { getMe } from "@/lib/api";
import PasswordForm from "./PasswordForm";

export const metadata = { title: "Mi cuenta" };

export default async function Cuenta({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) {
  const me = await getMe();
  if (!me) redirect("/acceso?next=/cuenta");
  const first = !!(await searchParams).primera || me.user.must_change;
  return (
    <div className="max-w-prose py-4">
      <p className="eyebrow">Mi cuenta</p>
      <h1 className="mt-2">{me.user.name}</h1>
      {first && <p className="callout mt-4 text-sm" role="alert">Por seguridad, cambie la contraseña inicial antes de continuar.</p>}
      <dl className="mt-6 grid grid-cols-[10rem_1fr] gap-y-1 text-sm" data-testid="account-info">
        <dt className="text-ink-soft">Usuario</dt><dd className="font-mono">{me.user.username}</dd>
        <dt className="text-ink-soft">Perfil</dt><dd>{me.user.role_label}</dd>
        <dt className="text-ink-soft">Permisos</dt><dd><ul className="list-disc pl-5">{me.user.permissions.map((p) => <li key={p}>{me.permission_labels[p] ?? p}</li>)}</ul></dd>
      </dl>
      <h2 className="mt-8 text-lg">Cambiar contraseña</h2>
      <PasswordForm first={first} />
    </div>
  );
}
