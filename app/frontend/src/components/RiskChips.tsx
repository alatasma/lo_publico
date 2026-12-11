import Link from "@/components/RLink";

/** Estados de un indicador del IRC. Se distinguen por color, borde Y símbolo (no solo por color):
 *  ▲ señal (relleno) · ○ sin señal (contorno continuo) · – no evaluable (contorno discontinuo, gris). */
export type ChipStatus = "activada" | "no_activada" | "no_evaluable" | "sin_registro";

const STYLE: Record<ChipStatus, { cls: string; sym: string; label: string }> = {
  activada: { cls: "border-accent bg-accent text-white", sym: "▲", label: "Señal" },
  no_activada: { cls: "border-ink bg-white text-ink", sym: "○", label: "Sin señal" },
  no_evaluable: { cls: "border-dashed border-ink-soft bg-paper-deep text-ink-soft", sym: "–", label: "No evaluable" },
  sin_registro: { cls: "border-dashed border-rule bg-white text-ink-soft", sym: "?", label: "Sin registro" },
};

const BASE = "inline-flex items-center gap-1 whitespace-nowrap border px-1.5 py-0.5 text-[0.7rem] font-semibold leading-tight";

export function StatusChip({ status }: { status: string }) {
  const s = STYLE[(status as ChipStatus)] ?? STYLE.sin_registro;
  return (
    <span className={`${BASE} uppercase tracking-wide ${s.cls}`} data-status={status}>
      <span aria-hidden="true">{s.sym}</span>{s.label}
    </span>
  );
}

export function IndicatorChip({ id, status, title, href }: { id: string; status: ChipStatus; title?: string; href?: string }) {
  const s = STYLE[status];
  const body = (
    <span className={`${BASE} font-mono ${s.cls}`} title={`${id}${title ? ` · ${title}` : ""} — ${s.label}`} data-status={status}>
      <span aria-hidden="true">{s.sym}</span>{id}
      <span className="sr-only"> ({s.label})</span>
    </span>
  );
  return href ? <Link href={href} className="no-underline">{body}</Link> : body;
}

export function ChipLegend() {
  return (
    <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-soft" aria-label="Leyenda de estados de los indicadores">
      <span className="flex items-center gap-1"><StatusChip status="activada" /> patrón estadístico detectado</span>
      <span className="flex items-center gap-1"><StatusChip status="no_activada" /> evaluado, sin patrón</span>
      <span className="flex items-center gap-1"><StatusChip status="no_evaluable" /> no se pudo evaluar (no cuenta como 0)</span>
    </p>
  );
}
