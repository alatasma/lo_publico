import type {
  BodyDetail, BodyList, CpvResponse, Distribution, Geometry, Health, Methodology, Overview,
  Policy, ProcessDetail, ProcessList, ProcessR011, ProcessRisk, RiskExploreList, RiskExploreStats, RiskCompare, RiskBodyAnalysis, Provinces, RiskMethodology, SupplierDetail, SupplierList, Timeseries, TopBodies, RiskDistribution, RegionsResponse } from "./types";
import { toQuery } from "./format";
import type { AdminStatus, AdminUsers, AuditEntry, Me } from "./types";

export const API_BASE = process.env.LOPUBLICO_API_URL || "http://127.0.0.1:8765";

export class ApiError extends Error {
  status: number;
  code?: string;
  requestId?: string;
  constructor(status: number, message: string, code?: string, requestId?: string) {
    super(message);
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

type Params = Record<string, string | number | boolean | null | undefined>;

/** Rutas cuyo resultado depende del perfil (IRC, administración, sesión): nunca se guardan en la caché compartida de Next. */
const PRIVATE = /^\/(risk|admin|auth)\/|\/risk(\/r011)?(\?|$)|^\/stats\/risk-distribution/;

async function sessionHeader(): Promise<Record<string, string>> {
  const { cookies } = await import("next/headers");
  const t = (await cookies()).get("lp_session")?.value;
  return t ? { Cookie: `lp_session=${t}` } : {};
}

async function get<T>(path: string, params: Params = {}, revalidate = 120): Promise<T> {
  const url = `${API_BASE}/api/v1${path}${toQuery(params)}`;
  const headers: Record<string, string> = { Accept: "application/json", ...(await sessionHeader()) };
  let res: Response;
  try {
    // los datos públicos (iguales para cualquier sesión válida) pueden cachearse; los del IRC y la administración, no
    res = await fetch(url, PRIVATE.test(path) ? { cache: "no-store", headers } : { next: { revalidate }, headers });
  } catch {
    throw new ApiError(0, "No se pudo conectar con la API de LO PÚBLICO.");
  }
  if (res.status === 401) {
    // sesión caducada o no válida: a la página de acceso (salvo si ya estamos en ella o no había sesión que caducar)
    const { headers: h } = await import("next/headers");
    const onLogin = (await h()).get("x-lp-path") === "/acceso";
    if (headers.Cookie && !onLogin) {
      const { redirect } = await import("next/navigation");
      redirect("/acceso?caducada=1");
    }
    throw new ApiError(401, "Sesión no iniciada o caducada.", "auth_required");
  }
  if (res.status === 403) {
    const body = await res.json().catch(() => ({}));
    if (body?.code === "must_change_password") {
      const { headers: h } = await import("next/headers");
      if ((await h()).get("x-lp-path") !== "/cuenta") {
        const { redirect } = await import("next/navigation");
        redirect("/cuenta?primera=1");
      }
    }
    throw new ApiError(403, body?.code === "forbidden_role" ? "Su perfil no permite acceder a este contenido." : "Acceso no permitido.", body?.code);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, body?.error ?? `La API respondió con el estado ${res.status}.`, body?.code, body?.request_id);
  }
  return (await res.json()) as T;
}

/** Usuario de la sesión, o null si no hay sesión válida (no redirige: lo usa la cabecera también en /acceso). */
export async function getMe(): Promise<Me | null> {
  const h = await sessionHeader();
  if (!h.Cookie) return null;
  try {
    const res = await fetch(`${API_BASE}/api/v1/auth/me`, { cache: "no-store", headers: { Accept: "application/json", ...h } });
    return res.ok ? ((await res.json()) as Me) : null;
  } catch {
    return null;
  }
}

/** GET con una query ya construida (admite parámetros repetidos, p. ej. indicator=R004&indicator=R009). */
async function getQs<T>(path: string, qs: URLSearchParams, revalidate = 60): Promise<T> {
  const q = qs.toString();
  return get<T>(`${path}${q ? `?${q}` : ""}`, {}, revalidate);
}

const enc = encodeURIComponent;

export const api = {
  health: () => get<Health>("/health", {}, 30),
  policy: () => get<Policy>("/policy"),
  methodology: () => get<Methodology>("/methodology"),
  regions: () => get<RegionsResponse>("/regions", {}, 60),
  overview: (region?: string) => get<Overview>("/stats/overview", { region }),
  timeseries: (p: Params) => get<Timeseries>("/stats/timeseries", p),
  distribution: (p: Params) => get<Distribution>("/stats/distribution", p),
  cpv: (limit = 12, region?: string) => get<CpvResponse>("/stats/cpv", { limit, region }),
  topBodies: (limit = 10, region?: string) => get<TopBodies>("/stats/top-bodies", { limit, region }),
  processes: (p: Params) => get<ProcessList>("/processes", p, 30),
  process: (id: string) => get<ProcessDetail>(`/processes/${enc(id)}`, {}, 60),
  riskDistribution: (region?: string) => get<RiskDistribution>("/stats/risk-distribution", { region }, 60),
  riskMethodology: () => get<RiskMethodology>("/risk/methodology", {}, 300),
  riskExplore: (qs: URLSearchParams) => getQs<RiskExploreList>("/risk/explore", qs, 60),
  riskCompare: (ids: string[]) => {
    const sp = new URLSearchParams();
    ids.forEach((i) => sp.append("id", i));
    return getQs<RiskCompare>("/risk/compare", sp, 30);
  },
  riskBodyAnalysis: (id: string, yearFrom?: string, yearTo?: string) =>
    get<RiskBodyAnalysis>(`/risk/bodies/${enc(id)}/analysis`, { year_from: yearFrom, year_to: yearTo }, 300),
  adminStatus: () => get<AdminStatus>("/admin/status", {}, 0),
  adminUsers: () => get<AdminUsers>("/admin/users", {}, 0),
  adminAudit: (p: Params) => get<{ items: AuditEntry[] }>("/admin/audit", p, 0),
  adminAuditVerify: () => get<{ ok: boolean; entries: number; first_error: string | null }>("/admin/audit/verify", {}, 0),
  riskExploreStats: (qs: URLSearchParams) => getQs<RiskExploreStats>("/risk/explore/stats", qs, 120),
  processRisk: (id: string) => get<ProcessRisk>(`/processes/${enc(id)}/risk`, {}, 60),
  processR011: (id: string) => get<ProcessR011>(`/processes/${enc(id)}/risk/r011`, {}, 60),
  bodies: (p: Params) => get<BodyList>("/bodies", p, 60),
  body: (id: string) => get<BodyDetail>(`/bodies/${enc(id)}`, {}, 60),
  suppliers: (p: Params) => get<SupplierList>("/suppliers", p, 60),
  supplier: (id: string) => get<SupplierDetail>(`/suppliers/${enc(id)}`, {}, 60),
  provinces: (p: Params = {}) => get<Provinces>("/territory/provinces", p),
  geometry: (region?: string) => get<Geometry>("/territory/geometry", { region }, 3600),
};

/** Resuelve en null si la petición falla (para secciones opcionales). Las redirecciones (sesión caducada) no se ocultan. */
export async function safe<T>(p: Promise<T>): Promise<T | null> {
  try {
    return await p;
  } catch (e) {
    const digest = (e as { digest?: unknown })?.digest;
    if (typeof digest === "string" && digest.startsWith("NEXT_REDIRECT")) throw e;
    return null;
  }
}

export function can(me: Me | null, perm: string): boolean {
  return !!me?.user?.permissions.includes(perm);
}
