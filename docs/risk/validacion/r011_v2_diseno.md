# R011 v2: novedad de proveedor con cobertura histórica explícita (IRC 0.4.2)

**Estado:** diagnóstico experimental, fuera del IRC compuesto. No sustituye a R011 v1 en las ejecuciones del IRC. Validación cerrada el 2026-12-12 con la regla de comprador DIR3 estricto (apartado 5).
**Código:** `risk/r011_v2/` (clasificación en `classify.py`, controles en `controls.py`, consultas en `sql/`, ejecución en `evaluate.py`).

## 1. Problema

R011 v1 (`risk/sql/R011.sql`) se activa cuando un adjudicatario de un expediente de emergencia no tiene adjudicaciones observadas del mismo órgano (`body_key`) ni de la misma división CPV en los tres años anteriores. La ausencia de registros se trata como ausencia de trayectoria, pero nada en el esquema de ejecución demuestra que las fuentes cubran toda esa ventana.

## 2. Separación de v1 y v2

- R011 v1 no se modifica. `risk/sql/`, `risk/run.py` y `config/risk-methodology.yaml` son idénticos a los de la ejecución 0.4.1: `code_sha256 = 44ea5f22…8b1e` y `methodology_sha256 = ea327129…4235` coinciden con `lp_risk.run`.
- R011 v2 no escribe en la base. Lee una ejecución existente (`proc`, `aw`, `signal` solo para mostrar v1), la release `lp_rel` (NIF del comprador, proveedores) y `lp_meta.raw_file` (ficheros ingeridos). La sesión es `READ ONLY`.
- Los estados de v2 usan nombres distintos a los de v1 (`activada`, `no_activada`, `no_evaluable`, `no_aplica`), para que no puedan mezclarse.

## 3. Estados

| Estado | Cuándo | Justificación |
|---|---|---|
| `no_aplica` | Tramitación ordinaria o urgente (`urgency_code` 1 o 2) | R011 solo evalúa emergencias. Se mantiene igual que en v1. |
| `datos_insuficientes` | Falta un dato esencial del expediente: tramitación, fecha válida de adjudicación o formalización, fecha ≥ 2015, órgano o CPV. También cuando ningún adjudicatario está identificado por CIF válido, incluidas las UTE sin NIF ni integrantes identificados. | Sin esos datos no se puede ni definir la ventana ni buscar antecedentes. |
| `con_antecedentes` | Al menos un antecedente del mismo comprador (por `body_key` o comprador normalizado) o de la misma división CPV en la ventana | Una observación positiva es concluyente aunque la cobertura sea parcial. |
| `no_evaluable_cobertura` | Sin antecedentes relevantes y (a) la cobertura de algún componente es `desconocida` o (b) parte del historial previo carece de CPV | No se puede distinguir ausencia real de ausencia de datos. |
| `sin_antecedentes_observados` | Sin antecedentes y ambos componentes con cobertura al menos `parcial` | Ausencia observada. **No** es ausencia real ni detección validada. |
| `sin_antecedentes_cobertura_verificada` | Sin antecedentes y ambos componentes `verificada` | Única situación en que puede afirmarse ausencia de antecedentes en la ventana. |

Respecto a la taxonomía propuesta, `no_aplica` se añade para no confundir los expedientes no urgentes (VA-01, VA-02) con falta de datos. El historial previo sin CPV, que en v1 era `no_evaluable`, pasa a `no_evaluable_cobertura`: es una laguna del historial, no del expediente evaluado.

**Agregación por expediente:** cada adjudicatario identificado se clasifica por separado. El expediente toma el estado más relevante para revisión, en este orden: verificada, observados, no evaluable por cobertura, datos insuficientes, con antecedentes. Si todos los adjudicatarios tienen datos insuficientes, el expediente también. El detalle por proveedor se conserva.

## 4. Cobertura

La cobertura se evalúa en dos componentes, porque R011 combina dos búsquedas con requisitos distintos.

### 4.1 Componente comprador

¿Están todas las adjudicaciones del comprador en la ventana dentro de canales ingeridos?

1. **Comprador:** se usa el comprador normalizado (apartado 5) y todos sus órganos.
2. **Canales:** son las fuentes de la ejecución en las que el comprador tiene adjudicaciones. Las consultas preliminares de mercado no cuentan como canal.
3. **Ingesta acreditada:** un año está cubierto si hay un fichero RAW `valid` en `lp_meta.raw_file` con periodo de ese año (`AAAA`, `AAAAMM`, `AAAAQn`, `AAAA-…`). Los ficheros únicos (`all`) y las páginas de API no acreditan periodos y dan cobertura desconocida.
4. **Clasificación:**
   - `desconocida` si el canal del propio expediente no tiene ingesta acreditada en todos los años de la ventana, o si el comprador se observa por primera vez después del inicio de la ventana.
   - `verificada` solo si existe además una atestación externa para ese comprador que abarque toda la ventana.
   - `parcial` en cualquier otro caso. Se enumeran los canales secundarios sin ingesta completa (por ejemplo `placsp_menores`, que empieza en 2018).

### 4.2 Componente sectorial (nacional)

¿Están todas las adjudicaciones del proveedor en la misma división CPV, de cualquier comprador de España, dentro de las fuentes?

- `desconocida` si la fuente troncal (`placsp_licitaciones`) no está ingerida en toda la ventana.
- `verificada` solo con una atestación nacional y sin huecos conocidos.
- `parcial` en cualquier otro caso. Se enumeran los huecos medidos fuente por fuente:
  - `sin_historial_sectorial_utilizable`: ninguna adjudicación con fecha de adjudicación, proveedor identificado y CPV ese año.
  - `historial_sectorial_parcial`: las utilizables son menos de la mitad de las adjudicaciones de la fuente ese año.

### 4.3 Atestaciones (`config/r011_v2_coverage_attestations.tsv`)

Una atestación afirma, con una referencia documental, que todas las adjudicaciones de un ámbito en un periodo se publicaron en un canal ingerido. Cada fila requiere evidencia y el cargador rechaza las filas sin ella. **El registro está vacío.** No se ha encontrado evidencia de ese tipo para ningún comprador ni para el ámbito nacional.

Las obligaciones legales de publicación (por ejemplo, el art. 347 LCSP) **no** son atestaciones: indican lo que debería publicarse, no lo que se publicó.

### 4.4 Por qué los registros antiguos no bastan

Que un comprador tenga registros anteriores a la ventana no demuestra que todo lo posterior esté publicado. Los datos lo muestran:

- ADIF aparece en `placsp_licitaciones` desde 2014, pero el volumen anual crece de 35 a 115, 190, 355, 329, 542 y 864 expedientes entre 2014 y 2020. En `placsp_menores`, ADIF tiene 73 expedientes en 2017 y 1.465 en 2018.
- Puertos del Estado aparece desde 2012, pero en `placsp_menores` tiene 23 expedientes en 2017, 4 en 2018 y 85 en 2019.

Por eso la cobertura nunca se declara `verificada` sin una atestación externa.

## 5. Identidad del comprador

**Regla oficial: DIR3 estricto** (decisión del 2026-12-12; `classify.buyer_key`).

- **Clave:** dos órganos son el mismo comprador solo si ambos declaran exactamente un NIF válido (`buyer_nif_declared` normalizado: mayúsculas, sin separadores ni prefijo `ES`, formato CIF), el mismo NIF, **y** la misma entidad DIR3 enlazada desde la fuente (`lp_rel.contracting_body.entity_link_basis = 'fuente_dir3_unico'`, clave `ent:dir3:…`). La clave es `buyer:nif:<NIF>|<entidad DIR3>`.
- **No se une** por NIF solo, por similitud de nombre ni por una entidad derivada del propio NIF (`ent:nif:…`, `entity_link_basis = 'fuente_nif_unico'`), porque esa entidad no es una confirmación independiente.
- **Sin acreditación** (sin NIF, con varios NIF o sin entidad DIR3 de la fuente), el órgano conserva su `body_key` y su historial propio. La base queda en `buyer_basis`: `body_key_sin_nif`, `body_key_nif_multiple` o `body_key_sin_dir3_acreditado`.
- `body_key` se conserva como dato complementario. El antecedente cuenta como mismo comprador si coincide por `body_key` **o** por comprador normalizado.
- **Riesgo medido en `lp_rel`:**
  - Hay 9.864 NIF de comprador válidos. 7.842 aparecen en más de un `body_key` (fragmentación) y 4.909 con más de un nombre.
  - 140 NIF corresponden a varias entidades DIR3. Ejemplos: P2807900B (Ayuntamiento de Madrid, 79 órganos y 33 entidades), S1911001D (Junta de Castilla-La Mancha, 243 órganos y 29 entidades). Con la regla oficial solo se unen los órganos de la misma entidad, no todo el NIF.
  - 74 órganos declaran más de un NIF válido; se excluyen.
  - 5.391.238 de 9.452.153 expedientes no tienen NIF de comprador válido y mantienen `body_key`.
  - Entidades de `contracting_body`: 27.346 enlazadas por DIR3 desde la fuente, 5.758 derivadas del NIF y 15.889 órganos sin entidad.

**Regla anterior (histórica): `nif_entidad_unica`** (PR #10; `classify.buyer_key_nif_entidad_unica`). El NIF sustituía a `body_key` cuando el órgano declaraba un único NIF válido y ese NIF correspondía a lo sumo a una entidad. Aceptaba entidades `ent:nif:…` y no tenía en cuenta los órganos sin entidad: de las 42 activaciones de v1 que pasaban a `con_antecedentes` por NIF, DIR3 solo confirma 30. Se conserva como referencia histórica y análisis de sensibilidad (`population.py --buyer-rule nif_entidad_unica`). Resultados de ambas reglas en `r011_v2_poblacion.md`.

## 6. UTE

- Una UTE sin NIF (clave por nombre) no está identificada: `datos_insuficientes`.
- Una UTE con NIF propio (`U…`) pero sin integrantes confirmados se evalúa con su propio historial. La cobertura de identidad se limita a `parcial`, porque el historial de los integrantes no es observable, así que nunca llega a `sin_antecedentes_cobertura_verificada`.
- Con integrantes confirmados por una fuente de identificadores (escritura de la UTE o registro AEAT), `merge_ute_history` suma el historial de los integrantes. La base no contiene ninguna relación UTE–integrante, por lo que este camino solo está cubierto por pruebas.

## 7. Limitaciones

- No hay atestaciones, de modo que `sin_antecedentes_cobertura_verificada` no se produce con los datos actuales. Es el resultado esperado de no inferir cobertura sin evidencia.
- La cobertura de ingesta se mide por año natural. Un fichero anual `valid` acredita que se descargó el año, no que la fuente publicara todo lo de ese año.
- La primera observación del comprador depende de la calidad de `body_key` y del NIF declarado. Si el comprador cambió de canal o de nombre antes de la ventana, puede parecer posterior.
- El componente sectorial no puede acreditarse: hay plataformas autonómicas sin datos para 2017–2020 y otras sin CPV o sin fecha de adjudicación.
- Un organismo publicado con órganos sin entidad DIR3 queda fragmentado y puede parecer comprador nuevo. Cae en `no_evaluable_cobertura` o `sin_antecedentes_observados`, nunca en `sin_antecedentes_cobertura_verificada`.
- v2 no modifica la regla ni el umbral de v1. La evaluación sobre la población completa, sin muestreo, está en `r011_v2_poblacion.md`.
- La integración en la webapp (persistencia, API, ficha del expediente y despliegue) está en `r011_v2_webapp.md`.
