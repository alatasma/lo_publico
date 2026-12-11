# Sistema visual de LO PÚBLICO

Carácter: observatorio público y periodismo de datos, no panel SaaS. Mucho aire, jerarquía tipográfica fuerte,
pocas tarjetas, sin animaciones decorativas.

## Tipografía (locales, @fontsource)
- Titulares y cifras destacadas: **Source Serif 4** (400, 600, 700, cursiva 400).
- Texto, tablas, formularios: **IBM Plex Sans** (400, 500, 600). Datos técnicos (NIF, hashes, expedientes): **IBM Plex Mono**.
- Escala: h1 `clamp(1.9rem, 4.5vw, 3rem)`, h2 `clamp(1.4rem, 2.6vw, 1.85rem)`, h3 1.2rem; cuerpo 16 px/1,6.
- Cifras con `font-variant-numeric: tabular-nums` (clase `.num`). Formato `es-ES` con separador de miles siempre (9.461).

## Paleta (variables CSS en `src/app/globals.css`, tokens en `tailwind.config.ts`)
| Token | Valor | Uso |
|---|---|---|
| `--ink` | `#16130f` | texto, filetes fuertes (contraste 17:1 sobre papel) |
| `--ink-soft` | `#4a443b` | texto secundario (8:1) |
| `--paper` | `#faf8f3` | fondo |
| `--paper-deep` | `#f0ece2` | pie, hover de filas, trazabilidad |
| `--rule` | `#d6cfbf` | filetes finos de tabla |
| `--accent` | `#0b5d4b` | color institucional único: enlaces, botones, series principales (7,6:1) |
| `--accent-soft` | `#dcebe6` | notas informativas |
| `--muted` | `#7a5c26` | secundario ocre: avisos |
| `--warn` / `--warn-soft` | `#8a3b12` / `#f6e6d8` | notas de límites y avisos metodológicos |

Series de gráficos: `#0b5d4b`, `#b08a4a`, `#5c6b73`, `#8a3b12`. Mapa coroplético: rampa secuencial de un solo tono
(`#e6efe9` a `#0b5d4b`), 5 clases con leyenda numérica.

## Componentes y reglas
- Filete negro superior para abrir secciones (`rule-top`) en lugar de tarjetas. Avisos con borde lateral (`callout`, `callout-info`).
- Tablas densas: cabecera en versales pequeñas con filete inferior de 2 px, filas con filete fino, cifras alineadas a la derecha.
- Gráficos ECharts en SVG: sin degradados, sin 3D, rejilla mínima, sin animación, leyenda directa; siempre con enlace
  «Ver los datos como tabla». Las distribuciones se dibujan como tablas con barra HTML (accesibles por sí mismas).
- Foco visible: contorno de 3 px en color acento. Enlace «Saltar al contenido». `prefers-reduced-motion` respetado.
- Insignias de estado: AUTORIZADO (relleno acento), PENDIENTE (aviso), RESTRINGIDO (borde tinta), NO PUBLICABLE (relleno tinta).
- Rejilla: contenedor máx. 72 rem, márgenes laterales de 16 px en móvil (24 px desde `sm`); sin scroll horizontal salvo dentro de tablas.

## Reglas de contenido
- Nunca totales ni rankings por importe; importes solo por registro y con etiqueta exacta
  («Importe adjudicado sin IVA», «Presupuesto base sin IVA»).
- Personas físicas: «Persona física (dato no publicado)».
- Lo no informado se rotula «No disponible en la fuente» (no equivale a «no ocurrió»).
- Fechas imposibles de la fuente (p. ej. año 5384) se muestran marcadas como no válidas, nunca corregidas.
- Cada indicador muestra definición, denominador, periodo, fuente, limitaciones y fecha de actualización.
