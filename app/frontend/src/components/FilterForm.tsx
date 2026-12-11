"use client";

import Link from "@/components/RLink";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

export interface Opt { value: string; label: string }

export interface FilterFormProps {
  values: Record<string, string>;
  provinces: Opt[];
  contractTypes: Opt[];
  procedures: Opt[];
  statuses: Opt[];
  sources: Opt[];
  bodyLabel?: string;
  supplierLabel?: string;
  riskAvailable?: boolean;
}

function Select({ name, label, value, options, any = "Todos" }: { name: string; label: string; value: string; options: Opt[]; any?: string }) {
  return (
    <div>
      <label htmlFor={`f-${name}`} className="label">{label}</label>
      <select id={`f-${name}`} name={name} defaultValue={value} className="field">
        <option value="">{any}</option>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </div>
  );
}

function Text({ name, label, value, type = "text", placeholder }: { name: string; label: string; value: string; type?: string; placeholder?: string }) {
  return (
    <div>
      <label htmlFor={`f-${name}`} className="label">{label}</label>
      <input id={`f-${name}`} name={name} type={type} defaultValue={value} placeholder={placeholder} className="field" autoComplete="off" />
    </div>
  );
}

export default function FilterForm(p: FilterFormProps) {
  const router = useRouter();
  const urlRegion = useSearchParams().get("region");
  const v = p.values;
  const [bodyId, setBodyId] = useState(v.body_id ?? "");
  const [supplierId, setSupplierId] = useState(v.supplier_id ?? "");
  const [open, setOpen] = useState(
    ["file_number", "body", "supplier", "year", "date_from", "date_to", "province", "contract_type", "procedure", "status", "is_minor", "source", "body_id", "supplier_id", "irc_min", "irc_max", "irc_calculable"].some((k) => v[k]),
  );

  function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const sp = new URLSearchParams();
    fd.forEach((val, key) => {
      const s = String(val).trim();
      if (s) sp.set(key, s);
    });
    if (urlRegion) sp.set("region", urlRegion);
    const qs = sp.toString();
    router.push(qs ? `/contratos?${qs}` : "/contratos");
  }

  return (
    <form action="/contratos" method="get" onSubmit={onSubmit} role="search" aria-label="Filtros de búsqueda de contratos" className="border-y border-ink py-4">
      <div className="grid gap-3 md:grid-cols-[1fr_auto] md:items-end">
        <Text name="q" label="Texto libre (objeto del contrato)" value={v.q ?? ""} type="search" placeholder="p. ej. material sanitario, limpieza, obras de reforma" />
        <div className="flex gap-2">
          <button type="submit" className="btn">Buscar</button>
          <Link href="/contratos" className="btn-ghost no-underline">Limpiar</Link>
        </div>
      </div>
      <details className="mt-3" open={open} onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)}>
        <summary className="text-sm font-semibold text-accent">Filtros avanzados</summary>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Text name="file_number" label="Expediente" value={v.file_number ?? ""} />
          <Text name="body" label="Organismo (nombre)" value={v.body ?? ""} />
          <Text name="supplier" label="Empresa adjudicataria (nombre)" value={v.supplier ?? ""} />
          <Text name="year" label="Año" value={v.year ?? ""} type="number" placeholder="2025" />
          <Text name="date_from" label="Desde" value={v.date_from ?? ""} type="date" />
          <Text name="date_to" label="Hasta" value={v.date_to ?? ""} type="date" />
          <Select name="province" label="Provincia (lugar de ejecución)" value={v.province ?? ""} options={p.provinces} />
          <Select name="contract_type" label="Tipo de contrato" value={v.contract_type ?? ""} options={p.contractTypes} />
          <Select name="procedure" label="Procedimiento" value={v.procedure ?? ""} options={p.procedures} />
          <Select name="status" label="Estado" value={v.status ?? ""} options={p.statuses} />
          <Select name="is_minor" label="Contrato menor" value={v.is_minor ?? ""} options={[{ value: "true", label: "Sí" }, { value: "false", label: "No" }]} />
          <Select name="source" label="Fuente" value={v.source ?? ""} options={p.sources} />
          {p.riskAvailable && (
            <>
              <Text name="irc_min" label="IRC mínimo (0–100)" value={v.irc_min ?? ""} type="number" placeholder="p. ej. 50" />
              <Text name="irc_max" label="IRC máximo (0–100)" value={v.irc_max ?? ""} type="number" placeholder="p. ej. 100" />
              <Select name="irc_calculable" label="Índice de riesgo" value={v.irc_calculable ?? ""} any="Todos" options={[
                { value: "true", label: "Con índice calculable" },
                { value: "false", label: "No calculable (información insuficiente)" },
              ]} />
            </>
          )}
          <Select name="sort" label="Ordenar por" value={v.sort ?? ""} any="Fecha (más recientes)" options={[
            { value: "fecha_asc", label: "Fecha (más antiguos)" },
            { value: "objeto", label: "Objeto (A–Z)" },
            { value: "expediente", label: "Expediente" },
            { value: "importe_desc", label: "Importe adjudicado (mayor primero)" },
            { value: "importe_asc", label: "Importe adjudicado (menor primero)" },
          ]} />
        </div>
        {(bodyId || supplierId) && (
          <div className="mt-3 flex flex-wrap gap-2 text-sm">
            {bodyId && (
              <span className="inline-flex items-center gap-2 border border-ink-soft bg-white px-2 py-1">
                Organismo: <strong>{p.bodyLabel ?? bodyId}</strong>
                <input type="hidden" name="body_id" value={bodyId} />
                <button type="button" onClick={() => setBodyId("")} aria-label="Quitar filtro de organismo" className="font-bold">×</button>
              </span>
            )}
            {supplierId && (
              <span className="inline-flex items-center gap-2 border border-ink-soft bg-white px-2 py-1">
                Empresa: <strong>{p.supplierLabel ?? supplierId}</strong>
                <input type="hidden" name="supplier_id" value={supplierId} />
                <button type="button" onClick={() => setSupplierId("")} aria-label="Quitar filtro de empresa" className="font-bold">×</button>
              </span>
            )}
          </div>
        )}
      </details>
    </form>
  );
}
