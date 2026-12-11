import Link from "@/components/RLink";
import { api, ApiError, can, getMe, safe } from "@/lib/api";
import NoIrcAccess from "@/components/NoIrcAccess";
import { fmtDate, fmtInt, hrefProcess } from "@/lib/format";
import { findRegion, regionFrom } from "@/lib/regions";
import Breadcrumbs from "@/components/Breadcrumbs";
import CleanGetForm from "@/components/CleanGetForm";
import { Bar, Coverage } from "@/components/RiskBits";
import { ExportLinks } from "@/components/ExportLinks";
import { CompareToggle, CompareTray } from "@/components/CompareSelection";
import { redirect } from "next/navigation";
import { FAMILY_LABELS } from "@/components/RiskPanel";
import { ChipLegend, IndicatorChip } from "@/components/RiskChips";
import { Callout, ErrorBox, PageTitle } from "@/components/ui";
import type { RiskExploreList, RiskExploreStats, RiskIndicatorDef } from "@/lib/types";

export const metadata = { title: "Exploración del riesgo" };

/** Enlace de filtro dentro de /riesgo: navegación completa (como el formulario). La navegación cliente de Next.js entre dos
 *  estados de esta misma ruta no llegaba a completarse en producción (detectado en las pruebas de interfaz, 2026-12-10).
 *  Los href ya incluyen la región. */
function F({ href: to, children, ...rest }: { href: string; children: React.ReactNode; className?: string; title?: string }) {
  return <a href={to} {...rest}>{children}</a>;
}

type SP = Record<string, string | string[] | undefined>;
const SINGLE = ["not_evaluable", "min_signals", "evaluability", "irc_min", "irc_max", "body_id", "body", "is_minor", "sort"] as const;
const PAGE_SIZE = 25;
const DEFAULT_SORT = "irc_cobertura";
const SORT_LABELS: Record<string, string> = {
  irc_cobertura: "IRC con cobertura suficiente primero",
  irc_desc: "IRC puro, de mayor a menor",
  senales_desc: "Más señales primero",
  irc_asc: "IRC de menor a mayor",
  fecha_desc: "Más recientes",
};

interface State {
  indicators: string[];
  single: Partial<Record<(typeof SINGLE)[number], string>>;
  region?: string;
  page: number;
}

function parse(raw: SP): State {
  const one = (k: string) => {
    const v = raw[k];
    return ((Array.isArray(v) ? v[0] : v) ?? "").trim();
  };
  const ind = raw.indicator;
  const indicators = [...new Set((Array.isArray(ind) ? ind : ind ? [ind] : []).map((x) => x.trim().toUpperCase()).filter((x) => /^R\d{3}$/.test(x)))].sort();
  const single: State["single"] = {};
  for (const k of SINGLE) if (one(k)) single[k] = one(k);
  return { indicators, single, region: regionFrom(raw), page: Math.max(1, parseInt(one("page") || "1", 10) || 1) };
}

function qs(st: State, over: { indicators?: string[]; single?: State["single"]; page?: number; keepSort?: boolean } = {}): URLSearchParams {
  const sp = new URLSearchParams();
  for (const i of over.indicators ?? st.indicators) sp.append("indicator", i);
  const single = { ...st.single, ...(over.single ?? {}) };
  for (const [k, v] of Object.entries(single)) if (v !== undefined && v !== "") sp.set(k, v);
  if (st.region) sp.set("region", st.region);
  if (over.page && over.page > 1) sp.set("page", String(over.page));
  return sp;
}

function href(st: State, over: Parameters<typeof qs>[1] = {}): string {
  const s = qs(st, over).toString();
  return `/riesgo${s ? `?${s}` : ""}`;
}

const pct = (n: number, d: number) => (d > 0 ? `${((100 * n) / d).toLocaleString("es-ES", { maximumFractionDigits: 1 })} %` : "—");

function Summary({ s, st, names }: { s: RiskExploreStats; st: State; names: Record<string, RiskIndicatorDef> }) {
  const maxBin = Math.max(...s.bins.map((b) => b.n), 1);
  const maxSig = Math.max(...s.by_signal_count.map((b) => b.n), 1);
  const multi = s.by_signal_count.filter((b) => b.min >= 2).reduce((a, b) => a + b.n, 0);
  return (
    <section aria-labelledby="resumen" className="mt-10">
      <h2 id="resumen" className="text-xl">Resumen de los expedientes filtrados</h2>
      <div className="mt-4 grid gap-6 sm:grid-cols-2 lg:grid-cols-5" data-testid="kpis">
        <div className="border-t-2 border-ink pt-2">
          <p className="eyebrow">Expedientes</p>
          <p className="num font-serif text-3xl font-semibold" data-testid="kpi-processes">{fmtInt(s.processes)}</p>
          <p className="text-xs text-ink-soft"><span className="num">{fmtInt(s.calculable)}</span> con índice calculable · <span className="num">{fmtInt(s.not_calculable)}</span> no calculables</p>
        </div>
        <div className="border-t-2 border-ink pt-2">
          <p className="eyebrow">IRC (calculables)</p>
          <p className="num font-serif text-3xl font-semibold">{s.irc_p50 === null ? "—" : s.irc_p50.toLocaleString("es-ES")}</p>
          <p className="text-xs text-ink-soft">mediana · percentil 90: <span className="num">{s.irc_p90?.toLocaleString("es-ES") ?? "—"}</span> · media: <span className="num">{s.irc_mean?.toLocaleString("es-ES") ?? "—"}</span></p>
        </div>
        <div className="border-t-2 border-ink pt-2">
          <p className="eyebrow">Con cobertura suficiente</p>
          <p className="num font-serif text-3xl font-semibold" data-testid="kpi-coverage">{fmtInt(s.coverage_ok ?? null)}</p>
          <p className="text-xs text-ink-soft">{s.coverage_ok === undefined ? "—" : pct(s.coverage_ok, s.processes)} · ≥ 3 de 6 familias evaluables y datos suficientes</p>
        </div>
        <div className="border-t-2 border-ink pt-2">
          <p className="eyebrow">Con al menos una señal</p>
          <p className="num font-serif text-3xl font-semibold">{fmtInt(s.processes - (s.by_signal_count[0]?.n ?? 0))}</p>
          <p className="text-xs text-ink-soft">{pct(s.processes - (s.by_signal_count[0]?.n ?? 0), s.processes)} de los expedientes</p>
        </div>
        <div className="border-t-2 border-ink pt-2">
          <p className="eyebrow">Con varias señales</p>
          <p className="num font-serif text-3xl font-semibold" data-testid="kpi-multi">{fmtInt(multi)}</p>
          <p className="text-xs text-ink-soft">
            {pct(multi, s.processes)} · <F href={href(st, { single: { min_signals: "2" } })}>ver solo estos →</F>
          </p>
        </div>
      </div>

      <div className="mt-8 grid gap-10 lg:grid-cols-2">
        <div>
          <h3 className="text-base">Distribución del IRC</h3>
          <p className="text-xs text-ink-soft">Pulsa un tramo para filtrar. Solo expedientes con índice calculable.</p>
          <ul className="mt-3 space-y-1.5">
            {s.bins.map((b) => (
              <li key={b.from} className="grid grid-cols-[5.5rem_1fr_5rem] items-center gap-3 text-sm">
                <F href={href(st, { single: { irc_min: String(b.from), irc_max: String(b.to === 100 ? 100 : b.to - 0.1), evaluability: "calculable" } })} className="num">
                  {b.from}–{b.to === 100 ? 100 : b.to}
                </F>
                <Bar n={b.n} max={maxBin} label={`IRC ${b.from}–${b.to}: ${b.n} expedientes`} />
                <span className="num text-right">{fmtInt(b.n)}</span>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-base">Número de señales por expediente</h3>
          <p className="text-xs text-ink-soft">Varias señales en un mismo expediente pueden orientar la revisión; ninguna prueba una irregularidad.</p>
          <ul className="mt-3 space-y-1.5">
            {s.by_signal_count.map((b) => (
              <li key={b.label} className="grid grid-cols-[5.5rem_1fr_5rem] items-center gap-3 text-sm">
                {b.min > 0 ? <F href={href(st, { single: { min_signals: String(b.min) } })}>{b.min >= 3 ? "3 o más" : b.label}</F> : <span>{b.label}</span>}
                <Bar n={b.n} max={maxSig} label={`${b.label}: ${b.n} expedientes`} />
                <span className="num text-right">{fmtInt(b.n)}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-10 max-w-3xl" data-testid="coverage-dist">
        <h3 className="text-base">Cobertura de la evaluación</h3>
        <p className="text-xs text-ink-soft">
          Familias de indicadores que pudieron evaluarse en cada expediente (de 6). Con menos de 2 el índice no se calcula; con menos de 3 su fiabilidad es baja.
          R005 y R007 no están implementados, así que como máximo se evalúan 4 familias.
        </p>
        <ul className="mt-3 space-y-1.5">
          {(s.by_families_evaluable ?? []).map((b) => (
            <li key={b.families} className="grid grid-cols-[9rem_1fr_5rem] items-center gap-3 text-sm">
              <span>{b.families} {b.families === 1 ? "familia" : "familias"}{b.families < 2 ? " · sin índice" : b.families < 3 ? " · baja" : ""}</span>
              <Bar n={b.n} max={Math.max(...(s.by_families_evaluable ?? []).map((x) => x.n), 1)} label={`${b.families} familias evaluables: ${b.n} expedientes`} />
              <span className="num text-right">{fmtInt(b.n)}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-10">
        <h3 className="text-base">Indicadores en los expedientes filtrados</h3>
        <p className="text-xs text-ink-soft">El porcentaje de señal se calcula sobre los expedientes en que el indicador pudo evaluarse. Pulsa una cifra para filtrar.</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[44rem] text-sm" data-testid="indicator-table">
            <thead>
              <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                <th className="py-1.5 pr-3 font-semibold">Indicador</th>
                <th className="py-1.5 pr-3 text-right font-semibold">▲ Señal</th>
                <th className="py-1.5 pr-3 text-right font-semibold">○ Sin señal</th>
                <th className="py-1.5 pr-3 text-right font-semibold">– Faltan datos</th>
                <th className="py-1.5 text-right font-semibold">– No aplica / no implementado</th>
              </tr>
            </thead>
            <tbody>
              {s.indicators.map((i) => {
                const def = names[i.id];
                const notImpl = def?.status === "no_implementado";
                const noAct = Math.max(0, i.evaluated - i.activated);
                const active = st.indicators.includes(i.id);
                return (
                  <tr key={i.id} className="border-b border-rule">
                    <td className="py-1.5 pr-3">
                      <span className="font-mono text-xs text-ink-soft">{i.id}</span> {def?.name}
                      <span className="block text-xs text-ink-soft">{FAMILY_LABELS[def?.family ?? ""] ?? def?.family}{notImpl ? " · no implementado" : " · regla experimental"}</span>
                    </td>
                    <td className="num py-1.5 pr-3 text-right">
                      {i.activated > 0 && !active ? (
                        <F href={href(st, { indicators: [...st.indicators, i.id] })} title={`Filtrar expedientes con señal ${i.id}`}>{fmtInt(i.activated)}</F>
                      ) : fmtInt(i.activated)}
                      <span className="block text-xs text-ink-soft">{notImpl ? "—" : pct(i.activated, i.evaluated)}</span>
                    </td>
                    <td className="num py-1.5 pr-3 text-right">{notImpl ? "—" : fmtInt(noAct)}</td>
                    <td className="num py-1.5 pr-3 text-right">
                      {i.not_evaluable_data > 0 && st.single.not_evaluable !== i.id ? (
                        <F href={href(st, { single: { not_evaluable: i.id } })} title={`Filtrar expedientes en que ${i.id} no se pudo evaluar por falta de datos`}>{fmtInt(i.not_evaluable_data)}</F>
                      ) : fmtInt(i.not_evaluable_data)}
                    </td>
                    <td className="num py-1.5 text-right">{fmtInt(notImpl ? s.processes : i.not_applicable)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {s.top_bodies.length > 0 && !st.single.body_id && (
        <div className="mt-10">
          <h3 className="text-base">Órganos con más expedientes con señales</h3>
          <p className="max-w-prose text-xs text-ink-soft">{s.note}</p>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[36rem] text-sm" data-testid="top-bodies">
              <thead>
                <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                  <th className="py-1.5 pr-3 font-semibold">Órgano de contratación</th>
                  <th className="py-1.5 pr-3 text-right font-semibold">Expedientes</th>
                  <th className="py-1.5 pr-3 text-right font-semibold">Con señal</th>
                  <th className="py-1.5 text-right font-semibold">Con varias señales</th>
                </tr>
              </thead>
              <tbody>
                {s.top_bodies.map((b) => (
                  <tr key={b.id} className="border-b border-rule">
                    <td className="py-1.5 pr-3"><Link href={`/riesgo/organismo/${encodeURIComponent(b.id)}`}>{b.name ?? "Órgano sin nombre"}</Link>
                      <F href={href(st, { single: { body_id: b.id, body: "" } })} className="ml-2 text-xs">filtrar aquí</F></td>
                    <td className="num py-1.5 pr-3 text-right">{fmtInt(b.processes)}</td>
                    <td className="num py-1.5 pr-3 text-right">{fmtInt(b.with_signal)} <span className="text-xs text-ink-soft">({pct(b.with_signal, b.processes)})</span></td>
                    <td className="num py-1.5 text-right">{fmtInt(b.with_multiple)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}

function Pager({ page, total, hrefFor }: { page: number; total: number; hrefFor: (p: number) => string }) {
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  if (pages <= 1) return null;
  return (
    <nav aria-label="Paginación" className="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm">
      <span className="num text-ink-soft">Página {fmtInt(page)} de {fmtInt(pages)}</span>
      <div className="flex gap-2">
        {page > 1 && <F className="btn-ghost no-underline" href={hrefFor(page - 1)}>← Anterior</F>}
        {page < pages && <F className="btn-ghost no-underline" href={hrefFor(page + 1)}>Siguiente →</F>}
      </div>
    </nav>
  );
}

function Results({ list, st, names }: { list: RiskExploreList; st: State; names: Record<string, RiskIndicatorDef> }) {
  const sort = st.single.sort ?? DEFAULT_SORT;
  return (
    <section aria-labelledby="expedientes" className="mt-12">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h2 id="expedientes" className="text-xl">Expedientes <span className="num text-ink-soft">({fmtInt(list.total)})</span></h2>
        <nav aria-label="Ordenar" className="flex flex-wrap gap-x-3 gap-y-1 text-sm">
          <span className="text-ink-soft">Ordenar:</span>
          {Object.entries(SORT_LABELS).map(([k, l]) => (
            k === sort ? <strong key={k} aria-current="true">{l}</strong> : <F key={k} href={href(st, { single: { sort: k } })}>{l}</F>
          ))}
        </nav>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <ChipLegend />
        <ExportLinks base="search" query={(() => { const q = qs(st); q.set("sort", sort); return q; })()} label="Exportar estos resultados"
          note={list.total > 1000 ? `Se exportan los primeros 1.000 de ${fmtInt(list.total)} (límite de la política)` : undefined} testid="export-search" />
      </div>
      {list.items.length === 0 ? (
        <p className="mt-6 text-sm">Ningún expediente cumple los filtros. <F href="/riesgo">Quitar todos los filtros</F></p>
      ) : (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[56rem] text-sm" data-testid="results">
            <thead>
              <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
                <th className="py-1.5 pr-2 font-semibold"><span className="sr-only">Seleccionar para comparar</span></th>
                <th className="py-1.5 pr-3 text-right font-semibold">IRC</th>
                <th className="py-1.5 pr-3 font-semibold">Indicadores</th>
                <th className="py-1.5 pr-3 font-semibold">Expediente</th>
                <th className="py-1.5 pr-3 font-semibold">Órgano de contratación</th>
                <th className="py-1.5 font-semibold">Detalle</th>
              </tr>
            </thead>
            <tbody>
              {list.items.map((it) => {
                const ph = hrefProcess(it.id);
                return (
                  <tr key={it.id} className="border-b border-rule align-top" data-testid="result-row" data-id={it.id}>
                    <td className="py-2 pr-2"><CompareToggle id={it.id} /></td>
                    <td className="py-2 pr-3 text-right">
                      {it.calculable && it.irc !== null ? (
                        <span className="num font-serif text-xl font-semibold" title={it.reliability === "baja" ? "Fiabilidad baja: pocas familias evaluables o datos incompletos" : "Fiabilidad media"}>
                          {it.irc.toLocaleString("es-ES")}{it.reliability === "baja" && <span className="text-ink-soft">*</span>}
                        </span>
                      ) : <span className="text-xs text-ink-soft">no calculable</span>}
                      <Coverage n={it.families_evaluable} ok={!!it.coverage_ok} calculable={it.calculable} />
                    </td>
                    <td className="py-2 pr-3">
                      <div className="flex max-w-[16rem] flex-wrap gap-1">
                        {it.activated.map((i) => <IndicatorChip key={i} id={i} status="activada" title={names[i]?.name} href={`${ph}#senal-${i}`} />)}
                        {it.not_evaluable_data.map((i) => <IndicatorChip key={i} id={i} status="no_evaluable" title={`${names[i]?.name ?? ""}: faltan datos`} href={`${ph}#senal-${i}`} />)}
                      </div>
                      <p className="mt-1 text-[0.7rem] text-ink-soft">
                        <span className="num">{it.n_activated}</span> con señal · <span className="num">{it.n_not_activated}</span> sin señal · <span className="num">{it.n_not_evaluable}</span> no evaluables
                      </p>
                    </td>
                    <td className="py-2 pr-3">
                      <Link href={`${ph}#riesgo`} className="font-semibold">{it.title ?? "(Sin objeto)"}</Link>
                      <span className="block text-xs text-ink-soft">
                        <span className="font-mono">{it.file_number ?? "sin nº de expediente"}</span> · {it.is_minor ? "Contrato menor" : "Licitación"} · {it.source_label} · <span className="num">{fmtDate(it.reference_date)}</span>
                      </span>
                    </td>
                    <td className="py-2 pr-3">
                      {it.contracting_body_name ?? "—"}
                      {it.contracting_body_id && st.single.body_id !== it.contracting_body_id && (
                        <F href={href(st, { single: { body_id: it.contracting_body_id, body: "" } })} className="block text-xs">Solo este órgano</F>
                      )}
                      {it.contracting_body_id && (
                        <Link href={`/riesgo/organismo/${encodeURIComponent(it.contracting_body_id)}`} className="block text-xs">Análisis del órgano</Link>
                      )}
                    </td>
                    <td className="py-2 text-xs">
                      <Link href={`${ph}#riesgo`} className="block">Desglose y explicación</Link>
                      <Link href={`${ph}#trazabilidad-irc`} className="block">Trazabilidad</Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <p className="mt-2 text-xs text-ink-soft">* Fiabilidad baja: menos de 3 familias evaluables o datos incompletos. Los chips grises (–) son indicadores no evaluables por falta de datos.</p>
      <Pager page={st.page} total={Math.min(list.total, 10_000)} hrefFor={(p) => href(st, { page: p })} />
    </section>
  );
}

function FilterPanel({ st, inds, bodyName }: { st: State; inds: RiskIndicatorDef[]; bodyName: string | null }) {
  const v = st.single;
  const impl = inds.filter((i) => i.status === "implementado");
  const chips: { label: string; to: string }[] = [];
  for (const i of st.indicators) chips.push({ label: `Señal ${i}`, to: href(st, { indicators: st.indicators.filter((x) => x !== i) }) });
  if (v.body_id) chips.push({ label: `Órgano: ${bodyName ?? v.body_id}`, to: href(st, { single: { body_id: "" } }) });
  if (v.body) chips.push({ label: `Órgano contiene «${v.body}»`, to: href(st, { single: { body: "" } }) });
  if (v.min_signals) chips.push({ label: `≥ ${v.min_signals} señales`, to: href(st, { single: { min_signals: "" } }) });
  if (v.evaluability) chips.push({ label: v.evaluability === "calculable" ? "Índice calculable" : "Índice no calculable", to: href(st, { single: { evaluability: "" } }) });
  if (v.not_evaluable) chips.push({ label: `${v.not_evaluable} no evaluable por falta de datos`, to: href(st, { single: { not_evaluable: "" } }) });
  if (v.irc_min || v.irc_max) chips.push({ label: `IRC ${v.irc_min ?? 0}–${v.irc_max ?? 100}`, to: href(st, { single: { irc_min: "", irc_max: "" } }) });
  if (v.is_minor) chips.push({ label: v.is_minor === "true" ? "Solo contratos menores" : "Sin contratos menores", to: href(st, { single: { is_minor: "" } }) });

  return (
    <section aria-labelledby="filtros" className="mt-8 border border-ink bg-white p-4">
      <h2 id="filtros" className="sr-only">Filtros</h2>
      <CleanGetForm action="/riesgo" className="grid gap-4 md:grid-cols-2 lg:grid-cols-4" data-testid="filter-form">
        {st.region && <input type="hidden" name="region" value={st.region} />}
        {v.body_id && <input type="hidden" name="body_id" value={v.body_id} />}
        {v.sort && <input type="hidden" name="sort" value={v.sort} />}
        <label className="text-sm">
          <span className="eyebrow block">Órgano de contratación</span>
          <input name="body" defaultValue={v.body ?? ""} placeholder="Nombre o parte del nombre" className="mt-1 w-full border border-ink px-2 py-1.5" />
        </label>
        <label className="text-sm">
          <span className="eyebrow block">Número de señales</span>
          <select name="min_signals" defaultValue={v.min_signals ?? ""} className="mt-1 w-full border border-ink bg-white px-2 py-1.5">
            <option value="">Cualquiera</option>
            <option value="1">Al menos 1</option>
            <option value="2">Al menos 2 (varias señales)</option>
            <option value="3">Al menos 3</option>
            <option value="4">Al menos 4</option>
          </select>
        </label>
        <label className="text-sm">
          <span className="eyebrow block">Evaluabilidad del índice</span>
          <select name="evaluability" defaultValue={v.evaluability ?? ""} className="mt-1 w-full border border-ink bg-white px-2 py-1.5">
            <option value="">Todos</option>
            <option value="calculable">Índice calculable</option>
            <option value="no_calculable">Índice no calculable (pocas familias evaluables)</option>
          </select>
        </label>
        <label className="text-sm">
          <span className="eyebrow block">Indicador no evaluable por falta de datos</span>
          <select name="not_evaluable" defaultValue={v.not_evaluable ?? ""} className="mt-1 w-full border border-ink bg-white px-2 py-1.5">
            <option value="">Cualquiera</option>
            {impl.map((i) => <option key={i.id} value={i.id}>{i.id} · {i.name}</option>)}
          </select>
        </label>
        <fieldset className="text-sm md:col-span-2">
          <legend className="eyebrow">Indicadores con señal (deben estar todos)</legend>
          <div className="mt-1 grid grid-cols-1 gap-x-4 gap-y-0.5 sm:grid-cols-2">
            {impl.map((i) => (
              <label key={i.id} className="flex items-center gap-2">
                <input type="checkbox" name="indicator" value={i.id} defaultChecked={st.indicators.includes(i.id)} />
                <span><span className="font-mono text-xs">{i.id}</span> {i.name}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <label><span className="eyebrow block">IRC mínimo</span>
            <input type="number" name="irc_min" min={0} max={100} step="0.1" defaultValue={v.irc_min ?? ""} className="mt-1 w-full border border-ink px-2 py-1.5" /></label>
          <label><span className="eyebrow block">IRC máximo</span>
            <input type="number" name="irc_max" min={0} max={100} step="0.1" defaultValue={v.irc_max ?? ""} className="mt-1 w-full border border-ink px-2 py-1.5" /></label>
        </div>
        <label className="text-sm">
          <span className="eyebrow block">Tipo de expediente</span>
          <select name="is_minor" defaultValue={v.is_minor ?? ""} className="mt-1 w-full border border-ink bg-white px-2 py-1.5">
            <option value="">Todos</option>
            <option value="true">Solo contratos menores</option>
            <option value="false">Sin contratos menores</option>
          </select>
        </label>
        <div className="flex items-end gap-3 lg:col-span-4">
          <button type="submit" className="btn">Aplicar filtros</button>
          <F href={st.region ? `/riesgo?region=${st.region}` : "/riesgo"} className="text-sm">Quitar todos</F>
        </div>
      </CleanGetForm>
      {chips.length > 0 && (
        <ul className="mt-4 flex flex-wrap gap-2 border-t border-rule pt-3 text-sm" aria-label="Filtros aplicados" data-testid="active-filters">
          {chips.map((c) => (
            <li key={c.label}><F href={c.to} className="inline-flex items-center gap-1 border border-ink px-2 py-0.5 no-underline" title="Quitar este filtro">{c.label} <span aria-hidden="true">✕</span><span className="sr-only">(quitar)</span></F></li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default async function RiesgoPage({ searchParams }: { searchParams: Promise<SP> }) {
  if (!can(await getMe(), "irc")) return <NoIrcAccess what="el análisis de señales de riesgo" />;
  const raw = await searchParams;
  const st = parse(raw);
  // URL con parámetros vacíos (p. ej. formulario enviado sin JavaScript): se redirige a la URL limpia equivalente
  if (Object.values(raw).some((v) => (Array.isArray(v) ? v.some((x) => !x.trim()) : v !== undefined && !v.trim()))) {
    redirect(href(st, { page: st.page }));
  }
  const q = qs(st);
  const listQs = qs(st, { page: st.page });
  listQs.set("page_size", String(PAGE_SIZE));
  const [regions, method, body] = await Promise.all([
    safe(api.regions()), safe(api.riskMethodology()), st.single.body_id ? safe(api.body(st.single.body_id)) : Promise.resolve(null),
  ]);
  const scope = findRegion(regions?.items, st.region)?.name ?? "España";
  let list: RiskExploreList | null = null;
  let stats: RiskExploreStats | null = null;
  let error: ApiError | null = null;
  try {
    [list, stats] = await Promise.all([api.riskExplore(listQs), api.riskExploreStats(q)]);
  } catch (e) {
    error = e instanceof ApiError ? e : new ApiError(0, "Error desconocido");
  }
  const inds = method?.indicators ?? [];
  const names = Object.fromEntries(inds.map((i) => [i.id, i]));
  const bodyName = body?.body.name ?? null;

  return (
    <>
      <Breadcrumbs items={[{ label: "Exploración del riesgo" }]} />
      <PageTitle
        eyebrow="Índice de Riesgo en la Contratación · experimental"
        title={`Exploración de señales de riesgo · ${scope}`}
        lede="Empieza por la visión general, filtra para localizar dónde se concentran las señales y abre cada expediente para ver el desglose, la explicación de cada indicador y la trazabilidad del cálculo."
      />
      {(list?.preview || stats?.preview) && (
        <div className="mt-6 border-2 border-warn bg-warn-soft px-4 py-3 text-sm font-bold uppercase tracking-wide text-warn" role="status">
          Vista previa interna — no publicable
        </div>
      )}
      <aside className="mt-4 border-2 border-ink bg-white p-4 text-sm" role="note" aria-label="Aviso sobre el índice">
        <p>{list?.disclaimer ?? stats?.disclaimer ?? "El IRC señala patrones estadísticos que pueden justificar una revisión. No determina ninguna irregularidad."}</p>
        <p className="mt-2 text-xs text-ink-soft">
          Todas las reglas son experimentales · metodología <span className="font-mono">{list?.methodology_version ?? method?.methodology_version}</span> · <Link href="/metodologia/riesgo">Metodología completa</Link>
        </p>
      </aside>

      {error ? (
        error.status === 422 ? (
          <div className="mt-8"><Callout kind="info" title="Exploración no disponible">El Índice de Riesgo no está disponible con el estado de publicación actual, o algún filtro no es válido.</Callout></div>
        ) : error.status === 403 ? (
          <div className="mt-8"><Callout kind="info" title="Exploración no disponible">La vista previa interna del índice no está disponible con publicación externa.</Callout></div>
        ) : (
          <div className="mt-8"><ErrorBox message={error.message} /></div>
        )
      ) : (
        <>
          <FilterPanel st={st} inds={inds} bodyName={bodyName} />
          {stats && <Summary s={stats} st={st} names={names} />}
          {list && <Results list={list} st={st} names={names} />}
        </>
      )}
      <CompareTray />
      <div className="h-16" aria-hidden="true" />
    </>
  );
}
