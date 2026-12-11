import { Suspense } from "react";
import { api, can, getMe, safe } from "@/lib/api";
import UserMenu from "./UserMenu";
import RLink, { RegionHidden } from "./RLink";
import NavLinks from "./NavLinks";
import RegionSelect from "./RegionSelect";

export default async function Header() {
  const me = await getMe();
  if (!me) {   // sin sesión (página de acceso): solo la marca; sin menú ni buscador, que exigen sesión
    return (
      <header className="border-b border-ink bg-paper">
        <div className="page py-4">
          <span className="block font-serif text-2xl font-bold tracking-tight text-ink sm:text-3xl">LO PÚBLICO</span>
          <span className="block text-xs text-ink-soft sm:text-sm">El dinero público, a la vista de todos.</span>
        </div>
      </header>
    );
  }
  const regions = me && !me.user.must_change ? await safe(api.regions()) : null;
  return (
    <header className="border-b border-ink bg-paper">
      <div className="page flex flex-wrap items-end justify-between gap-x-6 gap-y-3 py-4">
        <RLink href="/" className="no-underline" aria-label="LO PÚBLICO, ir al inicio">
          <span className="block font-serif text-2xl font-bold tracking-tight text-ink sm:text-3xl">
            LO PÚBLICO
          </span>
          <span className="block text-xs text-ink-soft sm:text-sm">
            El dinero público, a la vista de todos.
          </span>
        </RLink>
        <form action="/contratos" method="get" role="search" className="flex w-full max-w-md gap-2 sm:w-auto sm:min-w-[22rem]">
          <label htmlFor="global-q" className="sr-only">Buscar contratos</label>
          <input
            id="global-q"
            name="q"
            type="search"
            placeholder="Buscar contratos, p. ej. «material sanitario»"
            className="field flex-1"
            autoComplete="off"
          />
          <RegionHidden />
          <button type="submit" className="btn">Buscar</button>
        </form>
      </div>
      <div className="page flex flex-wrap items-center justify-between gap-x-6 gap-y-2 pb-2">
        <nav aria-label="Principal">
          <NavLinks irc={can(me, "irc")} />
        </nav>
        {regions ? (
          <Suspense fallback={null}>
            <RegionSelect regions={regions.items} />
          </Suspense>
        ) : (
          me ? <p className="text-xs text-ink-soft">Selector de ámbito no disponible (la API no respondió).</p> : null
        )}
        {me && <UserMenu user={me.user} />}
      </div>
    </header>
  );
}
