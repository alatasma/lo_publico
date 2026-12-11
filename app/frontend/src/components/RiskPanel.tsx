import Link from "@/components/RLink";
import type { ReactNode } from "react";
import { AMOUNT_KEY, fmtDateTime, fmtEuro, fmtPct, hrefProcess } from "@/lib/format";
import { ChipLegend, StatusChip } from "@/components/RiskChips";
import type {
  NotEvaluableKind, ProcessRisk, RiskAvailable, RiskBreakdown, RiskFamilies, RiskMethodology, RiskSignal, RiskTraceability, RuleLevel,
} from "@/lib/types";

export const FAMILY_LABELS: Record<string, string> = {
  competencia: "Competencia",
  concentracion: "Concentración",
  importe_umbral: "Importe y umbrales",
  temporal: "Patrón temporal",
  modificaciones: "Modificaciones",
  precio: "Precio",
};

const nf = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 3 });

function humanize(key: string): string {
  const s = key.replace(/_/g, " ").trim();
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function looksLikeId(v: unknown): v is string {
  return typeof v === "string" && /^[a-z0-9_]+:[A-Za-z0-9_.-]+$/i.test(v);
}

function renderValue(key: string, v: unknown): ReactNode {
  if (v === null || v === undefined) return <span className="text-ink-soft">sin dato</span>;
  if (typeof v === "number") return <span className="num">{AMOUNT_KEY.test(key) ? fmtEuro(v) : nf.format(v)}</span>;
  if (typeof v === "boolean") return v ? "Sí" : "No";
  if (typeof v === "string") {
    if (looksLikeId(v) && /id/.test(key)) return <Link href={hrefProcess(v)} className="break-all font-mono text-xs">{v}</Link>;
    return v;
  }
  if (Array.isArray(v)) {
    if (v.length === 0) return <span className="text-ink-soft">ninguno</span>;
    return (
      <ul className="space-y-0.5">
        {v.map((x, i) => (
          <li key={i}>
            {looksLikeId(x) ? <Link href={hrefProcess(x)} className="break-all font-mono text-xs">{x}</Link> : renderValue(key, x)}
          </li>
        ))}
      </ul>
    );
  }
  if (typeof v === "object") return <FlatList data={v as Record<string, unknown>} />;
  return String(v);
}

function FlatList({ data }: { data: Record<string, unknown> }) {
  const entries = Object.entries(data);
  if (entries.length === 0) return <span className="text-ink-soft">sin datos</span>;
  return (
    <dl className="grid gap-x-4 gap-y-1 sm:grid-cols-[minmax(10rem,14rem)_1fr]">
      {entries.map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="text-xs text-ink-soft">{humanize(k)}</dt>
          <dd className="break-words text-sm">{renderValue(k, v)}</dd>
        </div>
      ))}
    </dl>
  );
}

export function LevelBadge({ level, label }: { level?: RuleLevel; label?: string }) {
  if (!level) return null;
  const cls = level === "estable" ? "border-ink text-ink" : level === "experimental" ? "border-warn text-warn" : "border-rule text-ink-soft";
  return (
    <span className={`inline-block whitespace-nowrap border px-1.5 py-0.5 text-[0.7rem] font-semibold uppercase tracking-wide ${cls}`} title="Nivel de madurez de la regla">
      Regla {(label ?? level).toLowerCase()}
    </span>
  );
}

function Explanation({ s }: { s: RiskSignal }) {
  const e = s.explanation;
  if (!e) return null;
  const rows: [string, string | null][] = [
    ["Qué mide", e.what_it_measures],
    ["Por qué puede merecer revisión", e.why_it_matters],
    ["Cuándo se activa", e.activation_threshold],
    ["Con qué se compara", e.comparison_group],
    ["Periodo de referencia", e.reference_period],
    ["Cálculo", e.formula],
    ["Limitaciones conocidas", e.limitations],
    ["Estado de validación", e.validation_note],
    ["Qué no significa", e.what_it_does_not_mean],
  ];
  return (
    <dl className="grid gap-x-4 gap-y-1.5 sm:grid-cols-[minmax(10rem,13rem)_1fr]">
      {rows.filter(([, v]) => v).map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="text-xs text-ink-soft">{k}</dt>
          <dd className="text-sm">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

function SignalItem({ s }: { s: RiskSignal }) {
  const hasDetail = (s.evidence && Object.keys(s.evidence).length > 0) || (s.comparison && Object.keys(s.comparison).length > 0);
  return (
    <li className="border-t border-rule py-3" id={`senal-${s.indicator}`}>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="font-mono text-xs text-ink-soft">{s.indicator}</span>
        <strong>{s.name}</strong>
        <span className="text-xs text-ink-soft">· {FAMILY_LABELS[s.family] ?? s.family}</span>
        <StatusChip status={s.status} />
        <LevelBadge level={s.explanation?.level} label={s.explanation?.level_label} />
      </div>
      <p className="mt-1 max-w-prose text-sm">
        <span className="text-ink-soft">{s.status === "no_evaluable" ? "Motivo: " : "Resultado: "}</span>{s.reason}
      </p>
      {s.intensity !== null && s.intensity !== undefined && (
        <p className="mt-1 text-xs">
          Intensidad de la señal: <span className="num font-semibold">{nf.format(s.intensity)}</span> <span className="text-ink-soft">(escala 0–1)</span>
        </p>
      )}
      {s.explanation && (
        <details className="mt-2">
          <summary className="cursor-pointer text-sm text-accent">Qué significa este indicador</summary>
          <div className="mt-2 border-l-2 border-rule pl-3"><Explanation s={s} /></div>
        </details>
      )}
      {hasDetail && (
        <details className="mt-2">
          <summary className="cursor-pointer text-sm text-accent">Evidencia y comparación de este expediente</summary>
          <div className="mt-2 space-y-3 border-l-2 border-rule pl-3">
            {s.evidence && Object.keys(s.evidence).length > 0 && (
              <div><h5 className="eyebrow mb-1">Evidencia</h5><FlatList data={s.evidence} /></div>
            )}
            {s.comparison && Object.keys(s.comparison).length > 0 && (
              <div><h5 className="eyebrow mb-1">Comparación</h5><FlatList data={s.comparison} /></div>
            )}
          </div>
        </details>
      )}
    </li>
  );
}

function SignalGroup({ title, items, empty, intro }: { title: string; items: RiskSignal[]; empty: string; intro?: string }) {
  return (
    <div className="mt-8">
      <h3 className="text-base">{title} <span className="num text-ink-soft">({items.length})</span></h3>
      {intro && <p className="mt-1 max-w-prose text-sm text-ink-soft">{intro}</p>}
      {items.length === 0 ? <p className="mt-2 text-sm text-ink-soft">{empty}</p> : (
        <ul className="mt-2">{items.map((s) => <SignalItem key={s.indicator} s={s} />)}</ul>
      )}
    </div>
  );
}

const KIND_INTRO: Record<NotEvaluableKind, string> = {
  no_aplica: "La regla no está pensada para este tipo de expediente (por ejemplo, un indicador de competencia en un contrato menor). No indica ningún problema en los datos.",
  datos_insuficientes: "La regla sería aplicable, pero faltan datos o el grupo de comparación no es válido.",
  no_implementado: "Definido en la metodología, pero no se calcula con los datos disponibles.",
  otro: "Motivo no clasificado.",
};

function NotEvaluable({ r }: { r: RiskAvailable }) {
  const groups = r.not_evaluable_groups;
  if (!groups) return <SignalGroup title="No evaluables" items={r.not_evaluable} empty="Todos los indicadores pudieron evaluarse." />;
  const by = Object.fromEntries(r.not_evaluable.map((s) => [s.indicator, s]));
  return (
    <div className="mt-8">
      <h3 className="text-base">No evaluables <span className="num text-ink-soft">({r.not_evaluable.length})</span></h3>
      <p className="mt-1 max-w-prose text-sm text-ink-soft">
        Un indicador no evaluable <strong>no cuenta como cero</strong>: queda fuera del cálculo. Si ninguna regla de una familia es evaluable, la familia no entra en el índice.
      </p>
      {groups.length === 0 && <p className="mt-2 text-sm text-ink-soft">Todos los indicadores pudieron evaluarse.</p>}
      {groups.map((g) => (
        <div key={g.kind} className="mt-5">
          <h4 className="text-sm font-semibold">{g.label} <span className="num text-ink-soft">({g.indicators.length})</span></h4>
          <p className="mt-0.5 max-w-prose text-xs text-ink-soft">{KIND_INTRO[g.kind]}</p>
          <ul className="mt-1">{g.indicators.map((i) => by[i] && <SignalItem key={i} s={by[i]} />)}</ul>
        </div>
      ))}
    </div>
  );
}

function ScoreBreakdown({ b, names }: { b: RiskBreakdown; names: Record<string, string> }) {
  const fmt = (v: number | null) => (v === null ? "—" : nf.format(v));
  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[36rem] text-sm">
          <thead>
            <tr className="border-b-2 border-ink text-left text-xs text-ink-soft">
              <th className="py-1.5 pr-3 font-semibold">Familia</th>
              <th className="py-1.5 pr-3 font-semibold">Indicadores y resultado</th>
              <th className="py-1.5 pr-3 text-right font-semibold">Puntuación de la familia (0–1)</th>
              <th className="py-1.5 text-right font-semibold">Aporta al IRC</th>
            </tr>
          </thead>
          <tbody>
            {b.families.map((f) => (
              <tr key={f.family} className={`border-b border-rule align-top ${f.evaluable ? "" : "text-ink-soft"}`}>
                <td className="py-2 pr-3 font-semibold">{FAMILY_LABELS[f.family] ?? f.family}</td>
                <td className="py-2 pr-3">
                  <ul className="space-y-1">
                    {f.indicators.map((i) => (
                      <li key={i.indicator} className="flex flex-wrap items-center gap-2">
                        <a href={`#senal-${i.indicator}`} className="font-mono text-xs">{i.indicator}</a>
                        <span className="text-xs">{names[i.indicator] ?? ""}</span>
                        <StatusChip status={i.status} />
                        {i.value !== null && <span className="num text-xs">{fmt(i.value)}</span>}
                        {f.determined_by === i.indicator && <span className="text-xs text-accent">← determina la familia</span>}
                      </li>
                    ))}
                  </ul>
                </td>
                <td className="num py-2 pr-3 text-right">{f.evaluable ? fmt(f.score) : "no evaluable"}</td>
                <td className="num py-2 text-right">{f.points === null ? "no cuenta" : `${nf.format(f.points)} pt`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-sm">
        {b.calculable ? (
          <>
            IRC = 100 × <span className="num">{nf.format(b.sum_of_family_scores)}</span> (suma de familias evaluables) ÷{" "}
            <span className="num">{b.families_evaluable}</span> familias evaluables ={" "}
            <strong className="num">{b.irc_recomputed !== null ? nf.format(b.irc_recomputed) : "—"}</strong>
          </>
        ) : (
          <>Solo <span className="num">{b.families_evaluable}</span> de <span className="num">{b.families_total}</span> familias son evaluables; hacen falta al menos <span className="num">{b.min_evaluable_families}</span>. El índice no se calcula.</>
        )}
      </p>
      <p className="mt-1 text-xs text-ink-soft">
        En cada familia cuenta solo la señal más intensa (las señales de una misma familia están correlacionadas y no se suman). Todas las familias pesan igual.
        Una señal activada aporta su intensidad; una regla evaluada sin señal aporta 0; una regla no evaluable no aporta nada.
      </p>
      {!b.consistent_with_stored && (
        <p className="callout mt-3 text-sm" role="alert">
          La reconstrucción de la puntuación ({b.irc_recomputed ?? "—"}) no coincide con la almacenada ({b.irc_stored ?? "—"}). Revise la trazabilidad.
        </p>
      )}
    </div>
  );
}

const CHECK_LABELS: Record<string, string> = {
  run_registered: "Ejecución registrada",
  methodology_version_matches: "Versión de la metodología coincide con la de la ejecución",
  methodology_sha256_matches: "Fichero de metodología idéntico al usado en el cálculo",
  code_sha256_matches: "Código de las reglas idéntico al usado en el cálculo",
};

function short(h?: string | null) {
  return h ? `${h.slice(0, 12)}…` : "—";
}

function Traceability({ t, signals }: { t: RiskTraceability; signals: RiskSignal[] }) {
  return (
    <div className="border border-ink bg-paper-deep p-5 text-sm">
      <dl className="grid gap-x-4 gap-y-1.5 sm:grid-cols-[minmax(12rem,16rem)_1fr]">
        <dt className="text-xs text-ink-soft">Ejecución del cálculo</dt>
        <dd><span className="font-mono">{t.run_id ?? "—"}</span>{t.run_schema && <span className="ml-2 font-mono text-xs text-ink-soft">({t.run_schema})</span>}{t.frozen && <span className="ml-2 text-xs">· congelada (no se recalcula)</span>}</dd>
        <dt className="text-xs text-ink-soft">Calculado el</dt>
        <dd className="num">{fmtDateTime(t.calculated_at)}</dd>
        <dt className="text-xs text-ink-soft">Versión de las reglas</dt>
        <dd><span className="font-mono">{t.methodology_version ?? "—"}</span> <span className="inline-block whitespace-nowrap border border-warn px-1.5 py-0.5 text-[0.7rem] font-semibold uppercase tracking-wide text-warn" title="Nivel de madurez del índice compuesto">
          Índice {t.composite_level === "experimental" ? "experimental" : t.composite_level}
        </span></dd>
        {t.composite_note && (<><dt className="text-xs text-ink-soft">Alcance</dt><dd>{t.composite_note}</dd></>)}
        <dt className="text-xs text-ink-soft">Datos de entrada</dt>
        <dd className="font-mono">{t.input_release ?? "—"}</dd>
        <dt className="text-xs text-ink-soft">Huella de la metodología</dt>
        <dd className="font-mono text-xs" title={t.methodology_sha256_current}>{short(t.methodology_sha256_current)} <span className="font-sans text-ink-soft">({t.methodology_file})</span></dd>
        <dt className="text-xs text-ink-soft">Huella del código de reglas</dt>
        <dd className="font-mono text-xs" title={t.code_sha256_current}>{short(t.code_sha256_current)}</dd>
      </dl>
      <h4 className="mt-4 text-sm font-semibold">Comprobaciones de integridad {t.integrity_ok ? <span className="text-accent">· todas correctas</span> : <span className="text-warn">· con discrepancias</span>}</h4>
      <ul className="mt-1 space-y-0.5">
        {Object.entries(t.checks).map(([k, ok]) => (
          <li key={k}>{ok ? "✓" : "✗"} {CHECK_LABELS[k] ?? k}</li>
        ))}
      </ul>
      {!t.integrity_ok && (
        <p className="callout mt-3" role="alert">La metodología o el código actuales no son los usados en el cálculo: la explicación mostrada podría no corresponder a la puntuación.</p>
      )}
      <details className="mt-4">
        <summary className="cursor-pointer text-accent">Ficheros de cada regla</summary>
        <ul className="mt-2 space-y-0.5 text-xs">
          {signals.map((s) => (s.rule_files ?? []).map((f) => (
            <li key={s.indicator + f.path}><span className="font-mono">{s.indicator}</span> · <span className="font-mono">{f.path}</span> · <span className="font-mono" title={f.sha256}>{short(f.sha256)}</span></li>
          )))}
        </ul>
      </details>
    </div>
  );
}

function FamilyBars({ families }: { families: RiskFamilies }) {
  return (
    <ul className="space-y-2">
      {(Object.keys(FAMILY_LABELS) as (keyof RiskFamilies)[]).map((k) => {
        const v = families[k];
        return (
          <li key={k} className="grid grid-cols-[9rem_1fr_6.5rem] items-center gap-3 text-sm">
            <span>{FAMILY_LABELS[k]}</span>
            {v === null || v === undefined ? (
              <span className="text-xs text-ink-soft sm:col-span-2">no evaluable</span>
            ) : (
              <>
                <div className="h-3 bg-paper-deep" role="img" aria-label={`${FAMILY_LABELS[k]}: ${nf.format(v)} sobre 1`}>
                  <div className="h-3 bg-accent" style={{ width: `${Math.max(0, Math.min(1, v)) * 100}%` }} />
                </div>
                <span className="num text-right">{nf.format(v)} <span className="text-ink-soft">/ 1</span></span>
              </>
            )}
          </li>
        );
      })}
    </ul>
  );
}

function Results({ r }: { r: RiskAvailable }) {
  const sc = r.score;
  return (
    <>
      {r.preview && (
        <div className="mb-6 border-2 border-warn bg-warn-soft px-4 py-3 text-sm font-bold uppercase tracking-wide text-warn" role="status">
          Vista previa interna — no publicable
        </div>
      )}
      <div className="grid gap-8 md:grid-cols-3">
        <div className="border-t-2 border-ink pt-3">
          <p className="eyebrow">Índice de Riesgo en la Contratación (IRC)</p>
          {sc.calculable && sc.irc !== null ? (
            <p className="mt-1 font-serif text-5xl font-bold"><span className="num">{nf.format(sc.irc)}</span><span className="text-2xl text-ink-soft"> /100</span></p>
          ) : (
            <p className="mt-2 text-sm font-semibold">Índice no calculable: información insuficiente</p>
          )}
          {sc.message && <p className="mt-2 text-xs text-ink-soft">{sc.message}</p>}
          {sc.reliability_note && (
            <p className="mt-2 text-xs text-ink-soft">
              <strong>Fiabilidad {sc.reliability}:</strong> {sc.reliability_note}
            </p>
          )}
          <p className="mt-2 text-xs text-ink-soft">Intensidad de las señales estadísticas; no es una probabilidad.</p>
        </div>
        <div className="border-t-2 border-ink pt-3">
          <p className="eyebrow">Calidad de los datos</p>
          <p className="num mt-1 font-serif text-4xl font-semibold">{fmtPct(sc.data_quality)}</p>
          <p className="mt-2 text-xs text-ink-soft">Completitud y fiabilidad de los campos usados. Dimensión independiente del índice.</p>
        </div>
        <div className="border-t-2 border-ink pt-3">
          <p className="eyebrow">Cobertura del análisis</p>
          <p className="num mt-1 font-serif text-4xl font-semibold">{fmtPct(sc.coverage)}</p>
          <p className="mt-2 text-xs text-ink-soft">
            <span className="num">{Math.round(sc.coverage * 10)}</span> de 10 indicadores evaluables ·{" "}
            <span className="num">{sc.families_evaluable}</span> de 6 familias evaluables.
          </p>
        </div>
      </div>

      <div className="mt-10">
        <h3 className="text-base">Cómo se compone la puntuación</h3>
        <div className="mt-3">
          {r.breakdown ? (
            <ScoreBreakdown b={r.breakdown} names={Object.fromEntries([...r.activated, ...r.not_activated, ...r.not_evaluable].map((s) => [s.indicator, s.name]))} />
          ) : (
            <div className="max-w-2xl"><FamilyBars families={sc.families} /></div>
          )}
        </div>
      </div>

      <div className="mt-8"><ChipLegend /></div>
      <SignalGroup title="Señales detectadas" items={r.activated} empty="No se ha detectado ninguna señal estadística."
        intro="Patrones estadísticos que pueden justificar una revisión adicional. No prueban ninguna irregularidad." />
      <SignalGroup title="Evaluados sin señal" items={r.not_activated} empty="Ningún indicador evaluado sin señal." />
      <NotEvaluable r={r} />

      <p className="mt-8 max-w-prose border-l-4 border-accent pl-3 text-sm">{r.interpretation}</p>

      <div className="mt-10" id="trazabilidad-irc">
        <h3 className="text-base">Trazabilidad del cálculo</h3>
        <div className="mt-3">
          {r.traceability ? (
            <Traceability t={r.traceability} signals={[...r.activated, ...r.not_activated, ...r.not_evaluable]} />
          ) : (
            <p className="text-xs text-ink-soft">
              Calculado el <span className="num">{fmtDateTime(r.calculated_at)}</span> · ejecución <span className="font-mono">{r.run_id}</span> · metodología <span className="font-mono">{r.methodology_version}</span>
            </p>
          )}
        </div>
      </div>
    </>
  );
}

export default function RiskPanel({ risk, methodology }: { risk: ProcessRisk | null; methodology: RiskMethodology | null }) {
  if (!risk) {
    return (
      <div className="callout" role="note">
        <p>No se pudo cargar el análisis de señales de riesgo en este momento. El resto de la ficha no se ve afectado. Consulta la <Link href="/metodologia/riesgo">metodología del índice</Link>.</p>
      </div>
    );
  }
  return (
    <div>
      <aside className="border-2 border-ink bg-white p-4 text-sm" role="note" aria-label="Aviso sobre el índice">
        <p>{risk.disclaimer}</p>
        <p className="mt-2 text-xs text-ink-soft">
          Metodología <span className="font-mono">{risk.methodology_version}</span> · estado de publicación <strong>{risk.publication_status}</strong> ·{" "}
          <Link href="/metodologia/riesgo">Ver la metodología completa</Link>
        </p>
      </aside>
      <div className="mt-6">
        {risk.available ? (
          <Results r={risk} />
        ) : (
          <>
            <div className="callout-info" role="note">
              <p className="font-semibold">No publicado — pendiente de validación metodológica y jurídica</p>
              {risk.message && <p className="mt-1">{risk.message}</p>}
            </div>
            {methodology && methodology.indicators.length > 0 && (
              <div className="mt-6">
                <h3 className="text-base">Qué se analizará</h3>
                <p className="mt-1 text-sm text-ink-soft">Cuando se publique, el análisis evaluará estos {methodology.indicators.length} indicadores estadísticos:</p>
                <ul className="mt-2 grid gap-x-8 gap-y-1 text-sm sm:grid-cols-2">
                  {methodology.indicators.map((i) => (
                    <li key={i.id}><span className="font-mono text-xs text-ink-soft">{i.id}</span> {i.name}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
