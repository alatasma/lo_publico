import Link from "@/components/RLink";
import type { RegionItem } from "@/lib/types";
import { fmtInt } from "@/lib/format";
import { STATUS_LABEL } from "@/lib/regions";

/** Panel honesto para un territorio sin datos publicados. */
export default function NoDataPanel({ region, what = "esta sección" }: { region: RegionItem; what?: string }) {
  const noSource = region.status === "sin_fuente_publicable";
  return (
    <section className="callout" aria-labelledby="nodata-h" role="note">
      <p className="eyebrow">Sin datos publicados</p>
      <h2 id="nodata-h" className="!font-serif !text-2xl">{region.name}</h2>
      <p className="mt-1 text-sm">
        <strong>Estado:</strong> {STATUS_LABEL[region.status] ?? region.status}. Todavía no hay datos de {region.name} que mostrar en {what}.
      </p>
      <div className="mt-3 text-sm">
        <p className="font-semibold">{noSource ? "Por qué: no hay una fuente autonómica con licencia abierta" : "Por qué todavía no se publica"}</p>
        {region.regional_source && <p className="mt-1">Fuente regional: {region.regional_source}</p>}
        {region.blockers.length > 0 && (
          <ul className="mt-1 list-disc space-y-1 pl-5">
            {region.blockers.map((b) => <li key={b}>{b}</li>)}
          </ul>
        )}
        {!region.regional_source && region.blockers.length === 0 && (
          <p className="mt-1">No consta una fuente autonómica con licencia abierta para este territorio.</p>
        )}
      </div>
      {(region.internal_regional_sources ?? []).length > 0 && (
        <div className="mt-3 text-sm">
          <p className="font-semibold">Datos autonómicos incorporados internamente, pendientes de autorización para publicar</p>
          <ul className="mt-1 list-disc space-y-1 pl-5">
            {(region.internal_regional_sources ?? []).map((s) => <li key={s.id}><strong>{s.label}</strong>{s.reason ? ` — ${s.reason}` : ""}</li>)}
          </ul>
          <p className="mt-1 num">{fmtInt(region.internal_regional_processes ?? 0)} procesos incorporados (no publicados).</p>
        </div>
      )}
      <p className="mt-3 text-sm num">
        <strong>{fmtInt(region.internal_placsp_entries)}</strong> expedientes disponibles internamente (no publicados: PLACSP pendiente de autorización).
      </p>
      <p className="mt-3 text-sm"><Link href="/comunidades">Ver el estado de todas las comunidades →</Link></p>
    </section>
  );
}
