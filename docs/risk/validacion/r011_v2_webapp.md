# R011 v2 en la webapp (IRC 0.4.2)

R011 v2 se consulta en la ficha del expediente como **diagnóstico independiente**: indicador candidato (`candidate_only`), fuera del IRC compuesto. No interviene en la fórmula, las familias, los componentes ni los scores del IRC, que no cambian.

## 1. Arquitectura

Sigue el mismo camino que el IRC: cálculo por lotes, persistencia, capa pública materializada, API y ficha.

| Capa | Pieza | Qué hace |
|---|---|---|
| Cálculo | `risk/r011_v2/publish.py` | Calcula R011 v2 para todos los expedientes de una ejecución con `population.run(detail=True)` y `classify.py`. Usa la regla oficial de comprador (DIR3 estricto, `classify.buyer_key`). Añade los antecedentes relevantes de cada proveedor (`sql/pub_supplier_antecedents.sql`, los 5 más recientes y el total). Comprueba la huella (`--expect-fingerprint`). |
| Persistencia | Esquema nuevo `lp_risk_r011v2_<run_id>` | Tablas `meta` (ejecución, regla, huella), `process` (un registro por expediente: estado, motivos, ventana, cobertura del comprador y sectorial) y `supplier` (diagnóstico por proveedor, historial y antecedentes). No toca el esquema de la ejecución ni R011 v1. Si el esquema ya existe, se detiene: los resultados son inmutables. |
| Capa pública | Migración `app/db/migrations/0013_risk_r011_v2.sql` | Solo crea objetos nuevos: las vistas `lp_risk.current_r011_v2_*` (vacías hasta publicar) y las vistas materializadas `lp_public_v2.mv_risk_r011_v2`, `mv_risk_r011_v2_supplier` y `mv_risk_r011_v2_run`. Aplica el mismo control que el IRC (funcionalidad `irc`) y solo incluye procesos publicables (`mv_process`). |
| API | `GET /api/v1/processes/{id}/risk/r011` (`app/backend/lopublico_api/risk_r011.py`) | Permiso `irc`. Devuelve el estado agregado y el de cada proveedor, con motivos en lenguaje llano, ventana, cobertura (nivel y motivos), antecedentes, leyenda y procedencia (ejecución, regla, huella). La política proyecta los campos (`risk_r011_v2*` en `config/publication-policy.yaml`). No expone claves internas ni NIF de proveedores, y solo enlaza procesos y proveedores publicados. |
| Interfaz | `app/frontend/src/components/R011Panel.tsx` | Va en la ficha `/contratos/[id]`, sección «Análisis de señales de riesgo», debajo del panel del IRC y separado de él. Detallado en el apartado 2. |

### Estados en la interfaz

Cada estado se distingue por color, borde y símbolo, no solo por color:

| Estado | Etiqueta | Estilo |
|---|---|---|
| `con_antecedentes` | Antecedentes encontrados | ● borde continuo |
| `sin_antecedentes_observados` | Sin trayectoria observada en las fuentes disponibles | ◇ borde doble de acento |
| `no_evaluable_cobertura` | Cobertura insuficiente | ◌ discontinuo, aviso |
| `datos_insuficientes` | Datos insuficientes | – discontinuo, gris |
| `no_aplica` | No aplica | · gris |

## 2. Qué muestra la ficha

- **Estado del expediente:** el estado agregado, su explicación y los motivos.
- **Cobertura:**
  - Ventana analizada.
  - Cobertura del comprador, con la base de identidad usada.
  - Cobertura sectorial; si tiene más de cuatro motivos, se pliegan.
- **Sin trayectoria observada:** cuando el estado es `sin_antecedentes_observados`, se muestra siempre esta nota: «Sin trayectoria observada significa que no se ha encontrado ninguna adjudicación previa en las fuentes disponibles, no que el proveedor carezca de antecedentes reales».
- **Diagnóstico por proveedor:** cada proveedor tiene un bloque desplegable con su estado, sus motivos, su historial y sus antecedentes.
  - Con varios proveedores, el estado agregado se mantiene arriba y se explica la regla de agregación.
  - Un antecedente de una fuente no publicada se cuenta y se fecha, pero no se enlaza ni se identifica.
- **Leyenda:** recoge los cinco estados que pueden producirse. El estado «sin antecedentes con cobertura verificada» no se ofrece como resultado disponible; una nota explica que hoy no se produce porque no hay ninguna atestación.
- **Referencia histórica:** el estado de R011 v1 y la procedencia (ejecución, regla DIR3 estricto, huella y número de atestaciones).

## 3. Despliegue

`lopublico_v3` (clúster `data/pg/cluster17`, socket `data/pg/run`, sin TCP) es la **única** base de la webapp: la API en marcha lee de ella y en ella están las ejecuciones del IRC. No hay una base de producción separada. La activación de R011 v2 se ejecuta sobre `lopublico_v3`.

Los pasos 2 y 3 escriben en `lopublico_v3` y necesitan autorización expresa:

- **Migración 0013:** solo crea objetos nuevos (`lp_risk.current_r011_v2_*` y `lp_public_v2.mv_risk_r011_v2*`) y registra la versión en `lp_public.schema_migration`.
- **Sincronización de la política (`migrate.py`):** vacía y vuelve a llenar `lp_public.policy_source`, `policy_field` y `policy_feature` desde `config/publication-policy.yaml`, y registra la versión 2026-12-12.14. Las fuentes no cambian, así que PLACSP sigue en `PENDIENTE`.
- **`publish.py --write --publish`:** crea el esquema `lp_risk_r011v2_<run_id>`, apunta las vistas `lp_risk.current_r011_v2_*` y refresca las tres vistas materializadas de R011 v2.

Antes de escribir hay que tener una copia de seguridad recuperable de lo que se modifica (ver el apartado 5). La copia de `scripts/backup.py` solo incluye la definición de los esquemas, no los datos.

```bash
# 1) simulación, sin escribir: calcula y comprueba la huella oficial
LOPUBLICO_PGHOST="data/pg/run" .venv/bin/python -m risk.r011_v2.publish --schema lp_risk_run_20261211t165637z \
    --expect-fingerprint e64ec22b8a75dce039e466bbcf72c642fd464251d2b074b90fab8a538ac40d72
# 2) migración 0013 y sincronización de la política (2026-12-12.14)
.venv/bin/python -I app/db/migrate.py
# 3) persistir y publicar
LOPUBLICO_PGHOST="data/pg/run" .venv/bin/python -m risk.r011_v2.publish --schema lp_risk_run_20261211t165637z \
    --expect-fingerprint e64ec22b… --write --publish
```

Mientras no se publique, la API responde `available: false` con el motivo y la ficha muestra «Diagnóstico no disponible». El resto de la ficha y el IRC no cambian.

## 4. Verificación realizada (2026-12-12)

- **Cálculo:** `publish.py` reproduce la huella oficial `e64ec22b…` y las 2.031 activaciones de v1 (38 `con_antecedentes`, 808 `no_evaluable_cobertura`, 1.185 `sin_antecedentes_observados`). La producción se leyó siempre en transacciones `READ ONLY`.
- **Pila aislada:**
  - Base PostgreSQL efímera en `127.0.0.1:55432` con un subconjunto de la capa pública copiado en solo lectura.
  - Migración 0013 aplicada con `migrate.py`, y `publish.py --write --publish` ejecutado contra esa base.
  - API y frontend de la rama en puertos propios, con un almacén de usuarios temporal.
  - Para ver todos los estados en la ficha, se copió el resultado real de 4 emergencias PLACSP sobre 4 expedientes públicos. Es un fixture sintético, solo en esa base.
- **Pruebas:**
  - `risk/r011_v2/tests/test_publish.py`: unitarias del cálculo y del contrato de columnas con la migración.
  - `app/backend/tests/test_risk_r011.py`: unitarias de la API más integración contra la base local en solo lectura.
  - `app/e2e/test_ui_r011.py`: interfaz con Playwright.
- **IRC:** las sumas de control de `lp_public_v2.mv_risk_score`, `mv_risk_signal` y el `score` de la ejecución son idénticas antes y después. No cambia el código del IRC (`risk/sql`, `risk/run.py`, `risk.py`, `risk_explain.py`, metodología).

## 5. Limitaciones

- **PLACSP no es publicable.** Las 30.690 emergencias de la ejecución son de PLACSP, que la política mantiene en `PENDIENTE`. Ningún expediente PLACSP está en `mv_process`. Los 3.564.858 expedientes publicados no informan del tipo de tramitación, así que con la política actual la webapp solo puede mostrar `datos_insuficientes` («La fuente no informa del tipo de tramitación»). Los demás estados aparecerán cuando se autorice una fuente con emergencias. La interfaz y la API ya los soportan y están probados.
- **Ejecución de origen distinta.** La ejecución publicada del IRC es `20261209T032937Z` (0.3.0), y R011 v2 se calcula sobre `20261211T165637Z` (0.4.1). Cada panel indica su propia ejecución. El IRC muestra su aviso de versión metodológica distinta, como hasta ahora.
- **Nombres de proveedor.** Solo se nombran los proveedores publicados en `mv_supplier`. Los demás aparecen como «Adjudicatario identificado (no publicado en el portal)».
- **Atestaciones.** No hay ninguna, así que `sin_antecedentes_cobertura_verificada` no se produce (cero casos).
