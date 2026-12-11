import type { RegionItem } from "./types";

/** Códigos de comunidad/ciudad autónoma admitidos por la API (parámetro `region`). */
export const REGION_CODES = ["AN", "AR", "AS", "IB", "CN", "CB", "CL", "CM", "CT", "VC", "EX", "GA", "MD", "MC", "NC", "PV", "RI", "CE", "ML"] as const;

/** Código INE de comunidad (propiedad `ccaa_ine` de la geometría) a código de la API. */
export const CCAA_INE_TO_CODE: Record<string, string> = {
  "01": "AN", "02": "AR", "03": "AS", "04": "IB", "05": "CN", "06": "CB", "07": "CL", "08": "CM", "09": "CT", "10": "VC",
  "11": "EX", "12": "GA", "13": "MD", "14": "MC", "15": "NC", "16": "PV", "17": "RI", "18": "CE", "19": "ML",
};

export const STATUS_LABEL: Record<string, string> = {
  publicado: "Publicado",
  incorporada_no_publicada: "Incorporada, no publicada",
  fuente_identificada: "Fuente identificada",
  sin_fuente_publicable: "Sin fuente publicable",
};

/** Lee y valida `region` de los searchParams; devuelve undefined si falta o no es un código válido. */
export function regionFrom(sp: Record<string, string | string[] | undefined>): string | undefined {
  const v = Array.isArray(sp.region) ? sp.region[0] : sp.region;
  const c = v?.trim().toUpperCase();
  return c && (REGION_CODES as readonly string[]).includes(c) ? c : undefined;
}

export function findRegion(items: RegionItem[] | undefined, code: string | undefined): RegionItem | undefined {
  return code ? items?.find((r) => r.code === code) : undefined;
}

/** Comunidad a la que pertenece una fuente publicada (según /regions). */
export function regionOfSources(items: RegionItem[] | undefined, sources: (string | null | undefined)[]): RegionItem | undefined {
  return items?.find((r) => r.published_sources.some((s) => sources.includes(s.id)));
}

/** Añade `region` a un href interno si no lo lleva ya. */
export function withRegion(href: string, region: string | null | undefined): string {
  if (!region || !href.startsWith("/") || href.startsWith("//") || /[?&]region=/.test(href)) return href;
  const hashAt = href.indexOf("#");
  const base = hashAt >= 0 ? href.slice(0, hashAt) : href;
  const hash = hashAt >= 0 ? href.slice(hashAt) : "";
  return `${base}${base.includes("?") ? "&" : "?"}region=${region}${hash}`;
}
