"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Geometry, ProvinceCount, Provinces } from "@/lib/types";
import { fmtInt, fmtPct } from "@/lib/format";

// El worker se sirve en local (public/maplibre) para no depender de import.meta.url del bundler.
maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");

const RAMP = ["#e6efe9", "#b9d6cb", "#7fb3a2", "#3f8a75", "#0b5d4b"];

function breaksFor(max: number): number[] {
  return [0.2, 0.4, 0.6, 0.8].map((f) => Math.max(1, Math.round(max * f)));
}

function bounds(g: Geometry): [number, number, number, number] {
  let minX = 180, minY = 90, maxX = -180, maxY = -90;
  const walk = (c: unknown): void => {
    if (Array.isArray(c) && typeof c[0] === "number") {
      const [x, y] = c as number[];
      minX = Math.min(minX, x); maxX = Math.max(maxX, x);
      minY = Math.min(minY, y); maxY = Math.max(maxY, y);
    } else if (Array.isArray(c)) c.forEach(walk);
  };
  g.features.forEach((f) => walk((f.geometry as { coordinates: unknown }).coordinates));
  return [minX, minY, maxX, maxY];
}

interface Props {
  region: string;
  regionName: string;
  geometry: Geometry;
  initial: Provinces;
  contractTypes: string[];
  yearMin: number;
  yearMax: number;
}

export default function TerritoryExplorer({ region, regionName, geometry, initial, contractTypes, yearMin, yearMax }: Props) {
  const [data, setData] = useState<Provinces>(initial);
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [ctype, setCtype] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [mapError, setMapError] = useState<string | null>(null);

  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const readyRef = useRef(false);
  const dataRef = useRef(data);
  dataRef.current = data;

  const max = useMemo(() => Math.max(1, ...data.provinces.map((p) => p.n_processes)), [data]);
  const brk = useMemo(() => breaksFor(max), [max]);
  const selectedP: ProvinceCount | undefined = data.provinces.find((p) => p.code === selected);

  const featureData = useCallback(
    (d: Provinces): GeoJSON.FeatureCollection => ({
      type: "FeatureCollection",
      features: geometry.features.map((f) => {
        const code = (f.properties as { ine_province: string }).ine_province;
        const n = d.provinces.find((p) => p.code === code)?.n_processes ?? 0;
        return { ...f, properties: { ...f.properties, n } };
      }),
    }),
    [geometry],
  );

  // Inicializa el mapa: solo fondo + GeoJSON, sin teselas ni glifos remotos.
  useEffect(() => {
    if (!container.current) return;
    let map: maplibregl.Map;
    try {
      const b = bounds(geometry);
      map = new maplibregl.Map({
        container: container.current,
        style: {
          version: 8,
          sources: {},
          layers: [{ id: "bg", type: "background", paint: { "background-color": "#eef1ee" } }],
        },
        bounds: b,
        fitBoundsOptions: { padding: 24 },
        attributionControl: { customAttribution: geometry.attribution },
        cooperativeGestures: true,
        dragRotate: false,
        pitchWithRotate: false,
        keyboard: false,
      });
    } catch {
      setMapError("Tu navegador no puede mostrar el mapa (se necesita WebGL). La tabla inferior contiene los mismos datos.");
      return;
    }
    mapRef.current = map;
    map.touchZoomRotate.disableRotation();
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 8 });

    map.on("load", () => {
      map.addSource("prov", { type: "geojson", data: featureData(dataRef.current) });
      map.addLayer({
        id: "prov-fill",
        type: "fill",
        source: "prov",
        paint: {
          "fill-color": stepExpr(max_(dataRef.current)),
          "fill-opacity": 1,
        },
      });
      map.addLayer({ id: "prov-line", type: "line", source: "prov", paint: { "line-color": "#16130f", "line-width": 1 } });
      map.addLayer({
        id: "prov-sel", type: "line", source: "prov", filter: ["==", ["get", "ine_province"], ""],
        paint: { "line-color": "#16130f", "line-width": 3.5 },
      });
      readyRef.current = true;
    });

    const props = (e: maplibregl.MapMouseEvent) => map.queryRenderedFeatures(e.point, { layers: ["prov-fill"] })[0]?.properties as { ine_province: string; name: string; n: number } | undefined;

    map.on("mousemove", (e) => {
      const p = props(e);
      map.getCanvas().style.cursor = p ? "pointer" : "";
      if (p) {
        popup.setLngLat(e.lngLat).setHTML(`<strong>${p.name}</strong><br/>${fmtInt(Number(p.n))} procesos`).addTo(map);
      } else popup.remove();
    });
    map.on("mouseout", () => popup.remove());
    map.on("click", (e) => {
      const p = props(e);
      setSelected(p ? p.ine_province : null);
    });

    return () => {
      popup.remove();
      map.remove();
      mapRef.current = null;
      readyRef.current = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Actualiza coloreado cuando cambian los datos.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !readyRef.current) return;
    (map.getSource("prov") as maplibregl.GeoJSONSource | undefined)?.setData(featureData(data));
    map.setPaintProperty("prov-fill", "fill-color", stepExpr(max));
  }, [data, max, featureData]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !readyRef.current) return;
    map.setFilter("prov-sel", ["==", ["get", "ine_province"], selected ?? ""]);
  }, [selected]);

  async function apply(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    const sp = new URLSearchParams({ region });
    if (yearFrom) sp.set("year_from", yearFrom);
    if (yearTo) sp.set("year_to", yearTo);
    if (ctype) sp.set("contract_type", ctype);
    try {
      const res = await fetch(`/api/v1/territory/provinces?${sp.toString()}`);
      if (!res.ok) throw new Error(String(res.status));
      setData((await res.json()) as Provinces);
    } catch {
      setError("No se pudieron cargar los datos del territorio con ese filtro.");
    } finally {
      setLoading(false);
    }
  }

  const total = data.provinces.reduce((s, p) => s + p.n_processes, 0);

  return (
    <div>
      <form onSubmit={apply} className="grid gap-3 border-y border-ink py-4 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_2fr_auto] lg:items-end" aria-label="Filtros del mapa">
        <div>
          <label htmlFor="t-from" className="label">Año desde</label>
          <input id="t-from" type="number" min={yearMin} max={yearMax} value={yearFrom} onChange={(e) => setYearFrom(e.target.value)} className="field" placeholder={String(yearMin)} />
        </div>
        <div>
          <label htmlFor="t-to" className="label">Año hasta</label>
          <input id="t-to" type="number" min={yearMin} max={yearMax} value={yearTo} onChange={(e) => setYearTo(e.target.value)} className="field" placeholder={String(yearMax)} />
        </div>
        <div>
          <label htmlFor="t-type" className="label">Tipo de contrato</label>
          <select id="t-type" value={ctype} onChange={(e) => setCtype(e.target.value)} className="field">
            <option value="">Todos</option>
            {contractTypes.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <button type="submit" className="btn" disabled={loading}>{loading ? "Cargando…" : "Aplicar"}</button>
      </form>
      {error && <p role="alert" className="callout mt-3">{error}</p>}

      <div className="mt-6 grid gap-8 lg:grid-cols-[3fr_2fr]" aria-busy={loading}>
        <div>
          {mapError ? (
            <p className="callout">{mapError}</p>
          ) : (
            <div
              ref={container}
              role="application"
              aria-label={`Mapa de ${regionName} por provincias, coloreado según el número de procesos. La tabla inferior ofrece los mismos datos.`}
              className="h-[26rem] w-full border border-ink lg:h-[32rem]"
            />
          )}
          <div className="mt-3" aria-label="Leyenda del mapa">
            <p className="eyebrow mb-1">Procesos por provincia ({data.period})</p>
            <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs num">
              {RAMP.map((c, i) => {
                const lo = i === 0 ? 0 : brk[i - 1] + 1;
                const hi = i === RAMP.length - 1 ? null : brk[i];
                return (
                  <li key={c} className="flex items-center gap-1.5">
                    <span aria-hidden="true" className="inline-block h-3 w-5 border border-ink" style={{ background: c }} />
                    {hi === null ? `más de ${fmtInt(brk[3])}` : `${fmtInt(lo)}–${fmtInt(hi)}`}
                  </li>
                );
              })}
            </ul>
          </div>
        </div>

        <aside aria-live="polite" className="border-t-2 border-ink pt-3">
          <h2 className="!text-xl">{selectedP ? selectedP.name : "Detalle de la provincia"}</h2>
          {selectedP ? (
            <dl className="mt-3 space-y-2 text-sm">
              <div><dt className="eyebrow">Procesos con lugar de ejecución en la provincia</dt><dd className="num font-serif text-3xl font-bold">{fmtInt(selectedP.n_processes)}</dd></div>
              <div><dt className="eyebrow">Peso sobre el total del periodo</dt><dd className="num">{fmtPct(selectedP.n_processes / data.denominator)} de {fmtInt(data.denominator)} procesos</dd></div>
              <div><dt className="eyebrow">Código INE de provincia</dt><dd className="font-mono">{selectedP.code}</dd></div>
            </dl>
          ) : (
            <p className="mt-2 text-sm text-ink-soft">Pasa el cursor o haz clic sobre una provincia del mapa, o usa los botones de la tabla.</p>
          )}
          <div className="mt-6 border-t border-rule pt-3 text-sm">
            <p className="eyebrow">Sin provincia identificable</p>
            <p className="num font-serif text-3xl font-bold">{fmtInt(data.without_province)}</p>
            <p className="mt-1 text-xs text-ink-soft">Procesos que no declaran lugar de ejecución, lo declaran solo a nivel de comunidad o fuera de ella. No aparecen en el mapa.</p>
          </div>
        </aside>
      </div>

      <section className="mt-10" aria-labelledby="t-table-h">
        <h2 id="t-table-h" className="!text-xl">Tabla de datos por provincia</h2>
        <div className="mt-3 overflow-x-auto">
          <table className="tbl">
            <caption className="sr-only">Procesos por provincia de ejecución, periodo {data.period}</caption>
            <thead><tr><th scope="col">Provincia</th><th scope="col" className="text-right">Procesos</th><th scope="col" className="text-right">% del total</th><th scope="col"><span className="sr-only">Acción</span></th></tr></thead>
            <tbody>
              {data.provinces.map((p) => (
                <tr key={p.code} aria-selected={selected === p.code}>
                  <th scope="row" className="!border-b !border-rule !bg-transparent !px-2 !py-2 text-sm font-normal normal-case tracking-normal text-ink">{p.name}</th>
                  <td className="num text-right">{fmtInt(p.n_processes)}</td>
                  <td className="num text-right text-ink-soft">{fmtPct(p.n_processes / data.denominator)}</td>
                  <td className="text-right"><button type="button" className="text-accent underline" onClick={() => setSelected(p.code)}>Ver detalle<span className="sr-only"> de {p.name}</span></button></td>
                </tr>
              ))}
              <tr>
                <th scope="row" className="!border-b !border-rule !bg-transparent !px-2 !py-2 text-sm font-normal normal-case tracking-normal text-ink">Sin provincia identificable</th>
                <td className="num text-right">{fmtInt(data.without_province)}</td>
                <td className="num text-right text-ink-soft">{fmtPct(data.without_province / data.denominator)}</td>
                <td />
              </tr>
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-xs text-ink-soft num">
          Base: {fmtInt(data.denominator)} procesos en el periodo {data.period}{data.contract_type ? `, tipo «${data.contract_type}»` : ""}.
          Suma de provincias: {fmtInt(total)}; el resto ({fmtInt(data.without_province)}) no tiene provincia.
        </p>
      </section>
    </div>
  );
}

function max_(d: Provinces) {
  return Math.max(1, ...d.provinces.map((p) => p.n_processes));
}

function stepExpr(max: number): maplibregl.ExpressionSpecification {
  const b = breaksFor(max);
  return ["step", ["get", "n"], RAMP[0], b[0] + 1, RAMP[1], b[1] + 1, RAMP[2], b[2] + 1, RAMP[3], b[3] + 1, RAMP[4]] as maplibregl.ExpressionSpecification;
}
