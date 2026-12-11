# Informe de cobertura — derivados v3

Evidencias: `audit/out/v3/COV-*.csv`, `JXC-*.csv`, `audit/out/COV-11_v3.json`, `COV-11_municipios.csv`, `audit/out/JXC-05.json`.
Se distinguen tres coberturas: **registros** (¿está el expediente?), **campos** (¿tiene el dato?) y **documentos** (¿tenemos el
pliego?). La ausencia de registros no implica ausencia de actividad contractual.

## 1. Cobertura temporal por fuente

Versiones RAW con señal de Andalucía, por año de `updated` (COV-02):

| Año | placsp_licitaciones | placsp_menores | placsp_agregacion | junta_licitaciones | encargos | cpm |
|---|---|---|---|---|---|---|
| 2012 | 1.475 | — | — | — | — | — |
| 2013 | 2.509 | — | — | — | — | — |
| 2014 | 2.624 | — | — | — | — | — |
| 2015 | 3.943 | — | — | — | — | — |
| 2016 | 7.060 | — | 0 | — | — | — |
| 2017 | 10.791 | — | 0 | — | — | — |
| 2018 | 22.749 | 17.691 | 16.590 | 16.240 | — | — |
| 2019 | 39.185 | 31.127 | 27.142 | 27.103 | — | — |
| 2020 | 41.880 | 32.930 | 27.117 | 27.046 | — | — |
| 2021 | 54.560 | 41.987 | 32.968 | 32.943 | 54 | — |
| 2022 | 70.883 | 54.747 | 29.281 | 29.251 | 238 | 168 |
| 2023 | 106.764 | 62.175 | 41.243 | 12.012 | 323 | 178 |
| 2024 | 112.384 | 79.913 | 31.664 | 0 | 295 | 193 |
| 2025 | 127.660 | 85.277 | 35.667 | 0 | 309 | 185 |
| 2026 | 124.641 | 97.678 | 44.958 | 0 | 285 | 84 |

Contratos menores, adjudicaciones por año de adjudicación (COV-07):

| Año | junta_menores | placsp_menores |
|---|---|---|
| 2016 | 1 | 11 |
| 2017 | 42 | 62 |
| 2018 | 26.095 | 1.743 |
| 2019 | 25.474 | 4.069 |
| 2020 | 24.376 | 9.952 |
| 2021 | 26.622 | 39.339 |
| 2022 | 69.815 | 54.796 |
| 2023 | 101.321 | 61.248 |
| 2024 | 116.296 | 76.367 |
| 2025 | 124.805 | 85.053 |
| 2026 | 63.759 | 66.666 |

La Junta 2018–2021 tiene el 48–73 % de las fechas de adjudicación nulas (COV-09), así que esos años están infrarrepresentados en esta tabla.
Además hay 218.996 adjudicaciones sin fecha.

**Periodos históricos sin información en abierto (verificado):**
- Plataforma de la Junta antes de 2018: 0 entradas en agregación 2016–2017 (COV-02) y la XML empieza en 2018-02.
- Contratos menores de la Junta antes de 2018: el portal publica desde el conjunto 2018.
- PLACSP licitaciones 2012–2017: muy pocos órganos andaluces (73–229 activos al año, COV-03). Antes de 2018 la plataforma
  se usaba poco. **No implica ausencia de actividad.**
- Junta menores, julio–septiembre de 2026: retraso de publicación (fase 1). TED antes de nov. 2016: sin resultados en la API.

## 2. Cobertura por organismo

| Medida | Valor | Evidencia | Estado |
|---|---|---|---|
| Municipios de Andalucía (INE 2026) | 785 | COV-11 | Verificado |
| …con algún órgano registrado en PLACSP (XLSX de órganos) | 774 | COV-11 | Verificado parcialmente: el cruce es por nombre normalizado + provincia y al menos 1 de los 11 restantes (Armuña de Almanzora) es un fallo de cruce |
| …con procesos en nuestros datos | 757 | COV-11 | Ídem |
| Municipios sin órgano en PLACSP (potencialmente ausentes) | 11: Armuña de Almanzora*, Alpujarra de la Sierra, Huétor de Santillán, Las Gabias, Moclín, Cortelazor, La Granada de Río-Tinto, La Zarza-Perrunal, Sorihuela del Guadalimar, Viñuela, El Palmar de Troya | `COV-11_municipios.csv` | No verificado individualmente (*fallo de cruce confirmado) |
| Municipios con órgano en PLACSP pero sin procesos | 17 (todos pequeños: Benitagla, Macharaviaya, Alcudia de Monteagud…) | ídem | No verificado si publican en otra plataforma o no contratan |
| Órganos PLACSP andaluces activos | 3.036; **2.298 con procesos**, 738 sin procesos | COV-11 | Verificado (cruce exacto por ID_PLATAFORMA) |
| …de ellos, entidades locales | 2.236 activas, 1.725 con procesos | COV-11 | Verificado |
| …de ellos, AGE con sede en Andalucía | 121 activos, 106 con procesos | COV-11 | Verificado |
| Órganos activos por año y fuente | p. ej. placsp_licitaciones: 73 (2012) → 1.129 (2026) | COV-03 | Verificado |
| Órganos con huecos (activos en N−1 y N+1, sin procesos en N) | 12–52 por año (2017–2025) | COV-04 | Verificado |
| **Junta de Andalucía (administración autonómica)** | 610–616 nombres de órgano por fuente, **sin identificador** hasta 2024 | COV-08, ENT-02 | **No se puede medir la cobertura**: falta un directorio oficial de órganos de la Junta (DIR3) con el que comparar. Pendiente |

## 3. Cobertura por tipo de contrato y procedimiento (procesos en ámbito, COV-05/06)

| Fuente | Tipos principales | Procedimientos principales |
|---|---|---|
| placsp_licitaciones | Servicios 37 %, Suministros 33 %, Obras 19 % | Abierto simplificado 43 %, Abierto 35 %, Negociado sin publicidad 11 %, Restringido 5 % |
| placsp_agregacion | Servicios 49 %, Suministros 33 %, Obras 11 % | Abierto 38 %, **Otros (999) 22 %**, Abierto simplificado 17 %, Derivado de acuerdo marco 15 % |
| junta_licitaciones | Servicios 54 %, Suministros 25 %, Obras 12 % | Abierto 34 %, Abierto simplificado 28 %, Derivado de acuerdo marco 24 % |
| placsp_menores | Servicios 50 %, Suministros 41 %, Obras 6 % | Contrato menor 100 % |
| junta_menores | Suministros 78 %, Servicios 19 %, Obras 2 % (literales, no códigos) | MENOR 100 % |

La Junta tiene un peso muy alto de suministros menores: el SAS concentra 569.214 de 797.604 procesos de menores (fase 1).
"Otros" (999) es el 22 % en agregación, lo que limita los análisis por procedimiento de la plataforma autonómica.

## 4. Cobertura de campos (COV-08 procesos / COV-09 adjudicaciones, % no nulo)

| Fuente | órgano con id. | CPV | NUTS | presupuesto | fecha adj. | fecha form. | importe adj. | proveedor | UUID TED |
|---|---|---|---|---|---|---|---|---|---|
| placsp_licitaciones | 99,7 | 98,0 | 99,9 | 100 | 98,3 | 72,9 | 88,1 | 88,1 | 4,2 |
| placsp_menores | 98,4 | 42,6 | 100 | 100 | 100 | 7,2 | 99,2 | 99,2 | 0 |
| placsp_agregacion | 51,4 (DIR3 solo desde 2024) | 100 | 99,9 | 100 | **0** | 39,4 | 88,8 | 89,7 | 6,6 |
| junta_licitaciones | **0** | 100 | 99,8 | 100 | **0** | **0** | 86,6 | 87,9 | 0 |
| junta_menores | **0** | **0** | 66,0 | 0 | 72,5 | 75,9 | 100 | 99,9 | 0 |

## 5. Cobertura documental (COV-10)

| Fuente | procesos con referencias a documentos | con pliego administrativo | con pliego técnico | referencias | descargados |
|---|---|---|---|---|---|
| placsp_licitaciones | 152.876 de 171.837 (89 %) | 147.289 | 145.227 | 1.441.955 | **0** |
| placsp_menores | 24.544 de 393.666 (6 %) | 19.148 | 20.481 | 58.126 | 0 |
| placsp_encargos / cpm | 836 / 463 | — | — | 1.127 / 720 | 0 |
| agregación / Junta XML / Junta menores | **0** (el feed no incluye referencias a documentos) | 0 | 0 | 0 | 0 |

No se ha descargado ningún documento (decisión de la fase 1: datos personales y licencias de terceros).

## 6. ¿Está el XML de la Junta contenido en PLACSP? — **Verificado**

| Nivel | Prueba | Resultado |
|---|---|---|
| Entrada | JXC-01: `entry_id` de la XML presentes en agregación | 27.639 / 27.639 (100 %) |
| Versión | JXC-02: pares (`entry_id`, `updated`) | 144.595 / 144.595 (100 %, todos los años 2018–2023) |
| Contenido parseado | JXC-03: registro completo idéntico para la misma versión | 144.595 idénticos, 0 distintos (results, project, buyer y notices) |
| XML canónico | JXC-05: muestra aleatoria (semilla 20261208) de 300 pares, C14N 2.0 | 300 / 300 idénticos |
| Inverso | JXC-04: entradas Junta de agregación ausentes en la XML | 2023: 5.386 de 8.171; 2024–2026: 100 % ausentes (la XML está discontinuada) |

**Conclusión:** la XML de la Junta es un subconjunto exacto de PLACSP agregación y no aporta registros ni campos propios.
Matiz: el nivel de contenido se ha comprobado sobre el registro parseado (que excluye los contactos) en el 100 % y en XML canónico en una
muestra de 300. No se ha comparado el XML canónico del 100 %.

## 7. Solapamientos entre fuentes (DUP-02, entradas en ámbito)

| Par | Regla | Coincidencias | Interpretación |
|---|---|---|---|
| junta_licitaciones ⇄ placsp_agregacion | nº expediente + nombre de órgano | 25.671 | Contención (§6) |
| placsp_licitaciones ⇄ placsp_menores | ídem | 30 | Feeds disjuntos |
| placsp_cpm ⇄ placsp_licitaciones | ídem | 23 | Consultas que terminan en licitación |
| junta_menores ⇄ agregación / placsp_menores | ídem | 13 / 1 | Disjuntos |
| Proveedores con CIF en ≥ 2 fuentes | CIF válido | 24.417 de 69.986 (fase 1) | Llave de cruce real |
