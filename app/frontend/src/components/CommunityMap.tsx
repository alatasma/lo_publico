"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Geometry, RegionItem } from "@/lib/types";
import { fmtInt } from "@/lib/format";
import { CCAA_INE_TO_CODE, STATUS_LABEL } from "@/lib/regions";

maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");

const RAMP = ["#e6efe9", "#b9d6cb", "#7fb3a2", "#3f8a75", "#0b5d4b"];
const NO_DATA = "#ece7da";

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

/** Mapa de España por comunidad: cada provincia se colorea con el valor de su comunidad. Clic = abrir la comunidad. */
export default function CommunityMap({ geometry, regions, targetPath = "/" }: { geometry: Geometry; regions: RegionItem[]; targetPath?: string }) {
  const router = useRouter();
  const container = useRef<HTMLDivElement>(null);
  const [mapError, setMapError] = useState<string | null>(null);
  const byCode = useMemo(() => new Map(regions.map((r) => [r.code, r])), [regions]);
  const max = Math.max(1, ...regions.map((r) => r.published_processes));
  const brk = useMemo(() => [0.2, 0.4, 0.6, 0.8].map((f) => Math.max(1, Math.round(max * f))), [max]);
  const routerRef = useRef(router);
  routerRef.current = router;

  useEffect(() => {
    if (!container.current) return;
    let map: maplibregl.Map;
    try {
      map = new maplibregl.Map({
        container: container.current,
        style: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#eef1ee" } }] },
        bounds: bounds(geometry),
        fitBoundsOptions: { padding: 20 },
        attributionControl: { customAttribution: geometry.attribution },
        cooperativeGestures: true,
        dragRotate: false,
        pitchWithRotate: false,
        keyboard: false,
      });
    } catch {
      setMapError("Tu navegador no puede mostrar el mapa (se necesita WebGL). La tabla contiene los mismos datos.");
      return;
    }
    map.touchZoomRotate.disableRotation();
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 8 });
    const data: GeoJSON.FeatureCollection = {
      type: "FeatureCollection",
      features: geometry.features.map((f) => {
        const code = CCAA_INE_TO_CODE[(f.properties as { ccaa_ine: string }).ccaa_ine] ?? "";
        const r = byCode.get(code);
        return { ...f, properties: { ...f.properties, code, rname: r?.name ?? code, n: r?.published_processes ?? 0, status: r?.status ?? "" } };
      }),
    };
    map.on("load", () => {
      map.addSource("prov", { type: "geojson", data });
      map.addLayer({
        id: "fill", type: "fill", source: "prov",
        paint: {
          "fill-color": ["case", ["==", ["get", "n"], 0], NO_DATA,
            ["step", ["get", "n"], RAMP[0], brk[0] + 1, RAMP[1], brk[1] + 1, RAMP[2], brk[2] + 1, RAMP[3], brk[3] + 1, RAMP[4]]] as maplibregl.ExpressionSpecification,
        },
      });
      map.addLayer({ id: "line", type: "line", source: "prov", paint: { "line-color": "#16130f", "line-width": 0.6, "line-opacity": 0.6 } });
    });
    type P = { code: string; rname: string; n: number; status: string };
    const props = (e: maplibregl.MapMouseEvent) => map.queryRenderedFeatures(e.point, { layers: ["fill"] })[0]?.properties as P | undefined;
    map.on("mousemove", (e) => {
      const p = props(e);
      map.getCanvas().style.cursor = p ? "pointer" : "";
      if (p) {
        const body = Number(p.n) > 0 ? `${fmtInt(Number(p.n))} procesos publicados` : STATUS_LABEL[p.status] ?? "Sin datos";
        popup.setLngLat(e.lngLat).setHTML(`<strong>${p.rname}</strong><br/>${body}`).addTo(map);
      } else popup.remove();
    });
    map.on("mouseout", () => popup.remove());
    map.on("click", (e) => {
      const p = props(e);
      if (p?.code) routerRef.current.push(`${targetPath}?region=${p.code}`);
    });
    return () => { popup.remove(); map.remove(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div>
      {mapError ? (
        <p className="callout">{mapError}</p>
      ) : (
        <div ref={container} role="application"
             aria-label="Mapa de España por comunidades autónomas, coloreado según los procesos publicados. La tabla ofrece los mismos datos."
             className="h-[26rem] w-full border border-ink lg:h-[32rem]" />
      )}
      <div className="mt-3" aria-label="Leyenda del mapa">
        <p className="eyebrow mb-1">Procesos publicados por comunidad</p>
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs num">
          <li className="flex items-center gap-1.5">
            <span aria-hidden="true" className="inline-block h-3 w-5 border border-ink" style={{ background: NO_DATA }} />sin datos publicados
          </li>
          {RAMP.map((c, i) => {
            const lo = i === 0 ? 1 : brk[i - 1] + 1;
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
  );
}
