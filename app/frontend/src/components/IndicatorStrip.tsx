import type { Indicator } from "@/lib/types";
import { fmtInt } from "@/lib/format";

export default function IndicatorStrip({ indicators }: { indicators: Indicator[] }) {
  return (
    <ul className="grid gap-x-6 gap-y-8 sm:grid-cols-2 lg:grid-cols-4">
      {indicators.map((i) => (
        <li key={i.key} className="border-t-2 border-ink pt-3">
          <p className="num font-serif text-4xl font-bold leading-none">{fmtInt(i.value)}</p>
          <p className="mt-2 text-sm font-semibold">{i.label}</p>
          <p className="text-xs text-ink-soft">{i.period}</p>
          <details className="mt-2 text-xs text-ink-soft">
            <summary className="text-accent underline underline-offset-2">¿Qué significa?</summary>
            <dl className="mt-2 space-y-1.5">
              <div><dt className="inline font-semibold text-ink">Definición: </dt><dd className="inline">{i.definition}</dd></div>
              <div><dt className="inline font-semibold text-ink">Denominador: </dt><dd className="inline">{i.denominator}</dd></div>
              <div><dt className="inline font-semibold text-ink">Periodo: </dt><dd className="inline">{i.period}</dd></div>
              <div><dt className="inline font-semibold text-ink">Fuente: </dt><dd className="inline">{i.source}</dd></div>
              <div><dt className="inline font-semibold text-ink">Limitaciones: </dt><dd className="inline">{i.limitations}</dd></div>
              <div><dt className="inline font-semibold text-ink">Actualizado: </dt><dd className="inline">{i.updated_at}</dd></div>
            </dl>
          </details>
        </li>
      ))}
    </ul>
  );
}
