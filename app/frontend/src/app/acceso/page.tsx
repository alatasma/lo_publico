import LoginForm from "./LoginForm";

export const metadata = { title: "Acceso" };

type SP = Record<string, string | string[] | undefined>;

export default async function Acceso({ searchParams }: { searchParams: Promise<SP> }) {
  const sp = await searchParams;
  const raw = (Array.isArray(sp.next) ? sp.next[0] : sp.next) ?? "/";
  const next = raw.startsWith("/") && !raw.startsWith("//") ? raw : "/";        // solo rutas internas (sin redirección abierta)
  return (
    <div className="max-w-prose py-6">
      <p className="eyebrow">Piloto controlado · acceso restringido</p>
      <h1 className="mt-2">Iniciar sesión</h1>
      {sp.caducada && <p className="callout-info mt-4 text-sm" role="status">La sesión ha caducado o no es válida. Vuelva a iniciar sesión.</p>}
      <p className="mt-4 text-sm text-ink-soft">
        LO PÚBLICO está en un piloto controlado y solo es accesible desde este equipo. Las cuentas las crea el administrador.
        La sesión se cierra tras 30 minutos sin actividad.
      </p>
      <LoginForm next={next} />
    </div>
  );
}
