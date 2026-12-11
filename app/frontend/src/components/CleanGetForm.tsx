"use client";

import type { FormHTMLAttributes, ReactNode } from "react";

/** Formulario GET que no envía los campos vacíos: la URL resultante solo lleva los filtros aplicados.
 *  Sin JavaScript se envía tal cual y la página limpia la URL en el servidor. */
export default function CleanGetForm({ children, ...rest }: FormHTMLAttributes<HTMLFormElement> & { children: ReactNode }) {
  return (
    <form
      method="get"
      {...rest}
      onSubmit={(e) => {
        const form = e.currentTarget;
        const off: (HTMLInputElement | HTMLSelectElement)[] = [];
        for (const el of Array.from(form.elements)) {
          if ((el instanceof HTMLInputElement || el instanceof HTMLSelectElement) && el.name && !el.disabled) {
            const empty = el instanceof HTMLInputElement && (el.type === "checkbox" || el.type === "radio") ? false : el.value.trim() === "";
            if (empty) off.push(el);
          }
        }
        off.forEach((el) => (el.disabled = true));
        // se reactivan tras el envío por si la página no navega (p. ej. validación del navegador)
        setTimeout(() => off.forEach((el) => (el.disabled = false)), 0);
      }}
    >
      {children}
    </form>
  );
}
