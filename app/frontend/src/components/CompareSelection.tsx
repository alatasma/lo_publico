"use client";

import { useCallback, useEffect, useState } from "react";
import { compareHref } from "@/lib/compare";

/** Selección de expedientes para comparar. Se guarda solo en este navegador (localStorage), sin datos personales: únicamente
 *  identificadores de expediente. Máximo MAX expedientes. */
const KEY = "lp-compare-v1";
const EVT = "lp-compare-change";
export const MAX = 6;

function read(): string[] {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(v) ? v.filter((x) => typeof x === "string").slice(0, MAX) : [];
  } catch {
    return [];
  }
}

function write(ids: string[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(ids.slice(0, MAX)));
  } catch {
    /* almacenamiento no disponible: la selección no se conserva */
  }
  window.dispatchEvent(new Event(EVT));
}

function useSelection() {
  const [ids, setIds] = useState<string[]>([]);
  useEffect(() => {
    const sync = () => setIds(read());
    sync();
    window.addEventListener(EVT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EVT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const toggle = useCallback((id: string) => {
    const cur = read();
    write(cur.includes(id) ? cur.filter((x) => x !== id) : cur.length >= MAX ? cur : [...cur, id]);
  }, []);
  const clear = useCallback(() => write([]), []);
  return { ids, toggle, clear };
}

export function CompareToggle({ id, label }: { id: string; label?: string }) {
  const { ids, toggle } = useSelection();
  const on = ids.includes(id);
  const full = !on && ids.length >= MAX;
  return (
    <label className={`inline-flex cursor-pointer items-center gap-1 text-xs ${full ? "text-ink-soft" : ""}`} title={full ? `Máximo ${MAX} expedientes` : undefined}>
      <input type="checkbox" checked={on} disabled={full} onChange={() => toggle(id)} data-testid="compare-toggle" />
      <span>{label ?? "Comparar"}</span>
    </label>
  );
}

export function CompareTray() {
  const { ids, clear } = useSelection();
  if (ids.length === 0) return null;
  return (
    <div className="fixed inset-x-0 bottom-0 z-40 border-t-2 border-ink bg-white/95 px-4 py-3 shadow-lg" role="region" aria-label="Selección para comparar" data-testid="compare-tray">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 text-sm">
        <span><strong className="num" data-testid="compare-count">{ids.length}</strong> de {MAX} expedientes seleccionados para comparar</span>
        <span className="flex items-center gap-4">
          <span className="flex items-center gap-2 text-xs" data-testid="export-selection">
            <span className="text-ink-soft">Exportar:</span>
            {(["csv", "xlsx", "pdf"] as const).map((f) => (
              <a key={f} download data-format={f} href={`/api/v1/risk/export/selection.${f}?${ids.map((i) => `id=${encodeURIComponent(i)}`).join("&")}`}>{f.toUpperCase()}</a>
            ))}
          </span>
          <button type="button" onClick={clear} className="text-ink-soft underline">Vaciar selección</button>
          {ids.length >= 2 ? (
            <a className="btn no-underline" href={compareHref(ids)} data-testid="compare-go">Comparar {ids.length} expedientes →</a>
          ) : (
            <span className="text-ink-soft">Selecciona al menos 2</span>
          )}
        </span>
      </div>
    </div>
  );
}

/** En la página de comparación: sincroniza la selección guardada con los expedientes mostrados. */
export function CompareSync({ ids }: { ids: string[] }) {
  useEffect(() => {
    write(ids);
  }, [ids]);
  return null;
}
