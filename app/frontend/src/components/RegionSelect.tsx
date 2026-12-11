"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import type { RegionItem } from "@/lib/types";

export default function RegionSelect({ regions }: { regions: RegionItem[] }) {
  const router = useRouter();
  const pathname = usePathname();
  const sp = useSearchParams();
  const current = sp.get("region")?.toUpperCase() ?? "";
  const sorted = [...regions].sort((a, b) => a.name.localeCompare(b.name, "es"));

  function onChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const next = new URLSearchParams(sp.toString());
    next.delete("page");
    // Los filtros que dependen del territorio (provincia, organismo, empresa) no se arrastran al cambiar de ámbito.
    next.delete("province");
    next.delete("body_id");
    next.delete("supplier_id");
    next.delete("source");
    if (e.target.value) next.set("region", e.target.value);
    else next.delete("region");
    const qs = next.toString();
    const to = qs ? `${pathname}?${qs}` : pathname;
    // /riesgo: navegación completa. La navegación cliente entre dos estados de esa ruta no se completaba en producción.
    if (pathname === "/riesgo") window.location.assign(to);
    else router.push(to);
  }

  return (
    <div className="flex items-center gap-2">
      <label htmlFor="region-select" className="eyebrow whitespace-nowrap">Ámbito</label>
      <select id="region-select" value={current} onChange={onChange} className="field !w-auto !py-1.5 text-sm" aria-describedby="region-hint">
        <option value="">Toda España</option>
        {sorted.map((r) => (
          <option key={r.code} value={r.code}>{r.name}{r.status === "publicado" ? " ●" : ""}</option>
        ))}
      </select>
      <span id="region-hint" className="hidden text-xs text-ink-soft sm:inline">● con datos publicados</span>
    </div>
  );
}
