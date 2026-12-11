import Link from "@/components/RLink";
import { api, safe } from "@/lib/api";
import { PUBLISHER_TERMS_SHORT, fmtDatePlain as fmtDate, fmtInt, sourceLabel as sourceLabelStatic } from "@/lib/format";
import Breadcrumbs from "@/components/Breadcrumbs";
import MethodNote from "@/components/MethodNote";
import YearChart, { type YearSeries } from "@/components/YearChart";
import { Callout, KeyValue, PageTitle, Section, StatusBadge } from "@/components/ui";

export const metadata = { title: "Metodología y cobertura" };

export default async function Metodologia() {
  const [m, policy, regions] = await Promise.all([api.methodology(), api.policy(), safe(api.regions())]);
  const sourceLabel = (id: string) => m.source_labels?.[id] ?? sourceLabelStatic(id);
  const pubSources = (regions?.items ?? []).filter((r) => r.status === "publicado").flatMap((r) => r.published_sources)
    .map((s) => ({ label: s.label, license: policy.sources.find((x) => x.id === s.id)?.license ?? PUBLISHER_TERMS_SHORT }));
  const bySource = new Map<string, Record<number, number>>();
  m.coverage_by_year.forEach((r) => {
    if (r.year < 1990 || r.year > 2100) return;
    bySource.set(r.source, { ...(bySource.get(r.source) ?? {}), [r.year]: r.processes });
  });
  const series: YearSeries[] = [...bySource.entries()].map(([k, data]) => ({ name: sourceLabel(k), data }));
  const L = m.data_layers;
  const statusOf = new Map(policy.sources.map((s) => [s.id, s.status]));

  return (
    <>
      <Breadcrumbs items={[{ label: "Metodología" }]} />
      <PageTitle eyebrow="Transparencia sobre los datos" title="Metodología, cobertura y límites" lede="Qué datos se publican, de dónde vienen, cuáles no se publican y por qué, y qué controles de calidad se aplican." />
      <MethodNote scopeName="España" sources={pubSources} />

      <aside className="callout-info mt-6" role="note">
        <p>
          <strong>Índice de Riesgo en la Contratación (IRC).</strong> Señales estadísticas explicables, calculadas por procedimiento, que pueden justificar una revisión adicional. No determinan ilegalidad ni irregularidad alguna. <Link href="/metodologia/riesgo">Ver la metodología del índice de riesgo</Link>.
        </p>
      </aside>

      <Section id="modelo" title="Versión de los datos y de la política">
        <KeyValue items={[
          { k: "Versión de la política de publicación", v: <span className="font-mono">{policy.version}</span> },
          { k: "Huella SHA-256 de la política", v: <span className="break-all font-mono text-xs">{policy.sha256}</span> },
          { k: "Decisión", v: policy.decided_by },
          { k: "Edición de datos", v: <>{m.model.release} <span className="text-ink-soft">({m.model.release_status})</span></> },
          { k: "Fecha de edición", v: <span className="num">{m.model.release_date ? fmtDate(m.model.release_date) : "—"}</span> },
          { k: "Versión derivada", v: m.model.derived_version ?? "—" },
          { k: "Analizadores (parsers)", v: m.model.parsers ? Object.entries(m.model.parsers).map(([k, v]) => `${k}: ${v}`).join(" · ") : "—" },
          { k: "Migraciones de la capa pública", v: m.model.public_layer_migrations?.join(", ") ?? "—" },
          { k: "Generado", v: <span className="num">{m.generated_at}</span> },
          { k: "Publicación externa", v: policy.external_publication_enabled ? "Habilitada" : "Deshabilitada" },
        ]} />
      </Section>

      <Section id="fuentes" title="Fuentes y estado de publicación" intro="Solo las fuentes AUTORIZADAS alimentan lo que ves en esta web.">
        <div className="overflow-x-auto">
          <table className="tbl min-w-[52rem]">
            <caption className="sr-only">Fuentes de datos, estado de publicación, licencia y frecuencia</caption>
            <thead><tr><th scope="col">Fuente</th><th scope="col">Estado</th><th scope="col">Licencia</th><th scope="col">Frecuencia</th><th scope="col">Motivo / atribución</th></tr></thead>
            <tbody>
              {m.sources.map((s) => (
                <tr key={s.id}>
                  <th scope="row" className="!border-b !border-rule !bg-transparent !px-2 !py-2 text-sm font-medium normal-case tracking-normal text-ink">{sourceLabel(s.id)}<span className="block font-mono text-[11px] font-normal text-ink-soft">{s.id}</span></th>
                  <td><StatusBadge status={s.status} /></td>
                  <td>{s.license ?? <span className="text-xs text-ink-soft">{s.status === "AUTORIZADO" ? "Condiciones propias del publicador (sin licencia estándar verificada)" : "—"}</span>}</td>
                  <td className="text-xs">{s.frequency ?? "—"}</td>
                  <td className="text-xs">{s.reason ?? s.attribution ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-ink-soft"><strong>AUTORIZADO:</strong> licencia confirmada, se publica. <strong>PENDIENTE:</strong> a la espera de aclarar condiciones de reutilización. <strong>RESTRINGIDO:</strong> uso limitado. <strong>NO PUBLICABLE:</strong> requiere autorización expresa; no se redistribuye.</p>
      </Section>

      <Section id="capas" title="Las cuatro capas de datos">
        <div className="grid gap-8 md:grid-cols-2">
          <div className="min-w-0 border-t-2 border-accent pt-3">
            <h3>Publicados</h3>
            <p className="mt-1 text-sm text-ink-soft">{L.published.description}</p>
            <ul className="num mt-2 space-y-1 text-sm">
              <li><strong>{fmtInt(L.published.processes)}</strong> procesos</li>
              <li><strong>{fmtInt(L.published.results)}</strong> resultados</li>
              <li><strong>{fmtInt(L.published.contracting_bodies)}</strong> órganos de contratación</li>
              <li className="text-ink-soft">Fuentes: {L.published.sources.map(sourceLabel).join(", ")}</li>
            </ul>
          </div>
          <div className="min-w-0 border-t-2 border-ink pt-3">
            <h3>Internos (solo recuentos)</h3>
            <p className="mt-1 text-sm text-ink-soft">{L.internal_available.description}</p>
            <div className="mt-2 overflow-x-auto"><table className="tbl">
              <caption className="sr-only">Datos internos no publicados, por fuente</caption>
              <thead><tr><th scope="col">Fuente</th><th scope="col" className="text-right">Procesos</th><th scope="col">Años</th><th scope="col">Estado</th></tr></thead>
              <tbody>
                {L.internal_available.by_source.map((b) => (
                  <tr key={b.source}><td>{sourceLabel(b.source)}</td><td className="num text-right">{fmtInt(b.processes)}</td><td className="num">{b.years}</td><td><StatusBadge status={statusOf.get(b.source) ?? b.status} /></td></tr>
                ))}
              </tbody>
            </table></div>
          </div>
          <div className="border-t-2 border-ink pt-3">
            <h3>No autorizados</h3>
            <p className="mt-1 text-sm text-ink-soft">Fuentes que requieren autorización expresa y no se redistribuyen.</p>
            <ul className="mt-2 list-disc pl-5 text-sm">{L.not_authorized.map((s) => <li key={s}>{sourceLabel(s)}</li>)}</ul>
          </div>
          <div className="border-t-2 border-muted pt-3">
            <h3>Pendientes de validación</h3>
            <p className="mt-1 text-sm text-ink-soft">Información que existe pero aún no se publica hasta validarla.</p>
            <ul className="mt-2 list-disc pl-5 text-sm">{L.pending_validation.map((s) => <li key={s}>{s}</li>)}</ul>
          </div>
        </div>
      </Section>

      <Section id="cobertura" title="Cobertura por año y fuente" intro="Procesos publicados por año de referencia. Los años con fecha imposible en la fuente se excluyen de la serie (ver controles de calidad).">
        <YearChart series={series} stacked label="Procesos publicados por año y fuente" />
      </Section>

      <Section id="adquisicion" title="Historial de adquisición">
        <div className="overflow-x-auto"><table className="tbl min-w-[40rem]">
          <caption className="sr-only">Historial de descargas por fuente</caption>
          <thead><tr><th scope="col">Fuente</th><th scope="col" className="text-right">Ficheros descargados</th><th scope="col" className="text-right">Sin cambios</th><th scope="col" className="text-right">Fallidos</th><th scope="col">Primera</th><th scope="col">Última</th><th scope="col">Formatos</th></tr></thead>
          <tbody>{m.acquisition_history.map((a) => (
            <tr key={a.source}><td>{sourceLabel(a.source)}</td><td className="num text-right">{fmtInt(a.files_downloaded)}</td><td className="num text-right">{fmtInt(a.unchanged_checks)}</td><td className="num text-right">{fmtInt(a.failed)}</td><td className="num whitespace-nowrap">{fmtDate(a.first_request)}</td><td className="num whitespace-nowrap">{fmtDate(a.last_request)}</td><td className="text-xs">{a.formats}</td></tr>
          ))}</tbody>
        </table></div>
      </Section>

      <Section id="calidad" title="Controles de calidad">
        <div className="overflow-x-auto"><table className="tbl min-w-[40rem]">
          <caption className="sr-only">Controles de calidad y tratamiento aplicado</caption>
          <thead><tr><th scope="col" className="text-right">Casos</th><th scope="col">Qué se ha detectado</th><th scope="col">Qué se hace</th></tr></thead>
          <tbody>{m.quality.map((q) => <tr key={q.key}><td className="num text-right font-semibold">{fmtInt(q.value)}</td><td>{q.label}</td><td className="text-ink-soft">{q.action}</td></tr>)}</tbody>
        </table></div>
      </Section>

      <Section id="campos" title="Campos ausentes por fuente" intro="Número de procesos sin cada campo. Un campo ausente significa que la fuente no lo informa.">
        <div className="overflow-x-auto"><table className="tbl min-w-[40rem]">
          <caption className="sr-only">Campos ausentes por fuente</caption>
          <thead><tr><th scope="col">Fuente</th><th scope="col" className="text-right">Procesos</th><th scope="col" className="text-right">Sin expediente</th><th scope="col" className="text-right">Sin organismo</th><th scope="col" className="text-right">Sin provincia</th><th scope="col" className="text-right">Sin fecha</th><th scope="col" className="text-right">Sin resultados</th></tr></thead>
          <tbody>{m.missing_fields.map((f) => (
            <tr key={f.source}><td>{sourceLabel(f.source)}</td><td className="num text-right">{fmtInt(f.processes)}</td><td className="num text-right">{fmtInt(f.without_file_number)}</td><td className="num text-right">{fmtInt(f.without_body)}</td><td className="num text-right">{fmtInt(f.without_province)}</td><td className="num text-right">{fmtInt(f.without_reference_date)}</td><td className="num text-right">{fmtInt(f.without_results)}</td></tr>
          ))}</tbody>
        </table></div>
      </Section>

      <Section id="tamano" title="Cobertura por tamaño de organismo" intro="Número de órganos de contratación según su cantidad de procesos publicados.">
        <div className="max-w-md"><table className="tbl">
          <caption className="sr-only">Órganos de contratación por tramo de número de procesos</caption>
          <thead><tr><th scope="col">Procesos por órgano</th><th scope="col" className="text-right">Órganos</th></tr></thead>
          <tbody>{m.bodies_by_size.map((b) => <tr key={b.bucket}><td className="num">{b.bucket}</td><td className="num text-right">{fmtInt(b.bodies)}</td></tr>)}</tbody>
        </table></div>
      </Section>

      <Section id="normalizacion" title="Reglas de normalización">
        <ul className="max-w-prose list-disc space-y-2 pl-5 text-sm">{m.normalization.map((n, i) => <li key={i}>{n}</li>)}</ul>
      </Section>

      <Section id="limitaciones" title="Limitaciones">
        <ul className="max-w-prose list-disc space-y-2 pl-5 text-sm">{m.limitations.map((n, i) => <li key={i}>{n}</li>)}</ul>
        <div className="mt-6 max-w-prose"><Callout kind="info">Los importes se muestran únicamente por registro individual y con su etiqueta exacta (importe adjudicado sin IVA, presupuesto base sin IVA). Nunca se publican totales ni rankings por importe.</Callout></div>
      </Section>
    </>
  );
}
