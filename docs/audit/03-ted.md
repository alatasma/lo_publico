# Auditoría TED

Evidencias:
- `audit/out/v3/TED-01..06.csv` (SQL en `evidencias-v3.md`);
- `audit/out/v3/TED-07.csv` y `audit/out/TED-07_low_similarity_sample.json` (similitud de títulos);
- `audit/out/TED-08.json` (consulta a la API de los UUID sin coincidencia);
- `audit/out/TED-09.json` (tamaños de los paquetes XML);
- muestra RAW `data/raw/ted/ted_bulk_daily/202000100/`.

**Regla aplicada:** un enlace proceso ⇄ anuncio nunca fusiona registros. Se guarda como relación con método y confianza (`ted_link` en el esquema).

## 1. Reproducción de la cifra comunicada (98 %)

Fase 1: "7.977 de 8.126 procesos con UUID enlazan (98 %)". Reproducido (TED-01):

| Fuente | Ámbito | Procesos | Con UUID | Coincidencia `procedure-identifier` | % sobre con UUID | % sobre procesos |
|---|---|---|---|---|---|---|
| placsp_licitaciones | andalusian_buyer | 171.837 | 7.236 | 7.111 | **98,27 %** | 4,14 % |
| placsp_licitaciones | execution_only | 22.093 | 890 | 866 | 97,30 % | 3,92 % |
| **placsp_licitaciones (total)** | | 193.930 | **8.126** | **7.977** | **98,17 %** | 4,11 % |
| placsp_agregacion | andalusian_buyer | 61.804 | 4.073 | 819 (+2.762 solo por `notice-identifier`) | 20,1 % (87,9 % por cualquiera de los dos) | 1,3 % (5,8 %) |

**Estado: verificado.** El 98 % es correcto **sobre el denominador "procesos con UUID"**. Sobre todos los procesos es el 4 %, y sobre
los procesos sujetos a publicación en el DOUE (SARA, `OverThresholdIndicator = true`, TED-02) la medida pertinente es:
- placsp_licitaciones: 13.851 entradas SARA en ámbito, 7.622 con UUID (55 %). Con versiones desde 2024: 10.673 SARA, 7.622 con UUID (71 %);
- agregación: 6.493 SARA, 3.955 con UUID.

**Nuevo hallazgo: el UUID no significa lo mismo en todos los feeds.** En placsp_licitaciones coincide con el *procedure-identifier* de
TED. En agregación (plataforma de la Junta) coincide sobre todo con el *notice-identifier* (2.762) y solo en 819 casos con el
procedimiento. Por eso en el esquema, `ted_link.method` distingue `uuid=procedure_id` de `uuid=notice_id`.

## 2. Falsos positivos (TED-04, TED-07)

| Fuente | Procesos enlazados por UUID | Nº expediente y órgano coinciden | Solo expediente | Ninguno |
|---|---|---|---|---|
| placsp_licitaciones | 7.977 | **7.977 (100 %)** | 0 | 0 |
| placsp_agregacion | 3.581 | 0* | 852 | 2.728 |

\* En agregación el órgano no tiene NIF ni ID de plataforma (solo nombre, o DIR3 desde 2024), así que la coincidencia de órgano es
**estructuralmente imposible**: no es evidencia de error. Los formatos de nº de expediente también difieren ("CONTR 2026 …" frente al código de la
plataforma).

- **placsp_licitaciones: 0 falsos positivos detectados** (corroboración doble del 100 %). Estado: verificado.
- **agregación:** corroborado por similitud de título (Jaccard de tokens, quitando el prefijo "España – CPV –" de TED, TED-07):
  - vía procedure_id: 277 alta, 300 media, 242 baja;
  - vía notice_id: 619 alta, 713 media, 1.430 baja.

  Revisión manual de 10 casos de similitud baja: **10/10 son plausiblemente el mismo contrato**. Los títulos de TED son genéricos
  ("Contrato de Suministros (CONTR 2026 …)"); ejemplos: desfibriladores ↔ "Implantes quirúrgicos – Acuerdo marco", ambulancias ↔ "Ambulancias".
  Una colisión de UUID es implausible. El riesgo real es **semántico** (el enlace es al anuncio y no al procedimiento), no de identidad.
  Estado: **verificado parcialmente** (sin corroboración independiente para unos 1.670 enlaces de similitud baja).

## 3. Falsos negativos (TED-05, TED-08)

| Medida | Valor |
|---|---|
| Procesos placsp_licitaciones enlazables por la regla alta (id. de órgano NIF/ID_PLATAFORMA/DIR3 + nº expediente) | 8.498 |
| …también enlazados por UUID | 7.977 |
| **…sin UUID en PLACSP (falsos negativos del método UUID)** | **414** |
| …con UUID que apunta a otro procedimiento (conflicto a revisar) | 107 |
| UUID de PLACSP sin coincidencia en la descarga ES61 | 149 |
| …de ellos existen en TED **fuera del filtro ES61** (falsos negativos de la descarga) | 14 |
| …no encontrados en TED con ese `procedure-identifier` | 135 |

Estado: verificado (consultas reproducibles). El filtro territorial de la descarga TED (`place-of-performance` o `buyer-country-sub`
= ES61*) pierde anuncios de compradores andaluces cuyo lugar de ejecución está fuera de ES61 o no está informado.

## 4. Cobertura temporal (TED-03, TED-06)

| Año | Anuncios TED ES61 | Enlazados a un proceso por UUID | % |
|---|---|---|---|
| 2016–2022 | 152 · 2.809 · 3.571 · 4.980 · 5.718 · 6.840 · 7.010 | 0 | **0 %** |
| 2023 | 7.442 | 398 | 5,3 % |
| 2024 | 8.326 | 6.023 | 72,3 % |
| 2025 | 11.669 | 7.613 | 65,2 % |
| 2026 | 12.694 | 8.049 | 63,4 % |

Antes de eForms (nov. 2023) ni PLACSP publica el UUID ni la API de TED devuelve identificadores. **El enlace es inviable para 2016–2022
con los datos actuales.**

## 5. Recuperación del histórico TED 2016–2023 por XML masivo — investigado

| Pregunta | Resultado | Evidencia |
|---|---|---|
| ¿Están disponibles los paquetes? | **96/96 meses (2016-01…2023-12)** responden a `Range` | TED-09 |
| Volumen | **16,05 GB** comprimidos (1,79 GB en 2016 … 2,72 GB en 2023) | TED-09 |
| ¿Qué contiene un paquete? (muestra diaria OJ S 2020/100, 14,1 MB) | 4.803 anuncios XML (esquema R2.0.9), **42 con NUTS ES61** | muestra RAW |
| ¿Trae los identificadores que faltan en la API? | En los 42 anuncios ES61: `NATIONALID` del comprador 41/42, `REFERENCE_NUMBER` (nº expediente) 42/42, `CONTRACT_NO` 17, `CONTRACTOR` 18 (con `NATIONALID`), `VAL_TOTAL` 18 | muestra RAW |
| ¿Datos personales? | Sí: nombre, teléfono y email de contacto y NIF de contratistas que pueden ser personas físicas | muestra RAW |
| Condiciones | Reutilización libre con reconocimiento; uso justo: máx. 3 descargas concurrentes de paquetes | `06-licencias…` |

**Viabilidad: alta.** Se podría descargar y filtrar en local unos 16 GB (≈1 % de anuncios ES61) con 1 descarga a la vez, y enlazar con
PLACSP por NIF del comprador + nº expediente (regla alta), sin UUID. **No ejecutado** (fuera del alcance de esta fase). Riesgos:
- cambios de esquema entre versiones R2.0.8/R2.0.9;
- formatos de NIF con guiones ("S-4111001-F");
- minimización de contactos.

## 6. Conclusiones
- Cifra del 98 %: **verificada**, con un denominador que debe explicitarse siempre ("procesos con UUID").
- placsp_licitaciones: enlace UUID **fiable** (0 falsos positivos detectados) para 2023-11 en adelante.
- agregación: enlace UUID con **semántica mixta**. Usarlo como relación con método explícito, sin tratarlo como identidad de procedimiento.
- Histórico 2016–2023: recuperable mediante XML masivo con regla de órgano + expediente. Pendiente de ejecución.
