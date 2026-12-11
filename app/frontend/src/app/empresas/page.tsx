import Link from "@/components/RLink";
import { api, ApiError, safe } from "@/lib/api";
import { fmtInt, fmtYear, hrefSupplier, toQuery } from "@/lib/format";
import { findRegion, regionFrom } from "@/lib/regions";
import NoDataPanel from "@/components/NoDataPanel";
import Breadcrumbs from "@/components/Breadcrumbs";
import SearchBar from "@/components/SearchBar";
import { Callout, ErrorBox, PageTitle, Pagination } from "@/components/ui";
import type { SupplierList } from "@/lib/types";

export const metadata = { title: "Empresas adjudicatarias" };
const PAGE_SIZE = 30;

export default async function Empresas({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const sp = (await searchParams) as Record<string, string | undefined>;
  const region = regionFrom(sp);
  const regions = await safe(api.regions());
  const regionItem = findRegion(regions?.items, region);
  const q = sp.q?.trim() ?? "";
  const page = Math.max(1, parseInt(sp.page ?? "1", 10) || 1);
  if (regionItem && regionItem.status !== "publicado") {
    return (
      <>
        <Breadcrumbs items={[{ label: "Empresas" }]} />
        <PageTitle eyebrow="A quién se adjudica" title={`Empresas adjudicatarias · ${regionItem.name}`} />
        <NoDataPanel region={regionItem} what="el listado de empresas" />
      </>
    );
  }
  let list: SupplierList | null = null;
  let error: string | null = null;
  try {
    list = await api.suppliers({ q, region, page, page_size: PAGE_SIZE });
  } catch (e) {
    error = e instanceof ApiError ? e.message : "Error desconocido.";
  }
  return (
    <>
      <Breadcrumbs items={[{ label: "Empresas" }]} />
      <PageTitle eyebrow="A quién se adjudica" title={regionItem ? `Empresas adjudicatarias · ${regionItem.name}` : "Empresas adjudicatarias"} lede="Empresas y entidades con resultados de adjudicación, ordenadas por número de procesos. Las personas físicas no se publican." />
      <div className="mb-6"><Callout kind="info" title="Identidad de las empresas">
        {list?.identity_note ?? "Cada ficha es una clave de proveedor (NIF válido o nombre en la fuente). No se fusionan empresas por parecido."}{" "}
        Por eso una misma empresa puede aparecer en más de una ficha. No hay rankings de «sospechosos» ni de importes.
      </Callout></div>
      <SearchBar action="/empresas" q={q} label="Buscar empresa por nombre o NIF" placeholder="Nombre o NIF de la empresa" />
      {error && <div className="mt-6"><ErrorBox message={error} /></div>}
      {list && (
        <>
          <p className="num mt-6 text-sm" role="status"><strong className="font-serif text-2xl">{fmtInt(list.total)}</strong> {list.total === 1 ? "empresa" : "empresas"}{q ? ` para «${q}»` : ""}</p>
          {list.items.length === 0 ? (
            <p className="mt-6 border border-dashed border-ink-soft p-6 text-center text-sm text-ink-soft">No hay empresas con ese nombre.</p>
          ) : (
            <div className="mt-3 overflow-x-auto">
              <table className="tbl">
                <caption className="sr-only">Listado de empresas</caption>
                <thead><tr><th scope="col">Empresa</th><th scope="col">NIF</th><th scope="col" className="text-right">Procesos</th><th scope="col" className="text-right">Organismos</th><th scope="col" className="text-right">Años</th></tr></thead>
                <tbody>
                  {list.items.map((s) => (
                    <tr key={s.id}>
                      <td><Link href={hrefSupplier(s.id)}>{s.name}</Link>{s.names.length > 1 && <span className="block text-xs text-ink-soft">{s.names.length} denominaciones publicadas</span>}</td>
                      <td className="font-mono text-xs">{s.tax_id ?? "sin NIF"}</td>
                      <td className="num text-right">{fmtInt(s.n_processes)}</td>
                      <td className="num text-right">{fmtInt(s.n_bodies)}</td>
                      <td className="num whitespace-nowrap text-right text-ink-soft">{fmtYear(s.first_year)}–{fmtYear(s.last_year)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <Pagination page={list.page} pageSize={list.page_size} total={list.total} hrefFor={(p) => `/empresas${toQuery({ q, page: p > 1 ? p : undefined })}`} />
        </>
      )}
    </>
  );
}
