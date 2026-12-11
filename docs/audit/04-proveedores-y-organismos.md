# Auditoría de proveedores y organismos (sin fusiones)

Evidencias: `audit/entities.py` → `audit/out/v3/ENT-01_suppliers.csv`, `ENT-01_review_sample.json`, `ENT-02_orgs.csv`,
`ENT-03_org_cross_key_candidates.csv`, `ENT-summary.json` (log: `audit/out/entities_v3.log`).
**No se ha fusionado ninguna entidad.** Las clases son reglas automáticas de **triaje**. Su precisión se ha estimado con una revisión
manual de muestras aleatorias (semilla 20261208).

## 1. Proveedores con CIF válido y varias denominaciones

Cifra comunicada en la fase 1: 32.850. **Reproducida: 32.850** (v1 y v3).

> **Corrección 2026-12-08 (reproducibilidad).** Al repetir la auditoría se detectó que la agrupación de nombres dependía del orden de
> las filas cuando dos denominaciones tenían la misma frecuencia (desempate no determinista): entre dos ejecuciones cambiaba la clase
> de **203 proveedores (0,6 %)**. Se fijó el desempate (frecuencia desc., nombre asc.) en `audit/entities.py` y se verificó que dos
> ejecuciones consecutivas producen ficheros idénticos. Las cifras de esta tabla son las deterministas; el total de equivalentes +
> variantes (76,8 %) no cambia. Las muestras de precisión se tomaron con la versión anterior y siguen siendo orientativas.

| Clase (regla) | v3 | % | Precisión estimada en la muestra (10 casos) |
|---|---|---|---|
| **Mismo identificador, nombres equivalentes** (iguales tras normalizar mayúsculas, tildes, puntuación y forma jurídica) | 16.203 | 49,3 % | Alta (por construcción) |
| **Variantes ortográficas** (un único grupo de similitud ≥ 0,85 o inclusión de tokens) | 9.030 | 27,5 % | 10/10 correctas |
| **Posible error de origen** (grupos minoritarios ≤ 2 adjudicaciones o < 5 %, distintos del dominante) | 5.617 | 17,1 % | ≈3–4/10 errores reales de NIF (BOMAG/MAQUINTER, REALE SEGUROS/REALE VIDA, LEFEBVRE). El resto son acrónimos o nombres comerciales de la misma empresa (CPPS, Grupo OHP, Estación de Servicio Los Pinos) |
| **Identificador compartido** (≥ 2 grupos relevantes, solapados en el tiempo) | 1.225 | 3,7 % | ≈1–2/10. La mayoría son acrónimos o abreviaturas (GECONSAA = "Gestión y Control de Servicios de Abastecimiento", INERSUR, METTLER-TOLEDO S.A.E.) o cambios corporativos (GE Healthcare → Cytiva) |
| **Cambio de denominación** (grupos relevantes sin solape temporal) | 278 | 0,8 % | ≈5–6/10 cambios reales (Hipopoto → OpenWebinars, Womack Integrated Marketing → Womack Communication Group, Cañadas Arte → Artixion). El resto son variantes o acrónimos |
| **Sin resolución posible** (no encaja en las reglas; p. ej. sin fechas) | 497 | 1,5 % | Muchos son acrónimos (CONTURSA, GESTAGUA) o adquisiciones (Alere → Abbott Rapid Diagnostics) |

Además: **12.691 personas físicas seudonimizadas** con varios nombres. Se cuentan en agregado y sus nombres no se exportan.

**Interpretación:**
- El 76,8 % (equivalentes + variantes) es **resoluble con alta confianza** por normalización.
- El 23,2 % restante (7.617) son **candidatos** que necesitan revisión humana. Las reglas no detectan acrónimos y esa es la principal
  fuente de falsos positivos en las clases "compartido", "error" y "sin resolución".
- Los errores reales de NIF existen y afectan a los importes atribuidos (p. ej. un CIF con adjudicaciones de dos empresas distintas):
  **no se deben agregar importes por CIF sin revisar la clase**.
- Estado: **verificado parcialmente.** Recuento verificado; clasificación con precisión medida solo en una muestra de 60 casos revisados
  por el auditor, que es un sistema de IA. **Necesita confirmación humana.**

Mejoras propuestas (no implementadas): detector de acrónimos; registro mercantil (BORME) como fuente de cambios de denominación;
cola de revisión con `entity_link_candidate.review_status`.

## 2. Organismos contratantes

| Medida | Valor | Evidencia |
|---|---|---|
| Órganos (claves) con varias denominaciones | 801 | ENT-02 |
| …clave DIR3 | 678 (variantes 230, "posible error" 229, "compartido" 149, sin resolución 56, cambio 10, equivalentes 4) | ENT-summary |
| …clave NIF | 112 | ENT-summary |
| Nombres normalizados compartidos por varias claves | 880 | ENT-03 |
| …confianza media: el mismo nombre aparece con clave por nombre y con clave DIR3 → proponer DIR3 | 278 | ENT-03 |
| …a revisar: varias claves fuertes con el mismo nombre (p. ej. SANDETEL con 2 DIR3) | 187 | ENT-03 |
| …confianza baja: solo nombre, en fuentes distintas | 415 | ENT-03 |

**Hallazgo estructural (verificado por inspección de 12 casos al azar):** las clases "compartido" y "posible error" de los órganos
con clave DIR3 **no son errores**. El DIR3 identifica la **entidad** (p. ej. el Ayuntamiento de Lanjarón) y PLACSP publica por **órgano de
contratación** (Alcaldía, Pleno, Junta de Gobierno Local, Diputada Delegada…). Los 12 casos revisados son de este tipo. El modelo actual
mezcla los dos niveles en `org_key`. El esquema propuesto separa `public_entity` (DIR3/NIF) y `contracting_body` (ID_PLATAFORMA).

**Junta de Andalucía:** hasta 2023 sus órganos solo tienen nombre (agregación, XML, menores) y desde 2024 tienen DIR3 en agregación.
Los 278 candidatos de confianza media permiten **proponer**, sin aplicar, el DIR3 a las claves por nombre de años anteriores. Hacen falta
revisión humana y un directorio DIR3 oficial (no descargado). Las reestructuraciones de consejerías generan cambios reales de DIR3
y de denominación.

## 3. Reglas de vinculación y confianza (vigentes)

| Nivel | Regla | Uso |
|---|---|---|
| Alta | Mismo identificador oficial válido (CIF con dígito correcto, DIR3, ID_PLATAFORMA) **y** nombres equivalentes o variantes | Se puede agrupar en consultas, conservando las denominaciones |
| Media | Mismo nombre normalizado exacto ↔ clave fuerte en la misma fuente o plataforma | Propuesta de vínculo; necesita revisión |
| Baja | Solo similitud de nombre | Solo para generar candidatos |
| Nunca | Fusión automática por nombre parecido | Prohibido (ADR-006) |
