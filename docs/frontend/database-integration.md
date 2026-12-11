# Integración con la base de datos

> **Estado vigente (2026-12-09, fase de estabilización):** el portal funciona **solo en local** y lee la capa pública multiterritorio **`lp_public_v2`** (3.564.858 procesos de 25 fuentes y 13 territorios; las tablas de política siguen en `lp_public`). PLACSP está cargado internamente para toda España, pero **no está autorizado** para publicación. El IRC es **experimental** y está en **VISTA_PREVIA_INTERNA**. **No se pueden sumar importes como gasto público.** La publicación externa sigue **desactivada**. Detalle: `docs/stabilization/00-stabilization-report.md`.

Inspección real del 2026-12-08 sobre `lopublico_v3`:
- `lp_mirror_v3`: 17 tablas, copia exacta de v3.
- `lp_r2026_12_v3`: release modelada, con PK/FK/CHECK.
- Una vista: `lp_r2026_12_v3.contract`.
- Extensiones: `lp_ext_ted_hist_ted_bulk_0_1_1` y `lp_ext_dir3_2026_12_08`.
- `lp_meta`, `lp_restricted` y `lp_audit`.

Claves principales de la release:
- `procurement_process.process_id`, con `UNIQUE (source_id, entry_id)`;
- `tender_result.result_id → procurement_process`;
- `result_supplier (result_id, position) → tender_result, supplier`;
- `contracting_body.body_key ← procurement_process.body_key`;
- `public_entity.entity_key ← contracting_body.entity_key`;
- `procurement_process.prov_raw_sha256 → lp_meta.raw_file` (validada).

## Qué es publicable hoy (actualizado 2026-12-09)
La aplicación lee `lp_public_v2` (rol `lopublico_app`, `search_path = lp_public_v2, lp_public`), construida desde las vistas vigentes
`lp_rel.*` (release Andalucía v3 ∪ release autonómica vigente ∪ PLACSP nacional v4) y filtrada por la política.

| Fuente | Procesos publicados | Estado | Motivo |
|---|---|---|---|
| junta_menores / junta_licitaciones | 797.604 / 27.639 | **AUTORIZADO** | CC BY 4.0 (Junta) |
| 23 fuentes autonómicas y municipales (Cataluña, Asturias, C. Valenciana, Murcia, Castilla y León, Canarias, Ayto. de Madrid, Illes Balears, Aragón, Melilla, Navarra, La Rioja) | 2.739.615 | **AUTORIZADO** | Ver `config/publication-policy.yaml` y `docs/ccaa/03-verificacion-licencias.md` |
| **Total publicado** | **3.564.858** | | 13 territorios |
| PLACSP (toda España, release `lp_r2026_12_v4`) | 0 (≈ 5,38 M internos) | PENDIENTE | Sin licencia explícita; consulta a la DGPE redactada, no enviada |
| Extremadura, Vigo, País Vasco, La Rioja (menores) | 0 | PENDIENTE | Licencia no verificada o no abierta |
| TED / DIR3 | — | PENDIENTE | Enlaces a procesos PLACSP / licencia no verificada |

**Consecuencia:** la web cubre lo que publican las fuentes autonómicas y municipales autorizadas, no toda la contratación pública de cada
territorio (ayuntamientos, diputaciones, universidades y Estado publican en PLACSP, que no se publica).

## Sección → datos → limitaciones
| Sección | Vistas `lp_public_v2` | Origen interno | Limitaciones |
|---|---|---|---|
| Portada (indicadores) | `mv_cube`, `mv_body`, `mv_supplier`, `mv_result_supplier`, `mv_provenance` | release + `lp_meta.raw_file` | Solo recuentos. Año de referencia = primera adjudicación, si no formalización, si no anuncio. 4 fechas imposibles excluidas de las series |
| Buscador | `mv_process`, `mv_result_supplier`, `mv_supplier_name`, `mv_body`, `mv_result` | `procurement_process`, `tender_result`, `result_supplier`, `lp_mirror_v3.award_suppliers` (nombre publicado) | Importe en la lista solo si el proceso tiene un único resultado con importe publicable |
| Ficha | `mv_process`, `mv_process_extra` (CPV), `mv_result`, `mv_result_supplier`, `mv_event`, `mv_provenance` | `process_event`, `lp_meta.raw_file`, `lp_public.policy_source` | Licitaciones de la Junta: sin fecha de adjudicación por resultado. Menores: sin fase de licitación. Sin modificaciones ni prórrogas informadas en estas fuentes. Sin documentos (`document_ref` vacío para la Junta) |
| Organismos | `mv_body`, `mv_process` | `contracting_body` (clave por nombre en la fuente) | Nivel entidad/DIR3 no publicado. Los 2 conflictos DIR3 siguen sin asignar en la extensión interna; no afectan a la Junta |
| Empresas | `mv_supplier`, `mv_supplier_name`, `mv_result_supplier` | `supplier` (persona jurídica), `award_suppliers.name_raw` | Las personas físicas (49.205 resultados) no se publican. Las variantes de nombre se listan, no se fusionan |
| Territorio | `mv_cube` + `andalucia_provincias.geojson` (IGN, CC BY 4.0) | `procurement_process.execution_nuts` | Lugar de ejecución, no sede. En 2022–2023 los menores casi nunca lo declaran (6–9 %). Sin municipios |
| Metodología | `methodology.json` (generado con agregados) + `/policy` | `lp_meta`, release, auditoría | Para las fuentes no publicadas solo se muestran recuentos |
| Datos/API | `/policy`, OpenAPI | — | Descargas masivas deshabilitadas. Exportación ≤ 1.000 filas |

## Campos utilizables (resumen)
- **Publicables:** objeto, nº de expediente, órgano (nombre), tipo, procedimiento, estado, fechas, provincia de ejecución,
  presupuesto base (licitaciones), resultados, adjudicatarios persona jurídica (nombre y CIF válido), importes individuales con semántica
  comprobada, CPV (licitaciones), enlace a la ficha original de la Junta, procedencia (fichero, sha256, fecha de adquisición).
- **No publicables:** identificadores y nombres de personas físicas, seudónimos, `entry_id`, rutas y posiciones RAW, `run_id`, claves de
  la release interna (`legacy_org_key`), JSON original, contactos.
