import Link from "@/components/RLink";

export default function NotFound() {
  return (
    <div className="max-w-prose py-10">
      <p className="eyebrow">Error 404</p>
      <h1 className="mt-2">Página o registro no encontrado</h1>
      <p className="lede mt-4">
        No existe lo que buscas, o el registro no está entre los datos publicados.
      </p>
      <p className="mt-6">
        <Link className="btn no-underline" href="/contratos">Buscar contratos</Link>{" "}
        <Link className="btn-ghost no-underline" href="/">Ir al inicio</Link>
      </p>
    </div>
  );
}
