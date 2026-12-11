import Link from "@/components/RLink";
import { api, getMe, safe } from "@/lib/api";

export default async function Footer() {
  const me = await getMe();
  if (!me || me.user.must_change) {
    return (
      <footer className="mt-20 border-t-2 border-ink bg-paper-deep">
        <p className="page py-8 text-xs text-ink-soft">LO PÚBLICO · piloto controlado de acceso restringido. La atribución de las fuentes se muestra tras iniciar sesión.</p>
      </footer>
    );
  }
  const policy = await safe(api.policy());
  const attributions = Array.from(
    new Set(
      (policy?.sources ?? [])
        .filter((s) => s.status === "AUTORIZADO" && s.attribution)
        .map((s) => s.attribution as string),
    ),
  );
  return (
    <footer className="mt-20 border-t-2 border-ink bg-paper-deep">
      <div className="page grid gap-8 py-10 md:grid-cols-3">
        <div className="md:col-span-2">
          <h2 className="text-lg">Atribución y licencias</h2>
          <p className="mt-1 text-xs text-ink-soft">Fuentes autorizadas para publicación (política de publicación vigente).</p>
          {attributions.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-ink-soft">
              {attributions.map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-ink-soft">
              Atribución no disponible: no se pudo consultar la API.
            </p>
          )}
          <p className="mt-3 text-sm text-ink-soft">
            LO PÚBLICO solo publica datos de fuentes con licencia de reutilización confirmada. Los
            datos de la Plataforma de Contratación del Sector Público (PLACSP) no se publican
            todavía. Consulta la <Link href="/metodologia">metodología</Link> para conocer los
            límites de cobertura.
          </p>
        </div>
        <div className="text-sm">
          <h2 className="text-lg">Más información</h2>
          <ul className="mt-2 space-y-1">
            <li><Link href="/comunidades">Comunidades autónomas</Link></li>
            <li><Link href="/metodologia">Metodología y cobertura</Link></li>
            <li><Link href="/datos">Datos abiertos y API</Link></li>
            <li><a href="/api/docs">Documentación de la API</a></li>
          </ul>
          <p className="mt-4 text-xs text-ink-soft num">
            Versión de la política de publicación:{" "}
            <span className="font-mono">{policy?.version ?? "no disponible"}</span>
          </p>
        </div>
      </div>
    </footer>
  );
}
