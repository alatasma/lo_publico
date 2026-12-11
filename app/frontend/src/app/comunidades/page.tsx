import Link from "@/components/RLink";
import { api, safe } from "@/lib/api";
import { fmtInt } from "@/lib/format";
import { STATUS_LABEL } from "@/lib/regions";
import Breadcrumbs from "@/components/Breadcrumbs";
import CommunityMap from "@/components/CommunityMap";
import { Callout, ErrorBox, PageTitle, Section } from "@/components/ui";
import type { RegionStatus } from "@/lib/types";

export const metadata = { title: "Comunidades autónomas" };

const BADGE: Record<RegionStatus, string> = {
  publicado: "bg-accent text-white",
  incorporada_no_publicada: "bg-paper-deep text-accent border border-accent",
  fuente_identificada: "bg-warn-soft text-warn border border-warn",
  sin_fuente_publicable: "bg-paper-deep text-ink border border-ink",
};

export default async function Comunidades() {
  const [regions, geom] = await Promise.all([safe(api.regions()), safe(api.geometry())]);
  const items = [...(regions?.items ?? [])].sort(
    (a, b) => b.published_processes - a.published_processes || a.name.localeCompare(b.name, "es"),
  );
  const published = items.filter((r) => r.status === "publicado").length;
  return (
    <>
      <Breadcrumbs items={[{ label: "Comunidades" }]} />
      <PageTitle
        eyebrow="Dónde"
        title="Comunidades y ciudades autónomas"
        lede="Estado de la publicación de la contratación pública en cada territorio. Solo se publican datos de fuentes autonómicas con licencia de reutilización verificada; el resto aparece como pendiente, con el motivo."
      />
      {!regions ? <ErrorBox /> : (
        <>
          <div className="max-w-prose">
            <Callout kind="info" title="Los cuatro estados">
              <ul className="list-disc space-y-1 pl-5 text-sm">
                <li><strong>Publicado:</strong> hay datos de una fuente autonómica con licencia abierta verificada y se muestran en la web.</li>
                <li><strong>Incorporada, no publicada:</strong> los datos de la fuente autonómica ya están en la base, pero su licencia no permite todavía publicarlos (licencia propia, versión sin especificar o pendiente de revisión jurídica). Solo se muestran recuentos.</li>
                <li><strong>Fuente identificada:</strong> se conoce una fuente regional utilizable, pero su conector todavía no está terminado o quedan puntos por verificar.</li>
                <li><strong>Sin fuente publicable:</strong> no hay una fuente autonómica con licencia abierta que permita publicar.</li>
              </ul>
              <p className="mt-2 text-sm">{regions.note}</p>
            </Callout>
          </div>

          <Section id="mapa" title="Mapa por comunidad" intro={`${published} de ${items.length} territorios con datos publicados. Haz clic en una comunidad para abrir su observatorio. Los colores indican el número de procesos publicados, no importes ni gasto; las comunidades en gris claro no tienen datos publicados.`}>
            {geom ? (
              <CommunityMap geometry={geom} regions={items} />
            ) : <ErrorBox message="No se pudo cargar la geometría del mapa. La tabla inferior contiene los mismos datos." />}
          </Section>

          <Section id="tabla" title="Tabla de territorios">
            <div className="overflow-x-auto">
              <table className="tbl min-w-[56rem]">
                <caption className="sr-only">Estado de publicación por comunidad autónoma</caption>
                <thead>
                  <tr>
                    <th scope="col">Territorio</th>
                    <th scope="col">Estado</th>
                    <th scope="col" className="text-right">Procesos publicados</th>
                    <th scope="col">Fuentes publicadas</th>
                    <th scope="col" className="text-right">Expedientes internos PLACSP<span className="sr-only"> (no publicados)</span></th>
                    <th scope="col">Fuente regional / obstáculos</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((r) => (
                    <tr key={r.code}>
                      <th scope="row" className="!border-b !border-rule !bg-transparent !px-2 !py-2 text-sm font-normal normal-case tracking-normal text-ink">
                        <Link href={`/?region=${r.code}`} className="font-semibold">{r.name}</Link>
                        <span className="block font-mono text-[11px] text-ink-soft">{r.code}</span>
                      </th>
                      <td><span className={`inline-block whitespace-nowrap rounded-sm px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${BADGE[r.status]}`}>{STATUS_LABEL[r.status] ?? r.status}</span></td>
                      <td className="num text-right">{fmtInt(r.published_processes)}</td>
                      <td className="text-xs">{r.published_sources.length ? r.published_sources.map((s) => s.label).join(", ") : <span className="text-ink-soft">—</span>}</td>
                      <td className="num text-right text-ink-soft">
                        {fmtInt(r.internal_placsp_entries)}
                        {(r.internal_regional_processes ?? 0) > 0 && <span className="block text-[11px]">+ {fmtInt(r.internal_regional_processes ?? 0)} de fuente autonómica no publicable</span>}
                      </td>
                      <td className="max-w-[26rem] text-xs">
                        {r.status === "publicado" ? (
                          <span className="text-ink-soft">Publicado.</span>
                        ) : (
                          <details>
                            <summary className="cursor-pointer text-accent">{r.regional_source ? "Fuente y obstáculos" : "Por qué no hay datos"}</summary>
                            {r.regional_source && <p className="mt-1">{r.regional_source}</p>}
                            {r.blockers.length > 0 && <ul className="mt-1 list-disc space-y-1 pl-4">{r.blockers.map((b) => <li key={b}>{b}</li>)}</ul>}
                            {!r.regional_source && r.blockers.length === 0 && <p className="mt-1">Sin fuente autonómica con licencia abierta.</p>}
                          </details>
                        )}
                        <Link href={`/?region=${r.code}`} className="mt-1 block">Abrir {r.name} →</Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 max-w-prose text-xs text-ink-soft">
              Los expedientes internos de PLACSP son solo una cifra agregada de lo disponible internamente: no se publican hasta que se aclare su autorización de reutilización y no se suman a los procesos publicados.
            </p>
          </Section>
        </>
      )}
    </>
  );
}
