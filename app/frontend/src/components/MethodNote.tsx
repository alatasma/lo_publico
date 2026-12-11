import Link from "@/components/RLink";

export interface PublishedSource { label: string; license?: string | null }

export default function MethodNote({ limitations, scopeName, sources }: { limitations?: string[]; scopeName: string; sources: PublishedSource[] }) {
  return (
    <aside className="callout" aria-labelledby="method-note-h">
      <h2 id="method-note-h" className="!font-sans text-base font-bold">Nota metodológica: qué datos se publican y cuáles no</h2>
      <p className="mt-2">
        {sources.length > 0 ? (
          <>
            Para <strong>{scopeName}</strong> se publican hoy estas fuentes autonómicas y municipales autorizadas (entre paréntesis, su licencia o, si no declaran una licencia estándar, sus condiciones):{" "}
            {sources.map((s, i) => (
              <span key={s.label}>{i > 0 && "; "}<strong>{s.label}</strong>{s.license ? ` (${s.license})` : ""}</span>
            ))}
            .
          </>
        ) : (
          <>Para <strong>{scopeName}</strong> no se publica ninguna fuente todavía.</>
        )}{" "}
        Los datos de la Plataforma de Contratación del Sector Público (<strong>PLACSP</strong>), donde publican
        ayuntamientos, diputaciones, universidades y la Administración del Estado, están <strong>pendientes de
        autorización legal</strong> y no aparecen aquí. Por eso las cifras de esta web <strong>no describen toda la
        contratación pública</strong> de {scopeName}.
      </p>
      {limitations && limitations.length > 0 && (
        <ul className="mt-2 list-disc space-y-1 pl-5">
          {limitations.map((l) => <li key={l}>{l}</li>)}
        </ul>
      )}
      <p className="mt-2"><Link href="/metodologia">Ver la metodología completa</Link></p>
    </aside>
  );
}
