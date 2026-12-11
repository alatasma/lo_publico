import Link from "@/components/RLink";
import { redirect } from "next/navigation";
import { api, ApiError, safe } from "@/lib/api";
import {
  CONTRACT_TYPES, fmtDate, fmtEuro, fmtInt, hrefBody, hrefProcess, toQuery,
} from "@/lib/format";
import { findRegion, regionFrom, regionOfSources } from "@/lib/regions";
import NoDataPanel from "@/components/NoDataPanel";
import Breadcrumbs from "@/components/Breadcrumbs";
import FilterForm from "@/components/FilterForm";
import { Callout, ErrorBox, PageTitle, Pagination, Tag } from "@/components/ui";
import type { ProcessList } from "@/lib/types";

export const metadata = { title: "Buscar contratos" };

const FILTER_KEYS = [
  "q", "file_number", "body", "body_id", "supplier", "supplier_id", "year", "date_from", "date_to",
  "province", "contract_type", "procedure", "status", "is_minor", "source", "irc_min", "irc_max", "irc_calculable",
];
const PAGE_SIZE = 25;

type SP = Record<string, string | string[] | undefined>;

export default async function Contratos({ searchParams }: { searchParams: Promise<SP> }) {
  const raw = await searchParams;
  const get = (k: string) => {
    const v = raw[k];
    return (Array.isArray(v) ? v[0] : v)?.trim() ?? "";
  };
  const filters: Record<string, string> = {};
  for (const k of FILTER_KEYS) if (get(k)) filters[k] = get(k);
  const region = regionFrom(raw);
  const sort = get("sort");
  const page = Math.max(1, parseInt(get("page") || "1", 10) || 1);

  const regions = await safe(api.regions());
  const regionItem = findRegion(regions?.items, region);
  const scopeName = regionItem?.name ?? "España";
  if (regionItem && regionItem.status !== "publicado") {
    return (
      <>
        <Breadcrumbs items={[{ label: "Contratos" }]} />
        <PageTitle eyebrow="Búsqueda" title={`Contratos y licitaciones · ${scopeName}`} />
        <NoDataPanel region={regionItem} what="la búsqueda de contratos" />
      </>
    );
  }
  const sourceOpts = (regionItem ? [regionItem] : (regions?.items ?? []).filter((r) => r.status === "publicado"))
    .flatMap((r) => r.published_sources)
    .map((s) => ({ value: s.id, label: s.label }));

  const [provinces, procDist, statusDist, body, supplier, risk] = await Promise.all([
    safe(api.provinces({ region })),
    safe(api.distribution({ dim: "procedure", region })),
    safe(api.distribution({ dim: "status", region })),
    filters.body_id ? safe(api.body(filters.body_id)) : Promise.resolve(null),
    filters.supplier_id ? safe(api.supplier(filters.supplier_id)) : Promise.resolve(null),
    safe(api.riskDistribution(region)),
  ]);
  if (filters.supplier_id?.startsWith("sup:") && supplier?.supplier.id) {   // URL heredada con clave interna -> referencia opaca
    redirect(`/contratos${toQuery({ ...filters, supplier_id: supplier.supplier.id, region, sort, page: page > 1 ? page : undefined })}`);
  }
  const riskOn = !!risk?.available;
  const ircFilter = !!(filters.irc_min || filters.irc_max || filters.irc_calculable);

  let list: ProcessList | null = null;
  let error: string | null = null;
  try {
    list = await api.processes({ ...filters, region, sort: sort || undefined, page, page_size: PAGE_SIZE });
  } catch (e) {
    error = e instanceof ApiError && e.status === 422
      ? "Alguno de los filtros no es válido. Revisa las fechas y los valores introducidos."
      : e instanceof Error ? e.message : "Error desconocido.";
  }

  const qsBase = { ...filters, sort: sort || undefined };
  const hrefFor = (p: number) => `/contratos${toQuery({ ...qsBase, page: p > 1 ? p : undefined })}`;
  const csvHref = `/api/v1/processes/export.csv${toQuery({ ...filters, region })}`;
  const hasFilters = Object.keys(filters).length > 0;

  return (
    <>
      <Breadcrumbs items={[{ label: "Contratos" }]} />
      <PageTitle
        eyebrow="Búsqueda"
        title="Contratos y licitaciones"
        lede={`Procesos de contratación publicados con fuente abierta autorizada · ${scopeName}. Cada fila es un proceso (expediente); un proceso puede tener varios lotes y resultados.`}
      />

      <FilterForm
        values={{ ...filters, sort }}
        provinces={(provinces?.provinces ?? []).map((p) => ({ value: p.code, label: p.name }))}
        contractTypes={CONTRACT_TYPES.map((c) => ({ value: c, label: c }))}
        procedures={(procDist?.rows ?? []).map((r) => ({ value: r.key, label: r.key }))}
        statuses={(statusDist?.rows ?? []).map((r) => ({ value: r.key, label: r.key }))}
        sources={sourceOpts}
        riskAvailable={riskOn}
        bodyLabel={body?.body.name}
        supplierLabel={supplier?.supplier.name}
      />

      <div className="mt-6" aria-live="polite">
        {error && <ErrorBox message={error} />}

        {list && (
          <>
            <div className="flex flex-wrap items-end justify-between gap-3">
              <p className="num text-sm" role="status">
                <strong className="font-serif text-2xl">
                  {list.total_is_capped ? `Más de ${fmtInt(list.total - 1)}` : fmtInt(list.total)}
                </strong>{" "}
                {list.total === 1 ? "proceso encontrado" : "procesos encontrados"}
                {hasFilters ? " con estos filtros" : ""}
                {list.total_is_capped && <span className="text-ink-soft"> (el recuento exacto se limita a 200.000)</span>}
              </p>
              <a href={csvHref} className="btn-ghost no-underline" download>
                Descargar CSV (máx. 1.000 filas)
              </a>
            </div>

            {riskOn && ircFilter && (
              <div className="mt-4">
                <Callout title={risk?.preview ? "Filtro por Índice de Riesgo — vista previa interna, no publicable" : "Filtro por Índice de Riesgo"}>
                  El IRC mide la concentración de señales estadísticas observables; no determina ilegalidad, fraude ni corrupción y no es una probabilidad.
                  Los procesos sin índice calculable no se incluyen en los filtros por valor. <Link href="/metodologia/riesgo">Metodología</Link>.
                </Callout>
              </div>
            )}

            {list.match_mode === "aproximada" && (
              <div className="mt-4">
                <Callout title="Búsqueda aproximada">
                  No hay coincidencias exactas del texto buscado; se muestran resultados por
                  parecido. Revisa que correspondan a lo que buscas.
                </Callout>
              </div>
            )}

            {list.items.length === 0 ? (
              <div className="mt-8 border border-dashed border-ink-soft p-8 text-center">
                <p className="font-serif text-xl">No hay procesos con estos criterios</p>
                <p className="mt-2 text-sm text-ink-soft">
                  Prueba con menos filtros o con otras palabras. Recuerda que solo se publican las fuentes autonómicas y municipales autorizadas ({scopeName}):
                  los contratos de ayuntamientos o diputaciones (PLACSP) no están disponibles todavía.
                </p>
                <p className="mt-4"><Link href="/contratos" className="btn-ghost no-underline">Quitar todos los filtros</Link></p>
              </div>
            ) : (
              <div className="mt-4 overflow-x-auto">
                <table className="tbl min-w-[70rem]">
                  <caption className="sr-only">Resultados de la búsqueda de procesos de contratación</caption>
                  <thead>
                    <tr>
                      <th scope="col">Fecha</th>
                      <th scope="col">Expediente</th>
                      <th scope="col">Objeto</th>
                      {!region && <th scope="col">Comunidad</th>}
                      <th scope="col">Organismo</th>
                      <th scope="col">Tipo</th>
                      <th scope="col">Procedimiento</th>
                      <th scope="col">Adjudicatario(s)</th>
                      <th scope="col" className="text-right">Importe adjudicado sin IVA<span className="sr-only"> (solo si hay un único resultado)</span></th>
                      <th scope="col">Estado</th>
                      {riskOn && <th scope="col" className="text-right">IRC<span className="sr-only"> (índice de señales estadísticas, 0–100)</span></th>}
                    </tr>
                  </thead>
                  <tbody>
                    {list.items.map((it) => (
                      <tr key={it.id}>
                        <td className="num whitespace-nowrap" title={it.reference_date_basis ? `Fecha de referencia: ${it.reference_date_basis}` : undefined}>
                          {fmtDate(it.reference_date)}
                          {it.reference_date_basis && <span className="block text-[11px] text-ink-soft">{it.reference_date_basis}</span>}
                        </td>
                        <td className="max-w-[10rem] break-words font-mono text-xs">{it.file_number ?? "—"}</td>
                        <td className="min-w-[14rem] max-w-[22rem]">
                          <Link href={hrefProcess(it.id)} className="font-medium">{it.title ?? "(sin objeto)"}</Link>
                          {it.is_minor && <> <Tag>menor</Tag></>}
                        </td>
                        {!region && (
                          <td className="whitespace-nowrap text-xs">
                            {(() => {
                              const code = it.region_code ?? regionOfSources(regions?.items, [it.source])?.code;
                              const r = findRegion(regions?.items, code ?? undefined);
                              return r ? <Link href={`/?region=${r.code}`}>{r.name}</Link> : <span className="text-ink-soft">—</span>;
                            })()}
                          </td>
                        )}
                        <td className="max-w-[14rem]">
                          {it.contracting_body_id ? <Link href={hrefBody(it.contracting_body_id)}>{it.contracting_body_name}</Link> : it.contracting_body_name ?? "—"}
                        </td>
                        <td>{it.contract_type ?? "—"}</td>
                        <td>{it.procedure ?? "—"}</td>
                        <td className="max-w-[14rem]">
                          {it.suppliers_links && it.suppliers_links.length ? (
                            it.suppliers_links.map((s, i) => s.id && !s.is_natural_person ? (
                              <Link key={i} href={`/contratos${toQuery({ supplier_id: s.id })}`} className="block"
                                    title="Ver todos los procesos adjudicados a esta empresa">{s.name ?? "Adjudicatario sin nombre publicado"}</Link>
                            ) : <span key={i} className="block text-ink-soft">{s.is_natural_person ? "Persona física (no se publica)" : s.name ?? "—"}</span>)
                          ) : it.suppliers_preview && it.suppliers_preview.length ? (
                            it.suppliers_preview.map((s, i) => <span key={i} className="block">{s}</span>)
                          ) : <span className="text-ink-soft">sin adjudicatario</span>}
                        </td>
                        <td className="num whitespace-nowrap text-right">
                          {it.award_amount_single === null ? <span className="text-ink-soft" title="Sin importe o varios resultados: no se muestra un importe único">—</span> : fmtEuro(it.award_amount_single)}
                        </td>
                        <td>{it.status ?? "—"}</td>
                        {riskOn && (
                          <td className="num whitespace-nowrap text-right">
                            {it.irc_calculable && it.irc != null ? (
                              <span title={it.irc_reliability === "baja" ? "Fiabilidad baja: pocas familias de señales evaluables" : "Fiabilidad media"}>
                                {it.irc.toLocaleString("es-ES")}{it.irc_reliability === "baja" && <span className="text-ink-soft">*</span>}
                              </span>
                            ) : <span className="text-ink-soft" title="Índice no calculable: información insuficiente">n/c</span>}
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <Pagination page={list.page} pageSize={list.page_size} total={list.total} hrefFor={hrefFor} />

            <div className="mt-8 space-y-2 text-xs text-ink-soft">
              <p><strong>Importe adjudicado sin IVA:</strong> solo se muestra cuando el proceso tiene un único resultado con importe publicable. Al ordenar por importe, los procesos sin importe individual fiable aparecen al final (no se tratan como cero). En procesos con varios lotes o acuerdos marco el importe puede repetirse, por eso no se muestra ni se suma. Los importes no equivalen a gasto ejecutado.</p>
              <p><strong>Fecha:</strong> es la fecha de referencia del proceso; la base (adjudicación, formalización o primer anuncio) se indica bajo cada fecha.</p>
              <p>{list.coverage_note}</p>
              <p>Exportar a CSV incluye solo los campos autorizados para publicación y como máximo 1.000 filas.</p>
              {riskOn && <p><strong>IRC:</strong> intensidad de señales estadísticas (0–100), no una medida de irregularidad. «n/c» = no calculable por información insuficiente; «*» = fiabilidad baja (pocas familias de señales evaluables).{risk?.preview ? " Vista previa interna, no publicable." : ""}</p>}
            </div>
          </>
        )}
      </div>
    </>
  );
}
