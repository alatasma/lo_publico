import Link from "@/components/RLink";
import { api, safe } from "@/lib/api";
import { PUBLISHER_TERMS_SHORT, fmtDate, fmtInt, fmtYear, hrefBody } from "@/lib/format";
import { findRegion, regionFrom } from "@/lib/regions";
import NoDataPanel from "@/components/NoDataPanel";
import { RegionHidden } from "@/components/RLink";
import { BarTable, ErrorBox, Section, Unavailable } from "@/components/ui";
import IndicatorStrip from "@/components/IndicatorStrip";
import MethodNote from "@/components/MethodNote";
import YearChart, { type YearSeries } from "@/components/YearChart";
import RiskHistogram from "@/components/RiskHistogram";

export const metadata = { title: "Observatorio de la contratación pública" };

export default async function Home({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const region = regionFrom(await searchParams);
  const regions = await safe(api.regions());
  const regionItem = findRegion(regions?.items, region);
  const scopeName = regionItem?.name ?? (region ? region : "España");
  const noData = !!regionItem && regionItem.status !== "publicado";
  if (noData) {
    return (
      <>
        <section className="max-w-3xl">
          <p className="eyebrow mb-3">Observatorio · {scopeName}</p>
          <h1>{scopeName}: sin datos publicados todavía.</h1>
          <p className="lede mt-4">
            LO PÚBLICO solo muestra contratación de fuentes autonómicas y municipales con publicación autorizada. Aquí está el estado de este territorio.
          </p>
        </section>
        <div className="mt-8 max-w-3xl"><NoDataPanel region={regionItem} what="el observatorio" /></div>
      </>
    );
  }
  const [overview, ts, procDist, typeDist, cpv, top, meth, risk, policy] = await Promise.all([
    safe(api.overview(region)),
    safe(api.timeseries({ split: "source", region })),
    safe(api.distribution({ dim: "procedure", region })),
    safe(api.distribution({ dim: "contract_type", region })),
    safe(api.cpv(12, region)),
    safe(api.topBodies(10, region)),
    safe(api.methodology()),
    safe(api.riskDistribution(region)),
    safe(api.policy()),
  ]);

  // Fuentes publicadas del ámbito: de la comunidad seleccionada o de todas las comunidades con datos.
  const pubRegions = regionItem ? [regionItem] : (regions?.items ?? []).filter((r) => r.status === "publicado");
  const pubSources = new Map<string, { label: string; license?: string | null }>();
  pubRegions.forEach((r) => r.published_sources.forEach((s) =>
    pubSources.set(s.id, { label: s.label, license: policy?.sources.find((x) => x.id === s.id)?.license ?? PUBLISHER_TERMS_SHORT })));
  const sourceNames = new Map([...pubSources.entries()].map(([id, v]) => [id, v.label]));
  const sourceLabel = (id: string) => sourceNames.get(id) ?? id;

  const isMinor = (k: string) => /menores/.test(k) || /menores/i.test(sourceLabel(k));
  const bySource = new Map<string, Record<number, number>>();
  ts?.rows.forEach((r) => {
    const k = String(r.key);
    bySource.set(k, { ...(bySource.get(k) ?? {}), [r.year]: r.n_processes });
  });
  const stacked: YearSeries[] = [...bySource.entries()]
    .sort((a, b) => (isMinor(a[0]) ? 1 : isMinor(b[0]) ? -1 : 0))
    .map(([k, data]) => ({ name: sourceLabel(k), data }));
  const onlyTenders: YearSeries[] = stacked.filter((s) => !s.name.includes("menores"));

  const acquired = (meth?.acquisition_history ?? [])
    .filter((a) => (pubSources.size ? pubSources.has(a.source) : meth?.data_layers.published.sources.includes(a.source)))
    .map((a) => a.last_request)
    .filter(Boolean)
    .sort()
    .pop();
  const period = overview?.indicators.find((i) => i.key === "processes")?.period;

  return (
    <>
      <section className="grid gap-8 lg:grid-cols-5">
        <div className="lg:col-span-3">
          <p className="eyebrow mb-3">Observatorio {region ? `· ${scopeName}` : "de la contratación pública"}</p>
          <h1>{region ? `${scopeName}: el dinero público, a la vista de todos.` : "El dinero público, a la vista de todos."}</h1>
          <p className="lede mt-4 max-w-prose">
            LO PÚBLICO reúne los contratos publicados por las administraciones {region ? `de ${scopeName}` : "autonómicas (y algunos ayuntamientos) con datos abiertos autorizados"}{" "}
            para que cualquier persona pueda saber qué se contrata, quién lo contrata y a quién se
            adjudica. Datos abiertos, con su fuente, sus límites y su fecha de actualización a la vista.
            {!region && <> Elige un ámbito en la cabecera o consulta el <Link href="/comunidades">estado por comunidades</Link>.</>}
          </p>
        </div>
        <form action="/contratos" method="get" role="search" className="self-end lg:col-span-2">
          <label htmlFor="home-q" className="eyebrow mb-2 block">Buscar un contrato</label>
          <div className="flex gap-2">
            <input id="home-q" name="q" type="search" className="field !py-3 !text-base" placeholder="Objeto, p. ej. «limpieza hospital»" autoComplete="off" />
            <RegionHidden />
            <button type="submit" className="btn !px-5">Buscar</button>
          </div>
          <p className="mt-2 text-xs text-ink-soft">
            Búsqueda por texto en el objeto del contrato. <Link href="/contratos">Búsqueda avanzada</Link>
          </p>
        </form>
      </section>

      <div className="mt-10"><MethodNote scopeName={scopeName} sources={[...pubSources.values()]} limitations={region ? undefined : meth?.limitations.slice(1, 4)} /></div>

      <Section id="indicadores" title="Indicadores" intro="Cada indicador cuenta una cosa distinta: no son intercambiables. Despliega «¿Qué significa?» para ver definición, denominador, fuente y limitaciones.">
        {overview ? (
          <>
            <IndicatorStrip indicators={overview.indicators} />
            <p className="mt-6 max-w-prose text-sm text-ink-soft"><strong>Sobre los importes:</strong> {overview.money_note}</p>
          </>
        ) : <ErrorBox />}
      </Section>

      <Section id="evolucion" title="Evolución anual de los procesos" intro={ts?.definition}>
        {ts ? (
          <div className="grid gap-10 lg:grid-cols-2">
            <div>
              <h3 className="mb-2 text-base">Procesos por año y fuente (apilado)</h3>
              <YearChart series={stacked} stacked label="Gráfico de barras apiladas: procesos por año y fuente" />
            </div>
            <div>
              <h3 className="mb-2 text-base">Solo licitaciones (sin contratos menores), a su propia escala</h3>
              <YearChart series={onlyTenders} label="Gráfico de barras: licitaciones por año, sin contratos menores" />
              <p className="mt-2 text-xs text-ink-soft">
                Los contratos menores son la gran mayoría de los procesos y ocultan visualmente a las licitaciones en el gráfico apilado; por eso se muestran aparte.
                Los años de las licitaciones corresponden a la fecha del primer anuncio cuando la fuente no informa de adjudicación.
              </p>
            </div>
          </div>
        ) : <ErrorBox />}
      </Section>

      <Section id="distribuciones" title="Cómo se reparten los procesos">
        <div className="grid gap-10 lg:grid-cols-2">
          <div>
            <h3 className="mb-1 text-base">Por tipo de contrato</h3>
            {typeDist ? (
              <>
                <BarTable rows={typeDist.rows} caption="Procesos por tipo de contrato" labelHeader="Tipo" />
                <p className="mt-2 text-xs text-ink-soft num">Base: {fmtInt(typeDist.denominator)} {typeDist.denominator_label}. Periodo {typeDist.period}.</p>
              </>
            ) : <ErrorBox />}
          </div>
          <div>
            <h3 className="mb-1 text-base">Por procedimiento</h3>
            {procDist ? (
              <>
                <BarTable rows={procDist.rows} caption="Procesos por procedimiento" labelHeader="Procedimiento" />
                <p className="mt-2 text-xs text-ink-soft num">Base: {fmtInt(procDist.denominator)} {procDist.denominator_label}. Periodo {procDist.period}.</p>
              </>
            ) : <ErrorBox />}
          </div>
        </div>
      </Section>

      {risk?.available && risk.bins && (risk.calculable ?? 0) > 0 && (
        <Section id="irc" title="Índice de Riesgo en la Contratación (IRC)"
          intro="Distribución de la intensidad de señales estadísticas por procedimiento. Un valor alto indica más señales observables que pueden justificar una revisión, no una irregularidad ni su probabilidad.">
          {risk.preview && (
            <p className="mb-4 border border-warn bg-warn-soft px-3 py-2 text-sm font-semibold">VISTA PREVIA INTERNA — no publicable. Metodología experimental pendiente de validación metodológica y jurídica.</p>
          )}
          <div className="grid gap-10 lg:grid-cols-5">
            <div className="lg:col-span-3">
              <RiskHistogram bins={risk.bins} />
              <p className="mt-4"><Link className="btn no-underline" href={`/riesgo${region ? `?region=${region}` : ""}`}>Explorar expedientes por señales de riesgo →</Link></p>
              <p className="mt-2 text-xs text-ink-soft num">
                Base: {fmtInt(risk.calculable ?? 0)} {risk.denominator_label}. Sin índice por información insuficiente: {fmtInt(risk.not_calculable ?? 0)} de {fmtInt(risk.processes ?? 0)} procesos
                (no se cuentan como cero). Metodología {risk.methodology_version}.
              </p>
            </div>
            <div className="lg:col-span-2">
              <table className="tbl">
                <caption className="sr-only">Procesos por tramo del IRC</caption>
                <thead><tr><th scope="col">Tramo</th><th scope="col" className="text-right">Procesos</th><th scope="col" className="text-right">De ellos, fiabilidad baja</th></tr></thead>
                <tbody>
                  {risk.bins.map((b) => (
                    <tr key={b.from}>
                      <td><Link href={`/riesgo?evaluability=calculable&irc_min=${b.from}&irc_max=${b.to === 100 ? 100 : b.to - 0.1}${region ? `&region=${region}` : ""}`}>{b.from}–{b.to === 100 ? "100" : b.to}</Link></td>
                      <td className="num text-right">{fmtInt(b.n)}</td>
                      <td className="num text-right">{fmtInt(b.n_low_reliability)}</td>
                    </tr>
                  ))}
                  <tr><td><Link href={`/contratos?irc_calculable=false${region ? `&region=${region}` : ""}`}>No calculable</Link></td><td className="num text-right">{fmtInt(risk.not_calculable ?? 0)}</td><td className="num text-right">—</td></tr>
                </tbody>
              </table>
              {risk.by_source && (
                <p className="mt-3 text-xs text-ink-soft num">
                  {risk.by_source.map((s) => `${s.source}: ${fmtInt(s.calculable)} de ${fmtInt(s.processes)} calculables, mediana ${s.p50 ?? "—"}, p90 ${s.p90 ?? "—"}`).join(" · ")}
                </p>
              )}
            </div>
          </div>
          <p className="mt-4 max-w-prose text-sm text-ink-soft">{risk.disclaimer} <Link href="/metodologia/riesgo">Metodología del índice</Link>.</p>
        </Section>
      )}

      {region && risk?.available && (risk.calculable ?? 0) === 0 && (
        <Section id="irc" title="Índice de Riesgo en la Contratación (IRC)">
          <Unavailable>no hay procesos con índice calculable en {scopeName}. El índice no se estima para territorios sin datos suficientes.</Unavailable>
        </Section>
      )}

      <Section id="organismos" title="Órganos de contratación con más procesos" intro="Ordenados por número de procesos, no por importe. Un órgano con más procesos no es necesariamente el que más gasta ni el que contrata peor.">
        {top ? (
          <div className="overflow-x-auto">
            <table className="tbl">
              <caption className="sr-only">Órganos de contratación por número de procesos</caption>
              <thead><tr><th scope="col">Órgano de contratación</th><th scope="col" className="text-right">Procesos</th><th scope="col" className="text-right">Años</th></tr></thead>
              <tbody>
                {top.items.map((b) => (
                  <tr key={b.id}>
                    <td><Link href={hrefBody(b.id)}>{b.name}</Link></td>
                    <td className="num text-right">{fmtInt(b.n_processes)}</td>
                    <td className="num whitespace-nowrap text-right text-ink-soft">{fmtYear(b.first_year)}–{fmtYear(b.last_year)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <ErrorBox />}
        <p className="mt-3 text-xs text-ink-soft">Los órganos se muestran tal como los identifica cada fuente; no se fusionan por parecido de nombre. <Link href="/organismos">Ver todos los organismos</Link></p>
      </Section>

      <Section id="cpv" title="Divisiones CPV más frecuentes" intro="El CPV (Vocabulario Común de Contratos Públicos) clasifica el objeto del contrato. Aquí solo se muestra el código de división (dos primeras cifras); consulta la lista oficial para su significado.">
        {cpv ? (
          <>
            <BarTable rows={cpv.rows.map((r) => ({ key: `División ${r.key}`, n: r.n }))} caption="Procesos por división CPV" labelHeader="División CPV" />
            <p className="mt-2 text-xs text-ink-soft num">Base: {fmtInt(cpv.denominator)} {cpv.denominator_label}. Los códigos se explican en el <a href="https://ec.europa.eu/growth/tools-databases/cpv/" rel="noopener noreferrer" target="_blank">listado oficial de CPV</a> (enlace externo, no se carga desde esta web).</p>
          </>
        ) : <Unavailable>no se pudo consultar la clasificación CPV.</Unavailable>}
      </Section>

      <Section id="calidad" title="Cobertura y calidad de los datos">
        <div className="grid gap-8 md:grid-cols-3">
          <div className="border-t border-rule pt-2"><p className="eyebrow">Periodo cubierto</p><p className="mt-1 font-serif text-2xl num">{period ?? "No disponible"}</p></div>
          <div className="border-t border-rule pt-2"><p className="eyebrow">Última adquisición de datos</p><p className="mt-1 font-serif text-2xl num">{acquired ? fmtDate(acquired) : "No disponible"}</p></div>
          <div className="border-t border-rule pt-2"><p className="eyebrow">Versión del modelo de datos</p><p className="mt-1 font-serif text-2xl">{meth?.model.release ?? "No disponible"}</p><p className="text-xs text-ink-soft">{meth?.model.release_status}</p></div>
        </div>
        {meth && (
          <ul className="mt-6 max-w-prose list-disc space-y-1.5 pl-5 text-sm">
            {meth.quality.slice(0, 5).map((q) => (
              <li key={q.key}><span className="num font-semibold">{fmtInt(q.value)}</span> {q.label.charAt(0).toLowerCase() + q.label.slice(1)}. <span className="text-ink-soft">{q.action}</span></li>
            ))}
          </ul>
        )}
        <p className="mt-4 text-sm"><Link href="/metodologia">Ver todos los controles de calidad y la metodología →</Link></p>
      </Section>
    </>
  );
}
