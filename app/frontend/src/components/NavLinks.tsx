"use client";

import RLink from "./RLink";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/", label: "Inicio" },
  { href: "/comunidades", label: "Comunidades" },
  { href: "/contratos", label: "Contratos" },
  { href: "/riesgo", label: "Riesgo" },
  { href: "/organismos", label: "Organismos" },
  { href: "/empresas", label: "Empresas" },
  { href: "/territorio", label: "Territorio" },
  { href: "/metodologia", label: "Metodología" },
  { href: "/datos", label: "Datos" },
];

export default function NavLinks({ irc = true }: { irc?: boolean }) {
  const path = usePathname();
  return (
    <ul className="-mx-1 flex flex-wrap gap-x-1 gap-y-0">
      {NAV.filter((n) => irc || n.href !== "/riesgo").map((n) => {
        const active = n.href === "/" ? path === "/" : path === n.href || path.startsWith(n.href + "/");
        return (
          <li key={n.href}>
            <RLink
              href={n.href}
              aria-current={active ? "page" : undefined}
              className={`inline-block px-2 py-1.5 text-xs font-semibold uppercase tracking-[0.1em] no-underline hover:text-accent hover:underline sm:text-[13px] ${active ? "text-accent underline" : "text-ink"}`}
            >
              {n.label}
            </RLink>
          </li>
        );
      })}
    </ul>
  );
}
