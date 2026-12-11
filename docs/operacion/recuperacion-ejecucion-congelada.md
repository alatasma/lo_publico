# Recuperación de los datos de la ejecución congelada del IRC

Fecha: 2026-12-10. Material interno.

## Qué es y por qué no está en la copia de seguridad

| Elemento | Valor |
|---|---|
| Ejecución | `20261209T032937Z` · esquema `lp_risk_run_20261209t032937z` · metodología `irc-0.3.0-experimental` |
| Tamaño | 11 tablas, unos 53 GB. Ejemplos: `signal` tiene 94.798.530 filas y `score`, 9.479.853 |
| Dónde está | Solo en el clúster PostgreSQL local (`data/pg/cluster17`, 271 GB en total), en un disco cifrado con FileVault |
| Datos sensibles | `aw`, `in_award`, `src_cif` y `src_first_cif` contienen `supplier_key` (claves con el NIF del adjudicatario). Las entradas proceden de `lp_rel`, que incluye PLACSP, no autorizado para publicación |
| Copia de seguridad | Contiene la **definición** de los esquemas (`db/schema.sql`) y la **fila de metadatos** de `lp_risk.run`, pero **no los datos**. Así lo decidió el responsable en la fase 5: no convertir la ejecución en una copia permanente de información sensible por comodidad de reproducción |
| Línea base de integridad | `docs/operacion/linea-base-ejecucion-congelada.json`: filas y huella de contenido de cada tabla, fila de `lp_risk.run` y definición de las vistas `lp_risk.current_*`. Generada el 2026-12-10 |

Comprobar que la ejecución sigue intacta (solo lectura, alrededor de 1 minuto):

```bash
.venv/bin/python -I scripts/frozen_run_fingerprint.py --compare docs/operacion/linea-base-ejecucion-congelada.json
```

## Opciones de recuperación

Hay tres vías, con requisitos y garantías distintos. **Las opciones B y C crean copias con NIF y requieren autorización expresa del
responsable antes de ejecutarse.** Esa autorización debe documentar la justificación operativa, quién puede acceder y las garantías
de protección de datos. La opción A no copia datos sensibles.

### A. Recalcular (sin copiar datos sensibles)

Sirve si se pierde la ejecución pero se conservan, o se pueden reconstruir, los datos de entrada.

1. **Requisitos:**
   - las vistas `lp_rel` en el mismo estado que el 2026-12-09, reconstruidas desde RAW con los scripts de datos si se perdió el clúster (son horas de proceso);
   - PostgreSQL 17 con colación `C`, de la que depende R009 (véase la fase 5);
   - la misma metodología y el mismo código. Se comprueba con `scripts/healthcheck.py` («Ejecución del IRC») o con las huellas registradas en `config/risk-rule-maturity.yaml`.
2. **Recalcular:** `.venv/bin/python -I risk/run.py real`.
   - Crea una ejecución **nueva**, con otro identificador y otro esquema. Nunca sobrescribe otra.
   - Escribe en la base, así que necesita la autorización habitual para calcular.
3. **Comparar** la huella de cada tabla del nuevo esquema con la de la línea base. Hay que ajustar el nombre de esquema en `frozen_run_fingerprint.py` o usarlo como plantilla.
   - Si todas coinciden, la nueva ejecución reproduce exactamente la congelada.
   - Si alguna difiere, las entradas cambiaron. La nueva ejecución **no** sustituye a la de referencia de las fases 4 y 5.
4. **Usarla como referencia** (cambiar las vistas `lp_risk.current_*` con `risk/publish.py` y actualizar `config/risk-rule-maturity.yaml`) solo con autorización expresa.

**Limitación:** no garantiza los mismos datos si las fuentes se actualizaron después. Por eso existe la línea base de huellas.

### B. Copia cifrada solo del esquema de la ejecución (requiere autorización)

Es una copia exacta de los 53 GB. Se comprime a un tamaño estimado de entre 10 y 20 GB.

```bash
# NO EJECUTAR sin autorización expresa (contiene NIF de adjudicatarios)
PGHOST="$PWD/data/pg/run" /opt/homebrew/opt/postgresql@17/bin/pg_dump -Fc -Z 6 \
  -n lp_risk_run_20261209t032937z -t lp_risk.run lopublico_v3 \
| openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -out /RUTA/AUTORIZADA/ejecucion-20261209T032937Z.dump.enc
shasum -a 256 /RUTA/AUTORIZADA/ejecucion-20261209T032937Z.dump.enc   # anotar junto a la copia
```

**Restauración** (en un clúster sin ese esquema):

```bash
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in ejecucion-20261209T032937Z.dump.enc \
| PGHOST="$PWD/data/pg/run" /opt/homebrew/opt/postgresql@17/bin/pg_restore -d lopublico_v3 --no-owner
.venv/bin/python -I scripts/frozen_run_fingerprint.py --compare docs/operacion/linea-base-ejecucion-congelada.json
```

**Si ya existe la fila de la ejecución** en `lp_risk.run`, restaure solo el esquema: `pg_restore -n lp_risk_run_20261209t032937z`.

**Si faltan las vistas** `lp_risk.current_*`, se recrean desde `db/schema.sql` de la copia de seguridad. Para que la capa pública vuelva a mostrar la ejecución:
1. ejecute `risk/publish.py 20261209T032937Z`;
2. refresque `mv_risk_summary` y `mv_risk_activation` (migraciones 0010 y 0012).

**Custodia:**
- el fichero va en un soporte fuera del equipo y con acceso restringido;
- la contraseña se guarda aparte, en un gestor de contraseñas;
- la copia, su ubicación y su eliminación se registran en la auditoría como evento manual;
- hay que fijar una fecha de revisión para decidir si se elimina.

### C. Copia física de todo el clúster (requiere autorización)

Protege toda la base: datos derivados, PLACSP interno y todas las ejecuciones, unos 271 GB. Se hace con el clúster detenido o con `pg_basebackup`, y siempre cifrada (por ejemplo, una imagen de disco cifrada).

**Ventaja:** es la recuperación más rápida del servicio completo.

**Inconvenientes:** es la de mayor exposición y la que ocupa más espacio. Tiene las mismas condiciones de custodia que B y, además, incluye datos no publicables de PLACSP.

## Recomendación para el piloto

- **Mantener la decisión actual:** la ejecución se queda solo en el equipo cifrado.
- **Comprobarla antes y después del piloto** con `scripts/final_check.py`, que incluye la huella completa.
- **Aceptar la opción A como vía de recuperación por defecto.**
- **Valorar la opción B solo si** el piloto pasa a depender de la ejecución de referencia y la pérdida del equipo supone un riesgo inaceptable. En ese caso hace falta autorización expresa y quedan pendientes de decidir el soporte, el acceso y la duración de la custodia.
