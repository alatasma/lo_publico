# Informe de privacidad y seguridad

Evidencias:
- `audit/privacy_scan.py` → `audit/out/v1/PRV-01.json` y `audit/out/v3/PRV-01.json`;
- `audit/privacy_residuals.py` → `audit/out/v3/PRV-02.json`; `audit/out/v3/PRV-03.json`;
- tests `test_sanitize_text_and_codes` y `test_ted_person_ids_scrubbed`;
- `scripts/pseudonym_key_backup.sh` (probado con clave ficticia).

Método: se buscan patrones DNI/NIE con **letra de control válida** en todas las columnas de texto, lista y JSON de staging y
processed, y en metadatos, logs, documentación, salidas de auditoría, scripts y código. Ningún valor se imprime ni se guarda; solo
se registran recuentos y hashes truncados.

> Los datos seudonimizados **siguen siendo datos personales** (RGPD, considerando 26). Las capas derivadas contienen además
> **nombres** de personas físicas adjudicatarias, que la ley obliga a publicar pero que siguen requiriendo protección.

## 1. ¿Hay DNI/NIE fuera de RAW?

### v1 (fase 1): **sí — la afirmación de la fase 1 era falsa**
La fase 1 solo eliminaba los DNI de los campos NIF. Quedaban en texto libre y en TED. Apariciones con letra válida (PRV-01 v1):

| Lugar | Apariciones (valores distintos) | Naturaleza |
|---|---|---|
| `ted_notices.winner_ids` (staging y processed) | 285 (231) | **Identificadores de adjudicatarios persona física** |
| `processes.title` | 495 (249) | Mezcla: DNI reales ("CONTRATACIÓN DE D. … CON DNI …") y códigos |
| `documents.file_name` | 153 (117) | **Reales**: "CONTRATO [DNI - NOMBRE APELLIDOS]" |
| `award_suppliers.name_raw` / `suppliers.names` | 72 / 51 | **Reales** (DNI tecleado en el campo nombre) |
| `lots.name` | 25 (10) | Mezcla ("NIF: …" de personas) |
| `processes.buyer_org_key`, `organizations.org_key`, `entity_identifiers` | 183 / 2 / 3 | **Reales**: 2 órganos identificados con el NIF de una persona física |
| `staging/*` (record_json, TED fields_json, Junta CSV) | miles | Reales y códigos |
| `audit/out/v1/ENT-*.csv` | 5 | Salidas de auditoría generadas desde v1 |

### v3 (vigente candidata): **no en campos de texto ni de identificador**
- Remediación:
  - `scrub_record()`: los identificadores de personas pasan a seudónimo HMAC;
  - `sanitize_text()`: el DNI/NIE en texto libre se sustituye por `[DNI/NIE]`;
  - `sanitize_code()`: en códigos solo se enmascara si el valor completo es un DNI/NIE.

  Se aplica en staging antes de escribir nada (CODICE, Junta CSV, TED) y se genera en una versión nueva (`data/derived/v3`). Tests añadidos.
- Residuos en v3 (PRV-02): **20.570 apariciones, todas `embebido_en_codigo`, 0 `valor_completo`**:
  - `folder_id`: 881 en processed, 17.346 en el índice de staging;
  - `contract_id_raw`: 184; `documents.id`: 39; `entry_id`: 2; `orig_num_expediente` (Junta): 2;
  - en JSON solo bajo claves de código: `folder_id` 1.773, `contract_id` 244, `id` 51, `internal-identifier-proc` 34, `contract-identifier` 14.
- Prueba estadística (PRV-03): de 19.846 tokens "8 dígitos + letra" en `folder_id`, el 4,44 % tiene letra válida. Al azar se espera
  el 4,35 % (1/23). **Es coherente con números de secuencia, no con DNI.**
- Ficheros de texto: los únicos patrones están en tests y en la docstring de `identifiers.py`. Son **valores sintéticos**
  (ejemplos de manual, no de personas reales) y la caché de pytest.
- Estado: **verificado parcialmente**. No hay DNI/NIE en texto ni en identificadores. En los códigos estructurados, la ausencia se
  apoya en el contexto y en la estadística: no puede excluirse al 100 % que algún código incorpore un DNI real.

### Pendiente por la regla "no destruir datos"
`data/staging` y `data/processed` (v1) y `data/derived/v2` **siguen existiendo**. v1 contiene DNI/NIE fuera de RAW. Están protegidos
(permisos 700/600, fuera de Git) y **su borrado requiere su aprobación** (ver informe final).

## 2. Logs y exportaciones
- `data/metadata/logs/*.log`, `downloads.jsonl`, `runs/*.json`, `profile.json` y `raw_inventory.csv`: **0** patrones válidos (PRV-01).
- `docs/` (incluidos `docs/generated/`): **0**.
- `audit/out/v3`: **0**. `entities.py` sanea los nombres antes de escribir. Las salidas de v1 se regeneraron con saneamiento.
- Las exportaciones de auditoría contienen nombres de **personas jurídicas** y muestras de registros. Están fuera de Git (`audit/out/`).
- No hay "exportaciones" publicadas: nada se ha subido a ningún servicio.

## 3. Clave de seudonimización
| Control | Estado | Evidencia |
|---|---|---|
| Ubicación | `data/metadata/.pseudonym_key`, fuera de Git (`git check-ignore` ✓) | §5 |
| Permisos | `-rw-------` (600), propietario único | `stat` |
| Algoritmo | HMAC-SHA256 truncado a 20 hex (80 bits); un hash sin clave sería reversible por fuerza bruta en el espacio de 10⁸ DNI | `identifiers.py` |
| Uso | Solo en local. No se transmite | código |
| **Copia de seguridad** | **NO EXISTE.** Time Machine no tiene destino configurado (`tmutil destinationinfo`: "No destinations configured") | §comando |
| Procedimiento de copia/recuperación | `scripts/pseudonym_key_backup.sh` (AES-256-CBC + PBKDF2 600.000 iteraciones, no sobrescribe, verifica la huella). **Probado con clave ficticia**: huella idéntica tras exportar y restaurar, rechaza la sobrescritura y falla con frase incorrecta | prueba en scratchpad |
| Pérdida de la clave | No expone datos, pero rompe la vinculación con seudónimos anteriores (habría que regenerar todo y los seudónimos cambiarían) | — |
| **Acción pendiente (usuario)** | Ejecutar `scripts/pseudonym_key_backup.sh export <soporte-offline>/lp_key_AAAAMMDD.enc`, guardar la frase de paso en un gestor de contraseñas y anotar la huella | — |

## 4. Permisos de acceso a RAW y derivados
- Antes: directorios 755 y **918 de 919 ficheros legibles por otros usuarios** del sistema.
- **Ahora:** `chmod -R go-rwx data` → `drwx------` y `-rw-------`. 0 ficheros legibles por grupo u otros. El cambio es reversible y no borra nada.
- `scripts/run_all.sh` ejecuta con `umask 077`, así que los ficheros nuevos se crean privados.
- **FileVault está DESACTIVADO** (`fdesetup status` → "FileVault is Off"). Los 14 GB de RAW con datos personales, los derivados
  y la clave de seudonimización están **sin cifrar en disco**: cualquiera con acceso físico al equipo o al disco puede leerlos.
  **Hallazgo de severidad alta. Recomendación: activar FileVault** (decisión del usuario; no se ha cambiado).

## 5. Git
- El repositorio no tiene ningún commit (`git log` vacío): **no se ha versionado nada todavía**.
- `.gitignore` endurecido: `data/` completo, `**/.pseudonym_key`, `*.enc`, `audit/out/`. Comprobado con `git check-ignore`: la clave,
  `downloads.jsonl`, las salidas de auditoría y los derivados están ignorados; docs y código siguen siendo rastreables.
- Recomendado antes del primer commit: un hook `pre-commit` que ejecute `audit/privacy_scan.py` sobre los ficheros preparados.

## 6. Otras copias fuera del proyecto
- Scratchpad de la sesión (`/private/tmp/claude-501/…/scratchpad`): **254 MB** de muestras y ZIPs de descubrimiento (incluye datos
  personales de origen). Directorio raíz con permisos 700. El sistema lo limpia, pero **se propone borrarlo** (requiere aprobación).
- Salidas por terminal de esta sesión: los escaneos imprimen solo recuentos, nunca valores.

## 7. Datos personales que permanecen (a sabiendas)
| Dato | Dónde | Justificación | Medida |
|---|---|---|---|
| Nombres de personas físicas adjudicatarias | processed (`award_suppliers.name_raw`, `suppliers.names`), staging | Publicación legal obligatoria (perfil de contratante). Necesarios para auditar | Fuera de Git. Permisos 600. En el esquema propuesto pasan a `lp_restricted`. **No redistribuir** |
| Seudónimos HMAC de DNI/NIE | processed (`sup:person:*`), staging | Vinculación sin exponer el DNI | Siguen siendo datos personales |
| Contactos de órganos, DNI/NIE originales, documentos | Solo RAW | Conservación íntegra de originales | RAW 700/600, fuera de Git, no redistribuible |
