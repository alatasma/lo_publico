import Link from "@/components/RLink";
import type { ReactNode } from "react";
import { fmtInt, fmtPct } from "@/lib/format";

export function PageTitle({ eyebrow, title, lede }: { eyebrow?: string; title: ReactNode; lede?: ReactNode }) {
  return (
    <div className="mb-8 max-w-3xl">
      {eyebrow && <p className="eyebrow mb-2">{eyebrow}</p>}
      <h1>{title}</h1>
      {lede && <p className="lede mt-3">{lede}</p>}
    </div>
  );
}

export function Section({ id, title, children, intro }: { id?: string; title: string; children: ReactNode; intro?: ReactNode }) {
  return (
    <section id={id} className="mt-14" aria-labelledby={id ? `${id}-h` : undefined}>
      <div className="rule-top pt-3">
        <h2 id={id ? `${id}-h` : undefined}>{title}</h2>
        {intro && <p className="mt-2 max-w-prose text-sm text-ink-soft">{intro}</p>}
      </div>
      <div className="mt-5">{children}</div>
    </section>
  );
}

const STATUS_STYLE: Record<string, string> = {
  AUTORIZADO: "bg-accent text-white",
  PENDIENTE: "bg-warn-soft text-warn border border-warn",
  RESTRINGIDO: "bg-paper-deep text-ink border border-ink",
  NO_PUBLICABLE: "bg-ink text-white",
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`inline-block rounded-sm px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${STATUS_STYLE[status] ?? "border border-ink"}`}>
      {status.replace("_", " ")}
    </span>
  );
}

export function Tag({ children }: { children: ReactNode }) {
  return <span className="inline-block rounded-sm border border-rule bg-white px-1.5 py-0.5 text-xs text-ink-soft">{children}</span>;
}

export function Callout({ children, kind = "warn", title }: { children: ReactNode; kind?: "warn" | "info"; title?: string }) {
  return (
    <aside className={kind === "warn" ? "callout" : "callout-info"} role="note">
      {title && <p className="mb-1 font-semibold">{title}</p>}
      <div>{children}</div>
    </aside>
  );
}

export function ErrorBox({ title = "No se pudieron cargar los datos", message }: { title?: string; message?: string }) {
  return (
    <div className="callout" role="alert">
      <p className="font-semibold">{title}</p>
      <p>{message ?? "La API no respondió. Inténtalo de nuevo en unos instantes."}</p>
    </div>
  );
}

export function Unavailable({ children }: { children: ReactNode }) {
  return <p className="border border-dashed border-ink-soft px-3 py-2 text-sm text-ink-soft">No disponible: {children}</p>;
}

/** Lista de barras horizontales en HTML: accesible por sí misma (es una tabla). */
export function BarTable({
  rows, caption, hrefFor, labelHeader = "Categoría",
}: {
  rows: { key: string; n: number; share?: number }[];
  caption: string;
  hrefFor?: (key: string) => string | undefined;
  labelHeader?: string;
}) {
  const max = Math.max(1, ...rows.map((r) => r.n));
  return (
    <table className="tbl">
      <caption className="sr-only">{caption}</caption>
      <thead>
        <tr>
          <th scope="col">{labelHeader}</th>
          <th scope="col" className="w-[45%]"><span className="sr-only">Barra</span></th>
          <th scope="col" className="text-right">Procesos</th>
          {rows.some((r) => r.share !== undefined) && <th scope="col" className="text-right">%</th>}
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => {
          const href = hrefFor?.(r.key);
          return (
            <tr key={r.key}>
              <th scope="row" className="!border-b !border-rule !bg-transparent !px-2 !py-2 text-sm font-normal normal-case tracking-normal text-ink">
                {href ? <Link href={href}>{r.key}</Link> : r.key}
              </th>
              <td aria-hidden="true">
                <div className="h-3 bg-paper-deep">
                  <div className="h-3 bg-accent" style={{ width: `${Math.max(0.5, (r.n / max) * 100)}%` }} />
                </div>
              </td>
              <td className="num text-right">{fmtInt(r.n)}</td>
              {r.share !== undefined && <td className="num text-right text-ink-soft">{fmtPct(r.share)}</td>}
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

export function Pagination({ page, pageSize, total, hrefFor }: { page: number; pageSize: number; total: number; hrefFor: (p: number) => string }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  return (
    <nav aria-label="Paginación" className="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm">
      <span className="num text-ink-soft">Página {fmtInt(page)} de {fmtInt(pages)}</span>
      <div className="flex gap-2">
        {page > 1 ? <Link className="btn-ghost no-underline" href={hrefFor(page - 1)} rel="prev">← Anterior</Link> : null}
        {page < pages ? <Link className="btn-ghost no-underline" href={hrefFor(page + 1)} rel="next">Siguiente →</Link> : null}
      </div>
    </nav>
  );
}

export function KeyValue({ items }: { items: { k: string; v: ReactNode }[] }) {
  return (
    <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
      {items.map((i) => (
        <div key={i.k} className="border-t border-rule pt-2">
          <dt className="eyebrow">{i.k}</dt>
          <dd className="mt-0.5 break-words text-sm">{i.v}</dd>
        </div>
      ))}
    </dl>
  );
}
