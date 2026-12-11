import { headers } from "next/headers";
import { api, safe } from "@/lib/api";
import Breadcrumbs from "@/components/Breadcrumbs";
import Link from "@/components/RLink";
import { Callout, PageTitle, Section, StatusBadge } from "@/components/ui";

export const metadata = { title: "Datos abiertos y API" };

const ENTITY_LABELS: Record<string, string> = {
  process: "Proceso de contratación (process)",
  result: "Resultado de licitación (result)",
  supplier_in_result: "Adjudicatario dentro de un resultado (supplier_in_result)",
  supplier: "Empresa (supplier)",
  contracting_body: "Órgano de contratación (contracting_body)",
  provenance: "Procedencia (provenance)",
};

const ENDPOINTS: { path: string; desc: string }[] = [
  { path: "/api/v1/health", desc: "Estado del servicio y si la publicación externa está habilitada." },
  { path: "/api/v1/policy", desc: "Política de publicación: fuentes y estado de cada campo." },
  { path: "/api/v1/methodology", desc: "Metodología, cobertura, calidad y limitaciones." },
  { path: "/api/v1/stats/overview", desc: "Indicadores con definición, denominador, periodo, fuente y limitaciones." },
  { path: "/api/v1/stats/timeseries?split=source", desc: "Procesos por año (split: source, is_minor, contract_type, procedure, province)." },
  { path: "/api/v1/stats/distribution?dim=procedure", desc: "Distribución por dimensión, con su denominador." },
  { path: "/api/v1/processes?q=hospital&year=2025&page_size=5", desc: "Búsqueda de procesos con filtros, orden y paginación." },
  { path: "/api/v1/processes/{id}", desc: "Ficha completa de un proceso (el id lleva «:», codifícalo en la URL)." },
  { path: "/api/v1/risk/methodology", desc: "Metodología del índice de riesgo (IRC): indicadores, fórmulas, umbrales y estado de publicación." },
  { path: "/api/v1/processes/{id}/risk", desc: "Señales estadísticas de un proceso. Mientras la publicación esté pendiente devuelve available=false." },
  { path: "/api/v1/bodies?q=salud", desc: "Órganos de contratación; /bodies/{id} para el detalle." },
  { path: "/api/v1/suppliers?q=cajasol", desc: "Empresas adjudicatarias; /suppliers/{id} para el detalle." },
  { path: "/api/v1/territory/provinces", desc: "Procesos por provincia de ejecución." },
  { path: "/api/v1/territory/geometry", desc: "GeoJSON de las provincias (© IGN, CC BY 4.0)." },
  { path: "/api/v1/processes/export.csv?year=2025", desc: "Exportación CSV de la búsqueda, máximo 1.000 filas." },
];

export default async function Datos() {
  const h = await headers();
  const host = h.get("host") ?? "localhost:3000";
  const origin = `http://${host}`;
  const [policy, health] = await Promise.all([safe(api.policy()), safe(api.health())]);
  const ext = health?.external_publication_enabled ?? policy?.external_publication_enabled;

  return (
    <>
      <Breadcrumbs items={[{ label: "Datos" }]} />
      <PageTitle eyebrow="Datos abiertos" title="Datos y API" lede="Los datos de LO PÚBLICO se pueden consultar mediante una API abierta de solo lectura. Aquí se explica cómo usarla, qué campos existen y bajo qué condiciones." />

      <Section id="api" title="API">
        <p className="max-w-prose text-sm">API REST de solo lectura que devuelve JSON. Documentación interactiva (OpenAPI): <a href="/api/docs">/api/docs</a> · esquema: <a href="/api/openapi.json">/api/openapi.json</a>. Los identificadores contienen «:»; en las URLs deben codificarse (<span className="font-mono">%3A</span>).</p>
        <h3 className="mt-6 text-base">Ejemplos de peticiones</h3>
        <pre className="mt-2 overflow-x-auto border border-ink bg-white p-4 font-mono text-xs leading-relaxed" tabIndex={0} aria-label="Ejemplos de peticiones curl">{`# Indicadores generales
curl "${origin}/api/v1/stats/overview"

# Buscar contratos de 2025 que mencionen «hospital» (5 por página)
curl "${origin}/api/v1/processes?q=hospital&year=2025&page_size=5"

# Una ficha concreta (id codificado)
curl "${origin}/api/v1/processes/junta_licitaciones%3A2985b9154b66355b"

# Exportación CSV (máx. 1.000 filas)
curl -o contratos.csv "${origin}/api/v1/processes/export.csv?year=2025&contract_type=Obras"`}</pre>
        <h3 className="mt-8 text-base">Endpoints principales</h3>
        <div className="mt-2 overflow-x-auto"><table className="tbl min-w-[40rem]">
          <caption className="sr-only">Endpoints principales</caption>
          <thead><tr><th scope="col">Endpoint</th><th scope="col">Descripción</th></tr></thead>
          <tbody>{ENDPOINTS.map((e) => <tr key={e.path}><td className="whitespace-nowrap font-mono text-xs">GET {e.path}</td><td>{e.desc}</td></tr>)}</tbody>
        </table></div>
      </Section>

      <Section id="diccionario" title="Diccionario de datos" intro="Campos de cada entidad y su estado de publicación según la política vigente. Solo los campos AUTORIZADOS aparecen en la API pública.">
        {policy ? (
          <div className="space-y-8">
            {Object.entries(policy.fields).map(([entity, byStatus]) => (
              <div key={entity}>
                <h3 className="text-base">{ENTITY_LABELS[entity] ?? entity}</h3>
                <div className="mt-2 overflow-x-auto"><table className="tbl">
                  <caption className="sr-only">Campos de {entity} y estado de publicación</caption>
                  <thead><tr><th scope="col" className="w-40">Estado</th><th scope="col">Campos</th></tr></thead>
                  <tbody>
                    {Object.entries(byStatus).map(([status, fields]) => (
                      <tr key={status}>
                        <td><StatusBadge status={status} /></td>
                        <td className="font-mono text-xs leading-7">{fields.join(", ")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table></div>
              </div>
            ))}
          </div>
        ) : <p className="text-sm text-ink-soft">No disponible: no se pudo consultar la política de publicación.</p>}
      </Section>

      <Section id="esquema" title="Esquema de entidades">
        <ul className="max-w-prose list-disc space-y-2 pl-5 text-sm">
          <li><strong>Proceso</strong>: un expediente de una fuente (última versión publicada). Pertenece a un órgano de contratación y tiene cero o más resultados.</li>
          <li><strong>Resultado</strong>: resultado de la licitación, por lote cuando lo hay (adjudicado, formalizado, desierto, desistimiento, renuncia…). Tiene cero o más adjudicatarios.</li>
          <li><strong>Empresa</strong>: clave de proveedor (NIF con dígito de control válido o, si no, nombre dentro de la fuente). Sin fusión automática.</li>
          <li><strong>Órgano de contratación</strong>: según la identificación de la fuente; sin código DIR3 todavía.</li>
          <li><strong>Procedencia</strong>: fuente, licencia, fichero original (nombre, huella SHA-256, periodo), fecha de adquisición y versiones del registro.</li>
          <li><strong>Personas físicas</strong>: la API solo indica que el adjudicatario es una persona física; nombre e identificador no se publican.</li>
        </ul>
      </Section>

      <Section id="licencias" title="Licencias y atribución">
        <p className="max-w-prose text-sm">Cada fuente publicada tiene su propia licencia o condiciones de reutilización, y todas exigen citar el origen. La mayoría usa <strong>CC BY 4.0</strong>; algunas (p. ej. Cataluña, Región de Murcia, Illes Balears o Comunitat Valenciana) tienen condiciones propias del publicador: consulta su ficha de origen en la <Link href="/metodologia#fuentes">metodología</Link> antes de reutilizarlas. Las geometrías provinciales son © Instituto Geográfico Nacional (CC BY 4.0). Cada respuesta de la API y cada CSV exportado incluyen la atribución de las fuentes que contienen.</p>
        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-ink-soft">
          {Array.from(new Set((policy?.sources ?? []).filter((s) => s.status === "AUTORIZADO" && s.attribution).map((s) => s.attribution))).map((a) => <li key={a}>{a}</li>)}
        </ul>
      </Section>

      <Section id="descargas" title="Descargas">
        <Callout title="Descargas masivas deshabilitadas">
          Las descargas masivas del conjunto de datos están <strong>deshabilitadas</strong> hasta confirmar las condiciones legales. Solo existe la exportación CSV de una búsqueda, con un máximo de <strong>1.000 filas</strong> y únicamente los campos autorizados.
        </Callout>
        <p className="mt-4 text-sm">
          Publicación externa (<span className="font-mono">external_publication_enabled</span>):{" "}
          <strong>{ext === undefined ? "no disponible" : ext ? "habilitada" : "deshabilitada"}</strong>.
          {ext === false && " Los datos no se redistribuyen fuera de esta web hasta que se confirmen las condiciones legales."}
        </p>
      </Section>
    </>
  );
}
