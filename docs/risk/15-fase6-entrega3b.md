# Fase 6 — Entrega 3b: análisis por órgano de contratación

Fecha: 2026-12-10. Material interno.

## Qué hace

Página `/riesgo/organismo/<id>`. Se llega desde:
- la tabla de órganos del explorador;
- «Análisis del órgano» en cada fila del explorador;
- la ficha del organismo.

**Resumen.** Seis cifras separadas:
- expedientes (volumen, sin relación con el riesgo);
- señales;
- expedientes con y sin señal;
- porcentaje de indicadores evaluables;
- IRC medio y mediano;
- IRC no calculable.

Además, la distribución del IRC y la cobertura por familias.

**Evolución anual.** Volumen, expedientes con señal, señales, IRC medio y mediano, y no calculables. Los importes no se suman.

**Indicadores:**
- frecuencia de señal sobre los expedientes evaluados;
- datos ausentes;
- casos en que no aplica;
- casos en que determina la puntuación de su familia;
- contribución en puntos de IRC y su porcentaje.

Arriba se destacan el indicador que más contribuye y el que tiene más datos ausentes.

**Por tipo de expediente.** Para cada combinación de menor o licitación con el tipo de contrato: expedientes, porcentaje con señal, IRC medio y señales por indicador.

**Comparación entre dos años.** Frecuencia de cada señal en un año y en otro, y la diferencia en puntos porcentuales.

**Expedientes del órgano:**
- orden por IRC con cobertura suficiente primero, o por los otros órdenes;
- filtros por año, indicador y tramo de IRC;
- enlace a cada ficha y selección para el comparador.

**Avisos de interpretación.** No es una clasificación de órganos. El volumen no es riesgo. La comparación entre periodos puede reflejar diferencias aleatorias.

## Decisiones técnicas (reversibles)

| Decisión | Motivo |
|---|---|
| Migración `0012`: `mv_risk_activation`, una fila por señal activada (342.094) con su intensidad, órgano, fecha y tipo | La contribución necesita intensidades. Consultar la vista de señales de 10 GB por órgano sería lento. Se deriva sin recalcular y se elimina con `DROP` |
| La agrupación por familias se hace en la API con la metodología vigente | No duplica la metodología en la base |
| Caché en memoria de 10 minutos para el análisis por órgano y el resumen del explorador | Los resultados de la ejecución congelada no cambian. El órgano más grande tarda unos 4 s la primera vez y 2 ms después |
| Filtro `year` en `/risk/explore` | Para los expedientes del órgano por año |
| `RLink`: los enlaces a `/riesgo` y sus subrutas hacen navegación completa | La navegación de Next.js en el navegador hacia esas rutas no llegaba a completarse en producción. Ahora se corrige en un solo sitio |

## Rendimiento

Primera consulta:

| Órgano | Expedientes | Tiempo |
|---|---|---|
| Mediano | 10.000 | 0,09 s |
| El más grande | 570.000 | unos 4 s |

Después, la caché responde en 2 ms. La tabla de expedientes de un órgano responde en menos de 0,01 s.

## Pruebas

**API** (`tests/test_phase6_d3b.py`, 9 pruebas):
- coherencia interna, incluido que la suma de las contribuciones reproduce la suma de los IRC;
- contraste directo con `mv_risk_score` y `mv_risk_signal`;
- filtros por año e indicador;
- lenguaje y privacidad;
- 404 y control de publicación;
- rendimiento del órgano mediano, del más grande y de la caché.

**Interfaz:** 7 pruebas nuevas, 25 en total.

**Resultado:** backend con 142 pruebas superadas y 1 omitida.
