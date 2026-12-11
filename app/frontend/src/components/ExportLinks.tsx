/** Enlaces de descarga de exportaciones del IRC (la API valida límites, privacidad y registra cada exportación). */
export function ExportLinks({ base, query, formats = ["csv", "xlsx", "pdf"], label = "Exportar", note, testid }: {
  base: string; query?: URLSearchParams | string; formats?: ("csv" | "xlsx" | "pdf")[]; label?: string; note?: string; testid?: string;
}) {
  const q = typeof query === "string" ? query : query?.toString() ?? "";
  const names = { csv: "CSV", xlsx: "Excel (XLSX)", pdf: "PDF" };
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm" data-testid={testid}>
      <span className="eyebrow">{label}</span>
      {formats.map((f) => (
        <a key={f} href={`/api/v1/risk/export/${base}.${f}${q ? `?${q}` : ""}`} download className="btn-ghost no-underline" data-format={f}>
          {names[f]}
        </a>
      ))}
      {note && <span className="text-xs text-ink-soft">{note}</span>}
    </div>
  );
}
