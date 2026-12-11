import Link from "@/components/RLink";
import { notFound, permanentRedirect } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { fmtInt, fmtYear, hrefBody, toQuery } from "@/lib/format";
import Breadcrumbs from "@/components/Breadcrumbs";
import YearChart from "@/components/YearChart";
import { BarTable, Callout, KeyValue, Section } from "@/components/ui";
import type { SupplierDetail } from "@/lib/types";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }) {
  try {
    const d = await api.supplier(decodeURIComponent((await params).id));
    return { title: d.supplier.name };
  } catch {
    return { title: "Empresa" };
  }
}

export default async function EmpresaPage({ params }: { params: Promise<{ id: string }> }) {
  const id = decodeURIComponent((await params).id);
  let d: SupplierDetail;
  try {
    d = await api.supplier(id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
  const s = d.supplier;
  // URL heredada con la clave interna (sup:…): se redirige a la referencia opaca para que la clave no quede en la barra de direcciones
  if (s.id && s.id !== id) permanentRedirect(`/empresas/${encodeURIComponent(s.id)}`);
  const years = Object.fromEntries(d.by_year.filter((y) => y.y >= 1990 && y.y <= 2100).map((y) => [y.y, y.n]));
  return (
    <article>
      <Breadcrumbs items={[{ label: "Empresas", href: "/empresas" }, { label: s.name }]} />
      <p className="eyebrow mb-2">Empresa adjudicataria</p>
      <h1 className="max-w-4xl">{s.name}</h1>
      <div className="mt-6 max-w-prose"><Callout kind="info">
        Esta ficha agrupa resultados por <strong>{s.tax_id ? "NIF válido" : "nombre dentro de una fuente"}</strong>. No se fusionan empresas automáticamente: otras fichas podrían corresponder a la misma empresa con otro NIF o grafía.
        Aparecer aquí solo indica que la empresa consta como adjudicataria; no implica ninguna valoración.
      </Callout></div>
      <div className="mt-8">
        <KeyValue items={[
          { k: "NIF", v: s.tax_id ? <span className="font-mono">{s.tax_id}</span> : "Sin NIF en la fuente" },
          { k: "Procesos con resultado", v: <span className="num font-serif text-2xl font-bold">{fmtInt(s.n_processes)}</span> },
          { k: "Resultados", v: <span className="num">{fmtInt(s.n_results)}</span> },
          { k: "Organismos distintos", v: <span className="num">{fmtInt(s.n_bodies)}</span> },
          { k: "Años", v: <span className="num">{fmtYear(s.first_year)}–{fmtYear(s.last_year)}</span> },
        ]} />
      </div>
      <p className="mt-6"><Link className="btn no-underline" href={`/contratos${toQuery({ supplier_id: s.id })}`}>Ver los procesos de esta empresa →</Link></p>

      <Section id="nombres" title="Denominaciones publicadas" intro="Tal como aparecen en la fuente, con el número de resultados de cada una. No se corrigen ni se unifican.">
        <div className="overflow-x-auto"><table className="tbl">
          <caption className="sr-only">Denominaciones publicadas de la empresa</caption>
          <thead><tr><th scope="col">Denominación</th><th scope="col" className="text-right">Resultados</th></tr></thead>
          <tbody>{d.names_detail.map((n) => <tr key={n.name}><td>{n.name}</td><td className="num text-right">{fmtInt(n.n_results)}</td></tr>)}</tbody>
        </table></div>
      </Section>

      <Section id="anual" title="Procesos por año">
        <YearChart series={[{ name: "Procesos", data: years }]} label={`Procesos por año de ${s.name}`} height={260} />
      </Section>

      <Section id="organismos" title="Organismos que le adjudican" intro="Por número de procesos, no por importe.">
        <div className="overflow-x-auto"><table className="tbl">
          <caption className="sr-only">Organismos por número de procesos</caption>
          <thead><tr><th scope="col">Órgano de contratación</th><th scope="col" className="text-right">Procesos</th></tr></thead>
          <tbody>{d.bodies.map((b) => <tr key={b.id}><td><Link href={hrefBody(b.id)}>{b.name}</Link></td><td className="num text-right">{fmtInt(b.n_processes)}</td></tr>)}</tbody>
        </table></div>
      </Section>

      <Section id="procedimientos" title="Por procedimiento">
        <BarTable rows={d.by_procedure} caption="Procesos por procedimiento" labelHeader="Procedimiento" />
      </Section>
    </article>
  );
}
