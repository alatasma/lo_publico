import Link from "@/components/RLink";
import { notFound } from "next/navigation";
import { api, ApiError, can, getMe, safe } from "@/lib/api";
import NoIrcAccess from "@/components/NoIrcAccess";
import { fmtDate, fmtInt, hrefBody, hrefProcess } from "@/lib/format";
import Breadcrumbs from "@/components/Breadcrumbs";
import CleanGetForm from "@/components/CleanGetForm";
import { ExportLinks } from "@/components/ExportLinks";
import { FAMILY_LABELS } from "@/components/RiskPanel";
import { ChipLegend, IndicatorChip } from "@/components/RiskChips";
import { Bar, Coverage } from "@/components/RiskBits";
import { CompareToggle, CompareTray } from "@/components/CompareSelection";
import { Callout, ErrorBox } from "@/components/ui";
import type { RiskBodyAnalysis, RiskExploreList, RiskIndicatorDef } from "@/lib/types";

export const metadata = { title: "Análisis por órgano" };

type SP = Record<string, string | string[] | undefined>;
const PAGE_SIZE = 25;
const nf1 = (v: number | null | undefined) => (v === null || v === undefined ? "—" : v.toLocaleString("es-ES", { maximumFractionDigits: 1 }));
const pct = (n: number | null | undefined, d = 1) => (n === null || n === undefined ? "—" : `${(100 * n).toLocaleString("es-ES", { maximumFractionDigits: d })} %`);
const share = (n: number, d: number) => (d > 0 ? pct(n / d) : "—");
const TRAMOS: Record<string, [number, number]> = { "0": [0, 0], "0-25": [0.1, 25], "25-50": [25, 49.9], "50-75": [50, 74.9], "75-100": [75, 100] };
const SORTS: Record<string, string> = { irc_cobertura: "IRC con cobertura suficiente primero", irc_desc: "IRC puro", senales_desc: "Más señales", fecha_desc: "Más recientes" };

function one(raw: SP, k: string) {
  const v = raw[k];
  return ((Array.isArray(v) ? v[0] : v) ?? "").trim();
}

function Kpi({ label, value, sub, testid }: { label: string; value: string; sub?: React.ReactNode; testid?: string }) {
  return (
    <div className="border-t-2 border-ink pt-2" data-testid={testid}>
      <p className="eyebrow">{label}</p>
      <p className="num font-serif text-3xl font-semibold">{value}</p>
      {sub && <p className="text-xs text-ink-soft">{sub}</p>}
    </div>
  );
}

export default async function OrganoRiesgo({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<SP> }) {
  if (!can(await getMe(), "irc")) return <NoIrcAccess what="el análisis de señales de riesgo" />;
  const id = decodeURIComponent((await params).id);
  const raw = await searchParams;
  const yr = (k: string) => (/^\d{4}$/.test(one(raw, k)) ? one(raw, k) : "");
  const f = { year_from: yr("year_from"), year_to: yr("year_to"), year: one(raw, "year"), indicator: one(raw, "indicator"), tramo: one(raw, "tramo"),
              sort: one(raw, "sort"), ya: one(raw, "ya"), yb: one(raw, "yb"), page: Math.max(1, parseInt(one(raw, "page") || "1", 10) || 1) };
  if (f.year_from && f.year_to && Number(f.year_from) > Number(f.year_to)) [f.year_from, f.year_to] = [f.year_to, f.year_from];
  const base = `/riesgo/organismo/${encodeURIComponent(id)}`;
  const href = (over: Partial<Record<keyof typeof f, string | number>>, anchor = "") => {
    const sp = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...f, page: "", ...over })) if (v !== "" && v !== undefined && !(k === "page" && Number(v) <= 1)) sp.set(k, String(v));
    const q = sp.toString();
    return `${base}${q ? `?${q}` : ""}${anchor}`;
  };

  let d: RiskBodyAnalysis;
  let all: RiskBodyAnalysis;   // sin periodo: solo para ofrecer los años disponibles en los selectores (en caché en la API)
  try {
    [all, d] = await Promise.all([api.riskBodyAnalysis(id), f.year_from || f.year_to ? api.riskBodyAnalysis(id, f.year_from, f.year_to) : Promise.resolve(null)])
      .then(([a, p]) => [a, p ?? a]);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    if (e instanceof ApiError && (e.status === 422 || e.status === 403)) {
      return <div className="mt-8"><Callout kind="info" title="Análisis no disponible">El Índice de Riesgo no está disponible con el estado de publicación actual.</Callout></div>;
    }
    return <ErrorBox message={e instanceof Error ? e.message : undefined} />;
  }

  const qs = new URLSearchParams({ body_id: id, page_size: String(PAGE_SIZE), sort: f.sort || "irc_cobertura", page: String(f.page) });
  if (f.year) qs.set("year", f.year);
  if (f.year_from) qs.set("year_from", f.year_from);
  if (f.year_to) qs.set("year_to", f.year_to);
  if (f.indicator) qs.append("indicator", f.indicator);
  if (f.tramo && TRAMOS[f.tramo]) {
    qs.set("irc_min", String(TRAMOS[f.tramo][0])); qs.set("irc_max", String(TRAMOS[f.tramo][1]));
  }
  const [list, method] = await Promise.all([safe<RiskExploreList>(api.riskExplore(qs)), safe(api.riskMethodology())]);
  const defs: Record<string, RiskIndicatorDef> = Object.fromEntries((method?.indicators ?? []).map((i) => [i.id, i]));
  const allYears = all.by_year.filter((y) => y.year !== null).map((y) => y.year as number);
  const years = d.by_year.filter((y) => y.year !== null).map((y) => y.year as number);
  const periodText = f.year_from || f.year_to
    ? `${f.year_from || allYears[0] || "—"}–${f.year_to || allYears[allYears.length - 1] || "—"}`
    : `todos los años (${allYears[0] ?? "—"}–${allYears[allYears.length - 1] ?? "—"})`;
  const exportQs = new URLSearchParams();
  if (f.year_from) exportQs.set("year_from", f.year_from);
  if (f.year_to) exportQs.set("year_to", f.year_to);
  const solid = d.by_year.filter((y) => y.year !== null && y.processes >= 20).map((y) => y.year as number);
  const ya = Number(f.ya) || solid[solid.length - 2] || years[0];
  const yb = Number(f.yb) || solid[solid.length - 1] || years[years.length - 1];
  const yA = d.by_year.find((y) => y.year === ya);
  const yB = d.by_year.find((y) => y.year === yb);
  const maxYear = Math.max(...d.by_year.map((y) => y.processes), 1);
  const maxBin = Math.max(...d.bins.map((b) => b.n), 1);
  const contrib = Object.fromEntries(d.contributions.map((c) => [c.id, c]));
  const impl = d.indicators.filter((i) => defs[i.id]?.status !== "no_implementado");
  const topContrib = [...d.contributions].sort((a, b) => b.points - a.points)[0];
  const topMissing = [...impl].sort((a, b) => (b.missing_data_rate ?? 0) - (a.missing_data_rate ?? 0))[0];

  return (
    <article>
      <Breadcrumbs items={[{ label: "Exploración del riesgo", href: "/riesgo" }, { label: "Análisis por órgano" }]} />
      <p className="eyebrow mb-2">Índice de Riesgo en la Contratación · experimental · análisis por órgano</p>
      <h1 className="max-w-4xl" data-testid="body-name">{d.body.name}</h1>
      <p className="mt-2 text-sm text-ink-soft">
        {d.body.source_labels.join(" · ")} · <Link href={hrefBody(id)}>Ficha del organismo</Link> · <a href={`/riesgo?body_id=${encodeURIComponent(id)}`}>Ver en el explorador</a>
      </p>
      {d.preview && (
        <div className="mt-6 border-2 border-warn bg-warn-soft px-4 py-3 text-sm font-bold uppercase tracking-wide text-warn" role="status">Vista previa interna — no publicable</div>
      )}
      <aside className="mt-4 border-2 border-ink bg-white p-4 text-sm" role="note" aria-label="Cómo leer este análisis" data-testid="body-notes">
        <p><strong>No es una clasificación de órganos.</strong> {d.notes.no_ranking}</p>
        <p className="mt-1"><strong>Volumen no es riesgo.</strong> {d.notes.volume}</p>
        <p className="mt-2 text-xs text-ink-soft">{d.disclaimer} Todas las reglas son experimentales · metodología <span className="font-mono">{d.methodology_version}</span>.</p>
      </aside>

      <section className="mt-6 border border-ink bg-white p-4" aria-labelledby="periodo" data-testid="period-selector">
        <h2 id="periodo" className="eyebrow">Periodo analizado: <span className="num normal-case tracking-normal" data-testid="period-text">{periodText}</span></h2>
        <CleanGetForm action={base} className="mt-2 flex flex-wrap items-end gap-3 text-sm" data-testid="period-select-form">
          <label><span className="eyebrow block">Desde</span>
            <select name="year_from" defaultValue={f.year_from} className="mt-1 border border-ink bg-white px-2 py-1.5"><option value="">Primer año</option>{allYears.map((y) => <option key={y} value={y}>{y}</option>)}</select></label>
          <label><span className="eyebrow block">Hasta</span>
            <select name="year_to" defaultValue={f.year_to} className="mt-1 border border-ink bg-white px-2 py-1.5"><option value="">Último año</option>{allYears.map((y) => <option key={y} value={y}>{y}</option>)}</select></label>
          <button type="submit" className="btn">Aplicar periodo</button>
          {(f.year_from || f.year_to) && <a href={base}>Todos los años</a>}
        </CleanGetForm>
        <p className="mt-2 text-xs text-ink-soft">Todas las cifras, gráficos y tablas de esta página, y las exportaciones, usan este periodo (año de la fecha de referencia).</p>
        <div className="mt-3 border-t border-rule pt-3" data-testid="export-body">
          <ExportLinks base={`body/${encodeURIComponent(id)}`} query={exportQs} formats={["pdf", "xlsx", "csv"]} label={`Exportar el análisis (${periodText})`}
            note="Tabla de expedientes hasta 1.000 (el PDF muestra 200). Sin datos de proveedores. Cada exportación queda registrada." />
        </div>
      </section>

      {/* 1. Ficha analítica */}
      <section className="mt-10" aria-labelledby="resumen">
        <h2 id="resumen" className="text-xl">Resumen</h2>
        <div className="mt-4 grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6" data-testid="body-kpis">
          <Kpi testid="kpi-expedientes" label="Expedientes" value={fmtInt(d.processes)} sub={<>Volumen registrado; no indica riesgo</>} />
          <Kpi testid="kpi-senales" label="Señales" value={fmtInt(d.signals)} sub={<>indicadores con señal, sumados en todos los expedientes</>} />
          <Kpi testid="kpi-con-senal" label="Expedientes con señal" value={fmtInt(d.with_signal)} sub={<>{share(d.with_signal, d.processes)} · sin señal: <span className="num">{fmtInt(d.without_signal)}</span> · con varias: <span className="num">{fmtInt(d.with_multiple_signals)}</span></>} />
          <Kpi testid="kpi-evaluables" label="Indicadores evaluables" value={pct(d.evaluable_indicator_share)} sub={<>de todos los pares expediente × indicador · cobertura suficiente: <span className="num">{fmtInt(d.coverage_ok)}</span></>} />
          <Kpi testid="kpi-irc" label="IRC media · mediana" value={`${nf1(d.irc_mean)} · ${nf1(d.irc_p50)}`} sub={<>solo calculables · percentil 90: <span className="num">{nf1(d.irc_p90)}</span></>} />
          <Kpi testid="kpi-no-calculable" label="IRC no calculable" value={fmtInt(d.not_calculable)} sub={<>{share(d.not_calculable, d.processes)} · menos de 2 familias evaluables</>} />
        </div>

        <div className="mt-8 grid gap-10 lg:grid-cols-2">
          <div>
            <h3 className="text-base">Distribución del IRC</h3>
            <ul className="mt-3 space-y-1.5" data-testid="body-bins">
              {d.bins.map((b) => (
                <li key={b.from} className="grid grid-cols-[5.5rem_1fr_5rem] items-center gap-3 text-sm">
                  <a href={href({ tramo: b.from === 0 ? "0-25" : b.from < 25 ? "0-25" : b.from < 50 ? "25-50" : b.from < 75 ? "50-75" : "75-100", page: "" }, "#expedientes")} className="num">{b.from}–{b.to}</a>
                  <Bar n={b.n} max={maxBin} label={`IRC ${b.from}–${b.to}: ${b.n}`} />
                  <span className="num text-right">{fmtInt(b.n)}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="text-base">Cobertura de la evaluación</h3>
            <p className="text-xs text-ink-soft">Familias evaluables por expediente (de 6; R005 y R007 no están implementados).</p>
            <ul className="mt-3 space-y-1.5">
              {d.by_families_evaluable.map((b) => (
                <li key={b.families} className="grid grid-cols-[9rem_1fr_5rem] items-center gap-3 text-sm">
                  <span>{b.families} familias{b.families < 2 ? " · sin índice" : b.families < 3 ? " · baja" : ""}</span>
                  <Bar n={b.n} max={Math.max(...d.by_families_evaluable.map((x) => x.n), 1)} label={`${b.families} familias: ${b.n}`} />
                  <span className="num text-right">{fmtInt(b.n)}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Evolución anual */}
      <section className="mt-12" aria-labelledby="evolucion">
        <h2 id="evolucion" className="text-xl">Evolución anual</h2>
        <p className="max-w-prose text-xs text-ink-soft">{d.notes.years} Volumen = número de expedientes (los importes no se suman).</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[46rem] text-sm" data-testid="body-years">
            <thead>
              <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                <th className="py-1.5 pr-3 font-semibold">Año</th>
                <th className="py-1.5 pr-3 font-semibold">Expedientes (volumen)</th>
                <th className="py-1.5 pr-3 text-right font-semibold">Con señal</th>
                <th className="py-1.5 pr-3 text-right font-semibold">Señales</th>
                <th className="py-1.5 pr-3 text-right font-semibold">IRC media · mediana</th>
                <th className="py-1.5 text-right font-semibold">No calculables</th>
              </tr>
            </thead>
            <tbody>
              {d.by_year.map((y) => (
                <tr key={y.year ?? "nd"} className="border-b border-rule">
                  <td className="py-1.5 pr-3">{y.year ? <a href={href({ year: y.year, page: "" }, "#expedientes")}>{y.year}</a> : "sin fecha"}</td>
                  <td className="py-1.5 pr-3"><div className="grid grid-cols-[1fr_4.5rem] items-center gap-2"><Bar n={y.processes} max={maxYear} label={`${y.year}: ${y.processes}`} /><span className="num text-right">{fmtInt(y.processes)}</span></div></td>
                  <td className="num py-1.5 pr-3 text-right">{fmtInt(y.with_signal)} <span className="text-xs text-ink-soft">({share(y.with_signal, y.processes)})</span></td>
                  <td className="num py-1.5 pr-3 text-right">{fmtInt(y.signals)}</td>
                  <td className="num py-1.5 pr-3 text-right">{nf1(y.irc_mean)} · {nf1(y.irc_p50)}</td>
                  <td className="num py-1.5 text-right">{fmtInt(y.processes - y.calculable)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* 2. Indicadores */}
      <section className="mt-12" aria-labelledby="indicadores">
        <h2 id="indicadores" className="text-xl">Indicadores</h2>
        <p className="mt-1 max-w-prose text-sm" data-testid="body-highlights">
          {topContrib && topContrib.points > 0 && <>Más contribuye a las puntuaciones: <strong>{topContrib.id} · {defs[topContrib.id]?.name}</strong> ({pct(topContrib.share_of_points)} de los puntos). </>}
          {topMissing && topMissing.not_evaluable_data > 0 && <>Más datos ausentes: <strong>{topMissing.id} · {defs[topMissing.id]?.name}</strong> ({pct(topMissing.missing_data_rate)} de los expedientes).</>}
        </p>
        <p className="mt-1 max-w-prose text-xs text-ink-soft">{d.notes.contribution}</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[60rem] text-sm" data-testid="body-indicators">
            <thead>
              <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                <th className="py-1.5 pr-3 font-semibold">Indicador</th>
                <th className="py-1.5 pr-3 text-right font-semibold">▲ Con señal</th>
                <th className="py-1.5 pr-3 text-right font-semibold">Frecuencia (sobre evaluados)</th>
                <th className="py-1.5 pr-3 text-right font-semibold">– Faltan datos</th>
                <th className="py-1.5 pr-3 text-right font-semibold">– No aplica</th>
                <th className="py-1.5 pr-3 text-right font-semibold">Determina su familia</th>
                <th className="py-1.5 text-right font-semibold">Contribución al IRC</th>
              </tr>
            </thead>
            <tbody>
              {d.indicators.map((i) => {
                const c = contrib[i.id];
                const notImpl = defs[i.id]?.status === "no_implementado";
                return (
                  <tr key={i.id} className="border-b border-rule" data-testid={`ind-${i.id}`}>
                    <td className="py-1.5 pr-3"><span className="font-mono text-xs text-ink-soft">{i.id}</span> {defs[i.id]?.name}
                      <span className="block text-xs text-ink-soft">{FAMILY_LABELS[defs[i.id]?.family ?? ""] ?? ""}{notImpl ? " · no implementado" : " · regla experimental"}</span></td>
                    <td className="num py-1.5 pr-3 text-right">{i.activated > 0 ? <a href={href({ indicator: i.id, page: "" }, "#expedientes")}>{fmtInt(i.activated)}</a> : fmtInt(i.activated)}</td>
                    <td className="num py-1.5 pr-3 text-right">{notImpl ? "—" : pct(i.activation_rate)} <span className="block text-xs text-ink-soft">{notImpl ? "" : `${fmtInt(i.evaluated)} evaluados`}</span></td>
                    <td className="num py-1.5 pr-3 text-right">{fmtInt(i.not_evaluable_data)} <span className="block text-xs text-ink-soft">{pct(i.missing_data_rate)}</span></td>
                    <td className="num py-1.5 pr-3 text-right">{fmtInt(i.not_applicable)}</td>
                    <td className="num py-1.5 pr-3 text-right">{fmtInt(c?.n_determines_family ?? 0)}</td>
                    <td className="num py-1.5 text-right">{nf1(c?.points ?? 0)} pt <span className="block text-xs text-ink-soft">{pct(c?.share_of_points ?? null)}</span></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-12" aria-labelledby="tipos">
        <h2 id="tipos" className="text-xl">Señales por tipo de expediente</h2>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[46rem] text-sm" data-testid="body-types">
            <thead>
              <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                <th className="py-1.5 pr-3 font-semibold">Tipo</th>
                <th className="py-1.5 pr-3 text-right font-semibold">Expedientes</th>
                <th className="py-1.5 pr-3 text-right font-semibold">Con señal</th>
                <th className="py-1.5 pr-3 text-right font-semibold">IRC medio</th>
                <th className="py-1.5 font-semibold">Señales por indicador</th>
              </tr>
            </thead>
            <tbody>
              {d.by_type.map((t, k) => (
                <tr key={k} className="border-b border-rule align-top">
                  <td className="py-1.5 pr-3">{t.is_minor ? "Contrato menor" : t.is_minor === false ? "Licitación" : "Sin clasificar"} · {t.contract_type ?? "tipo no informado"}</td>
                  <td className="num py-1.5 pr-3 text-right">{fmtInt(t.processes)}</td>
                  <td className="num py-1.5 pr-3 text-right">{fmtInt(t.with_signal)} <span className="text-xs text-ink-soft">({share(t.with_signal, t.processes)})</span></td>
                  <td className="num py-1.5 pr-3 text-right">{nf1(t.irc_mean)}</td>
                  <td className="py-1.5"><span className="flex flex-wrap gap-1">{Object.entries(t.activations).sort((a, b) => b[1] - a[1]).map(([i, n]) => (
                    <span key={i} className="inline-flex items-center gap-1"><IndicatorChip id={i} status="activada" title={defs[i]?.name} /><span className="num text-xs">{fmtInt(n)}</span></span>
                  ))}{Object.keys(t.activations).length === 0 && <span className="text-xs text-ink-soft">sin señales</span>}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {yA && yB && years.length >= 2 && (
        <section className="mt-12" aria-labelledby="periodos">
          <h2 id="periodos" className="text-xl">Comparación entre periodos</h2>
          <CleanGetForm action={base} className="mt-2 flex flex-wrap items-end gap-3 text-sm" data-testid="period-form">
            {(["year_from", "year_to", "year", "indicator", "tramo", "sort"] as const).map((k) => f[k] ? <input key={k} type="hidden" name={k} value={f[k]} /> : null)}
            <label><span className="eyebrow block">Periodo A</span>
              <select name="ya" defaultValue={String(ya)} className="mt-1 border border-ink bg-white px-2 py-1.5">{years.map((y) => <option key={y} value={y}>{y}</option>)}</select></label>
            <label><span className="eyebrow block">Periodo B</span>
              <select name="yb" defaultValue={String(yb)} className="mt-1 border border-ink bg-white px-2 py-1.5">{years.map((y) => <option key={y} value={y}>{y}</option>)}</select></label>
            <button className="btn" type="submit">Comparar</button>
          </CleanGetForm>
          <p className="mt-2 text-xs text-ink-soft">Frecuencia de cada señal sobre los expedientes en que el indicador pudo evaluarse; se omiten los indicadores que no se pudieron evaluar en ninguno de los dos años. Con pocos expedientes, las diferencias pueden deberse al azar.</p>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[40rem] text-sm" data-testid="body-periods">
              <thead>
                <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                  <th className="py-1.5 pr-3 font-semibold">Indicador</th>
                  <th className="py-1.5 pr-3 text-right font-semibold">{ya}</th>
                  <th className="py-1.5 pr-3 text-right font-semibold">{yb}</th>
                  <th className="py-1.5 text-right font-semibold">Diferencia</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-rule"><td className="py-1.5 pr-3">Expedientes</td><td className="num py-1.5 pr-3 text-right">{fmtInt(yA.processes)}</td><td className="num py-1.5 pr-3 text-right">{fmtInt(yB.processes)}</td><td className="py-1.5 text-right text-xs text-ink-soft">volumen, no riesgo</td></tr>
                <tr className="border-b border-rule"><td className="py-1.5 pr-3">IRC media</td><td className="num py-1.5 pr-3 text-right">{nf1(yA.irc_mean)}</td><td className="num py-1.5 pr-3 text-right">{nf1(yB.irc_mean)}</td>
                  <td className="num py-1.5 text-right">{yA.irc_mean !== null && yB.irc_mean !== null ? `${yB.irc_mean - yA.irc_mean >= 0 ? "+" : ""}${nf1(yB.irc_mean - yA.irc_mean)}` : "—"}</td></tr>
                {yA.indicators.filter((i) => defs[i.id]?.status !== "no_implementado" &&
                  (i.evaluated > 0 || (yB.indicators.find((x) => x.id === i.id)?.evaluated ?? 0) > 0)).map((ia) => {
                  const ib = yB.indicators.find((x) => x.id === ia.id)!;
                  const diff = ia.activation_rate !== null && ib.activation_rate !== null ? ib.activation_rate - ia.activation_rate : null;
                  return (
                    <tr key={ia.id} className="border-b border-rule">
                      <td className="py-1.5 pr-3"><span className="font-mono text-xs text-ink-soft">{ia.id}</span> {defs[ia.id]?.name}</td>
                      <td className="num py-1.5 pr-3 text-right">{pct(ia.activation_rate)} <span className="block text-xs text-ink-soft">{fmtInt(ia.activated)}/{fmtInt(ia.evaluated)}</span></td>
                      <td className="num py-1.5 pr-3 text-right">{pct(ib.activation_rate)} <span className="block text-xs text-ink-soft">{fmtInt(ib.activated)}/{fmtInt(ib.evaluated)}</span></td>
                      <td className="num py-1.5 text-right">{diff === null ? "—" : `${diff >= 0 ? "+" : ""}${(100 * diff).toLocaleString("es-ES", { maximumFractionDigits: 1 })} p.p.`}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* 3. Expedientes del órgano */}
      <section className="mt-12" aria-labelledby="expedientes" id="expedientes">
        <h2 className="text-xl" id="expedientes-h">Expedientes del órgano <span className="num text-ink-soft">({fmtInt(list?.total ?? 0)})</span></h2>
        <CleanGetForm action={`${base}#expedientes`} className="mt-3 flex flex-wrap items-end gap-3 text-sm" data-testid="body-filter-form">
          {f.year_from && <input type="hidden" name="year_from" value={f.year_from} />}
          {f.year_to && <input type="hidden" name="year_to" value={f.year_to} />}
          {f.ya && <input type="hidden" name="ya" value={f.ya} />}
          {f.yb && <input type="hidden" name="yb" value={f.yb} />}
          <label><span className="eyebrow block">Año</span>
            <select name="year" defaultValue={f.year} className="mt-1 border border-ink bg-white px-2 py-1.5"><option value="">Todos</option>{years.map((y) => <option key={y} value={y}>{y}</option>)}</select></label>
          <label><span className="eyebrow block">Indicador con señal</span>
            <select name="indicator" defaultValue={f.indicator} className="mt-1 border border-ink bg-white px-2 py-1.5"><option value="">Cualquiera</option>
              {(method?.indicators ?? []).filter((i) => i.status === "implementado").map((i) => <option key={i.id} value={i.id}>{i.id} · {i.name}</option>)}</select></label>
          <label><span className="eyebrow block">Tramo de IRC</span>
            <select name="tramo" defaultValue={f.tramo} className="mt-1 border border-ink bg-white px-2 py-1.5"><option value="">Todos</option>
              <option value="0">0</option><option value="0-25">más de 0 y hasta 25</option><option value="25-50">25–50</option><option value="50-75">50–75</option><option value="75-100">75–100</option></select></label>
          <label><span className="eyebrow block">Orden</span>
            <select name="sort" defaultValue={f.sort || "irc_cobertura"} className="mt-1 border border-ink bg-white px-2 py-1.5">{Object.entries(SORTS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
          <button className="btn" type="submit">Filtrar</button>
          {(f.year || f.indicator || f.tramo) && <a href={href({ year: "", indicator: "", tramo: "", page: "" }, "#expedientes")}>Quitar filtros</a>}
        </CleanGetForm>
        <div className="mt-3"><ChipLegend /></div>
        {!list || list.items.length === 0 ? (
          <p className="mt-4 text-sm">Ningún expediente cumple los filtros.</p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[52rem] text-sm" data-testid="body-results">
              <thead>
                <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                  <th className="py-1.5 pr-2"><span className="sr-only">Comparar</span></th>
                  <th className="py-1.5 pr-3 text-right font-semibold">IRC</th>
                  <th className="py-1.5 pr-3 font-semibold">Indicadores</th>
                  <th className="py-1.5 pr-3 font-semibold">Expediente</th>
                  <th className="py-1.5 font-semibold">Detalle</th>
                </tr>
              </thead>
              <tbody>
                {list.items.map((it) => {
                  const ph = hrefProcess(it.id);
                  return (
                    <tr key={it.id} className="border-b border-rule align-top" data-testid="body-row" data-id={it.id}>
                      <td className="py-2 pr-2"><CompareToggle id={it.id} /></td>
                      <td className="py-2 pr-3 text-right">
                        {it.calculable && it.irc !== null ? <span className="num font-serif text-xl font-semibold">{nf1(it.irc)}{it.reliability === "baja" && <span className="text-ink-soft">*</span>}</span> : <span className="text-xs text-ink-soft">no calculable</span>}
                        <Coverage n={it.families_evaluable} ok={!!it.coverage_ok} calculable={it.calculable} />
                      </td>
                      <td className="py-2 pr-3"><div className="flex max-w-[16rem] flex-wrap gap-1">
                        {it.activated.map((i) => <IndicatorChip key={i} id={i} status="activada" title={defs[i]?.name} href={`${ph}#senal-${i}`} />)}
                        {it.not_evaluable_data.map((i) => <IndicatorChip key={i} id={i} status="no_evaluable" title={defs[i]?.name} href={`${ph}#senal-${i}`} />)}
                      </div></td>
                      <td className="py-2 pr-3"><Link href={`${ph}#riesgo`} className="font-semibold">{it.title ?? "(Sin objeto)"}</Link>
                        <span className="block text-xs text-ink-soft"><span className="font-mono">{it.file_number ?? "sin nº"}</span> · {it.is_minor ? "Contrato menor" : "Licitación"} · <span className="num">{fmtDate(it.reference_date)}</span></span></td>
                      <td className="py-2 text-xs"><Link href={`${ph}#riesgo`} className="block">Desglose</Link><Link href={`${ph}#trazabilidad-irc`} className="block">Trazabilidad</Link></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        {list && list.total > PAGE_SIZE && (
          <nav aria-label="Paginación" className="mt-4 flex items-center justify-between text-sm">
            <span className="num text-ink-soft">Página {fmtInt(f.page)} de {fmtInt(Math.ceil(Math.min(list.total, 10_000) / PAGE_SIZE))}</span>
            <span className="flex gap-2">
              {f.page > 1 && <a className="btn-ghost no-underline" href={href({ page: f.page - 1 }, "#expedientes")}>← Anterior</a>}
              {f.page * PAGE_SIZE < Math.min(list.total, 10_000) && <a className="btn-ghost no-underline" href={href({ page: f.page + 1 }, "#expedientes")}>Siguiente →</a>}
            </span>
          </nav>
        )}
      </section>
      <CompareTray />
      <div className="h-16" aria-hidden="true" />
    </article>
  );
}
