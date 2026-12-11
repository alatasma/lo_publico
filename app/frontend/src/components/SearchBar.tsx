import RLink, { RegionHidden } from "./RLink";

export default function SearchBar({ action, q, label, placeholder }: { action: string; q: string; label: string; placeholder: string }) {
  return (
    <form action={action} method="get" role="search" className="flex max-w-xl gap-2">
      <label htmlFor="list-q" className="sr-only">{label}</label>
      <input id="list-q" name="q" type="search" defaultValue={q} placeholder={placeholder} className="field" autoComplete="off" />
      <RegionHidden />
      <button type="submit" className="btn">Buscar</button>
      {q && <RLink href={action} className="btn-ghost no-underline">Limpiar</RLink>}
    </form>
  );
}
