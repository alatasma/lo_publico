import Link from "@/components/RLink";
import { notFound } from "next/navigation";
import { api, ApiError, safe } from "@/lib/api";
import { fmtInt, fmtYear, hrefSupplier, sourceLabel, toQuery } from "@/lib/format";
import { findRegion, regionOfSources } from "@/lib/regions";
import Breadcrumbs from "@/components/Breadcrumbs";
import YearChart from "@/components/YearChart";
import { BarTable, Callout, KeyValue, Section } from "@/components/ui";
import type { BodyDetail } from "@/lib/types";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }) {
  try {
    const d = await api.body(decodeURIComponent((await params).id));
    return { title: d.body.name };
  } catch {
    return { title: "Organismo" };
  }
}

export default async function OrganismoPage({ params }: { params: Promise<{ id: string }> }) {
  const id = decodeURIComponent((await params).id);
  let d: BodyDetail;
  try {
    d = await api.body(id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
  const b = d.body;
  const regions = await safe(api.regions());
  const comm = findRegion(regions?.items, b.region_code ?? regionOfSources(regions?.items, b.sources)?.code);
  const years = Object.fromEntries(d.by_year.filter((y) => y.y >= 1990 && y.y <= 2100).map((y) => [y.y, y.n]));
  return (
    <article>
      <Breadcrumbs items={[{ label: "Organismos", href: "/organismos" }, { label: b.name }]} />
      <p className="eyebrow mb-2">Órgano de contratación</p>
      <h1 className="max-w-4xl">{b.name}</h1>
      <div className="mt-6 max-w-prose"><Callout kind="info">
        Este perfil corresponde a un <strong>órgano de contratación según su identificación en la fuente</strong> ({b.key_basis === "name_in_source" ? "nombre dentro de cada fuente" : b.key_basis}).
        El nivel de entidad (código DIR3) todavía no se publica y los organismos no se fusionan por parecido de nombre: la misma entidad puede tener otros perfiles.
      </Callout></div>
      <div className="mt-8">
        <KeyValue items={[
          { k: "Procesos de contratación", v: <span className="num font-serif text-2xl font-bold">{fmtInt(b.n_processes)}</span> },
          { k: "Años con actividad", v: <span className="num">{fmtYear(b.first_year)}–{fmtYear(b.last_year)}</span> },
          { k: "Comunidad", v: comm ? <Link href={`/?region=${comm.code}`}>{comm.name}</Link> : "No determinada" },
          { k: "Fuentes", v: (b.source_labels ?? b.sources.map(sourceLabel)).join(", ") },
          { k: "Procesos con adjudicatario persona física", v: <><span className="num">{fmtInt(d.natural_person_processes)}</span> (datos no publicados)</> },
        ]} />
      </div>
      <p className="mt-6"><Link className="btn no-underline" href={`/contratos${toQuery({ body_id: b.id })}`}>Ver los procesos de este organismo →</Link>
        <Link className="btn-ghost ml-3 no-underline" href={`/riesgo/organismo/${encodeURIComponent(b.id)}`}>Análisis de señales de riesgo (experimental) →</Link></p>

      <Section id="anual" title="Procesos por año" intro="Año de referencia del proceso (adjudicación, formalización o primer anuncio, según lo que informe la fuente).">
        <YearChart series={[{ name: "Procesos", data: years }]} label={`Procesos por año de ${b.name}`} height={260} />
      </Section>

      <Section id="tipos" title="Por tipo de contrato">
        <BarTable rows={d.by_contract_type} caption="Procesos por tipo de contrato" labelHeader="Tipo" />
      </Section>

      <Section id="empresas" title="Empresas adjudicatarias por número de procesos" intro={d.ranking_note}>
        <div className="overflow-x-auto">
          <table className="tbl">
            <caption className="sr-only">Empresas por número de procesos adjudicados</caption>
            <thead><tr><th scope="col">Empresa</th><th scope="col">NIF</th><th scope="col" className="text-right">Procesos</th></tr></thead>
            <tbody>
              {d.suppliers_by_processes.map((s) => (
                <tr key={s.id}>
                  <td><Link href={hrefSupplier(s.id)}>{s.name}</Link></td>
                  <td className="font-mono text-xs">{s.tax_id ?? "—"}</td>
                  <td className="num text-right">{fmtInt(s.n_processes)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 max-w-prose text-xs text-ink-soft">
          Que una empresa aparezca aquí con muchos procesos no implica ninguna irregularidad. No se muestran importes agregados ni rankings por dinero. Las personas físicas no se listan.
        </p>
      </Section>
    </article>
  );
}
