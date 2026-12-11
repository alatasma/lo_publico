import Link from "@/components/RLink";
import { api, safe } from "@/lib/api";
import { CONTRACT_TYPES, fmtInt } from "@/lib/format";
import { findRegion, regionFrom } from "@/lib/regions";
import Breadcrumbs from "@/components/Breadcrumbs";
import CommunityMap from "@/components/CommunityMap";
import NoDataPanel from "@/components/NoDataPanel";
import TerritoryExplorer from "@/components/TerritoryExplorer";
import { Callout, ErrorBox, PageTitle } from "@/components/ui";

export const metadata = { title: "Territorio" };

export default async function Territorio({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const region = regionFrom(await searchParams);
  const regions = await safe(api.regions());
  const regionItem = findRegion(regions?.items, region);

  // Sin ámbito: España por comunidades.
  if (!region) {
    const geom = await safe(api.geometry());
    const items = regions?.items ?? [];
    const published = items.filter((r) => r.status === "publicado");
    return (
      <>
        <Breadcrumbs items={[{ label: "Territorio" }]} />
        <PageTitle eyebrow="Dónde" title="Procesos por comunidad autónoma" lede="Elige una comunidad en el mapa o en el selector de ámbito de la cabecera para ver sus procesos por provincia." />
        {geom && regions ? (
          <>
            <div className="mb-6 max-w-prose">
              <Callout kind="info" title="Cómo leer este mapa">
                Cada provincia se colorea con el total de procesos publicados de su comunidad. Los colores indican el número de procesos, no importes ni gasto. Las comunidades sin datos publicados aparecen en gris claro; consulta el <Link href="/comunidades">estado por comunidades</Link>.
              </Callout>
            </div>
            <CommunityMap geometry={geom} regions={items} targetPath="/territorio" />
            <section className="mt-8" aria-labelledby="t-pub-h">
              <h2 id="t-pub-h" className="!text-xl">Comunidades con datos publicados</h2>
              <table className="tbl mt-3 max-w-xl">
                <caption className="sr-only">Procesos publicados por comunidad</caption>
                <thead><tr><th scope="col">Comunidad</th><th scope="col" className="text-right">Procesos</th></tr></thead>
                <tbody>
                  {published.map((r) => (
                    <tr key={r.code}>
                      <td><Link href={`/territorio?region=${r.code}`}>{r.name}</Link></td>
                      <td className="num text-right">{fmtInt(r.published_processes)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
            <p className="mt-6 text-xs text-ink-soft">{geom.attribution} Mapa sin servicios externos de teselas: solo se dibujan los límites provinciales.</p>
          </>
        ) : (
          <ErrorBox message="No se pudieron cargar la geometría o los datos territoriales." />
        )}
      </>
    );
  }

  const name = regionItem?.name ?? region;
  if (regionItem && regionItem.status !== "publicado") {
    return (
      <>
        <Breadcrumbs items={[{ label: "Territorio" }]} />
        <PageTitle eyebrow="Dónde" title={`Procesos por provincia · ${name}`} />
        <NoDataPanel region={regionItem} what="el mapa territorial" />
      </>
    );
  }

  const [geom, prov, ts] = await Promise.all([safe(api.geometry(region)), safe(api.provinces({ region })), safe(api.timeseries({ split: "source", region }))]);
  const years = (ts?.rows ?? []).map((r) => r.year).filter((y) => y >= 1990 && y <= 2100);
  const yearMin = years.length ? Math.min(...years) : 2016;
  const yearMax = years.length ? Math.max(...years) : new Date().getFullYear();
  const noProvince = !!prov && prov.provinces.every((p) => p.n_processes === 0);
  return (
    <>
      <Breadcrumbs items={[{ label: "Territorio" }]} />
      <PageTitle eyebrow="Dónde" title={`Procesos por provincia · ${name}`} lede="Número de procesos de contratación según la provincia donde se ejecutarán, no según la sede del organismo que contrata." />
      {geom && prov ? (
        <>
          <div className="mb-6 max-w-prose">
            <Callout title="Cómo leer este mapa">
              <strong>{prov.definition}</strong> {prov.limitations}{" "}
              Los colores indican el número de procesos, no importes ni gasto.
            </Callout>
            {noProvince && (
              <div className="mt-4">
                <Callout title={`Sin provincia identificable en ${name}`}>
                  Ninguno de los {fmtInt(prov.denominator)} procesos publicados de este ámbito declara una provincia de ejecución identificable, por lo que el mapa no puede colorearse.
                  Los procesos siguen consultables en <Link href="/contratos">Contratos</Link>.
                </Callout>
              </div>
            )}
          </div>
          <TerritoryExplorer region={region} regionName={name} geometry={geom} initial={prov} contractTypes={CONTRACT_TYPES} yearMin={yearMin} yearMax={yearMax} />
          <p className="mt-6 text-xs text-ink-soft">{geom.attribution} Mapa sin servicios externos de teselas: solo se dibujan los límites provinciales.</p>
        </>
      ) : (
        <ErrorBox message="No se pudieron cargar la geometría o los datos territoriales." />
      )}
    </>
  );
}
