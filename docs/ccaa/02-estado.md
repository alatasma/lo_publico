# Comunidades autónomas — estado de la incorporación (2026-12-08)

> **Estado verificado el 2026-12-09:** 13 territorios publicados en el portal **local**; 3.564.858 procesos en la capa pública `lp_public_v2`. PLACSP nacional cargado internamente y **no autorizado**. Publicación externa desactivada.

| Estado | Territorios | Procesos |
|---|---|---|
| **Publicado** | Cataluña (1,50 M), Andalucía (825 k), Asturias (357 k), Comunitat Valenciana (303 k), Murcia (213 k), Castilla y León (143 k), Canarias (95 k), Madrid — solo Ayuntamiento (43 k), Illes Balears (32 k), Aragón (27 k), Melilla (13 k), Navarra (11 k), La Rioja (7 k) | **3.564.858** |
| **Incorporada, no publicada** | Extremadura (137 k; aviso legal solo uso privado), Galicia — Vigo (12 k; CC BY-NC-ND posible), País Vasco (28 k + 85 k menores 2025; API sin licencia declarada), La Rioja menores (358 k; licencia no visible en todas las fichas) | internos |
| **Sin fuente autonómica** | Cantabria, Castilla-La Mancha, Ceuta | solo PLACSP interno |

**PLACSP de toda España está incorporado internamente** (release `lp_r2026_12_v4`: 5,38 M procesos, 10 M registros con todas sus versiones).
Cubre las 19 comunidades. Su publicación es una decisión pendiente del responsable: cambiar su estado en `config/publication-policy.yaml`
y refrescar completaría Madrid (Comunidad), Galicia (Xunta), Castilla-La Mancha, Extremadura, Cantabria, Ceuta y País Vasco.

Verificación de licencias (2026-12-08): `docs/ccaa/03-verificacion-licencias.md`. Búsqueda ampliada: `docs/ccaa/04-busqueda-ampliada.md`.

> **Corrección (2026-12-09):** una versión anterior de este documento explicaba aquí por qué Cataluña, Murcia, Comunitat Valenciana,
> Illes Balears y La Rioja "seguían pendientes", aunque la tabla de arriba ya las daba por publicadas. El estado real lo fija
> `config/publication-policy.yaml` (versión 2026-12-08.13): esas fuentes están **AUTORIZADO** y publicadas en el portal local.
> Las dudas de licencia **siguen documentadas y sin resolver**, y requieren revisión jurídica antes de cualquier publicación externa:
- **Cataluña (AUTORIZADO):** "Llicència oberta d'ús d'informació – Catalunya" (no sublicenciar, no alterar el contenido); falta confirmar con un abogado el tratamiento de las obras derivadas.
- **Región de Murcia (AUTORIZADO):** condiciones propias del aviso legal, no una licencia estándar.
- **Comunitat Valenciana e Illes Balears (AUTORIZADO):** "CC BY" sin versión en la ficha; la versión se apoya en el aviso legal del portal.
- **La Rioja:** contratación electrónica AUTORIZADO (CC BY 4.0 vista en datos.gob.es); **contratos menores PENDIENTE** (licencia no visible en su portal).
- **País Vasco (PENDIENTE):** la API no declara licencia propia.
- **Extremadura (PENDIENTE):** aviso legal de uso privado. **Vigo (PENDIENTE):** licencia por conjunto ambigua (posible CC BY-NC-ND).

En la web, las seis fuentes AUTORIZADO cuya política no declara una licencia estándar (Cataluña ×2, Murcia ×4, Valencia, Baleares) se
muestran con "condiciones propias del publicador" y enlace a su ficha, nunca con el texto interno del campo `license`
(`docs/stabilization/03-data-attribution.md`).

Para publicar una de ellas basta con cambiar su estado en `config/publication-policy.yaml`, una vez documentada la decisión, y refrescar.

## Arquitectura
- **Marco genérico** `connectors/connector-es-ccaa`:
  - una fuente = un YAML (`sources/`) con la descarga (urls/template/ckan/paged_json), el formato, el mapeo, la clave de proceso y la semántica de importes;
  - privacidad: seudónimo HMAC con la misma clave que Andalucía, enmascarados de NIF reconocidos y saneado de DNI/NIE;
  - procedencia en `downloads.jsonl`;
  - staging versionado `ccaa-flat-0.2.0`;
  - normalización al mismo esquema que v3.
- **PostgreSQL:**
  - espejo y release autonómica (`lp_mirror_ccaa_<fecha>`, `lp_r_ccaa_<fecha>`), mediante `pg/build_ccaa.py`;
  - vistas vigentes `lp_rel.*`, que unen Andalucía y autonomías con región y provincia (INE);
  - capa pública multiterritorio `lp_public_v2` (migraciones 0007–0009);
  - la v1 (`lp_public`) se conserva.
- **Importes:** solo se muestran como "sin IVA" cuando la fuente lo declara (`amount_semantics`). Castilla y León y Asturias publican importes
  con IVA, que no se muestran como importe sin IVA. Navarra y Canarias, desconocido.
- **PLACSP:** recuentos internos por comunidad (asignación por provincia del comprador o, si falta, por lugar de ejecución). No se publica.

## Incidencias de esta fase (corregidas)
- **Privacidad:** el NIF enmascarado como `XXXXX112F` (País Vasco) no se reconocía como enmascarado. Corregido, con test.
  El escaneo de la capa pública da 0 DNI/NIE, 0 nombres de persona física y 0 NIF publicados que no sean CIF válidos.
- **Importes múltiples en una celda (`60000||60000`):** se leían como un número enorme. Ahora no se interpretan.
- **Filas de continuación (Navarra), registros partidos por saltos de línea (La Rioja), marcadores `_U`/`_Z` (Canarias) y fechas
  ficticias 01/06 (Asturias):** nuevas opciones del marco (`fill_down`, `require`, `null_values`, `null_if`).
- **`pg/build_ccaa.py` recreaba `lp_rel.*` con `DROP … CASCADE` y eliminó las vistas materializadas de `lp_public_v2`:** objetos
  derivados, sin pérdida de datos de origen. Se recrearon con la migración 0009 y el script ya no usa CASCADE.
- **Construcción del modelo:** pasó de más de 14 min a 10 s al añadir ANALYZE tras cada carga (sin estadísticas, el planificador elegía bucles anidados).
- **Proveedores duplicados entre releases (mismo NIF):** la vista `lp_rel.supplier` da una fila por clave.

## Pendiente
- ~~Melilla (lector XLS)~~: resuelto, Melilla está publicada (13.245 procesos).
- Separar nombre y NIF en una misma celda (Asturias 2019-2021, Melilla).
- Contratos menores del País Vasco (unas 1.900 peticiones por año a una API paginada de 50 en 50).
- Cataluña 2011-2022.
- Provincias de las comunidades uniprovinciales: no se infieren.
- IRC: las dos últimas ejecuciones (`20261208T231958Z`, `20261209T032937Z`) se calcularon sobre `lp_rel` (Andalucía, fuentes autonómicas y PLACSP nacional: 9.479.853 procesos). Se muestran en el portal local, en vista previa interna, solo para procesos publicables.
- Objetos de pruebas sustituidos que pueden borrarse con autorización:
  - esquemas `lp_mirror_ccaa_20261208t163402z` y `lp_r_ccaa_20261208t163402z` (solo Navarra);
  - staging `ccaa-flat-0.1.0`;
  - normalizaciones intermedias en `processed/`.
