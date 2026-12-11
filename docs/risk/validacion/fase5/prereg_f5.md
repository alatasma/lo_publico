# Fase 5 — Prerregistro: réplica municipal independiente de R009 (CCyL, contratos menores 2023)

Estado: CONGELADO antes de consultar cualquier puntuación IRC (huella y hora en `prereg_f5.sha256`).
Ejecución IRC que se evaluará: `lp_risk_run_20261209t032937z` (irc-0.3.0-experimental). No se recalcula ni se modifica.
Fuente documental: Consejo de Cuentas de Castilla y León, "Fiscalización de los contratos menores de los ayuntamientos de más de 10.000 habitantes que no sean capitales de provincia, ejercicio 2023", Acuerdo 123/2025 (Pleno de 26/11/2025). PDF de 242 páginas; código de validación impreso en cada página.

## 1. Clases documentales

- **F (señalados por posible fraccionamiento):** los 73 contratos del Cuadro 27 (apartado VI.3, págs. 62–67 del PDF; conclusión 16). El informe los presenta como contratos "que pudieran incurrir en fraccionamiento indebido" y en los que "existen indicios"; no son fraccionamientos acreditados ni se califican como corrupción. Se agrupan en 17 cadenas, delimitadas por las filas "Total" del cuadro (suma comprobada: 526.996,14 €, igual a la del informe).
- **M (muestra revisada, área II):** los 314 contratos del Anexo 1 (págs. 84–119). 16 de ellos están también en F.
- **P (población revisada en el área III):** los 7.626 contratos menores comunicados por los 14 ayuntamientos a la Plataforma de rendición de cuentas (Cuadro 28). El análisis de fraccionamiento se hizo sobre esta población completa (apartado II.3.1). El informe no publica la relación individual; se aproxima con los contratos menores 2023 de esos ayuntamientos en LO PÚBLICO. El informe dice "al menos 73", por lo que un contrato de P no señalado no se presume libre de fraccionamiento.
- **G (hallazgos generales sin contrato concreto):** comunicación incompleta (Benavente, La Bañeza), publicidad en el perfil (Cuadro 8), concentración de adjudicatarios (conclusión 17, área IV), recomendaciones 9–10. No entran en la comparación.

## 2. Correspondencia con LO PÚBLICO (antes de puntuaciones)

Claves: ayuntamiento (body_key de cualquier órgano "Ayuntamiento de <municipio>"), código de contrato frente a folder_id / contract_number, objeto (título), fecha, importe (el informe da importes con IVA; se compara con awarded_payable y, si falta, con awarded_tax_exclusive × 1,21 / × 1,10 / × 1,04 / × 1,00), proveedor (coincidencia de los dígitos visibles del NIF enmascarado con el NIF del adjudicatario; se usa solo como evidencia en el directorio de trabajo y no se registra en el proyecto).

- **exacta:** código idéntico (normalizado: mayúsculas, sin espacios) en el mismo ayuntamiento y al menos uno de importe (±1 %) u objeto coincidente.
- **muy probable:** sin código, pero mismo ayuntamiento, objeto coincidente, importe ±1 % y, si hay fecha, ±31 días; o código idéntico con importe discrepante pero objeto y proveedor coincidentes.
- **posible:** dos de cuatro (objeto, importe ±5 %, fecha ±31 días, proveedor).
- **ambigua:** más de un candidato con la misma evidencia.
- **no localizada:** ninguno de los anteriores.

No se fuerzan coincidencias. Las clases posible, ambigua y no localizada no son positivos; se informan aparte.

## 2 bis. Resultado de la correspondencia (sin puntuaciones)

- 39 de 73 contratos de F: exacta (código idéntico + objeto; 25 también con importe). 12 de 17 cadenas.
- 34 no localizados: Arroyo de la Encomienda (ARR-1, ARR-2; 6), Ponferrada (PON-1, PON-2; 16) y Santa Marta de Tormes SMT-3 (12, mantenimiento informático mensual). El informe (Cuadro 8 y págs. 34–35) indica que Arroyo y Ponferrada publicaron sus menores como documentos del perfil, no en los datos abiertos; LO PÚBLICO no tiene menores 2023 de esos ayuntamientos. Los candidatos automáticos "posible/ambigua" de estas cadenas se revisaron a mano y se rechazaron (objetos distintos: licitaciones de material informático, extintores, carpas, etc.).
- Ninguna correspondencia muy probable ni posible aceptada.
- Anomalías documentales registradas: (a) en las cadenas BEJ-1, BEJ-2 y BEJ-5 el importe del Cuadro 27, rotulado "IVA incluido", coincide con el importe sin IVA de LO PÚBLICO; (b) cinco importes de BEJ-2 son idénticos a cinco de PON-2 (posible error de edición del informe; LO PÚBLICO confirma los de Béjar); (c) MIR-2 2023/00002593E figura con 17.998,75 € en el Cuadro 27 y 12.100,00 € en el Anexo 1 (LO PÚBLICO: 12.100,00 con IVA); (d) BEJ-3 (1060/2022 y 1060/2023) y BEJ-4 (114/2023 y 1142/2023) son pares con el mismo objeto, importe, fecha y proveedor: pueden ser el mismo contrato comunicado dos veces. Se mantienen como el informe los presenta.
- Anexo 1: 187 de 314 contratos con correspondencia exacta (se usan solo para etiquetar el subgrupo M1-muestra).

## 3. Muestra positiva

Positivos = contratos de F con correspondencia exacta o muy probable (39, en 12 cadenas; anexo A). Unidad principal de análisis: la **cadena** (17 como máximo); los contratos se informan además individualmente, pero no se tratan como observaciones independientes.

## 4. Controles

Selección determinista: md5(process_id || 'lp-irc-val-f5-2026-12-09') ascendente; k = 5 por positivo; relajación solo si hay menos de 3 controles; se registra el nivel. Un control puede repetirse entre positivos; se informan los controles únicos.

- **M1 (mismo ayuntamiento, no señalado):** contratos de la fuente placsp_menores del mismo body_key, mismo tipo de contrato (contract_type_code), año de referencia 2023 (fecha de adjudicación → formalización → publicación), importe dentro de ×1/3–×3 del positivo, que no estén en F. L1: cualquier tipo. L2: banda ×1/10–×10. L3: años 2022–2024.
- **M1-muestra (subgrupo descriptivo):** controles de M1 que además están en el Anexo 1 (revisados individualmente por el Consejo en el área II y no señalados en el Cuadro 27).
- **M2 (otro ayuntamiento):** contratos menores de otro órgano de nivel local que no sea ninguno de los 14 ayuntamientos fiscalizados, misma fuente, mismo tipo, año 2023, banda de importe ×1/3–×3, mismo quintil de tamaño (número de menores del órgano en 2023 en la fuente, entre órganos locales; año y nivel según O1/O3/O18 de la fase 4, universo `univ.pkl` de la fase 4). L0 limitado a órganos cuya provincia más frecuente (province_ine) es de Castilla y León (05, 09, 24, 34, 37, 40, 42, 47, 49); L1 cualquier provincia; L2 banda ×1/10–×10; L3 sin quintil.
- **Base del órgano (descriptiva):** proporción de R009 y R004 activados entre todos los contratos menores 2023 del mismo body_key, excluidos los de F.

## 5. Exclusiones

- Contratos de F con fecha o expediente de 2022 se mantienen como positivos si se localizan, marcados.
- is_deleted no se usa como filtro (como O17 de la fase 4); se informa la proporción.
- Del universo de controles se excluye todo process_id que figure en cualquier tabla de validación anterior y todo process_id que aparezca como candidato (de cualquier clase) en la correspondencia de F. Los contratos de las cadenas no localizadas no pueden excluirse por identificador; se registra esta limitación.
- Importe para la banda: suma de awarded_tax_exclusive (respaldo: presupuesto si ≤ 1 €), como O2 de la fase 4.

## 6. Predicciones estructurales (fijadas antes de ver puntuaciones)

R009 exige ≥ 3 contratos menores del mismo órgano, proveedor y tipo en ±45 días, con títulos similares, y suma ≥ umbral (15.000 € sin IVA en servicios y suministros; 40.000 € en obras). Se registra, a partir del informe y de los datos de LO PÚBLICO (no de las puntuaciones), qué cadenas no pueden activar R009 solo con sus propios miembros: cadenas de 2 contratos, cadenas con varios proveedores o tipos que dejan menos de 3 por combinación, y cadenas cuya suma en una ventana de ±45 días no alcanza el umbral. Predicciones registradas (anexo B):

- Las 12 cadenas localizadas tienen, con sus propios miembros, menos de 3 contratos por combinación órgano–proveedor–tipo dentro de ±45 días, o no tienen proveedor identificado. **Por construcción, R009 no puede activarse en ninguna de ellas usando solo los contratos señalados.** Si se activa, será por otros contratos no señalados del mismo proveedor.
- 4 cadenas (BEJ-1, BEJ-2, MIR-2, SMT-1; 20 contratos) no tienen adjudicatario en LO PÚBLICO: se espera R009 no evaluable (y R010 no evaluable).
- 10 contratos están en la banda de R004 [14.250, 15.000) € sin IVA (BEJ-1 ×2, BEJ-5 ×2, BAN-1 ×3, LAG-1 ×2, MIR-1 ×1): se espera R004 activado en ellos si es evaluable.

## 7. Métricas (descriptivas)

Por cadena y por ayuntamiento: R009 y R004 activados / evaluables / no evaluables; IRC (mediana, media, IQR, % > 0); indicadores no evaluables; familias evaluables. Por grupo (F, M1, M1-muestra, M2, base): las mismas, con n. Diferencias absolutas y relativas con tamaños de muestra. Sin AUC, ROC, precisión, sensibilidad, umbrales optimizados ni inferencia causal.

## 8. Análisis de sensibilidad

Solo después de presentar los resultados del IRC actual y fuera del IRC. Se documentarán todas las variantes probadas, incluidos los resultados desfavorables. No se ajustarán para maximizar el resultado en F.


## Anexo A. Positivos (clase F) y correspondencia

| Cadena | Código (informe) | Clase | process_id | Fecha BD | Importe sin IVA BD | Tipo BD | Proveedor en BD | R004: banda [14.250, 15.000) |
|---|---|---|---|---|---|---|---|---|
| ARA-1 | MEN/SUMIN/2023000016 | exacta | placsp_menores:78e1cb6628274d28 | 2023-08-22 | 4996.00 | 1 | P1 | no |
| ARA-1 | MEN/SUMIN/2023000022 | exacta | placsp_menores:deeb86cce9ca5891 | 2023-08-22 | 11634.00 | 1 | P1 | no |
| ARR-1 | CM231030 | no localizada | — | — | — | — | — | — |
| ARR-1 | CM2311291 | no localizada | — | — | — | — | — | — |
| ARR-2 | CM2305165 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| ARR-2 | CM23062117 | no localizada | — | — | — | — | — | — |
| ARR-2 | CM2311292 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| ARR-2 | CM230724 | no localizada | — | — | — | — | — | — |
| BEJ-1 | 309/2023 | exacta | placsp_menores:1433e16529f5dcd5 | 2023-01-26 | 14700.00 | 2 | sin proveedor | sí |
| BEJ-1 | 1746/2023 | exacta | placsp_menores:9ddac7fc6c3a1af0 | 2023-05-04 | 14450.50 | 2 | sin proveedor | sí |
| BEJ-2 | 691/2023 | exacta | placsp_menores:0c2f6c7cfe36d303 | 2023-03-01 | 9719.47 | 2 | sin proveedor | no |
| BEJ-2 | 690/2023 | exacta | placsp_menores:fe3bedb1968f5926 | 2023-03-01 | 181.70 | 2 | sin proveedor | no |
| BEJ-2 | 1909/2023 | exacta | placsp_menores:430e81f28e67fa9b | 2023-05-10 | 2689.20 | 2 | sin proveedor | no |
| BEJ-2 | 1908/2023 | exacta | placsp_menores:ef408748f4db767d | 2023-05-10 | 4050.60 | 2 | sin proveedor | no |
| BEJ-2 | 2387/2023 | exacta | placsp_menores:294c07aa17b419b5 | 2023-06-16 | 511.65 | 2 | sin proveedor | no |
| BEJ-2 | 3606/2023 | exacta | placsp_menores:0c2967f65d37929e | 2023-10-24 | 4356.23 | 2 | sin proveedor | no |
| BEJ-2 | 3607/2023 | exacta | placsp_menores:83d6f17de5a171b6 | 2023-10-24 | 7927.44 | 2 | sin proveedor | no |
| BEJ-3 | 1060/2022 | exacta | placsp_menores:b74fd58162982273 | 2023-01-17 | 8950.00 | 2 | P2 | no |
| BEJ-3 | 1060/2023 | exacta | placsp_menores:cea838cf76a198d6 | 2023-01-17 | 8950.00 | 2 | P2 | no |
| BEJ-4 | 114/2023 | exacta | placsp_menores:2a16cafb4ac0b21b | 2023-03-29 | 8600.80 | 1 | P3 | no |
| BEJ-4 | 1142/2023 | exacta | placsp_menores:a5e368f24ddb2643 | 2023-03-29 | 8600.80 | 1 | P3 | no |
| BEJ-5 | 1119/2023 | exacta | placsp_menores:729f4576248cc3a4 | 2023-03-29 | 14950.91 | 1 | P4 | sí |
| BEJ-5 | 1118/2023 | exacta | placsp_menores:9c655b915ac9c749 | 2023-03-29 | 14900.00 | 1 | P4 | sí |
| BAN-1 | 212/2023 | exacta | placsp_menores:99fc38665bbb7033 | 2023-01-31 | 14996.88 | 2 | P5 | sí |
| BAN-1 | 1025/2023 | exacta | placsp_menores:5f9f20ac4d9f4923 | 2023-04-26 | 14996.88 | 2 | P5 | sí |
| BAN-1 | 1026/2023 | exacta | placsp_menores:0db08c86498f81b4 | 2023-04-26 | 14996.88 | 2 | P5 | sí |
| LAG-1 | 157161 | exacta | placsp_menores:ae7f6f8eed75b4a6 | 2023-11-15 | 14930.73 | 2 | P6 | sí |
| LAG-1 | 157155 | exacta | placsp_menores:5981bad5022263a9 | 2023-11-14 | 14975.18 | 2 | P6 | sí |
| MIR-1 | 2023/00004683L | exacta | placsp_menores:6ff9d30da75aee87 | 2023-06-15 | 6797.35 | 1 | P7 | no |
| MIR-1 | 2023/00005724W | exacta | placsp_menores:bef81f3e7050570c | 2023-08-09 | 14992.60 | 1 | P7 | sí |
| MIR-2 | 2023/00002567L | exacta | placsp_menores:5de735a9744a1ab1 | 2023-05-23 | 9000.00 | 2 | sin proveedor | no |
| MIR-2 | 2023/00002593E | exacta | placsp_menores:4b50231155c7072a | 2023-05-23 | 10000.00 | 2 | sin proveedor | no |
| PON-1 | INT22/2023/1317 | no localizada | — | — | — | — | — | — |
| PON-1 | INT22/2023/1318 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1703 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1762 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1720 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1721 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| PON-2 | INT22/2023/1700 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1696 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1704 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1687 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1694 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| PON-2 | INT22/2023/1685 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1787 | no localizada | — | — | — | — | — | — |
| PON-2 | INT22/2023/1788 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| PON-2 | INT22/2023/1857 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| PON-2 | INT22/2023/1697 | no localizada | — | — | — | — | — | — |
| SMT-1 | 4374/2022 | exacta | placsp_menores:5efd9fe5d0cc2243 | 2022-12-20 | 1265.00 | 2 | sin proveedor | no |
| SMT-1 | 147/2023 | exacta | placsp_menores:1864cce2578e4564 | 2023-01-27 | 1380.00 | 2 | sin proveedor | no |
| SMT-1 | 887/2023 | exacta | placsp_menores:77edff6bee8780a6 | 2023-03-08 | 1012.00 | 2 | sin proveedor | no |
| SMT-1 | 892/2023 | exacta | placsp_menores:6c864488444f266f | 2023-03-23 | 965.00 | 2 | sin proveedor | no |
| SMT-1 | 1706/2023 | exacta | placsp_menores:0a56ee0e6273534e | 2023-05-05 | 1454.00 | 2 | sin proveedor | no |
| SMT-1 | 2336/2023 | exacta | placsp_menores:52dfda4141a81c32 | 2023-06-23 | 2143.75 | 2 | sin proveedor | no |
| SMT-1 | 2564/2023 | exacta | placsp_menores:45a2f572c24d4220 | 2023-07-06 | 3072.80 | 2 | sin proveedor | no |
| SMT-1 | 3377/2023 | exacta | placsp_menores:7c3feea88a853249 | 2023-09-14 | 2365.00 | 2 | sin proveedor | no |
| SMT-1 | 3837/2023 | exacta | placsp_menores:96308a568fb9ce32 | 2023-10-24 | 2719.75 | 2 | sin proveedor | no |
| SMT-2 | 4317/2022 | exacta | placsp_menores:9bd61e3e576006a4 | 2022-12-21 | 2100.00 | 2 | P8 | no |
| SMT-2 | 501/2023 | exacta | placsp_menores:c5c8cb892e61e2a5 | 2023-02-13 | 2800.00 | 1 | P8 | no |
| SMT-2 | 2560/2023 | exacta | placsp_menores:c8742e981a3bbcbf | 2023-07-06 | 1000.00 | 2 | P8 | no |
| SMT-2 | 3778/2023 | exacta | placsp_menores:ad02c1c23a03575f | 2023-10-27 | 13049.71 | 1 | P8 | no |
| SMT-3 | 420.9/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 599.12/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 1450.9/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 1450.10/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 2489.1/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 1955.4/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 2781.12/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 2796.22/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 3556.1/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 3914.1/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 4307.8/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |
| SMT-3 | 4489.22/2023 | no localizada (candidatos automáticos revisados y rechazados) | — | — | — | — | — | — |

## Anexo B. Estructura de cadenas (datos de LO PÚBLICO, sin puntuaciones)

| Cadena | Contratos localizados | Proveedores en BD | Tipos | Fechas | Máx. contratos mismo proveedor+tipo en ±45 días | Suma sin IVA de la cadena |
|---|---|---|---|---|---|---|
| ARA-1 | 2 | 1 | suministro | 22/08/2023 ×2 | 2 | 16.630,00 |
| BEJ-1 | 2 | sin proveedor | servicios | 26/01, 04/05/2023 | — | 29.150,50 |
| BEJ-2 | 7 | sin proveedor | servicios | 01/03–24/10/2023 | — | 29.436,29 |
| BEJ-3 | 2 | 1 | servicios | 17/01/2023 ×2 | 2 | 17.900,00 |
| BEJ-4 | 2 | 1 | suministro | 29/03/2023 ×2 | 2 | 17.201,60 |
| BEJ-5 | 2 | 1 | suministro | 29/03/2023 ×2 | 2 | 29.850,91 |
| BAN-1 | 3 | 1 | servicios | 31/01, 26/04 ×2 | 2 | 44.990,64 |
| LAG-1 | 2 | 1 | servicios | 14–15/11/2023 | 2 | 29.905,91 |
| MIR-1 | 2 | 1 | suministro | 15/06, 09/08/2023 | 1 | 21.789,95 |
| MIR-2 | 2 | sin proveedor (informe: 2 distintos) | servicios | 23/05/2023 ×2 | — | 19.000,00 |
| SMT-1 | 9 | sin proveedor | servicios | 20/12/2022–24/10/2023 | — | 16.377,30 |
| SMT-2 | 4 | 1 | 2 servicios + 2 suministros | 21/12/2022–27/10/2023 | 1 | 18.949,71 |
