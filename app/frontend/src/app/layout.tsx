import type { Metadata } from "next";
import "./globals.css";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import { cookies, headers } from "next/headers";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { default: "LO PÚBLICO · El dinero público, a la vista de todos", template: "%s · LO PÚBLICO" },
  description:
    "Observatorio de transparencia de la contratación pública. Datos abiertos de fuentes autonómicas con licencia de reutilización verificada, por comunidad autónoma.",
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // sin sesión, toda página salvo /acceso lleva al formulario de acceso (la API valida la sesión en cada petición)
  const h = await headers();
  const path = h.get("x-lp-path") ?? "/";
  if (path !== "/acceso" && !(await cookies()).get("lp_session")) {
    const target = path + (h.get("x-lp-search") ?? "");
    redirect(path === "/" ? "/acceso" : `/acceso?next=${encodeURIComponent(target)}`);
  }
  return (
    <html lang="es">
      <body className="min-h-screen bg-paper">
        <a href="#contenido" className="skip-link">Saltar al contenido</a>
        <Header />
        <main id="contenido" className="page pt-8 sm:pt-12" tabIndex={-1}>
          {children}
        </main>
        <Footer />
      </body>
    </html>
  );
}
