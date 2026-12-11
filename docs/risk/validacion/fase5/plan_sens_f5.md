# Plan del análisis de sensibilidad de R009 (fase 5) — fijado antes de calcular variantes

Autorizado por el usuario tras presentar los resultados de la fase 5. No modifica el prerregistro (`prereg_f5.md`, SHA-256 bd1d0d28…41b4de)
ni la selección (`sel_f5.json`, ec8e03f2…). Se calcula fuera del IRC sobre una extracción de solo lectura de la tabla `aw` de la ejecución
`lp_risk_run_20261209t032937z` (`q_sens.sql`). Ninguna variante sustituye a R009; todas son exploratorias.

## Paso 0. Reproducción de la regla original
Se reimplementa R009 tal como está en `risk/sql/R009.sql` (filtros de `m`, DISTINCT ON por result_id, umbral LCSP 15.000/40.000 desde
2018-03-09, similitud de trigramas tipo pg_trgm sobre títulos en minúsculas, ≥ 2 relacionados, suma ≥ U, importe propio < U).
Criterio de aceptación: coincidencia del 100 % con el estado R009 almacenado en `signal` para todos los procesos extraídos. Si no
coincide, se informa la discrepancia y no se interpretan las variantes.

## Rejilla factorial completa (todas las combinaciones se informan)
- n mínimo del grupo (incluido el propio): 3 (original) | 2
- ventana: ±45 días (original) | ±90 | ±365 | mismo año natural
- proveedor: mismo proveedor con NIF válido (original) | sin exigir proveedor (agrupa por órgano × tipo; los contratos sin proveedor pasan a ser evaluables)
- similitud de objeto: 0,3 | 0,4 (original) | 0,5
- descuento de compras recurrentes: no (original) | sí
= 2 × 4 × 2 × 3 × 2 = 96 variantes; la variante original es (3, 45, mismo, 0,4, no).

Descuento de compras recurrentes (definición fijada ahora): un contrato es "recurrente" si él y sus candidatos (mismo órgano, tipo,
proveedor si la variante lo exige, similitud ≥ umbral de la variante, ±365 días) cubren ≥ 6 meses naturales distintos. Una
activación de un contrato recurrente se cuenta como "descontada" (no activada).

## Grupos y unidades
- Contratos: F (39 exactos), M1 (74), M1-muestra (10), M2 (39), base (1.610), Anexo 1 exactos no F.
- Cadenas: una cadena F se activa si se activa al menos uno de sus miembros. Para cada cadena se indica si la activación se apoya en
  otro miembro de la misma cadena del Consejo (concordancia de grupo) o solo en contratos no señalados.
- Órganos: tasa de activación en la base por órgano (7 órganos con F localizados); M2 por órgano de procedencia.

## Lectura fijada de antemano
- Tasa en la base y en M2 = carga de alertas sobre contratos no señalados (falsos positivos potenciales; no son "limpios": el
  informe dice "al menos 73").
- Una variante "separa" solo si aumenta F claramente más que base/M1/M2 y en más de un órgano y más de una cadena; con 12 cadenas
  ningún resultado es concluyente.
- Se informa qué activaciones en F dependen de contratos sin proveedor (solo posibles en variantes "sin exigir proveedor").
- Ninguna activación de una variante es prueba de fraccionamiento ni redefine R009.
