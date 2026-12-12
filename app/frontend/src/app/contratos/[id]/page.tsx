import Link from "@/components/RLink";
import { notFound } from "next/navigation";
import { api, ApiError, can, getMe, safe } from "@/lib/api";
import NoIrcAccess from "@/components/NoIrcAccess";
import {
  fmtDate, fmtDateTime, fmtEuro, hrefBody, hrefSupplier, NATURAL_PERSON_LABEL, resultKindLabel,
} from "@/lib/format";
import { findRegion, regionOfSources } from "@/lib/regions";
import Breadcrumbs from "@/components/Breadcrumbs";
import RiskPanel from "@/components/RiskPanel";
import R011Panel from "@/components/R011Panel";
import { CompareToggle, CompareTray } from "@/components/CompareSelection";
import { Callout, KeyValue, Section, Tag } from "@/components/ui";
import type { ProcessDetail } from "@/lib/types";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  try {
    const d = await api.process(decodeURIComponent(id));
    return { title: d.process.title ?? "Contrato" };
  } catch {
    return { title: "Contrato" };
  }
}

export default async function ContratoPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: rawId } = await params;
  const id = decodeURIComponent(rawId);
  let d: ProcessDetail;
  try {
    d = await api.process(id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
  const p = d.process;
  const pv = d.provenance;
  const me = await getMe();
  const irc = can(me, "irc");
  const [risk, riskMethod, regions, r011] = await Promise.all([
    irc ? safe(api.processRisk(id)) : Promise.resolve(null), safe(api.riskMethodology()), safe(api.regions()),
    irc ? safe(api.processR011(id)) : Promise.resolve(null),
  ]);
  const comm = findRegion(regions?.items, p.region_code ?? regionOfSources(regions?.items, [p.source])?.code);

  return (
    <article>
      <Breadcrumbs items={[{ label: "Contratos", href: "/contratos" }, { label: p.file_number ?? p.id }]} />
      <p className="eyebrow mb-2">
        {p.is_minor ? "Contrato menor" : "Licitación"} · {p.source_label}
      </p>
      <h1 className="max-w-4xl">{p.title ?? "(Sin objeto)"}</h1>
      {risk?.available && (
        <p className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
          <span className="eyebrow">IRC (experimental)</span>
          <strong className="num">{risk.score.calculable && risk.score.irc !== null ? `${risk.score.irc.toLocaleString("es-ES")} / 100` : "no calculable"}</strong>
          <span className="text-ink-soft">
            <span className="num">{risk.activated.length}</span> señales · <span className="num">{risk.not_evaluable.length}</span> indicadores no evaluables
          </span>
          <a href="#riesgo">Ver desglose y explicación ↓</a>
          <CompareToggle id={p.id} label="Añadir a la comparación" />
          {can(me, "exportar_irc") && <a href={`/api/v1/risk/export/process/${encodeURIComponent(p.id)}.pdf`} download className="btn-ghost no-underline" data-testid="export-process-pdf">Informe PDF del expediente</a>}
        </p>
      )}

      <div className="mt-8">
        <KeyValue
          items={[
            { k: "Expediente", v: <span className="font-mono">{p.file_number ?? "—"}</span> },
            { k: "Órgano de contratación", v: p.contracting_body_id ? <Link href={hrefBody(p.contracting_body_id)}>{p.contracting_body_name}</Link> : p.contracting_body_name ?? "—" },
            { k: "Comunidad", v: comm ? <Link href={`/?region=${comm.code}`}>{comm.name}</Link> : "No determinada" },
            { k: "Tipo de contrato", v: p.contract_type ?? "—" },
            { k: "Procedimiento", v: p.procedure ?? "—" },
            { k: "Estado", v: p.status ?? "—" },
            { k: "Provincia (lugar de ejecución)", v: p.province_name ?? (p.execution_place_scope ? `Sin provincia (${p.execution_place_scope})` : "Sin dato") },
            { k: `Fecha de referencia (${p.reference_date_basis ?? "base no indicada"})`, v: <span className="num">{fmtDate(p.reference_date)}</span> },
            { k: "Presupuesto base sin IVA", v: p.budget_tax_exclusive !== null && p.budget_tax_exclusive !== undefined ? <span className="num">{fmtEuro(p.budget_tax_exclusive)}</span> : "No disponible en la fuente" },
            { k: "CPV principal", v: p.cpv_main ? <span className="font-mono">{p.cpv_main}</span> : "No informado" },
            { k: "Resultados / adjudicados", v: <span className="num">{p.n_results} / {p.n_awarded}</span> },
            { k: "Contrato formalizado", v: p.has_formalization ? "Sí, consta formalización" : "No consta en la fuente" },
          ]}
        />
      </div>

      {d.notes.length > 0 && (
        <div className="mt-6 space-y-2">
          {d.notes.map((n, i) => <Callout key={i} kind="info">{n}</Callout>)}
        </div>
      )}

      <Section id="resultados" title="Resultados y lotes" intro="Cada fila es un resultado de la licitación (por lote cuando lo hay). Desierto, desistimiento o renuncia no son adjudicaciones. Los importes se muestran por resultado y nunca se suman.">
        {d.results.length === 0 ? (
          <p className="border border-dashed border-ink-soft px-3 py-2 text-sm text-ink-soft">
            La fuente no informa de ningún resultado para este proceso. No significa necesariamente que no se haya adjudicado.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="tbl min-w-[48rem]">
              <caption className="sr-only">Resultados del proceso</caption>
              <thead>
                <tr>
                  <th scope="col">Lote</th>
                  <th scope="col">Resultado</th>
                  <th scope="col">Adjudicatario(s)</th>
                  <th scope="col" className="text-right">Importe adjudicado sin IVA</th>
                  <th scope="col">Fechas</th>
                  <th scope="col">N.º contrato</th>
                </tr>
              </thead>
              <tbody>
                {d.results.map((r) => (
                  <tr key={r.id}>
                    <td>{r.lot_id ?? "—"}</td>
                    <td>
                      {resultKindLabel(r.result_kind)}
                      {r.is_exact_duplicate && <> <Tag>repetido en la fuente</Tag></>}
                    </td>
                    <td>
                      {r.suppliers.length === 0 ? <span className="text-ink-soft">sin adjudicatario</span> : (
                        <ul className="space-y-1">
                          {r.suppliers.map((s, i) => (
                            <li key={i}>
                              {s.is_natural_person ? (
                                <span className="italic text-ink-soft">{NATURAL_PERSON_LABEL}</span>
                              ) : s.supplier_id ? (
                                <Link href={hrefSupplier(s.supplier_id)}>{s.name ?? "Adjudicatario sin nombre publicado"}</Link>
                              ) : (s.name ?? "—")}
                              {!s.is_natural_person && s.tax_id && <span className="ml-2 font-mono text-xs text-ink-soft">{s.tax_id}</span>}
                            </li>
                          ))}
                        </ul>
                      )}
                    </td>
                    <td className="num text-right">
                      {r.amount_publishable && r.awarded_tax_exclusive !== null ? fmtEuro(r.awarded_tax_exclusive) : (
                        <span className="text-ink-soft" title={!r.amount_publishable ? "Importe repetido o no validado: no se muestra" : "Sin importe"}>
                          {r.amount_publishable ? "sin importe" : "no mostrado"}
                        </span>
                      )}
                      {r.amount_scope && r.amount_scope !== "resultado" && <span className="block text-[11px] text-ink-soft">ámbito: {r.amount_scope}</span>}
                    </td>
                    <td className="num whitespace-nowrap text-xs">
                      {r.award_date && <span className="block">Adjudicación: {fmtDate(r.award_date)}</span>}
                      {r.contract_issue_date && <span className="block">Formalización: {fmtDate(r.contract_issue_date)}</span>}
                      {!r.award_date && !r.contract_issue_date && <span className="text-ink-soft">—</span>}
                    </td>
                    <td className="font-mono text-xs">{r.contract_number ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Section>

      <Section id="cronologia" title="Cronología">
        {d.timeline.events.length === 0 ? (
          <p className="text-sm text-ink-soft">La fuente no informa de hitos con fecha para este proceso.</p>
        ) : (
          <ol className="max-w-prose border-l-2 border-ink pl-5">
            {d.timeline.events.map((e, i) => (
              <li key={i} className="relative pb-5 last:pb-0">
                <span aria-hidden="true" className="absolute -left-[1.55rem] top-2 h-2.5 w-2.5 rounded-full bg-ink" />
                <p className="num text-sm font-semibold">{fmtDate(e.date)}</p>
                <p>{e.label}</p>
              </li>
            ))}
          </ol>
        )}
        {d.timeline.not_available.length > 0 && (
          <div className="mt-8 max-w-prose">
            <h3 className="text-base">No disponible en la fuente</h3>
            <p className="mt-1 text-sm text-ink-soft">Que la fuente no informe de algo no significa que no haya ocurrido.</p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
              {d.timeline.not_available.map((n, i) => <li key={i}>{n}</li>)}
            </ul>
          </div>
        )}
      </Section>

      <Section id="riesgo" title="Análisis de señales de riesgo" intro="Señales estadísticas que pueden justificar una revisión adicional. No determinan ilegalidad ni irregularidad alguna.">
        {irc ? (
          <>
            <RiskPanel risk={risk} methodology={riskMethod} />
            <R011Panel r011={r011} />
          </>
        ) : <NoIrcAccess />}
      </Section>

      <Section id="trazabilidad" title="Trazabilidad">
        <div className="border border-ink bg-paper-deep p-5">
          <KeyValue
            items={[
              { k: "Fuente", v: pv.source_label },
              { k: "Licencia", v: pv.license },
              { k: "Atribución", v: pv.attribution },
              { k: "Registro original", v: pv.original_record_url ? <a href={pv.original_record_url} rel="noopener noreferrer" target="_blank" className="break-all">Ver el registro en la fuente original ↗</a> : "No disponible" },
              { k: "Página del conjunto de datos", v: pv.publisher_dataset_url ? <a href={pv.publisher_dataset_url} rel="noopener noreferrer" target="_blank" className="break-all">{pv.publisher_dataset_url}</a> : "No disponible" },
              { k: "Fichero original", v: pv.file_name ?? "No disponible" },
              { k: "Periodo del fichero", v: pv.file_period ?? "No disponible" },
              { k: "Descarga del fichero", v: pv.file_download_url ? <a href={pv.file_download_url} rel="noopener noreferrer" target="_blank" className="break-all">Descargar fichero original ↗</a> : "No disponible" },
              { k: "SHA-256 del fichero", v: pv.file_sha256 ? <span className="break-all font-mono text-xs">{pv.file_sha256}</span> : "No disponible" },
              { k: "Fecha de adquisición", v: <span className="num">{fmtDateTime(pv.acquired_at)}</span> },
              { k: "Versiones del registro", v: <span className="num">{pv.record_versions ?? "—"}</span> },
            ]}
          />
        </div>
        <p className="mt-4 text-xs text-ink-soft">
          Datos de la fuente tal como se publicaron, con las normalizaciones descritas en la{" "}
          <Link href="/metodologia">metodología</Link>. {pv.attribution}
        </p>
      </Section>
      {irc && <CompareTray />}
    </article>
  );
}
