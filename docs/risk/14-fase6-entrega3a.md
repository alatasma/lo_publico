# Fase 6 — Entrega 3a: ajustes del explorador y comparación de expedientes

Fecha: 2026-12-10. Material interno.

## Qué cambia

- **Orden predeterminado** (`irc_cobertura`): primero los expedientes con cobertura suficiente y, dentro de cada grupo, por IRC. No altera ninguna puntuación.
  - Cobertura suficiente significa índice calculable, al menos 3 familias evaluables y calidad de datos de al menos 0,5. Es el mismo criterio que separa la fiabilidad "media" de la "baja".
  - Se mantiene el orden por IRC puro (`irc_desc`).
- **Cobertura visible:**
  - en cada fila, un medidor de 6 familias con la etiqueta "cobertura suficiente" o "cobertura baja";
  - en el resumen, la cifra de expedientes con cobertura suficiente y la distribución de familias evaluables.
- **Referencias opacas de proveedor:**
  - la API ya no devuelve claves internas (`sup:…`); devuelve `e` seguido de 20 caracteres hexadecimales, obtenidos con un HMAC-SHA256 y una clave secreta local (`data/secrets/supplier-ref.key`, permisos 0600);
  - los nombres de campo no cambian y la política no se modifica;
  - las claves heredadas se aceptan solo como entrada, y la web redirige las URL antiguas de empresa y de filtro a la referencia.
- **URL limpias:**
  - el formulario no envía campos vacíos;
  - si una URL llega con parámetros vacíos, el servidor redirige a la URL limpia.
- **Comparación de expedientes** (`/riesgo/comparar`):
  - **Selección:** de 2 a 6 expedientes, desde la tabla del explorador o desde la ficha. Se guarda solo en el navegador y únicamente con identificadores de expediente.
  - **Tabla:** IRC, cobertura, calidad de datos, puntuación de cada familia, estado e intensidad de cada indicador, datos del expediente y datos disponibles. Los datos disponibles se muestran solo como sí o no, sin datos del proveedor.
  - **Lectura:** las filas que cambian entre expedientes se marcan con "difiere". También se indican las señales en común.
  - **Aviso:** compartir señales no indica relación entre los expedientes ni irregularidad.
  - **Endpoint:** `GET /api/v1/risk/compare?id=…`, con el mismo control de publicación que el resto del IRC.

## Base de datos

Migración `0011`: un índice sobre `mv_risk_summary` para el orden por cobertura. Sin cambios en los datos. La política se volvió a sincronizar desde el mismo YAML (huella `5275392…`, sin cambios).

## Errores encontrados y corregidos

- **Bloqueo en `refs.resolve()`.** El cerrojo no era reentrante, así que la primera búsqueda por referencia tras arrancar podía colgar la API. Ahora es `RLock`.
- **Referencia desconocida en el filtro de empresa.** Usaba un centinela que PostgreSQL rechaza. Ahora usa una condición `false`.
- **Error de página en `/riesgo`.** La caché de `fetch` de Next.js sirvió un resumen anterior a los campos nuevos. La página tolera ahora que falten.

## Pruebas

- **API** (`tests/test_phase6_d3.py`, 18 pruebas):
  - seguridad de las referencias: fichero de clave privado, no es un hash sin clave, sin claves internas en ninguna respuesta ni en la exportación;
  - regresión del filtro por empresa;
  - orden por cobertura sin cambios de puntuación;
  - estadísticas de cobertura contrastadas con la base;
  - comparación: coherencia con la ficha, límites, privacidad y control de publicación.
- **Interfaz:** 8 pruebas nuevas, 18 en total.
- **Resultado:** backend con 133 pruebas superadas y 1 omitida; interfaz con 18 superadas.
