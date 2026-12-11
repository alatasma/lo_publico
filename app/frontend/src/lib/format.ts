const nf = new Intl.NumberFormat("es-ES", { useGrouping: "always", maximumFractionDigits: 0 });
const pf = new Intl.NumberFormat("es-ES", { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });
const mf = new Intl.NumberFormat("es-ES", {
  style: "currency",
  currency: "EUR",
  useGrouping: "always",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function fmtInt(n: number | null | undefined): string {
  return n === null || n === undefined ? "—" : nf.format(n);
}

export function fmtPct(share: number | null | undefined): string {
  if (share === null || share === undefined) return "—";
  if (share > 0 && share < 0.001) return "<0,1 %";
  return pf.format(share).replace(/\s/g, " ");
}

/** Campos de importe en evidencias del IRC (misma regla que los PDF): se muestran en euros con dos decimales. */
export const AMOUNT_KEY = /importe|suma|umbral|presupuesto|amount|budget/i;

/** Importe individual en euros (solo para importes que la API devuelve por registro). */
export function fmtEuro(n: number | null | undefined): string {
  return n === null || n === undefined ? "sin importe" : mf.format(n);
}

/* Regla ÚNICA de fecha verificable para datos de las fuentes (la misma que la API y la capa pública,
   lp_public_v2.mv_process_extra.reference_date_plausible): entre el 01/01/2000 y la fecha de consulta + 366 días.
   Las fechas fuera de ese intervalo se muestran con su valor original y marcadas; nunca se corrigen. */
const VALID_FROM = "2000-01-01";
const DAYS_AHEAD = 366;

function validUntil(): string {
  const d = new Date();
  d.setUTCDate(d.getUTCDate() + DAYS_AHEAD);
  return d.toISOString().slice(0, 10);
}

export function isPlausibleDate(iso: string | null | undefined): boolean {
  if (!iso) return false;
  const day = iso.slice(0, 10).padStart(10, "0");
  return /^\d{4}-\d{2}-\d{2}$/.test(day) && day >= VALID_FROM && day <= validUntil();
}

export function isPlausibleYear(y: number | null | undefined): y is number {
  return typeof y === "number" && y >= 2000 && y <= Number(validUntil().slice(0, 4));
}

export function fmtYear(y: number | null | undefined): string {
  if (y === null || y === undefined) return "—";
  return isPlausibleYear(y) ? String(y) : `${y} (año no verificable en la fuente)`;
}

/** Fecha de un dato de la fuente (YYYY-MM-DD) a dd/mm/aaaa; marca las fechas no verificables sin corregirlas. */
export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const m = /^(\d{1,4})-(\d{2})-(\d{2})/.exec(iso);
  if (!m) return iso;
  const [, y, mo, d] = m;
  if (!isPlausibleDate(iso)) return `${d}/${mo}/${y} (fecha no verificable en la fuente)`;
  return `${d}/${mo}/${y}`;
}

/** Fecha que NO procede de una fuente (umbrales legales, fecha de edición…): sin marca de validez. */
export function fmtDatePlain(iso: string | null | undefined): string {
  if (!iso) return "—";
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : iso;
}

/** Fecha y hora corta en España (dd/mm/aaaa hh:mm), para tablas de administración. */
export function fmtStamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  const dt = new Date(iso.replace(/([+-]\d{2})(\d{2})$/, "$1:$2"));
  if (Number.isNaN(dt.getTime())) return iso;
  return new Intl.DateTimeFormat("es-ES", { dateStyle: "short", timeStyle: "medium", timeZone: "Europe/Madrid" }).format(dt);
}

export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return new Intl.DateTimeFormat("es-ES", { dateStyle: "long", timeStyle: "short", timeZone: "Europe/Madrid" }).format(dt);
}

export const SOURCE_LABELS: Record<string, string> = {
  junta_licitaciones: "Junta de Andalucía · Licitaciones",
  junta_menores: "Junta de Andalucía · Contratos menores",
  placsp_licitaciones: "PLACSP · Licitaciones",
  placsp_agregacion: "PLACSP · Agregación",
  placsp_menores: "PLACSP · Contratos menores",
  placsp_encargos: "PLACSP · Encargos a medios propios",
  placsp_cpm: "PLACSP · Consultas preliminares",
  nc_registro_contratos: "Gobierno de Navarra · Registro de Contratos",
  registro_contratos: "Registro de Contratos de la Junta",
  sirec: "SIREC",
  ted: "TED (Diario Oficial de la UE)",
  dir3: "DIR3 (directorio de unidades)",
  ine_municipios: "INE · Municipios",
  geo_ign_provincias: "IGN · Límites provinciales",
};

export const sourceLabel = (id: string) => SOURCE_LABELS[id] ?? id;

/** Texto que sustituye a la licencia cuando la política no declara una licencia estándar para la fuente. */
export const PUBLISHER_TERMS_SHORT = "condiciones de reutilización propias del publicador";

export const CONTRACT_TYPES = [
  "Suministros",
  "Servicios",
  "Obras",
  "Concesión de servicios",
  "Gestión de servicios públicos",
  "Concesión de obras",
  "Administrativo especial",
  "Privado",
  "Patrimonial",
  "Arrendamiento",
  "Colaboración público-privada",
  "Otros",
  "Sin dato",
];

export const RESULT_KIND_LABELS: Record<string, string> = {
  adjudicado: "Adjudicado",
  formalizado: "Formalizado",
  desierto: "Desierto",
  desistimiento: "Desistimiento",
  renuncia: "Renuncia",
  otros: "Otros",
};

export const resultKindLabel = (k: string | null | undefined) =>
  k ? RESULT_KIND_LABELS[k] ?? k : "—";

export const NATURAL_PERSON_LABEL = "Persona física (dato no publicado)";

/** Enlace a una entidad cuyos IDs contienen ':'. */
export const hrefProcess = (id: string) => `/contratos/${encodeURIComponent(id)}`;
export const hrefBody = (id: string) => `/organismos/${encodeURIComponent(id)}`;
export const hrefSupplier = (id: string) => `/empresas/${encodeURIComponent(id)}`;

export function toQuery(params: Record<string, string | number | boolean | null | undefined>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v === null || v === undefined || v === "") continue;
    sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}
