/* eslint-disable react/jsx-key -- las celdas de cada fila son posicionales; <Row> las envuelve en <td key={i}> */
import Link from "@/components/RLink";
import { api, ApiError, can, getMe, safe } from "@/lib/api";
import NoIrcAccess from "@/components/NoIrcAccess";
import { fmtDate, fmtPct, hrefProcess } from "@/lib/format";
import Breadcrumbs from "@/components/Breadcrumbs";
import { FAMILY_LABELS } from "@/components/RiskPanel";
import { ChipLegend, StatusChip } from "@/components/RiskChips";
import { CompareSync } from "@/components/CompareSelection";
import { compareHref } from "@/lib/compare";
import { ExportLinks } from "@/components/ExportLinks";
import { Callout, ErrorBox, PageTitle } from "@/components/ui";
import type { RiskAvailable, RiskCompare, RiskCompareItem, RiskSignal } from "@/lib/types";

export const metadata = { title: "Comparar expedientes" };

type SP = Record<string, string | string[] | undefined>;
const nf = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 3 });

function riskOf(it: RiskCompareItem): RiskAvailable | null {
  return it.risk.available ? (it.risk as RiskAvailable) : null;
}

function signalOf(r: RiskAvailable | null, ind: string): RiskSignal | undefined {
  if (!r) return undefined;
  return [...r.activated, ...r.not_activated, ...r.not_evaluable].find((s) => s.indicator === ind);
}

/** Fila de la matriz: marca si el valor difiere entre expedientes. */
function Row({ label, sub, cells, keys, testid }: { label: React.ReactNode; sub?: string; cells: React.ReactNode[]; keys: string[]; testid?: string }) {
  const differs = new Set(keys).size > 1;
  return (
    <tr className={`border-b border-rule align-top ${differs ? "bg-accent-soft" : ""}`} data-testid={testid} data-differs={differs ? "1" : "0"}>
      <th scope="row" className="py-2 pr-3 text-left text-sm font-normal">
        {label}
        {sub && <span className="block text-xs text-ink-soft">{sub}</span>}
        {differs && <span className="mt-0.5 block text-[0.7rem] font-semibold uppercase tracking-wide text-accent">difiere</span>}
      </th>
      {cells.map((c, i) => <td key={i} className="py-2 pr-3 text-sm">{c}</td>)}
    </tr>
  );
}

export default async function CompararPage({ searchParams }: { searchParams: Promise<SP> }) {
  if (!can(await getMe(), "irc")) return <NoIrcAccess what="el análisis de señales de riesgo" />;
  const raw = (await searchParams).id;
  const ids = [...new Set((Array.isArray(raw) ? raw : raw ? [raw] : []).map((x) => x.trim()).filter(Boolean))];
  const method = await safe(api.riskMethodology());

  let d: RiskCompare | null = null;
  let error: ApiError | null = null;
  if (ids.length >= 2) {
    try {
      d = await api.riskCompare(ids);
    } catch (e) {
      error = e instanceof ApiError ? e : new ApiError(0, "Error desconocido");
    }
  }
  const items = d?.items ?? [];
  const without = (pid: string) => compareHref(items.map((i) => i.process.id).filter((x) => x !== pid));
  const families = method?.composite.families ?? {};
  const names = Object.fromEntries((method?.indicators ?? []).map((i) => [i.id, i.name]));

  return (
    <>
      <Breadcrumbs items={[{ label: "Exploración del riesgo", href: "/riesgo" }, { label: "Comparar expedientes" }]} />
      <PageTitle eyebrow="Índice de Riesgo en la Contratación · experimental" title="Comparar expedientes"
        lede="Indicadores, puntuaciones, cobertura de la evaluación y datos disponibles, lado a lado. Las filas marcadas con «difiere» cambian entre expedientes." />
      {ids.length < 2 ? (
        <div className="mt-8"><Callout kind="info" title="Selecciona al menos 2 expedientes">
          Marca «Comparar» en la tabla del <Link href="/riesgo">explorador</Link> o en la ficha de un expediente (hasta 6).
        </Callout></div>
      ) : error ? (
        error.status === 422 ? (
          <div className="mt-8"><Callout kind="info" title="Comparación no disponible">Indica entre 2 y 6 expedientes distintos, o el índice no está disponible con el estado de publicación actual.</Callout></div>
        ) : (
          <div className="mt-8"><ErrorBox message={error.message} /></div>
        )
      ) : d && (
        <>
          <CompareSync ids={items.map((i) => i.process.id)} />
          {d.preview && (
            <div className="mt-6 border-2 border-warn bg-warn-soft px-4 py-3 text-sm font-bold uppercase tracking-wide text-warn" role="status">Vista previa interna — no publicable</div>
          )}
          <aside className="mt-4 border-2 border-ink bg-white p-4 text-sm" role="note" aria-label="Aviso sobre la comparación">
            <p>{d.note}</p>
            <p className="mt-2 text-xs text-ink-soft">{d.disclaimer}</p>
          </aside>
          {d.missing.length > 0 && (
            <div className="mt-4"><Callout kind="info">{d.missing.length} identificador(es) no corresponden a expedientes publicados y se han omitido.</Callout></div>
          )}

          <div className="mt-4">
            <ExportLinks base="selection" label="Exportar la comparación" testid="export-compare"
              query={(() => { const q = new URLSearchParams({ origin: "comparacion" }); items.forEach((i) => q.append("id", i.process.id)); return q; })()} />
          </div>
          <section className="mt-8" aria-labelledby="coinciden">
            <h2 id="coinciden" className="text-xl">Señales en común</h2>
            <p className="mt-2 text-sm" data-testid="shared">
              {d.shared_activated.length > 0 ? (
                <>Los {items.length} expedientes comparten señal en <strong>{d.shared_activated.map((i) => `${i} (${names[i] ?? i})`).join(", ")}</strong>.</>
              ) : "Ninguna señal se da en todos los expedientes."}
              {" "}Señales presentes en alguno: <span className="font-mono">{d.any_activated.join(", ") || "ninguna"}</span>.
            </p>
            {!d.same_run && <p className="callout mt-2 text-sm">Los expedientes proceden de ejecuciones distintas del índice: no son directamente comparables.</p>}
          </section>

          <section className="mt-8" aria-labelledby="matriz">
            <h2 id="matriz" className="text-xl">Comparación</h2>
            <div className="mt-2"><ChipLegend /></div>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full min-w-[48rem] text-sm" data-testid="compare-table">
                <thead>
                  <tr className="border-b-2 border-ink align-bottom">
                    <th className="w-56 py-2 pr-3 text-left text-xs text-ink-soft">Expediente</th>
                    {items.map((it) => (
                      <th key={it.process.id} className="py-2 pr-3 text-left align-top font-normal" data-testid="compare-col">
                        <Link href={`${hrefProcess(it.process.id)}#riesgo`} className="font-semibold">{it.process.title ?? "(Sin objeto)"}</Link>
                        <span className="block text-xs text-ink-soft">
                          <span className="font-mono">{it.process.file_number ?? "sin nº"}</span> · {it.process.contracting_body_name ?? "—"} · <span className="num">{fmtDate(it.process.reference_date)}</span>
                        </span>
                        <span className="mt-1 flex gap-3 text-xs">
                          <Link href={`${hrefProcess(it.process.id)}#trazabilidad-irc`}>Trazabilidad</Link>
                          {items.length > 2 && <a href={without(it.process.id)} data-testid="compare-remove">Quitar</a>}
                        </span>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  <tr><th colSpan={items.length + 1} className="pt-4 pb-1 text-left eyebrow">Puntuación y cobertura</th></tr>
                  <Row label="IRC" testid="row-irc"
                    keys={items.map((it) => String(riskOf(it)?.score.irc ?? "nc"))}
                    cells={items.map((it) => {
                      const r = riskOf(it);
                      return r?.score.calculable && r.score.irc !== null ? (
                        <span className="num font-serif text-2xl font-semibold">{nf.format(r.score.irc)}{r.score.reliability === "baja" && <span className="text-ink-soft">*</span>}</span>
                      ) : <span className="text-ink-soft">no calculable</span>;
                    })} />
                  <Row label="Familias evaluables" sub="de 6; con menos de 3, fiabilidad baja"
                    keys={items.map((it) => String(riskOf(it)?.score.families_evaluable))}
                    cells={items.map((it) => <span className="num">{riskOf(it)?.score.families_evaluable ?? "—"}/6</span>)} />
                  <Row label="Calidad de los datos" keys={items.map((it) => String(riskOf(it)?.score.data_quality))}
                    cells={items.map((it) => <span className="num">{fmtPct(riskOf(it)?.score.data_quality ?? null)}</span>)} />
                  <Row label="Indicadores" sub="con señal · sin señal · no evaluables"
                    keys={items.map((it) => { const r = riskOf(it); return r ? `${r.activated.length}-${r.not_activated.length}-${r.not_evaluable.length}` : "-"; })}
                    cells={items.map((it) => { const r = riskOf(it); return r ? <span className="num">{r.activated.length} · {r.not_activated.length} · {r.not_evaluable.length}</span> : "—"; })} />

                  {Object.entries(families).map(([fam, inds]) => (
                    <FamilyRows key={fam} fam={fam} inds={inds} items={items} names={names} />
                  ))}

                  <tr><th colSpan={items.length + 1} className="pt-6 pb-1 text-left eyebrow">Datos del expediente</th></tr>
                  <Row label="Tipo de expediente" keys={items.map((it) => String(it.process.is_minor))}
                    cells={items.map((it) => (it.process.is_minor ? "Contrato menor" : "Licitación"))} />
                  <Row label="Tipo de contrato" keys={items.map((it) => it.process.contract_type ?? "")} cells={items.map((it) => it.process.contract_type ?? "—")} />
                  <Row label="Procedimiento" keys={items.map((it) => it.process.procedure ?? "")} cells={items.map((it) => it.process.procedure ?? "—")} />
                  <Row label="Órgano de contratación" keys={items.map((it) => it.process.contracting_body_id ?? "")} cells={items.map((it) => it.process.contracting_body_name ?? "—")} />
                  <Row label="Fuente" keys={items.map((it) => it.process.source)} cells={items.map((it) => it.process.source_label)} />

                  <tr><th colSpan={items.length + 1} className="pt-6 pb-1 text-left eyebrow">Datos disponibles para el análisis</th></tr>
                  {Object.entries(d.availability_labels).map(([k, lbl]) => (
                    <Row key={k} label={lbl} testid={`avail-${k}`}
                      keys={items.map((it) => String(it.availability[k as keyof typeof it.availability]))}
                      cells={items.map((it) => (it.availability[k as keyof typeof it.availability] ? <span>✓ consta</span> : <span className="text-ink-soft">— no consta</span>))} />
                  ))}
                  <Row label="Base de la fecha de referencia" keys={items.map((it) => it.availability.date_basis ?? "")}
                    cells={items.map((it) => it.availability.date_basis ?? "—")} />
                </tbody>
              </table>
            </div>
            <p className="mt-2 text-xs text-ink-soft">* Fiabilidad baja. Un indicador no evaluable no cuenta como cero. Ejecución y metodología: <span className="font-mono">{d.methodology_version}</span>; todas las reglas son experimentales.</p>
          </section>
        </>
      )}
    </>
  );
}

function FamilyRows({ fam, inds, items, names }: { fam: string; inds: string[]; items: RiskCompareItem[]; names: Record<string, string> }) {
  return (
    <>
      <tr><th colSpan={items.length + 1} className="pt-6 pb-1 text-left eyebrow">{FAMILY_LABELS[fam] ?? fam}</th></tr>
      <Row label={<span className="font-semibold">Puntuación de la familia</span>} sub="0–1; la señal más intensa de la familia"
        keys={items.map((it) => String(riskOf(it)?.breakdown?.families.find((f) => f.family === fam)?.score ?? "ne"))}
        cells={items.map((it) => {
          const f = riskOf(it)?.breakdown?.families.find((x) => x.family === fam);
          return !f || !f.evaluable ? <span className="text-ink-soft">no evaluable</span> : <span className="num">{nf.format(f.score ?? 0)}{f.points !== null && <span className="text-xs text-ink-soft"> · {nf.format(f.points)} pt</span>}</span>;
        })} />
      {inds.map((ind) => (
        <Row key={ind} testid={`row-${ind}`} label={<><span className="font-mono text-xs text-ink-soft">{ind}</span> {names[ind] ?? ""}</>}
          keys={items.map((it) => signalOf(riskOf(it), ind)?.status ?? "-")}
          cells={items.map((it) => {
            const s = signalOf(riskOf(it), ind);
            if (!s) return "—";
            return (
              <span className="block">
                <StatusChip status={s.status} />
                {s.intensity !== null && s.intensity !== undefined && <span className="num ml-1 text-xs">{nf.format(s.intensity)}</span>}
                {s.status === "no_evaluable" && <span className="mt-0.5 block text-xs text-ink-soft">{s.not_evaluable_kind_label ?? s.reason}</span>}
              </span>
            );
          })} />
      ))}
    </>
  );
}
