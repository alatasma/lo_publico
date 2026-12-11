# 06 — Decisiones y próximos pasos

## 1. Decisiones tomadas (con respaldo en el repositorio)

| Decisión | Respaldo | Observación |
|---|---|---|
| Nombre **LO PÚBLICO** | `README.md`, cabecera del portal | |
| Lema **"El dinero público, a la vista de todos."** | Cabecera del portal (`src/components/Header.tsx`, HTML verificado) | No aparece en el README |
| **Andalucía como primer módulo territorial** | `README.md` (Fase 1), ADR-005 ("Qué es Andalucía": cuatro señales) | Ya ampliado a 13 territorios publicados + PLACSP nacional interno |
| **Núcleo común + conectores independientes** | ADR-004 (modelo común inspirado en OCDS), `connectors/*`, `docs/ccaa/01-guia-conector.md` (una fuente = un YAML) | |
| **Histórico recuperable** | ADR-002 (capas RAW/STAGING/PROCESSED/METADATA), ADR-003 (adquisición incremental con validadores HTTP), releases inmutables (ADR-010), `downloads.jsonl` | RAW nunca se modifica; los duplicados se enlazan (`entry_versions`), no se borran |
| **Portal / dashboard público** | `app/`, `docs/frontend/` | Existe en local; la publicación externa **no** está autorizada |
| **Open Source** | `README.md` → Apache-2.0 para el código | Falta el fichero `LICENSE`; los datos no quedan cubiertos |
| **Separación datos internos / públicos** | Esquemas internos vs `lp_public*`, rol `lopublico_app`, "doble barrera" (`docs/frontend/architecture.md`, `publication-policy.md`) | |
| **Trazabilidad de registros** | `prov_raw_sha256`/`prov_member`/`prov_position` con FK a `lp_meta.raw_file`; `lp_meta.code_snapshot`; `connector_es_andalucia.locate` | |
| **Precaución con importes** | `docs/audit/01-integridad.md`, `amounts_additive`, `amount_scope`; la API no agrega importes | "No usar sumas de importes como gasto" |
| **No fusionar empresas por similitud** | ADR-006 (resolución de entidades conservadora) | Tampoco se vinculan órganos a DIR3 por nombre (fase 3, punto 13) |
| **El riesgo no es una acusación** | `config/risk-methodology.yaml`, `docs/risk/*`, aviso obligatorio en la API; unidad = procedimiento; sin rankings de empresas/órganos/personas | |
| **Restricciones de redistribución** | `config/publication-policy.yaml`; `lp_meta.source.redistribution_allowed = false`; `data/` fuera de Git | PLACSP y Registro de Contratos no se redistribuyen |
| Minimización de datos personales (HMAC para DNI/NIE; personas físicas en `lp_restricted`) | ADR-007, `docs/audit/05-privacidad.md` | Decisión permanente: personas físicas = "dato no publicado" (P-08) |
| TLS siempre verificado | ADR-008 | |
| No raspar en masa backends no documentados | ADR-009 | Por eso Registro de Contratos/SiREC no se descargan |
| PostgreSQL local sin TCP ni contraseñas, locale builtin C.UTF-8 | ADR-010, `scripts/pg.sh` | |
| Stack Python + Parquet + DuckDB sin servicios para el pipeline | ADR-001 | |
| La política YAML es la **fuente única de verdad** de lo publicable | `config/publication-policy.yaml` (cabecera) | Cambiar un estado exige decisión documentada + `app/db/migrate.py` + refresco |
| Pesos iguales en el IRC; familia = máximo de sus indicadores; < 2 familias → no calculable | `docs/risk/05-indice-compuesto.md` | Justificado por falta de casos validados |
| IRC calculado también sobre fuentes no publicables (para comparaciones completas), mostrado solo para publicables | `docs/risk/06-estado-y-publicacion.md` | |
| Sin AWS ni servicios en la nube | Todos los informes de fase | |
| Borrados solo con autorización expresa por bloques, con manifiesto y verificación | `docs/fase3/00-solicitud-de-borrado.md`, `03-informe-borrado.md` | |

No se han encontrado en el repositorio decisiones sobre: dominio, alojamiento, gobernanza, financiación, ni identidad visual más allá de `docs/frontend/ui-system.md`.

## 2. Próximos pasos priorizados (no iniciados)

### Bloque A — Imprescindible antes de seguir construyendo (consolidar)

| # | Qué falta | Por qué importa | Depende de | Riesgo | Esfuerzo | Desbloquea |
|---|---|---|---|---|---|---|
| A1 | **Primer commit** en Git (y copia remota privada), revisando antes `.gitignore` para no excluir `app/backend/data/` | Todo el código existe solo en un disco sin cifrar y sin historial | Decisión del responsable | Subir por error datos o la clave (mitigado: `data/` ignorado) | 0,5 día | Trabajo seguro, revisiones, CI |
| A2 | **FileVault + copia offline de la clave** | Pérdida de clave = seudónimos irreproducibles; disco sin cifrar con datos personales en RAW | Responsable (manual) | Ninguno técnico | 1 h + cifrado en segundo plano | Condición del veredicto de la fase 2 |
| A3 | **Poner al día la documentación** (README, `docs/risk/06`, `docs/ccaa/02`, `docs/frontend/*`) según `HANDOFF.md` §6 | Hoy describe un estado anterior (IRC "no publicado", "solo Andalucía") | — | Bajo | 0,5–1 día | Traspasos fiables |
| A4 | Corregir `scripts/app.sh` (PID real) y la atribución fija del CSV | Fallos verificados; la atribución es un requisito CC BY | A1 | Bajo | 1–2 h | Operación fiable, cumplimiento de licencias |
| A5 | **Plan de limpieza** de esquemas superados (~80 GB) con el procedimiento de bloques | Disco: 256 GB libres; cada ejecución del IRC ocupa ~53 GB | Autorización | Borrar algo vigente (mitigable: punteros `lp_rel.pointer`, `lp_risk.current_run`) | 0,5 día | Espacio para nuevas cargas |

### Bloque B — Necesario para un portal público funcional

| # | Qué falta | Por qué | Depende de | Riesgo | Esfuerzo | Desbloquea |
|---|---|---|---|---|---|---|
| B1 | Auditoría (49 comprobaciones + privacidad) sobre `lp_rel`/v4/CCAA, no solo v3 | Lo publicado hoy es mayoritariamente autonómico y no tiene auditoría equivalente | A1 | Hallazgos que obliguen a recargar | 2–4 días | Confianza en lo publicado |
| B2 | Tratamiento de fechas imposibles en las fuentes autonómicas | Años 19, 202, 2042… llegan a la capa pública | B1 | Bajo | 1 día | Series temporales correctas |
| B3 | Revisión jurídica de licencias dudosas (Cataluña, Murcia, Valencia, Baleares, La Rioja) y de la política para un servicio externo | Riesgo legal al publicar | Asesoría | Que alguna fuente vuelva a PENDIENTE | externo | Publicación externa |
| B4 | Decidir sobre el IRC para la versión pública: volver a PENDIENTE o validar | Hoy está visible en local en vista previa; publicarlo exige validación con casos y revisión jurídica | B3, conjunto de casos | Reputacional y legal | semanas | Publicar con o sin IRC |
| B5 | Medir rendimiento sobre `lp_public_v2` (3,56 M) y ajustar | Las cifras documentadas son de 825 k | — | Consultas > 8 s → 503 | 1 día | Despliegue |
| B6 | Endurecimiento para despliegue: revisión de seguridad, límites de tasa, cabeceras, proxy inverso, copia de la BD pública aislada (sin esquemas internos) | Hoy todo está en la misma base que los datos internos | B1–B5 | Exposición de datos internos si se despliega tal cual | 1–2 semanas | Publicación |
| B7 | Fichero `LICENSE`, README de datos/atribuciones, aviso legal y procedimiento de rectificación | Requisito open source y de reutilización | B3 | Bajo | 1 día | Publicación |
| B8 | Pruebas de frontend y de accesibilidad (axe/Lighthouse), y CI que ejecute las suites seguras | No existen | A1 | Bajo | 2–3 días | Calidad sostenida |

### Bloque C — Funcionalidades avanzadas (después)

- Semántica de importes (acuerdos marco, lotes, IVA por fuente) para poder mostrar sumas con definición.
- Respuesta de la DGPE → publicar PLACSP (completaría Comunidad de Madrid, Xunta, C-LM, Extremadura, Cantabria, Ceuta, País Vasco).
- Detección de duplicidad PLACSP ⇄ fuentes autonómicas antes de publicar PLACSP.
- DIR3 publicado (licencia) y nivel de entidad.
- Mapa municipal; diccionario CPV oficial; documentos de expediente.
- IRC: R005 (modificaciones) y R007 (precios) requieren datos que hoy no hay; validación con casos conocidos.
- Pendientes CCAA (`docs/ccaa/02-estado.md`): separar nombre/NIF en una celda (Asturias, Melilla), menores del País Vasco, Cataluña 2011–2022.
- Revisión humana de los 124 enlaces TED de baja similitud y de los candidatos de entidades.

**Recomendación del siguiente paso:** A1 → A2 → A3 en ese orden, sin tocar datos. Son baratos y eliminan el mayor riesgo actual (perder el proyecto o traspasarlo con documentación incorrecta).
