/** Piezas visuales compartidas del explorador y del análisis por órgano. */

export function Coverage({ n, ok, calculable }: { n: number; ok: boolean; calculable: boolean }) {
  const label = !calculable ? "sin índice" : ok ? "cobertura suficiente" : "cobertura baja";
  return (
    <span className="mt-1 block" title={`${n} de 6 familias de indicadores evaluables · ${label}`} data-testid="coverage">
      <span className="flex justify-end gap-0.5" aria-hidden="true">
        {Array.from({ length: 6 }, (_, i) => (
          <span key={i} className={`h-1.5 w-2 ${i < n ? (ok ? "bg-ink" : "bg-warn") : "border border-rule bg-white"}`} />
        ))}
      </span>
      <span className={`block text-[0.7rem] ${ok ? "text-ink-soft" : "text-warn"}`}><span className="num">{n}</span>/6 familias · {label}</span>
    </span>
  );
}

export function Bar({ n, max, label }: { n: number; max: number; label: string }) {
  return (
    <div className="h-2.5 bg-paper-deep" role="img" aria-label={label}>
      <div className="h-2.5 bg-accent" style={{ width: `${max > 0 ? Math.max(n > 0 ? 1 : 0, (100 * n) / max) : 0}%` }} />
    </div>
  );
}

