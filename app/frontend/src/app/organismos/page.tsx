import Link from "@/components/RLink";
import { api, ApiError, safe } from "@/lib/api";
import { fmtInt, fmtYear, hrefBody, sourceLabel, toQuery } from "@/lib/format";
import { findRegion, regionFrom, regionOfSources } from "@/lib/regions";
import NoDataPanel from "@/components/NoDataPanel";
import Breadcrumbs from "@/components/Breadcrumbs";
import SearchBar from "@/components/SearchBar";
import { Callout, ErrorBox, PageTitle, Pagination } from "@/components/ui";
import type { BodyList } from "@/lib/types";

export const metadata = { title: "Organismos contratantes" };
const PAGE_SIZE = 30;

export default async function Organismos({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const sp = (await searchParams) as Record<string, string | undefined>;
  const region = regionFrom(sp);
  const regions = await safe(api.regions());
  const regionItem = findRegion(regions?.items, region);
  const q = sp.q?.trim() ?? "";
  const page = Math.max(1, parseInt(sp.page ?? "1", 10) || 1);
  if (regionItem && regionItem.status !== "publicado") {
    return (
      <>
        <Breadcrumbs items={[{ label: "Organismos" }]} />
        <PageTitle eyebrow="Quién contrata" title={`Órganos de contratación · ${regionItem.name}`} />
        <NoDataPanel region={regionItem} what="el listado de organismos" />
      </>
    );
  }
  let list: BodyList | null = null;
  let error: string | null = null;
  try {
    list = await api.bodies({ q, region, page, page_size: PAGE_SIZE });
  } catch (e) {
    error = e instanceof ApiError ? e.message : "Error desconocido.";
  }
  return (
    <>
      <Breadcrumbs items={[{ label: "Organismos" }]} />
      <PageTitle eyebrow="Quién contrata" title={regionItem ? `Órganos de contratación · ${regionItem.name}` : "Órganos de contratación"} lede="Los organismos que publican contratos, ordenados por número de procesos (no por importe)." />
      <div className="mb-6">
        <Callout kind="info" title="Qué es un «órgano de contratación» aquí">
          {list?.model_note ?? "El nivel entidad (DIR3) no se publica hasta verificar su licencia; no se fusionan órganos por parecido de nombre."}{" "}
          Esto significa que una misma entidad puede aparecer varias veces (una por fuente o por grafía del nombre).
        </Callout>
      </div>
      <SearchBar action="/organismos" q={q} label="Buscar organismo por nombre" placeholder="Nombre del organismo" />
      {error && <div className="mt-6"><ErrorBox message={error} /></div>}
      {list && (
        <>
          <p className="num mt-6 text-sm" role="status"><strong className="font-serif text-2xl">{fmtInt(list.total)}</strong> {list.total === 1 ? "organismo" : "organismos"}{q ? ` para «${q}»` : ""}</p>
          {list.items.length === 0 ? (
            <p className="mt-6 border border-dashed border-ink-soft p-6 text-center text-sm text-ink-soft">No hay organismos con ese nombre.</p>
          ) : (
            <div className="mt-3 overflow-x-auto">
              <table className="tbl">
                <caption className="sr-only">Listado de organismos</caption>
                <thead><tr><th scope="col">Órgano de contratación</th>{!region && <th scope="col">Comunidad</th>}<th scope="col">Fuente</th><th scope="col" className="text-right">Procesos</th><th scope="col" className="text-right">Años</th></tr></thead>
                <tbody>
                  {list.items.map((b) => (
                    <tr key={b.id}>
                      <td><Link href={hrefBody(b.id)}>{b.name}</Link></td>
                      {!region && (() => {
                        const r = findRegion(regions?.items, b.region_code ?? regionOfSources(regions?.items, b.sources)?.code);
                        return <td className="whitespace-nowrap text-xs">{r ? <Link href={`/?region=${r.code}`}>{r.name}</Link> : "—"}</td>;
                      })()}
                      <td className="text-xs text-ink-soft">{(b.source_labels ?? b.sources.map(sourceLabel)).join(", ")}</td>
                      <td className="num text-right">{fmtInt(b.n_processes)}</td>
                      <td className="num whitespace-nowrap text-right text-ink-soft">{fmtYear(b.first_year)}–{fmtYear(b.last_year)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <Pagination page={list.page} pageSize={list.page_size} total={list.total} hrefFor={(p) => `/organismos${toQuery({ q, page: p > 1 ? p : undefined })}`} />
        </>
      )}
    </>
  );
}
