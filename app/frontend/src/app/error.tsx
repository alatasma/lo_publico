"use client";

import Link from "@/components/RLink";

export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="max-w-prose py-10">
      <p className="eyebrow">Algo ha fallado</p>
      <h1 className="mt-2">No hemos podido mostrar esta página</h1>
      <p className="lede mt-4">
        Puede ser un fallo temporal de la API de datos. No se ha perdido ningún dato.
      </p>
      {error.digest && <p className="mt-2 font-mono text-xs text-ink-soft">Referencia: {error.digest}</p>}
      <div className="mt-6 flex gap-3">
        <button type="button" className="btn" onClick={() => reset()}>Reintentar</button>
        <Link className="btn-ghost no-underline" href="/">Ir al inicio</Link>
      </div>
    </div>
  );
}
