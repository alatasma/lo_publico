import { NextResponse, type NextRequest } from "next/server";

/** Pasa la ruta y la consulta a los componentes de servidor (x-lp-path, x-lp-search). La exigencia de sesión se aplica en el layout
 *  raíz (redirect() de Next conserva el host del navegador) y, de verdad, en la API en cada petición. */
export function middleware(req: NextRequest) {
  const headers = new Headers(req.headers);
  headers.set("x-lp-path", req.nextUrl.pathname);
  headers.set("x-lp-search", req.nextUrl.search);
  return NextResponse.next({ request: { headers } });
}

export const config = { matcher: ["/((?!api/|_next/|favicon|maplibre/|.*\\.(?:png|svg|ico|woff2?|css|js|mjs|json|geojson)$).*)"] };
