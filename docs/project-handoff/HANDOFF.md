# LO PÚBLICO — Documento de traspaso

**Fecha:** 2026-12-09 · **Autor:** auditoría de solo lectura hecha por un asistente de IA (Claude). No se cambió código, datos, base de datos ni configuración; solo se crearon los documentos de `docs/project-handoff/`.
**Raíz:** `/Users/andres/Documents/lo publico` (rutas relativas a ella). Detalle en `00`–`07` de esta carpeta.
**Leyenda:** V = verificado el 2026-12-09 · VD = tomado de documentos del proyecto · NV = no verificado.

---

## 1. Qué es

**LO PÚBLICO** — *"El dinero público, a la vista de todos."* Infraestructura abierta para adquirir, conservar, normalizar y mostrar datos
oficiales de contratación pública española, con trazabilidad completa hasta el fichero original. Empezó por Andalucía. Incluye un
**Índice de Riesgo en la Contratación (IRC)** experimental que señala concentraciones de señales estadísticas; **no** mide corrupción ni probabilidades.

Todo funciona **solo en local** (un Mac). No hay nube, ni despliegue, ni commits en Git.

## 2. Qué existe realmente

| Pieza | Estado |
|---|---|
| Conectores | `connectors/connector-es-andalucia` (PLACSP, Junta, TED, DIR3) y `connectors/connector-es-ccaa` (29 fuentes en YAML). Tests 30 + 11 en verde (V) |
| Datos | RAW 31 GB (`data/raw`), derivados Parquet 11 GB (`data/derived/v3`, `v4`, `ext/`). `data/` fuera de Git (V) |
| PostgreSQL 17 | Base `lopublico_v3`, **263 GB**, 26 esquemas; sin TCP; rol de app de solo lectura (V) |
| Los 27.460.165 registros | Siguen intactos en `lp_mirror_v3` (count exacto, V). Ahora son una parte de la base |
| PLACSP nacional | Cargado internamente: release `lp_r2026_12_v4`, 5,38 M procesos. **No publicable** (V) |
| Capa pública | `lp_public_v2`: **3.564.858 procesos**, 25 fuentes, 13 territorios (Cataluña, Andalucía, Asturias, C. Valenciana, Murcia, CyL, Canarias, Ayto. de Madrid, Baleares, Aragón, Melilla, Navarra, La Rioja) (V) |
| Portal | Next.js (`app/frontend`, :3000) + FastAPI (`app/backend`, :8765, 21 endpoints GET). Buscador, filtros, fichas, cronología, empresas, organismos, territorio/mapa, gráficos, metodología, página de datos/API. **Datos reales, sin datos simulados.** Backend 59 tests ✔ + 1 omitido (V) |
| IRC | 8 de 10 indicadores calculados (R005 y R007 no calculables), índice compuesto, ejecución vigente `20261209T032937Z` (irc-0.3.0) sobre 9,48 M procesos. Visible en el portal local como **VISTA_PREVIA_INTERNA** con aviso (V) |
| Auditoría de datos | 49 comprobaciones, último 49/49 sobre v3 (VD). Sin auditoría equivalente sobre v4/CCAA |
| Documentación | Abundante (`docs/`), pero **parcialmente desfasada** (ver §6) |

## 3. Qué NO existe

- Commits en Git, remoto, CI, fichero `LICENSE`.
- Publicación en Internet, revisión de seguridad para despliegue, autenticación (no prevista).
- Sumas de importes (bloqueadas a propósito), descargas masivas (deshabilitadas), mapa municipal.
- Datos del Registro de Contratos de la Junta y del SiREC (sin permiso; ADR-009 prohíbe raspar).
- Validación del IRC con casos reales; revisión jurídica del IRC y de varias licencias.
- Pruebas de frontend y de accesibilidad.
- FileVault (está **apagado**, V). Copia offline de la clave de seudonimización: según el último documento, no existe (NV hoy).

## 4. Cómo está construido

```
data/raw (inmutable) → connectors → Parquet versionado → PostgreSQL:
  espejos lp_mirror_* → releases lp_r_* (inmutables, estado "candidata") → vistas vigentes lp_rel (v3 ∪ CCAA ∪ v4)
  → capa pública lp_public_v2 (vistas materializadas, solo fuentes AUTORIZADO) → rol lopublico_app → FastAPI → Next.js
IRC: risk/run.py lee lp_rel → esquema nuevo lp_risk_run_<id> → risk/publish.py → lp_public_v2.mv_risk_*
Política: config/publication-policy.yaml (fuente única de verdad) → lp_public.policy_* + proyección de campos en la API
```
Más detalle: `01-repository-and-architecture.md`, `02-database-and-data.md`, `03-application-status.md`.

## 5. Cómo se ejecuta

```bash
cd "/Users/andres/Documents/lo publico"
scripts/pg.sh start            # PostgreSQL (socket local)
scripts/app.sh start           # API 127.0.0.1:8765 + web 127.0.0.1:3000
curl -s http://127.0.0.1:8765/api/v1/health
```
⚠️ `scripts/app.sh status/stop` no detectan los procesos (guarda el PID equivocado). Usar `lsof -nP -iTCP:3000 -iTCP:8765 -sTCP:LISTEN`.
El portal estaba **en marcha** durante la auditoría y se ha dejado así. Runbook completo: `07-local-runbook.md`.

## 6. Discrepancias entre la documentación y la realidad (corregir antes de fiarse de los docs)

> **Actualización 2026-12-09 (fase de estabilización):** las discrepancias de esta tabla se corrigieron en los documentos, salvo los
> informes generados (`docs/risk/01, 02, 04` y `docs/frontend/performance.md`), que llevan un aviso. También se corrigieron el fallo de
> `scripts/app.sh` y la atribución del CSV. Ver `docs/stabilization/00-stabilization-report.md`.

| Documento dice | Realidad verificada |
|---|---|
| `README.md` y `docs/risk/06-estado-y-publicacion.md`: IRC "NO PUBLICADO", `features.irc: PENDIENTE`, "vistas `mv_risk_*` vacías" | Política: `VISTA_PREVIA_INTERNA`; `lp_public_v2.mv_risk_score` tiene 3,56 M filas; la API devuelve el IRC con `preview: true` |
| `README.md`: metodología `irc-0.2.0-experimental` | `config/risk-methodology.yaml` y la ejecución vigente: `irc-0.3.0-experimental` |
| `docs/ccaa/02-estado.md`: "El IRC solo está calculado para Andalucía" | Las dos últimas ejecuciones usan `lp_rel` (Andalucía + CCAA + PLACSP nacional): 9.479.853 procesos |
| `README.md`: "Publicadas: Andalucía, Castilla y León, Asturias, Canarias, Aragón y Navarra" | 13 territorios publicados |
| `docs/ccaa/02-estado.md`: explica por qué Cataluña, Murcia, Valencia, Baleares y La Rioja "siguen pendientes" | Están AUTORIZADO en la política y publicadas (el mismo documento las lista como publicadas en su tabla) |
| `docs/frontend/limitations.md` (P-01), `architecture.md`, `performance.md`: solo Junta, 825.243 procesos, esquema `lp_public` | La API usa `lp_public_v2` (3,56 M). Rendimiento no medido sobre v2 |
| `docs/ccaa/02-estado.md`: "Pendiente: Melilla (lector XLS)" | Melilla publicada (13.245 procesos) |
| `lp_public.policy_version` en la BD: `2026-12-08.9` | YAML: `2026-12-08.13` (estados de fuentes coinciden; etiqueta no) |
| `.gitignore` pretende excluir solo los datos | También excluye `app/backend/data/` (GeoJSON y `methodology.json` que la API necesita) |

## 7. Datos: qué hay y qué cuidar

- Publicables y publicados: Junta de Andalucía (CC BY 4.0) + 23 fuentes autonómicas/municipales + INE/IGN.
- Internos, no publicables: PLACSP (sin licencia explícita; consulta a la DGPE redactada, no enviada), TED (enlaza a PLACSP), DIR3 (licencia sin verificar), Extremadura, Vigo, País Vasco, La Rioja menores.
- Prohibidos: Registro de Contratos y SiREC.
- **No sumar importes como gasto** (acuerdos marco, lotes, importes repetidos, IVA variable por fuente).
- Fechas imposibles en origen llegan a la capa pública en varias fuentes autonómicas (años 19, 202, 2042…).
- Personas físicas: seudonimizadas y separadas en `lp_restricted`; nunca se publican.
Detalle: `02-database-and-data.md`, `04-security-and-legal.md`.

## 8. Decisiones que no deben cambiarse sin justificación documentada

1. RAW inmutable y releases inmutables (un cambio = esquema nuevo); trazabilidad por fila al fichero original.
2. `config/publication-policy.yaml` es la única fuente de verdad de lo publicable; doble barrera (vistas + proyección de campos).
3. La aplicación nunca usa el administrador de PostgreSQL; sin TCP; todo en 127.0.0.1 mientras no haya autorización.
4. No fusionar empresas ni órganos por similitud de nombre.
5. No presentar sumas de importes como gasto.
6. Minimización de datos personales (HMAC, `lp_restricted`, "dato no publicado").
7. El IRC señala patrones estadísticos por procedimiento; sin rankings de empresas, órganos o personas; aviso obligatorio; no publicar fuera sin validación y revisión jurídica.
8. No redistribuir PLACSP ni Registro de Contratos; no raspar backends no documentados.
9. Sin AWS ni nube; borrados solo con autorización por bloques y con manifiesto.
Lista completa con referencias: `06-decisions-and-roadmap.md` §1.

## 9. Siguiente paso recomendado

1. **Primer commit** en Git (revisando `.gitignore` para `app/backend/data/`) y copia remota privada.
2. **FileVault + copia offline de la clave** (lo hace el responsable; `docs/fase3/02-filevault-y-copia-de-clave.md`).
3. **Actualizar la documentación** de la tabla del §6.
4. Corregir `scripts/app.sh` y la atribución fija del CSV ("Fuente: Junta de Andalucía" en todas las exportaciones).
5. Después: auditoría sobre v4/CCAA, revisión jurídica de licencias dudosas y decisión sobre el IRC antes de pensar en publicar.

Roadmap completo y priorizado: `06-decisions-and-roadmap.md` §2.

## 10. Documentos clave del proyecto

`README.md` · `config/publication-policy.yaml` · `config/risk-methodology.yaml` · `docs/architecture-decisions.md` (ADR-001…010) ·
`docs/source-inventory.md` · `docs/audit/00-informe-final.md` · `docs/fase3/01-informe-fase3.md` · `docs/fase3/03-informe-borrado.md` ·
`docs/frontend/architecture.md` · `docs/risk/00-README.md` … `06` · `docs/ccaa/02-estado.md` · `docs/ccaa/03-verificacion-licencias.md`.
