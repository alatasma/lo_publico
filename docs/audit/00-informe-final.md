# LO PÚBLICO — Fase 2: Informe final de auditoría, cobertura y consolidación

**Fecha:** 2026-12-08 · **Objeto:** derivados v1 (fase 1) y v3 (candidata) sobre 14,8 GB de RAW · **Alcance:** solo local; ni nube
ni escritura en bases de datos remotas.
**Reproducción:** `scripts/run_audit.sh v3` (2 min 15 s, sin red) y `NET=1 scripts/run_audit.sh v3` (con consultas públicas a TED y a
páginas legales). Evidencia legible: `docs/audit/evidencias-v3.md` (49 comprobaciones SQL). Detalle por área: `01`…`09` en esta carpeta.
**Auditor:** sistema de IA (Claude). Las revisiones manuales de muestras deben confirmarse por una persona.

## 1. Veredicto

**La base de datos v3 está preparada para ser el núcleo *interno* de LO PÚBLICO, con condiciones.** No está preparada todavía
para publicar cifras agregadas de importe ni para redistribuir datos.

| Dimensión | Veredicto | Por qué |
|---|---|---|
| Integridad estructural | ✅ Verificada | 0 duplicados de clave, 0 huérfanos en 10 relaciones, procedencia completa, linaje coherente (INT-01…07) |
| Integridad semántica | ⚠️ Parcial | Recuentos fiables. **Importes agregados no válidos** (SEM-06/07). `first_publication_date` mal derivada (TMP-05). "Adjudicación" y "contrato" necesitaban redefinición (CNT-04/05) |
| Cobertura | ⚠️ Conocida, con huecos documentados | Plataforma Junta sin datos antes de 2018 ni fechas de adjudicación. TED 2016–2022 no enlazable. 11+17 municipios por revisar |
| Seguridad y privacidad | ⚠️ Corregida en v3, con acciones pendientes | v1 tenía DNI/NIE fuera de RAW (la afirmación de la fase 1 era falsa). v3 no los tiene en texto ni en identificadores. **FileVault desactivado y clave sin copia de seguridad** |
| Licencias | ⚠️ Uso interno sí; redistribución con condiciones | Junta CC BY 4.0. PLACSP sin licencia explícita y con `robots.txt` restrictivo. Registro de Contratos y SiREC sin permiso |
| Modelo para crecer a España | ✅ Diseño listo (no ejecutado) | Índice nacional en staging. Esquema propuesto con entidad/órgano, versionado y separación de datos personales. Sintaxis validada |

### Condiciones para darla por núcleo (bloqueantes)
1. **Seguridad:** activar FileVault (L-02) y hacer la copia cifrada offline de la clave (L-03). *Usuario.*
2. **Aprobar el borrado de v1** (contiene DNI/NIE fuera de RAW), de v2 (superada) y de las copias temporales de la sesión (L-04). *Usuario.*
3. **No usar sumas de importes** hasta implementar `amounts_additive`/`amount_scope` en la migración (L-01).
4. **Ejecutar la migración a PostgreSQL local** y repetir la auditoría sobre el motor con FK (L-21, L-24).

## 2. Hallazgos clasificados

Estados: **V** = verificado · **VP** = verificado parcialmente · **NV** = no verificado · **PAE** = pendiente de autorización externa.

### 2.1 Cifras y estructura
| # | Hallazgo | Estado | Evidencia |
|---|---|---|---|
| 1 | 1.563.950 procesos (1.453.886 en ámbito andaluz) | V | CNT-01/02/03 |
| 2 | 1.738.938 "adjudicaciones": son resultados; 56.967 sin adjudicación; 1.681.460 efectivas con proveedor | V | CNT-05/06 |
| 3 | 886.011 "contratos" = resultados con nº o fecha de formalización (605.557 menores de la Junta, solo con fecha) | V | CNT-04 |
| 4 | Integridad referencial: 0 huérfanos; claves únicas; contadores coherentes; una versión vigente por entrada | V | INT-01…07 |
| 5 | Validación pydantic: 0 rechazos | V | SEM-04 |
| 6 | v1 → v3: 47/49 comprobaciones idénticas (2 diferencias explicadas por la re-clave de 2 órganos con NIF de persona física); v2 → v3: 49/49 | V | VER-01 |
| 7 | **Importes repetidos por lote → sumas de fase 1 infladas** (agregación 212.573 → 93.556 M€; Junta XML 150.448 → 33.502 M€) | V (el patrón); NV (cualquier total corregido) | SEM-06/07 |
| 8 | 6.535 `TenderResult` duplicados exactos en origen | V | DUP-04 |
| 9 | `first_publication_date` mal derivada | V | TMP-05 |
| 10 | Fechas implausibles y orden de eventos incoherente (1.430 + 54 + … antes de 2000; 2.075 formalizaciones antes de la adjudicación) | V (recuento); NV (causa) | TMP-01/02 |
| 11 | 12.782 adjudicaciones con importe ≤ 0 en licitaciones (probables acuerdos marco) | V (recuento); NV (causa) | SEM-01 |

### 2.2 Cobertura
| # | Hallazgo | Estado | Evidencia |
|---|---|---|---|
| 12 | XML de la Junta ⊂ PLACSP agregación: 100 % de entradas, 100 % de versiones, 100 % de registros parseados idénticos; 300/300 en XML canónico (muestra) | V (parseado, 100 %); VP (XML canónico, muestra) | JXC-01…05 |
| 13 | Plataforma Junta: 0 datos antes de 2018; sin fecha de adjudicación; sin id. de órgano hasta 2024; sin documentos | V | COV-02/08/09/10 |
| 14 | 774/785 municipios con órgano en PLACSP; 757 con procesos | VP (cruce por nombre; ≥1 fallo confirmado) | COV-11 |
| 15 | 2.298 de 3.036 órganos PLACSP andaluces activos aparecen en los datos | V | COV-11 |
| 16 | Cobertura de órganos de la Junta | NV (sin directorio oficial) | `02-cobertura` §2 |
| 17 | Cobertura documental: 89 % de los procesos de licitaciones con referencias; 0 documentos descargados; 0 referencias en Junta/agregación | V | COV-10 |
| 18 | Feeds PLACSP prácticamente disjuntos entre sí (≤ 30 coincidencias) | V | DUP-02 |

### 2.3 TED
| # | Hallazgo | Estado | Evidencia |
|---|---|---|---|
| 19 | 98 % reproducido: 7.977/8.126 sobre "procesos con UUID"; 4,1 % sobre todos los procesos; 71 % de los SARA con versiones desde 2024 tienen UUID | V | TED-01/02 |
| 20 | placsp_licitaciones: 0 falsos positivos (100 % con expediente y órgano coincidentes) | V | TED-04 |
| 21 | Agregación: el UUID apunta mayoritariamente al anuncio (2.762) y no al procedimiento (819); ~1.670 enlaces sin corroboración independiente | VP | TED-01/04/07 |
| 22 | Falsos negativos: 414 enlazables por órgano + expediente sin UUID; 107 conflictos; 14 UUID existen en TED fuera del filtro ES61; 135 no existen en TED | V | TED-05/08 |
| 23 | 2016–2022: 0 % enlazable con la API | V | TED-06 |
| 24 | Histórico por XML masivo: 96/96 meses disponibles, 16,05 GB; la muestra 2020 trae NIF del comprador (41/42) y nº de expediente (42/42) | V (disponibilidad y contenido de la muestra); NV (enlace masivo, no ejecutado) | TED-09 |

### 2.4 Proveedores y organismos
| # | Hallazgo | Estado | Evidencia |
|---|---|---|---|
| 25 | 32.850 proveedores con CIF y varias denominaciones (reproducido) | V | ENT-01 |
| 26 | Clasificación: 76,8 % equivalentes o variantes; 23,2 % candidatos (error de origen 5.617, compartido 1.225, cambio de denominación 278, sin resolución 497; cifras deterministas tras la corrección del 2026-12-08) | VP (precisión estimada en 60 casos; las reglas no detectan acrónimos) | ENT-01 + revisión |
| 27 | Hay errores reales de NIF en origen (p. ej. BOMAG/MAQUINTER, REALE SEGUROS/REALE VIDA) | V (casos concretos); NV (prevalencia) | ENT-01 muestra |
| 28 | Órganos "con varios nombres" bajo un DIR3 = varios órganos de la misma entidad (Alcaldía/Pleno/JGL), no errores | V (12/12 casos) | ENT-02 |
| 29 | 278 candidatos de confianza media para proponer el DIR3 a órganos de la Junta identificados solo por nombre | VP (sin revisión humana) | ENT-03 |

### 2.5 Seguridad y privacidad
| # | Hallazgo | Estado | Evidencia |
|---|---|---|---|
| 30 | **v1 contiene DNI/NIE fuera de RAW** (winner_ids TED, títulos, nombres de fichero, nombres, lotes, claves de 2 órganos) | V | PRV-01 v1 |
| 31 | v3: 0 DNI/NIE en texto e identificadores; 20.570 residuos solo embebidos en códigos, con tasa de letra válida igual al azar (4,44 % frente a 4,35 %) | VP | PRV-01/02/03 v3 |
| 32 | Logs, metadatos, docs y salidas de auditoría v3: 0 patrones (solo valores sintéticos en tests) | V | PRV-01 v3 |
| 33 | Clave: permisos 600, fuera de Git, HMAC-SHA256 | V | `05-privacidad` §3 |
| 34 | **Clave sin copia de seguridad**; procedimiento cifrado creado y probado con clave ficticia | V (ausencia); V (procedimiento); pendiente del usuario (ejecución) | §3 |
| 35 | **FileVault desactivado** | V | `fdesetup status` |
| 36 | RAW y derivados eran legibles por otros usuarios del sistema → corregido a 700/600; `umask 077` en el pipeline | V | `stat`, `find` |
| 37 | Git: 0 commits; `.gitignore` excluye `data/`, la clave, `*.enc` y `audit/out/` | V | `git check-ignore` |

### 2.6 Licencias
| # | Hallazgo | Estado | Evidencia |
|---|---|---|---|
| 38 | Junta CKAN: CC BY 4.0 explícita | V | LIC-01 |
| 39 | PLACSP: sin licencia explícita; reutilización según la modalidad básica (RD 1495/2011, art. 8.1) y condiciones generales de Hacienda | V (texto de Hacienda); NV (aviso legal propio de PLACSP) | LIC-01 |
| 40 | PLACSP `robots.txt`: `Disallow: /` en ambos hosts | V | LIC-01 |
| 41 | Registro de Contratos y SiREC: sin licencia ni permiso de extracción ni de redistribución | PAE | carta 1 |
| 42 | TED: reutilización libre con reconocimiento; máx. 3 descargas concurrentes de paquetes | V (copia Wayback) | LIC-01 |

## 3. Cambios realizados en esta fase (sin destruir datos)
- **Código:**
  - minimización completa (`scrub_record`, `sanitize_text`, `sanitize_code`), aplicada en staging (CODICE, Junta CSV y TED);
  - versionado de derivados (`LOPUBLICO_DERIVED_VERSION`);
  - opción `allow_html` en el descargador para las páginas legales;
  - 2 tests nuevos (28/28 en verde).
- **Datos:**
  - v2 y v3 generadas desde RAW en `data/derived/`; **v1 intacta**;
  - copias de `docs/generated` y `profile.json` de v1 y v2 conservadas en sus carpetas `v1/` y `v2/`.
- **Nuevos RAW con procedencia:**
  - INE municipios;
  - un paquete TED diario de muestra;
  - 16 páginas legales, la de Hacienda dos veces porque la página cambia su ETag en cada petición;
  - certificado intermedio FNMT verificado con `openssl verify` contra la raíz de certifi.
- **Permisos y Git:** permisos de `data/` endurecidos; `.gitignore` endurecido.
- **Documentos:** auditoría `docs/audit/00…09`, cartas en `docs/audit/cartas/`, esquema SQL, plan de migración y versionado.
- **Ningún** dato se ha escrito fuera del equipo. Ninguna base de datos (local ni remota) se ha creado ni escrito. **No se ha usado AWS.**

## 4. Decisiones que necesita tomar usted
| # | Decisión | Recomendación |
|---|---|---|
| D1 | Borrar `data/staging` + `data/processed` (v1) | **Sí**: contienen DNI/NIE fuera de RAW y son reproducibles desde RAW con el código de la fase 1 |
| D2 | Borrar `data/derived/v2` | Sí, tras aceptar v3 (v2 → v3: 49/49 comprobaciones idénticas) |
| D3 | Borrar las copias temporales de la sesión (254 MB, scratchpad) | Sí |
| D4 | Activar FileVault | Sí (severidad alta) |
| D5 | Copia cifrada offline de la clave de seudonimización | Sí, con `scripts/pseudonym_key_backup.sh export …` |
| D6 | Enviar las cartas a la Junta y a la DGPE | Sí, tras revisión jurídica |
| D7 | Fase siguiente: migración a PostgreSQL local + TED XML 2016–2023 + DIR3 oficial | Sí, en ese orden |

## 5. Incertidumbres declaradas
- La precisión de la clasificación de entidades y los enlaces TED de agregación se apoyan en muestras pequeñas revisadas por una IA.
- No es posible excluir al 100 % que algún código estructurado contenga un DNI real (L-22).
- El esquema no se ha ejecutado. Las FK solo se han comprobado lógicamente en DuckDB.
- La cobertura de órganos de la Junta no es medible sin un directorio oficial.
- Las páginas legales de TED se leyeron vía Wayback (la web viva responde con un desafío anti-bot). Las de PLACSP no se pudieron leer.
