import Link from "@/components/RLink";
import { api } from "@/lib/api";
import { fmtDatePlain as fmtDate, fmtInt } from "@/lib/format";
import Breadcrumbs from "@/components/Breadcrumbs";
import { FAMILY_LABELS } from "@/components/RiskPanel";
import { Callout, ErrorBox, KeyValue, PageTitle, Section, StatusBadge } from "@/components/ui";
import type { RiskMethodology } from "@/lib/types";

export const metadata = { title: "Metodología del Índice de Riesgo en la Contratación" };

export default async function MetodologiaRiesgo() {
  let m: RiskMethodology;
  try {
    m = await api.riskMethodology();
  } catch {
    return (
      <>
        <Breadcrumbs items={[{ label: "Metodología", href: "/metodologia" }, { label: "Índice de riesgo" }]} />
        <PageTitle eyebrow="Metodología" title="Índice de Riesgo en la Contratación (IRC)" />
        <ErrorBox message="No se pudo cargar la metodología del índice. Inténtalo de nuevo en unos instantes." />
      </>
    );
  }
  const c = m.composite;
  const fam = (id: string) => FAMILY_LABELS[id] ?? id;

  return (
    <>
      <Breadcrumbs items={[{ label: "Metodología", href: "/metodologia" }, { label: "Índice de riesgo" }]} />
      <PageTitle
        eyebrow="Metodología"
        title="Índice de Riesgo en la Contratación (IRC)"
        lede="Un conjunto de señales estadísticas explicables, calculadas sobre cada procedimiento de contratación, que pueden servir para decidir dónde merece la pena mirar con más atención."
      />

      <div className="max-w-3xl space-y-4">
        <aside className="border-2 border-ink bg-white p-4 text-sm" role="note" aria-label="Aviso sobre el índice">
          <p>{m.disclaimer}</p>
        </aside>
        <KeyValue items={[
          { k: "Estado de publicación", v: <StatusBadge status={m.publication_status} /> },
          { k: "Estado de la metodología", v: m.status },
          { k: "Versión de la metodología", v: <span className="font-mono">{m.methodology_version}</span> },
          { k: "Unidad de análisis", v: <>{m.unit} <span className="text-ink-soft">(procedimiento; nunca empresas, organismos ni personas)</span></> },
        ]} />
      </div>

      <Section id="indicadores" title="Resumen de indicadores" intro="Cada indicador tiene una hipótesis, una definición, una fórmula y unas limitaciones explícitas.">
        <div className="overflow-x-auto">
          <table className="tbl min-w-[40rem]">
            <caption className="sr-only">Indicadores del índice, familia y estado de implementación</caption>
            <thead><tr><th scope="col">Id</th><th scope="col">Indicador</th><th scope="col">Familia</th><th scope="col">Estado</th></tr></thead>
            <tbody>
              {m.indicators.map((i) => (
                <tr key={i.id}>
                  <td className="font-mono text-xs"><a href={`#${i.id}`}>{i.id}</a></td>
                  <td>{i.name}</td>
                  <td>{fam(i.family)}</td>
                  <td>{i.status === "implementado" ? "Implementado" : "No implementado"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section id="detalle" title="Detalle de cada indicador">
        <div className="space-y-12">
          {m.indicators.map((i) => (
            <section key={i.id} id={i.id} aria-labelledby={`${i.id}-h`} className="scroll-mt-20">
              <h3 id={`${i.id}-h`} className="border-t border-ink pt-3">
                <span className="font-mono text-base text-ink-soft">{i.id}</span> {i.name}
              </h3>
              <p className="mt-1 text-xs text-ink-soft">Familia: {fam(i.family)} · {i.status === "implementado" ? "Implementado" : "No implementado"}</p>
              <dl className="mt-4 grid max-w-4xl gap-x-8 gap-y-4 md:grid-cols-[12rem_1fr]">
                {[
                  ["Hipótesis", i.hypothesis],
                  ["Definición", i.definition],
                  ["Fórmula", i.formula],
                  ["Periodo de referencia", i.reference_period],
                  ["Grupo de comparación", i.comparison_group],
                  ["Umbral de activación", i.activation_threshold],
                  ["Justificación", i.justification],
                  ["Limitaciones", i.limitations],
                  ["Datos necesarios", i.data_requirements],
                ].map(([k, v]) => (
                  <div key={k} className="contents">
                    <dt className="eyebrow">{k}</dt>
                    <dd className="text-sm">{v}</dd>
                  </div>
                ))}
                <div className="contents">
                  <dt className="eyebrow">Variables</dt>
                  <dd className="text-sm">
                    {i.variables.length === 0 ? "—" : i.variables.map((v) => <code key={v} className="mr-2 inline-block font-mono text-xs">{v}</code>)}
                  </dd>
                </div>
              </dl>
            </section>
          ))}
        </div>
      </Section>

      <Section id="compuesto" title="El índice compuesto">
        <div className="max-w-3xl space-y-4 text-sm">
          <div>
            <h3 className="text-base">Familias de indicadores</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {Object.entries(c.families).map(([f, ids]) => <li key={f}><strong>{fam(f)}</strong>: <span className="font-mono text-xs">{ids.join(", ")}</span></li>)}
            </ul>
          </div>
          <p><strong>Agregación dentro de cada familia:</strong> <span className="font-mono">{c.family_aggregation}</span> (la señal más intensa de la familia; así varios indicadores correlacionados no cuentan varias veces).</p>
          <p><strong>Pesos entre familias:</strong> {c.weights === "equal" ? "iguales" : c.weights}. {c.weights_justification}</p>
          <p><strong>Fórmula:</strong> <span className="font-mono text-xs">{c.score}</span></p>
          <p><strong>Mínimo de familias evaluables:</strong> <span className="num">{fmtInt(c.min_evaluable_families)}</span>. Por debajo de ese mínimo el índice no se calcula y se indica «información insuficiente».</p>
          <p><strong>Los valores ausentes no son cero.</strong> Un indicador que no puede evaluarse por falta de datos no puntúa 0: queda fuera del cálculo y se muestra como «no evaluable».</p>
          {c.correlation_check && <p><strong>Control de correlación:</strong> {c.correlation_check}</p>}
          <div>
            <h3 className="text-base">Tres dimensiones que se muestran por separado</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              <li><strong>Intensidad</strong>: el valor del índice (0–100), que resume la fuerza de las señales estadísticas detectadas.</li>
              <li><strong>Calidad de los datos</strong>: cuán completos y fiables son los datos usados.</li>
              <li><strong>Cobertura del análisis</strong>: cuántos de los 10 indicadores han podido evaluarse.</li>
            </ul>
            <p className="mt-2 text-ink-soft">Un índice bajo con cobertura o calidad baja es un resultado no concluyente, no una ausencia de señales.</p>
          </div>
        </div>
      </Section>

      <Section id="umbrales" title="Umbrales legales de contrato menor" intro="Importes máximos sin IVA según la norma vigente en cada fecha.">
        <div className="overflow-x-auto">
          <table className="tbl min-w-[40rem]">
            <caption className="sr-only">Umbrales de contrato menor por periodo de vigencia</caption>
            <thead><tr><th scope="col">Desde</th><th scope="col">Hasta</th><th scope="col">Base legal</th><th scope="col" className="text-right">Obras</th><th scope="col" className="text-right">Servicios</th><th scope="col" className="text-right">Suministros</th></tr></thead>
            <tbody>
              {m.minor_thresholds.map((t) => (
                <tr key={t.from}>
                  <td className="num whitespace-nowrap">{fmtDate(t.from)}</td>
                  <td className="num whitespace-nowrap">{t.to ? fmtDate(t.to) : "vigente"}</td>
                  <td>{t.legal_basis}</td>
                  <td className="num text-right">{fmtInt(t.obras)} €</td>
                  <td className="num text-right">{fmtInt(t.servicios)} €</td>
                  <td className="num text-right">{fmtInt(t.suministros)} €</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section id="que-no-es" title="Qué no es este índice">
        <ul className="max-w-prose list-disc space-y-2 pl-5 text-sm">
          <li>No determina que exista ninguna ilegalidad o irregularidad: solo señala patrones estadísticos que merecen revisión.</li>
          <li>No es una probabilidad ni una predicción sobre ningún procedimiento.</li>
          <li>No evalúa ni clasifica a empresas, organismos ni personas, y no genera rankings: la unidad de análisis es el procedimiento.</li>
          <li>No sustituye el examen de los pliegos, el expediente completo ni el criterio de quien revisa.</li>
          <li>Una señal puede tener explicaciones legítimas (mercados estrechos, especificidad técnica, urgencias justificadas).</li>
          <li>Un resultado sin señales o con información insuficiente es no concluyente.</li>
        </ul>
        <div className="mt-6 max-w-prose"><Callout kind="info">Los resultados se publicarán solo tras la validación metodológica y jurídica. Hasta entonces el estado es <strong>{m.publication_status}</strong>. Volver a la <Link href="/metodologia">metodología general</Link>.</Callout></div>
      </Section>
    </>
  );
}
