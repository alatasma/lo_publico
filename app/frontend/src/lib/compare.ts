/** URL de la página de comparación (utilizable en servidor y cliente). */
export function compareHref(ids: string[]) {
  const sp = new URLSearchParams();
  ids.forEach((i) => sp.append("id", i));
  return `/riesgo/comparar?${sp.toString()}`;
}
