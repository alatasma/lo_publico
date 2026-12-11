# IRC — índice compuesto experimental (fase 5)

## Tres dimensiones que no se mezclan
| Dimensión | Campo | Definición |
|---|---|---|
| A. Intensidad de señales | `irc` (0–100) | Media de las puntuaciones de las familias **evaluables** |
| B. Calidad de los datos | `data_quality` (0–1) | Entre los indicadores aplicables al procedimiento, proporción que tenía los datos necesarios |
| C. Cobertura | `coverage` (0–1) | Indicadores evaluables / indicadores definidos (incluye los no implementados, R005 y R007) |

## Cálculo
1. Cada indicador da `activada` (intensidad 0–1), `no_activada` (0) o `no_evaluable` (sin valor; **nunca 0**).
2. **Familias:**
   - competencia: R001, R008;
   - concentración: R002, R003, R010;
   - importe y umbral: R004, R009;
   - temporal: R006;
   - modificaciones: R005;
   - precio: R007.

   La puntuación de la familia es el **máximo** de sus indicadores evaluables. Las señales correlacionadas (p. ej. concentración y
   repetición) no se suman.
3. `IRC = 100 × Σ puntuación_familia / nº de familias evaluables`, con **pesos iguales**. Justificación: sin casos validados no hay base
   empírica para ponderar distinto. Es la opción por defecto de la guía OCDE/JRC de indicadores compuestos.
4. Con menos de 2 familias evaluables, el resultado es **"Índice no calculable: información insuficiente"**.
5. La puntuación se descompone siempre en familias e indicadores, cada uno con su evidencia y su grupo de comparación.

## Comprobaciones previas a publicar una puntuación
| Requisito | Estado |
|---|---|
| Indicadores validados con casos conocidos | **No cumplido.** No hay conjunto de referencia (`04-validacion.md` §6) |
| Señales redundantes no se cuentan dos veces | Cumplido por diseño (máximo por familia). Se mide phi entre todos los pares (`04-validacion.md` §3) |
| Información suficiente | Cumplido por diseño (regla de no calculabilidad y estados "no evaluable") |
| Comparaciones razonables | Grupos con mínimos (20 adjudicaciones, 10 procesos, 10 pares). Umbrales legales por fecha. Revisión externa pendiente |
| Cobertura y calidad conocidas | Cumplido (`02-disponibilidad-datos.md` y dimensiones B y C por procedimiento) |
| Revisión jurídica | **Pendiente** |

**Interpretación obligatoria:** un IRC alto significa más señales estadísticas observables, no una mayor probabilidad demostrada de
irregularidad.
