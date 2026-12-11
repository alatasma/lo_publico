"use client";

import Link from "next/link";
import { Suspense, type ComponentProps } from "react";
import { useSearchParams } from "next/navigation";
import { REGION_CODES, withRegion } from "@/lib/regions";

type Props = ComponentProps<typeof Link>;

function useRegion(): string | undefined {
  const v = useSearchParams().get("region")?.toUpperCase();
  return v && (REGION_CODES as readonly string[]).includes(v) ? v : undefined;
}

/** Rutas del análisis de riesgo: navegación completa. La navegación cliente de Next.js hacia /riesgo y sus subrutas no se
 *  completaba en producción (detectado en las pruebas de interfaz de la fase 6); con un enlace normal funciona siempre. */
function isFullNav(href: Props["href"]): href is string {
  return typeof href === "string" && (href === "/riesgo" || href.startsWith("/riesgo?") || href.startsWith("/riesgo/") || href.startsWith("/riesgo#"));
}

const NEXT_ONLY = new Set(["prefetch", "replace", "scroll", "shallow", "passHref", "legacyBehavior", "locale", "onNavigate", "as"]);

function Inner({ href, ...rest }: Props) {
  const region = useRegion();
  if (isFullNav(href)) {
    const a = Object.fromEntries(Object.entries(rest).filter(([k]) => !NEXT_ONLY.has(k))) as React.AnchorHTMLAttributes<HTMLAnchorElement>;
    return <a href={withRegion(href, region)} {...a} />;
  }
  return <Link href={typeof href === "string" ? withRegion(href, region) : href} {...rest} />;
}

/** Enlace interno que conserva el ámbito territorial (?region=XX) de la URL actual. */
export default function RLink(props: Props) {
  if (isFullNav(props.href)) {
    return (
      <Suspense fallback={<a href={props.href} className={props.className}>{props.children}</a>}>
        <Inner {...props} />
      </Suspense>
    );
  }
  return (
    <Suspense fallback={<Link {...props} />}>
      <Inner {...props} />
    </Suspense>
  );
}

function HiddenInner() {
  const region = useRegion();
  return region ? <input type="hidden" name="region" value={region} /> : null;
}

/** Campo oculto `region` para formularios GET que deben conservar el ámbito. */
export function RegionHidden() {
  return (
    <Suspense fallback={null}>
      <HiddenInner />
    </Suspense>
  );
}
