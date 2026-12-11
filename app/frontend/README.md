# LO PÚBLICO · frontend

Next.js 15 (App Router) + TypeScript + Tailwind CSS 3 + ECharts + MapLibre GL.
Consume la API existente (por defecto `http://127.0.0.1:8765`). Sin servicios de terceros en tiempo de ejecución:
tipografías locales (`@fontsource`), gráficos SVG, mapa sin teselas.

## Requisitos
Node 20+ y la API de LO PÚBLICO en marcha.

## Instalación y ejecución
```bash
cd app/frontend
npm install
cp .env.example .env.local        # opcional; LOPUBLICO_API_URL por defecto = http://127.0.0.1:8765
npm run dev                       # desarrollo en http://localhost:3000
npm run build && npm run start    # producción en http://localhost:3000
npm run lint
```

- Las páginas se renderizan en el servidor contra `LOPUBLICO_API_URL`.
- El navegador solo habla con Next: `/api/:path*` se reenvía a `${LOPUBLICO_API_URL}/api/:path*`
  (incluye `/api/v1/...`, `/api/docs` y `/api/openapi.json`).
- `npm run dev`/`build` copian el worker de MapLibre a `public/maplibre/` (script `copy-maplibre-worker`).

## Estructura
- `src/app/` rutas: `/`, `/contratos`, `/contratos/[id]`, `/organismos`, `/organismos/[id]`, `/empresas`,
  `/empresas/[id]`, `/territorio`, `/metodologia`, `/datos`, `error.tsx`, `not-found.tsx`.
- `src/components/` componentes (cabecera, pie, gráficos, mapa, filtros, tablas).
- `src/lib/api.ts` fetchers tipados; `src/lib/types.ts` tipos; `src/lib/format.ts` formato es-ES.
- Sistema visual: `docs/frontend/ui-system.md`.
