import Link from "@/components/RLink";
import { fmtDate, fmtDateTime, hrefProcess, hrefSupplier } from "@/lib/format";
import type { ProcessR011, R011Available, R011Coverage, R011Kind, R011Reason, R011Supplier } from "@/lib/types";

/** Estados de R011 v2. Se distinguen por color, borde Y símbolo (no solo por color), como los chips del IRC:
 *  ● antecedentes encontrados · ◇ sin trayectoria observada · ◌ falta de cobertura (discontinuo) · – datos insuficientes · · no aplica */
const KIND: Record<R011Kind, { cls: string; sym: string }> = {
  antecedentes: { cls: "border-ink bg-white text-ink", sym: "●" },
  ausencia_observada: { cls: "border-2 border-accent bg-accent-soft text-ink", sym: "◇" },
  falta_cobertura: { cls: "border-dashed border-warn bg-warn-soft text-warn", sym: "◌" },
  datos_insuficientes: { cls: "border-dashed border-ink-soft bg-paper-deep text-ink-soft", sym: "–" },
  no_aplica: { cls: "border-rule bg-white text-ink-soft", sym: "·" },
  verificada: { cls: "border-ink bg-ink text-white", sym: "■" },
  desconocido: { cls: "border-dashed border-rule bg-white text-ink-soft", sym: "?" },
};

export function R011Chip({ kind, label }: { kind: R011Kind; label: string }) {
  const k = KIND[kind] ?? KIND.desconocido;
  return (
    <span className={`inline-flex items-center gap-1 border px-1.5 py-0.5 text-[0.7rem] font-semibold uppercase leading-tight tracking-wide ${k.cls}`}
      data-kind={kind} data-testid="r011-chip">
      <span aria-hidden="true">{k.sym}</span>{label}
    </span>
  );
}

function Reasons({ items, title }: { items: R011Reason[]; title?: string }) {
  if (items.length === 0) return null;
  return (
    <div className="mt-2">
      {title && <p className="text-xs font-semibold text-ink-soft">{title}</p>}
      <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm">
        {items.map((r) => <li key={r.code} data-code={r.code}>{r.label}</li>)}
      </ul>
    </div>
  );
}

function CoverageBlock({ title, c, hint }: { title: string; c: R011Coverage; hint?: string | null }) {
  const many = c.reasons.length > 4;
  return (
    <div className="border-t border-rule pt-2">
      <p className="text-xs text-ink-soft">{title}</p>
      <p className="text-sm font-semibold">{c.label}</p>
      {hint && <p className="text-xs text-ink-soft">{hint}</p>}
      {many ? (
        <details className="mt-1">
          <summary className="cursor-pointer text-sm text-accent">Ver los <span className="num">{c.reasons.length}</span> motivos</summary>
          <Reasons items={c.reasons} />
        </details>
      ) : <Reasons items={c.reasons} />}
    </div>
  );
}

function supplierTitle(s: R011Supplier): string {
  if (s.name) return s.name;
  if (!s.identified) return s.is_ute ? "UTE sin identificar" : "Adjudicatario sin CIF válido";
  return "Adjudicatario identificado (no publicado en el portal)";
}

function SupplierItem({ s, open }: { s: R011Supplier; open: boolean }) {
  const h = s.history;
  return (
    <li className="border border-rule bg-white" data-testid="r011-supplier" data-state={s.state}>
      <details open={open}>
        <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2">
          <span className="num text-xs text-ink-soft">Adjudicatario {s.position}</span>
          <span className="font-semibold">{supplierTitle(s)}</span>
          <R011Chip kind={s.state_kind} label={s.state_label} />
        </summary>
        <div className="border-t border-rule px-3 py-3 text-sm">
          {s.supplier_id && <p className="mb-2"><Link href={hrefSupplier(s.supplier_id)}>Ficha de la empresa</Link></p>}
          <p>{s.summary}</p>
          <Reasons items={s.reasons} title="Motivos" />
          {h && (
            <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 sm:grid-cols-4">
              <div><dt className="text-xs text-ink-soft">Adjudicaciones previas observadas</dt><dd className="num">{h.prior_total ?? "—"}</dd></div>
              <div><dt className="text-xs text-ink-soft">Al mismo comprador</dt><dd className="num">{h.prior_same_buyer ?? "—"}</dd></div>
              <div><dt className="text-xs text-ink-soft">En la misma división CPV</dt><dd className="num">{h.prior_same_cpv ?? "—"}</dd></div>
              <div><dt className="text-xs text-ink-soft">Previas sin CPV</dt><dd className="num">{h.prior_without_cpv ?? "—"}</dd></div>
            </dl>
          )}
          {s.antecedents.length > 0 && (
            <div className="mt-3">
              <p className="text-xs font-semibold text-ink-soft">
                Antecedentes relevantes{" "}
                {s.antecedents_total !== null && s.antecedents_total > s.antecedents_shown ? (
                  <>(los <span className="num">{s.antecedents_shown}</span> más recientes de <span className="num">{s.antecedents_total}</span>)</>
                ) : <>(<span className="num">{s.antecedents_shown}</span>)</>}
              </p>
              <ul className="mt-1 space-y-0.5">
                {s.antecedents.map((a, i) => (
                  <li key={i} className="text-sm" data-testid="r011-antecedent">
                    <span className="num">{fmtDate(a.ref_date)}</span> ·{" "}
                    {[a.same_buyer && "mismo comprador", a.same_cpv && "misma división CPV"].filter(Boolean).join(" y ")}
                    {" · "}
                    {a.published && a.process_id ? (
                      <Link href={hrefProcess(a.process_id)} className="break-all font-mono text-xs">{a.process_id}</Link>
                    ) : <span className="text-ink-soft">expediente de una fuente no publicada en el portal</span>}
                    {a.source_label && <span className="text-xs text-ink-soft"> ({a.source_label})</span>}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </details>
    </li>
  );
}

function Legend({ r }: { r: ProcessR011 }) {
  return (
    <div className="mt-8">
      <h4 className="text-sm">Estados posibles</h4>
      <ul className="mt-2 space-y-2 text-sm" aria-label="Leyenda de estados de R011">
        {r.legend.map((l) => (
          <li key={l.state} className="flex flex-col gap-1 sm:flex-row sm:items-start sm:gap-3">
            <span className="shrink-0 sm:w-72"><R011Chip kind={l.kind} label={l.label} /></span>
            <span className="text-ink-soft">{l.summary}</span>
          </li>
        ))}
      </ul>
      <p className="mt-3 max-w-prose text-xs text-ink-soft" data-testid="r011-verified-note">{r.verified_note}</p>
    </div>
  );
}

function Result({ r }: { r: R011Available }) {
  const p = r.process;
  const multi = r.suppliers.length > 1;
  return (
    <>
      {r.preview && (
        <p className="mb-4 inline-block border-2 border-warn bg-warn-soft px-3 py-1 text-xs font-bold uppercase tracking-wide text-warn" role="status">
          Vista previa interna — no publicable
        </p>
      )}
      <div className="border-t-2 border-ink pt-3" data-testid="r011-process" data-state={p.state}>
        <p className="eyebrow">Estado del expediente</p>
        <p className="mt-2"><R011Chip kind={p.state_kind} label={p.state_label} /></p>
        <p className="mt-2 max-w-prose text-sm">{p.summary}</p>
        <Reasons items={p.reasons} title="Motivos" />
        {p.state === "sin_antecedentes_observados" && (
          <p className="mt-3 max-w-prose border-l-4 border-accent pl-3 text-sm" data-testid="r011-observed-note">{r.interpretation}</p>
        )}
      </div>

      {(p.window || p.buyer || p.sector) && (
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {p.window && (
            <div className="border-t border-rule pt-2">
              <p className="text-xs text-ink-soft">Ventana analizada</p>
              <p className="num text-sm font-semibold">{fmtDate(p.window.start)} – {fmtDate(p.window.end)}</p>
              <p className="text-xs text-ink-soft">Tres años anteriores a la adjudicación o formalización.</p>
            </div>
          )}
          {p.buyer && <CoverageBlock title="Cobertura del comprador" c={p.buyer.coverage} hint={p.buyer.basis_label} />}
          {p.sector && <CoverageBlock title="Cobertura sectorial (nacional)" c={p.sector.coverage} />}
        </div>
      )}

      {r.suppliers.length > 0 && (
        <div className="mt-8">
          <h4 className="text-sm">Diagnóstico por proveedor</h4>
          {multi && (
            <p className="mt-1 max-w-prose text-xs text-ink-soft">
              El expediente toma el estado más relevante para revisión de entre sus proveedores. Cada proveedor conserva su propio
              diagnóstico: despliegue cada uno para consultarlo.
            </p>
          )}
          <ul className="mt-2 space-y-2">
            {r.suppliers.map((s) => <SupplierItem key={s.position} s={s} open={!multi} />)}
          </ul>
        </div>
      )}

      {p.v1_status && (
        <p className="mt-6 text-xs text-ink-soft">
          Referencia histórica: R011 v1 dio <strong>{p.v1_status.replace(/_/g, " ")}</strong> para este expediente.
        </p>
      )}
      <p className="mt-2 text-xs text-ink-soft">
        Calculado el <span className="num">{fmtDateTime(r.run.computed_at)}</span> sobre la ejecución <span className="font-mono">{r.run.id}</span> ·{" "}
        {r.run.buyer_rule_label} · huella <span className="font-mono">{r.run.fingerprint.slice(0, 12)}…</span> ·{" "}
        <span className="num">{r.run.attestations}</span> atestaciones de cobertura
      </p>
    </>
  );
}

export default function R011Panel({ r011 }: { r011: ProcessR011 | null }) {
  return (
    <div className="mt-12 border border-ink bg-paper-deep p-5" id="r011" data-testid="r011-panel">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="text-base">{r011?.name ?? "Novedad de proveedor en emergencia (R011 v2)"}</h3>
        <span className="border border-warn px-1.5 py-0.5 text-[0.7rem] font-semibold uppercase tracking-wide text-warn">Diagnóstico candidato</span>
        <span className="border border-ink px-1.5 py-0.5 text-[0.7rem] font-semibold uppercase tracking-wide" data-testid="r011-outside-irc">Fuera del IRC</span>
      </div>
      {!r011 ? (
        <p className="mt-3 text-sm">No se pudo cargar el diagnóstico R011 en este momento. El resto de la ficha no se ve afectado.</p>
      ) : (
        <>
          <p className="mt-2 max-w-prose text-sm">{r011.independence_note}</p>
          <p className="mt-1 max-w-prose text-xs text-ink-soft">{r011.disclaimer}</p>
          <div className="mt-5">
            {r011.available ? <Result r={r011} /> : (
              <div className="callout-info" role="note" data-testid="r011-unavailable">
                <p className="font-semibold">Diagnóstico no disponible para este expediente</p>
                {r011.message && <p className="mt-1">{r011.message}</p>}
              </div>
            )}
          </div>
          <details className="mt-6">
            <summary className="cursor-pointer text-sm text-accent">Qué significa cada estado</summary>
            <Legend r={r011} />
          </details>
        </>
      )}
    </div>
  );
}
