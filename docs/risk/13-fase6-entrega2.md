# Fase 6 — Entrega 2: exploración del riesgo

Fecha: 2026-12-10. Material interno.

## Qué hace

La página `/riesgo` ("Riesgo" en el menú) lleva de la visión general al expediente. También se llega desde la portada.

**Filtros:**
- órgano de contratación, por nombre o haciendo clic en uno;
- indicadores con señal (tienen que darse todos);
- número mínimo de señales;
- evaluabilidad del índice;
- indicador no evaluable por falta de datos;
- rango de IRC;
- tipo de expediente;
- comunidad.

Los filtros aplicados se muestran como etiquetas que se pueden quitar una a una.

**Resumen del conjunto filtrado:**
- cifras clave: expedientes, IRC calculable, mediana y percentil 90, con señal, con varias señales;
- distribución del IRC;
- número de señales por expediente;
- tabla por indicador: con señal, sin señal, faltan datos, no aplica;
- órganos con más expedientes con señales.

Las cifras del resumen se pueden pulsar y filtran el conjunto.

**Tabla de expedientes:**
- se ordena por IRC (de mayor a menor o al revés), por número de señales o por fecha;
- cada fila enlaza al desglose y a la trazabilidad de la ficha, y cada indicador enlaza a su explicación.

**Diferenciación visual:** cada estado tiene color, borde y símbolo propios.
- **▲ señal:** relleno.
- **○ sin señal:** contorno continuo.
- **– no evaluable:** contorno discontinuo y gris.

## Decisiones técnicas (reversibles)

| Decisión | Motivo |
|---|---|
| Migración `0010`: `lp_public_v2.mv_risk_summary`, derivada de `mv_risk_score`, `mv_risk_signal` y `mv_process` | Filtros y estadísticas rápidos sobre 3,56 M de expedientes. Copia la puntuación almacenada: no recalcula. Hereda el control de publicación. Se deshace con `DROP MATERIALIZED VIEW` |
| `/api/v1/risk/explore` y `/api/v1/risk/explore/stats` | Mismo control de publicación que el resto del IRC: 422 si no está autorizado, 403 con publicación externa. Los campos de cada fila pasan por la proyección de la política |
| En `/riesgo`, los enlaces de filtro, la paginación y el selector de comunidad hacen una navegación completa | En producción, la navegación del lado del cliente de Next.js entre dos estados de esta ruta no se completaba. Lo detectaron las pruebas de interfaz |
| Pruebas de interfaz con Playwright y el Chrome del sistema (`app/e2e/`) | No descarga navegadores |

Al aplicar la migración, `migrate.py` volvió a sincronizar la política desde el mismo YAML sin cambios (huella `5275392…`, idéntica antes y después). Solo se refrescó la vista nueva.

## Claves de proveedor

- **Evidencias de la capa pública del IRC:** en una muestra del 1 %, ninguna contiene claves `sup:` ni NIF.
- **Exploración:** las respuestas de la API y la pantalla no incluyen datos de proveedores. Hay pruebas que lo comprueban en la API y en la pantalla.
- **Corregido:** en la ficha y en la lista de contratos, un adjudicatario sin nombre mostraba su clave interna como texto. Ahora muestra "Adjudicatario sin nombre publicado".
- **Pendiente de decisión:** las claves siguen apareciendo en las URL de las fichas de empresa y del filtro por empresa (`/empresas/sup:nif:…`, `supplier_id=`). Es la funcionalidad de empresas que ya existía y que la política autoriza. Cambiarlo afecta a la política y se propone aparte.

## Pruebas

**API** (`app/backend/tests/test_risk_explore.py`, 16 pruebas):
- filtros, ordenación y paginación;
- coherencia entre el resumen y la tabla;
- contraste con las vistas de origen;
- coherencia entre la exploración y la ficha;
- ausencia de datos de proveedores;
- control de publicación.

**Interfaz** (`app/e2e/test_ui_risk.py`, 10 pruebas con el navegador):
- visión general y avisos;
- filtro por indicador y por varias señales;
- quitar un filtro;
- ordenación;
- profundizar en órgano y expediente: el IRC de la fila es el de la ficha, con desglose y trazabilidad;
- los tres estados se distinguen visualmente;
- ni claves ni NIF en pantalla;
- portada → exploración;
- selector de comunidad;
- paginación.

**Resultado:**
- backend: 115 pruebas superadas y 1 omitida;
- interfaz: 10 superadas.

```
(cd app/backend && ../../.venv/bin/python -m pytest -q tests)
.venv/bin/pip install -r app/e2e/requirements.txt && .venv/bin/python -m pytest -q app/e2e   # con la app en marcha
```
