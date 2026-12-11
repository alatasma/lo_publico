# Política de publicación

> **Estado vigente (2026-12-09, fase de estabilización):** el portal funciona **solo en local** y lee la capa pública multiterritorio **`lp_public_v2`** (3.564.858 procesos de 25 fuentes y 13 territorios; las tablas de política siguen en `lp_public`). PLACSP está cargado internamente para toda España, pero **no está autorizado** para publicación. El IRC es **experimental** y está en **VISTA_PREVIA_INTERNA**. **No se pueden sumar importes como gasto público.** La publicación externa sigue **desactivada**. Detalle: `docs/stabilization/00-stabilization-report.md`.

Fichero único y versionado: **`config/publication-policy.yaml`** (versión vigente `2026-12-08.3`). Se sincroniza en
`lp_public.policy_source / policy_field / policy_version` con `app/db/migrate.py`, que registra el sha256 del fichero.

## Estados
| Estado | Significado | Efecto |
|---|---|---|
| AUTORIZADO | Condiciones de reutilización confirmadas y campo revisado | Se publica |
| PENDIENTE | Falta confirmación legal o de calidad | **No** se publica |
| RESTRINGIDO | Uso interno (trazabilidad, auditoría) | **No** se publica |
| NO_PUBLICABLE | Datos personales, secretos, rutas, o fuentes sin autorización | **No** se publica nunca |

**Regla:** lo que no está listado como AUTORIZADO no sale de la API.

## Cómo se aplica (en el backend, no en el frontend)
1. **SQL:** las vistas `lp_public.mv_*` se construyen con `JOIN policy_source … status = 'AUTORIZADO'`. Los registros de otras fuentes no
   existen en la capa pública.
2. **Rol:** `lopublico_app` no puede leer ningún otro esquema: ni `lp_r2026_12_v3`, ni `lp_meta`, ni `lp_restricted`, ni el espejo. Lo comprueba un test.
3. **API:** `policy.project(entidad, fila)` devuelve solo los campos AUTORIZADO de esa entidad. Si una fila trae una fuente no autorizada,
   lanza `PermissionError` (403).
4. **Texto:** todo texto devuelto pasa por un detector de DNI/NIE (letra de control) y por un filtro de rutas locales. En SQL, la función
   `lp_public.mask_dni` ya enmascara al construir las vistas: es defensa en profundidad.
5. **Personas físicas:** solo se devuelve `is_natural_person: true`. Nunca su nombre, identificador ni seudónimo.
6. **Importes:** no hay agregados monetarios. Un importe individual solo se devuelve si `amount_scope = 'resultado'` y no es un duplicado.
7. **Publicación externa:** `LOPUBLICO_EXTERNAL_PUBLICATION=0` (por defecto). Todo escucha en 127.0.0.1. Abrir el portal a terceros exige
   autorización expresa.

## Fuentes (resumen)
- AUTORIZADO (27): `junta_licitaciones` y `junta_menores` (CC BY 4.0), 23 fuentes autonómicas y municipales (ver la política),
  `ine_municipios` y `geo_ign_provincias` (CC BY 4.0, © IGN). La atribución aparece en el pie de página, en cada ficha y en cada CSV.
  Solo se muestra como licencia un identificador estándar (`CC BY x.y`); para seis fuentes la política no lo tiene y se muestran
  "condiciones propias del publicador" con enlace a la ficha de origen (`docs/stabilization/03-data-attribution.md`).
- PENDIENTE (13): fuentes PLACSP (5), TED, DIR3, Extremadura (2), Vigo, País Vasco (2), La Rioja menores.
- NO_PUBLICABLE: Registro de Contratos, SiREC.

El enlace "ficha original" lleva a la página pública de la Junta que figura en el propio conjunto de datos. Es un enlace, no una
redistribución de datos de SiREC.

## Cambiar un estado
1. Documentar la decisión: quién, cuándo, base legal o técnica.
2. Editar el YAML y subir `version`.
3. Ejecutar `app/db/migrate.py --refresh` y `app/db/build_methodology.py`.
4. Ejecutar `pytest app/backend/tests`: las pruebas de seguridad deben seguir pasando.

## Pruebas automáticas
`app/backend/tests/test_publication_security.py`:
- sin DNI/NIE en ninguna respuesta (incluidas más de 300 fichas reales y 50 con personas físicas);
- sin claves internas;
- sin rutas locales;
- sin fuentes no autorizadas (un id PLACSP devuelve 404 y el filtro `source=placsp_*` se rechaza);
- el rol de BD no lee esquemas internos ni escribe;
- sin acceso a RAW ni SQL arbitrario;
- solo `GET`;
- la exportación respeta campos y límite;
- no hay claves monetarias agregadas en las estadísticas.

## Funcionalidades analíticas (`features`)
| Funcionalidad | Estado | Efecto |
|---|---|---|
| `irc` (Índice de Riesgo en la Contratación) | **VISTA_PREVIA_INTERNA** (desde 2026-12-08) | Con `PENDIENTE`, las vistas `mv_risk_*` estarían vacías y la API solo devolvería el aviso y la metodología. Hoy, con `VISTA_PREVIA_INTERNA`, `lp_public_v2.mv_risk_*` contiene resultados (3,56 M procesos) que se muestran muestra resultados con el aviso "no publicable" y solo si la publicación externa está desactivada (si no, 403) |
