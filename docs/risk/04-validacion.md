# IRC — validación (irc-0.2.0-experimental)

> **Aviso (2026-12-09):** documento generado por `risk/report.py` para la metodología `irc-0.2.0-experimental` (ejecución sobre `lp_r2026_12_v3`, solo Andalucía). La metodología y la ejecución vigentes son `irc-0.3.0-experimental` / `20261209T032937Z` (sobre `lp_rel`, 9,48 M procesos). **No se ha regenerado** en la fase de estabilización porque `report.py` sobrescribe estos documentos; queda pendiente de autorización (`docs/stabilization/07-remaining-issues.md`).

## 1. Conjunto sintético

`risk/tests/synthetic.py` incluye casos normales, anómalos, incompletos y límite para cada indicador implementado: umbral exacto, un céntimo por debajo, cambio legal del 09/03/2018, fechas imposibles, grupos pequeños, falta de ofertas, falta de NIF, proveedor sin datos y proceso vacío. Ejecutar con `pytest risk/tests`. Se cargan solo en el esquema `lp_risk_synth` y una prueba comprueba que ninguna ejecución real contiene identificadores sintéticos.

Hallazgo de las pruebas: R008 se activaba con un único uso del negociado sin publicidad cuando casi ningún par lo usaba (p90 ≈ 0). Se añadió un mínimo absoluto (0,25) y se documentó en la metodología.

## 2. Distribución del índice en datos reales (interna)

| Fuente | Procesos | Calculable | IRC medio | p50 / p90 / p99 | Cobertura media | Calidad media |
|---|---|---|---|---|---|---|
| junta_licitaciones | 27.639 | 21.073 (76 %) | 8.0 | 0.0 / 37.2 / 50.0 | 0.324 | 0.580 |
| junta_menores | 797.604 | 225.943 (28 %) | 5.4 | 0.0 / 31.9 / 58.7 | 0.204 | 0.341 |
| placsp_agregacion | 61.816 | 52.363 (85 %) | 8.7 | 0.0 / 37.0 / 74.0 | 0.394 | 0.712 |
| placsp_cpm | 463 | 0 (0 %) | None |  | 0.063 | 0.105 |
| placsp_encargos | 1.158 | 1.148 (99 %) | 4.8 | 0.0 / 23.7 / 75.9 | 0.328 | 0.410 |
| placsp_licitaciones | 193.930 | 173.617 (90 %) | 6.8 | 0.0 / 23.6 / 45.7 | 0.405 | 0.695 |
| placsp_menores | 481.340 | 447.286 (93 %) | 3.8 | 0.0 / 18.7 / 44.4 | 0.416 | 0.695 |

Histograma del IRC (procesos calculables, tramos de 10): 0–10: 762.431, 10–20: 39.369, 20–30: 41.715, 30–40: 57.876, 40–50: 11.304, 50–60: 4.225, 60–70: 2.900, 70–80: 1.129, 80–90: 91, 90–100: 236, 100–110: 154

## 3. Independencia de los indicadores (phi entre activaciones)

Se calcula sobre los procesos donde ambos indicadores son evaluables. Si |phi| > 0,7 entre indicadores de familias distintas, el índice no debe publicarse sin revisar la redundancia.

| A | B | Procesos con ambos evaluables | phi |
|---|---|---|---|
| R001 | R002 | 92.148 | 0.04 |
| R001 | R003 | 153.786 | 0.007 |
| R001 | R004 | 0 | None |
| R001 | R006 | 140.742 | 0.141 |
| R001 | R008 | 167.844 | None |
| R001 | R009 | 0 | None |
| R001 | R010 | 80.013 | 0.124 |
| R002 | R003 | 574.047 | 0.161 |
| R002 | R004 | 427.065 | 0.0 |
| R002 | R006 | 543.394 | 0.08 |
| R002 | R008 | 135.279 | -0.003 |
| R002 | R009 | 428.741 | 0.207 |
| R002 | R010 | 302.123 | -0.012 |
| R003 | R004 | 495.571 | -0.018 |
| R003 | R006 | 681.267 | 0.003 |
| R003 | R008 | 212.875 | -0.015 |
| R003 | R009 | 497.579 | 0.096 |
| R003 | R010 | 366.832 | 0.03 |
| R004 | R006 | 657.720 | 0.018 |
| R004 | R008 | 0 | None |
| R004 | R009 | 495.571 | 0.076 |
| R004 | R010 | 243.001 | -0.058 |
| R006 | R008 | 199.689 | 0.022 |
| R006 | R009 | 497.578 | 0.154 |
| R006 | R010 | 336.542 | 0.035 |
| R008 | R009 | 0 | None |
| R008 | R010 | 117.473 | -0.023 |
| R009 | R010 | 243.746 | 0.004 |

Pares bloqueantes: 0.

## 4. Acumulación bajo el umbral del contrato menor (R004, contexto de grupo)

Ratio = contratos en [0,95·U, U) / contratos en [0,85·U, 0,90·U). Sin acumulación, cabría esperar un valor cercano o inferior a 1 (la densidad suele decrecer con el importe).

| Fuente | Tipo | Año | Contratos | Banda 95–100 % | Banda 85–90 % | Ratio |
|---|---|---|---|---|---|---|
| junta_menores | Obras | 2018 | 3.110 | 200 | 52 | 3.85 |
| junta_menores | Obras | 2019 | 2.607 | 187 | 40 | 4.68 |
| junta_menores | Obras | 2020 | 2.753 | 290 | 81 | 3.58 |
| junta_menores | Obras | 2021 | 2.005 | 363 | 76 | 4.78 |
| junta_menores | Obras | 2022 | 1.342 | 180 | 42 | 4.29 |
| junta_menores | Obras | 2023 | 1.994 | 378 | 72 | 5.25 |
| junta_menores | Obras | 2024 | 1.559 | 223 | 51 | 4.37 |
| junta_menores | Obras | 2025 | 1.614 | 251 | 55 | 4.56 |
| junta_menores | Obras | 2026 | 924 | 130 | 33 | 3.94 |
| junta_menores | Servicios | 2018 | 13.874 | 762 | 213 | 3.58 |
| junta_menores | Servicios | 2019 | 16.373 | 1.064 | 301 | 3.53 |
| junta_menores | Servicios | 2020 | 15.611 | 1.295 | 267 | 4.85 |
| junta_menores | Servicios | 2021 | 18.637 | 1.651 | 367 | 4.50 |
| junta_menores | Servicios | 2022 | 18.138 | 1.886 | 436 | 4.33 |
| junta_menores | Servicios | 2023 | 19.219 | 2.074 | 512 | 4.05 |
| junta_menores | Servicios | 2024 | 21.072 | 1.842 | 441 | 4.18 |
| junta_menores | Servicios | 2025 | 19.666 | 1.764 | 414 | 4.26 |
| junta_menores | Servicios | 2026 | 11.634 | 1.109 | 229 | 4.84 |
| junta_menores | Suministros | 2018 | 33.116 | 3.195 | 1.640 | 1.95 |
| junta_menores | Suministros | 2019 | 54.932 | 8.251 | 3.063 | 2.69 |
| junta_menores | Suministros | 2020 | 65.432 | 12.258 | 2.931 | 4.18 |
| junta_menores | Suministros | 2021 | 75.503 | 14.983 | 2.987 | 5.02 |
| junta_menores | Suministros | 2022 | 65.350 | 10.690 | 2.421 | 4.42 |
| junta_menores | Suministros | 2023 | 79.335 | 11.855 | 3.531 | 3.36 |
| junta_menores | Suministros | 2024 | 92.408 | 15.012 | 4.105 | 3.66 |
| junta_menores | Suministros | 2025 | 101.932 | 17.533 | 5.002 | 3.51 |
| junta_menores | Suministros | 2026 | 50.255 | 8.697 | 2.642 | 3.29 |
| placsp_menores | Obras | 2018 | 1.606 | 105 | 23 | 4.57 |
| placsp_menores | Obras | 2019 | 1.921 | 155 | 63 | 2.46 |
| placsp_menores | Obras | 2020 | 1.959 | 157 | 48 | 3.27 |
| placsp_menores | Obras | 2021 | 2.979 | 312 | 100 | 3.12 |
| placsp_menores | Obras | 2022 | 3.901 | 499 | 118 | 4.23 |
| placsp_menores | Obras | 2023 | 3.715 | 497 | 97 | 5.12 |
| placsp_menores | Obras | 2024 | 4.001 | 456 | 101 | 4.51 |
| placsp_menores | Obras | 2025 | 4.452 | 501 | 106 | 4.73 |
| placsp_menores | Obras | 2026 | 3.927 | 521 | 94 | 5.54 |
| placsp_menores | Servicios | 2018 | 11.112 | 416 | 93 | 4.47 |
| placsp_menores | Servicios | 2019 | 15.959 | 632 | 121 | 5.22 |
| placsp_menores | Servicios | 2020 | 14.409 | 728 | 118 | 6.17 |
| placsp_menores | Servicios | 2021 | 19.885 | 999 | 172 | 5.81 |
| placsp_menores | Servicios | 2022 | 27.722 | 1.573 | 232 | 6.78 |
| placsp_menores | Servicios | 2023 | 30.417 | 1.660 | 291 | 5.70 |
| placsp_menores | Servicios | 2024 | 38.227 | 2.064 | 305 | 6.77 |
| placsp_menores | Servicios | 2025 | 41.879 | 2.481 | 390 | 6.36 |
| placsp_menores | Servicios | 2026 | 32.997 | 2.180 | 329 | 6.63 |
| placsp_menores | Suministros | 2018 | 9.523 | 278 | 54 | 5.15 |
| placsp_menores | Suministros | 2019 | 12.886 | 346 | 86 | 4.02 |
| placsp_menores | Suministros | 2020 | 14.857 | 413 | 101 | 4.09 |
| placsp_menores | Suministros | 2021 | 17.309 | 580 | 113 | 5.13 |
| placsp_menores | Suministros | 2022 | 22.507 | 1.046 | 179 | 5.84 |
| placsp_menores | Suministros | 2023 | 26.085 | 920 | 192 | 4.79 |
| placsp_menores | Suministros | 2024 | 32.536 | 886 | 203 | 4.36 |
| placsp_menores | Suministros | 2025 | 36.565 | 860 | 215 | 4.00 |
| placsp_menores | Suministros | 2026 | 27.856 | 824 | 204 | 4.04 |

## 5. Muestra para revisión manual (fuentes Junta, muestreo determinista)

Muestreo por hash del identificador (≈ 1/1000 de las activaciones). Sirve para comprobar que la explicación y la evidencia son coherentes con el expediente; **no es una validación contra casos conocidos**.

| Indicador | Proceso | Objeto | Intensidad | Evidencia |
|---|---|---|---|---|
| R001 | `junta_licitaciones:00b5b6543eedb286` | Póliza de seguro de responsabilidad civil patrimonial /sanitaria | 0.7854 | {"con_n_ofertas": 1, "con_una_oferta": 1, "resultados_adjudicados": 1} |
| R001 | `junta_licitaciones:a191b5dfc9ac44f9` | contratacion de franquicia de restauracion tipo fast casual con caracter mexicano en sierr | 0.44 | {"con_n_ofertas": 1, "con_una_oferta": 1, "resultados_adjudicados": 1} |
| R001 | `junta_licitaciones:af6d30884b99d7d0` | DF y CSS obras acondicionamiento Nave 1 San José de la Rinconada | 0.574 | {"con_n_ofertas": 1, "con_una_oferta": 1, "resultados_adjudicados": 1} |
| R001 | `junta_licitaciones:b2d257ba9deea8f2` | arrendamiento de local/espacio para actividad comercial especializada restringida para ven | 0.5349 | {"con_n_ofertas": 1, "con_una_oferta": 1, "resultados_adjudicados": 1} |
| R001 | `junta_licitaciones:c16ad3e4834e55bc` | Servicio vigilancia y seguridad DT Fomento, Infraestructuras y Ordenacion | 0.7274 | {"con_n_ofertas": 1, "con_una_oferta": 1, "resultados_adjudicados": 1} |
| R002 | `junta_menores:6e9d270280f4fb1d` | SUMINISTRO KITS BATERÍAS DE CONDENSADORES EDIFICIO 2 C.A.ALMANJÁYAR | 0.2192 | {"hhi": 0.4144, "cuota_principal": 0.633, "proveedores_grupo": 13, "adjudicaciones_grupo": 49, "adjudicatario_es_principal": true} |
| R002 | `junta_menores:95e55b372915f933` | VIGILANCIA DE COMEDORES CEIP SANTA TERESA DE JESÚS DE FUENTES DE ANDALUCÍA | 0.1103 | {"hhi": 0.3327, "cuota_principal": 0.474, "proveedores_grupo": 9, "adjudicaciones_grupo": 57, "adjudicatario_es_principal": true} |
| R004 | `junta_menores:0097d3db526a3d3c` | Centro de Salud | 0.5 | {"umbral": 40000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 38999.98, "proporcion_del_umbral": 0.975} |
| R004 | `junta_menores:00b16f0b4a8617da` | ADALIMUMAB 40MG/PLUMA PRECARGADA 0,40 ML | 0.84 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14880.0, "proporcion_del_umbral": 0.992} |
| R004 | `junta_menores:01eb439d20f396d1` | SERVICIO GOOGLE CLOUD PLATFORM (GCP) | 0.8667 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14900.0, "proporcion_del_umbral": 0.9933} |
| R004 | `junta_menores:03e74249f26e913c` | PEMBROLIZUMAB 100MG/INYECTABLE IV | 0.4159 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14561.96, "proporcion_del_umbral": 0.9708} |
| R004 | `junta_menores:06c7b9bff208b185` | DIVERSO MATERIAL DE FONTANERIA Y CLIMATIZACION | 0.9797 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14984.8, "proporcion_del_umbral": 0.999} |
| R004 | `junta_menores:0b158d5dbea138a2` | USTEKINUMAB 90MG/JERINGA PRECARGADA 1 ML | 0.9585 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14968.84, "proporcion_del_umbral": 0.9979} |
| R004 | `junta_menores:0c589d92c0018d0b` | ELOSULFASA ALFA 5MG/INYECTABLE IV | 0.824 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14868.0, "proporcion_del_umbral": 0.9912} |
| R004 | `junta_menores:0c98028689658750` | AGALSIDASA ALFA 3,50MG/INYECTABLE IV | 0.4334 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14575.04, "proporcion_del_umbral": 0.9717} |
| R004 | `junta_menores:0f5627363b45708e` | DUPILUMAB 300MG/PLUMA PRECARGADA | 0.9868 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14990.11, "proporcion_del_umbral": 0.9993} |
| R004 | `junta_menores:0f72953ed70589a9` | GAMMAGLOBULINA HUMANA POLIVALENTE 5G/ INYECTABLE IV 200 ML | 0.0 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14250.0, "proporcion_del_umbral": 0.95} |
| R004 | `junta_menores:0fc7c5b0c7e70588` | SOMATROPINA 15MG/CARTUCHO | 0.8 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14850.0, "proporcion_del_umbral": 0.99} |
| R004 | `junta_menores:16eaa7a2b498a5b5` | ETANERCEPT 50MG/JERINGA PRECARGADA | 0.4769 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14607.65, "proporcion_del_umbral": 0.9738} |
| R004 | `junta_menores:1994ce75e86b3f9a` | EMICIZUMAB 60MG/INYECTABLE SUBCUTANEO 0,40 ML | 0.5258 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14644.38, "proporcion_del_umbral": 0.9763} |
| R004 | `junta_menores:19b3023023df3615` | INMUNOGLOBULINA G HUMANA 10G/INYECTABLE IV | 0.98 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14985.0, "proporcion_del_umbral": 0.999} |
| R004 | `junta_menores:1ad0afb20be9080c` | FIBRINOGENO HUMANO 1G/INYECTABLE IV | 0.7798 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14834.88, "proporcion_del_umbral": 0.989} |
| R004 | `junta_menores:2037b09525785e5c` | ISATUXIMAB 500MG INYECTABLE IV | 0.0701 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14302.57, "proporcion_del_umbral": 0.9535} |
| R004 | `junta_menores:20fd8433024d94a2` | CVO LIMPIEZA | 0.9986 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14998.98, "proporcion_del_umbral": 0.9999} |
| R004 | `junta_menores:22c33b80ff33aed5` | ABIRATERONA 500MG, COMPRIMIDOS | 0.8352 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14876.39, "proporcion_del_umbral": 0.9918} |
| R004 | `junta_menores:26d5921702ff75d8` | REACTIVOS | 0.9135 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14935.12, "proporcion_del_umbral": 0.9957} |
| R004 | `junta_menores:27f9c08e401c8a51` | MASCARILLA QUIRURGICA EFB 98% ANTISALPICADURA | 0.988 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14991.0, "proporcion_del_umbral": 0.9994} |
| R004 | `junta_menores:28ab291803d9a4e0` | ADALIMUMAB 40MG/PLUMA, PLUMA PRECARGADA | 0.5624 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14671.8, "proporcion_del_umbral": 0.9781} |
| R004 | `junta_menores:290b410ac9e9fd48` | DOLUTEGRAVIR 50MG / LAMIVUDINA 300MG, COMPRIMIDOS | 0.9441 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14958.04, "proporcion_del_umbral": 0.9972} |
| R004 | `junta_menores:29662507cf5469e7` | INMUNOGLOBULINA G HUMANA 10G/INYECTABLE IV | 0.98 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14985.0, "proporcion_del_umbral": 0.999} |
| R004 | `junta_menores:2ab17111647e5172` | CABOTEGRAVIR 600MG/INYECTABLE IM | 0.1778 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14383.38, "proporcion_del_umbral": 0.9589} |
| R004 | `junta_menores:2e498195ca99e1c0` | IBRUTINIB 420MG, COMPRIMIDOS | 0.5134 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14635.03, "proporcion_del_umbral": 0.9757} |
| R004 | `junta_menores:32db82462621902f` | FIBRINOGENO HUMANO 1G/INYECTABLE IV | 0.9158 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14936.85, "proporcion_del_umbral": 0.9958} |
| R004 | `junta_menores:3b6150de548d81e1` | MATERIAL SANITARIO PARA CONSUMO INTERNO | 0.998 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14998.5, "proporcion_del_umbral": 0.9999} |
| R004 | `junta_menores:3de886bd946f62fc` | IBRUTINIB 560MG, COMPRIMIDOS | 0.2891 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14466.82, "proporcion_del_umbral": 0.9645} |
| R004 | `junta_menores:3e632ff61bd04d0c` | INFLIXIMAB 100MG/INYECTABLE IV | 0.9259 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14944.39, "proporcion_del_umbral": 0.9963} |
| R004 | `junta_menores:3f12a6a694359172` | INFLIXIMAB 100MG/INYECTABLE IV | 0.9204 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14940.32, "proporcion_del_umbral": 0.996} |
| R004 | `junta_menores:42dbe2f867e74b9f` | IVACAFTOR 150MG, COMPRIMIDOS | 0.0995 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14324.66, "proporcion_del_umbral": 0.955} |
| R004 | `junta_menores:435f85acdc4fd7d8` | TRASTUZUMAB DERUXTECAN 100MG/INNYECTABLE IV | 0.0099 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14257.39, "proporcion_del_umbral": 0.9505} |
| R004 | `junta_menores:4423d49e3de958b1` | INHIBIDORES DE LA PROTEIN KINASA | 0.7548 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14816.09, "proporcion_del_umbral": 0.9877} |
| R004 | `junta_menores:4599f5dc1adc606f` | ENFORTUMAB 20MG/INYECTABLE IV | 0.9076 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14930.68, "proporcion_del_umbral": 0.9954} |
| R004 | `junta_menores:45ad7aa91a258b7f` | SERVICIOS DE SEGUIMIENTO DE PROYECTOS | 0.84 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14880.0, "proporcion_del_umbral": 0.992} |
| R004 | `junta_menores:4821608c18d2d4c1` | PEMETREXED 500MG/INYECTABLE IV | 0.24 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14430.0, "proporcion_del_umbral": 0.962} |
| R004 | `junta_menores:49b232ef745cbe23` | DIMETILFUMARATO 240MG, CAPSULAS | 0.9385 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14953.9, "proporcion_del_umbral": 0.9969} |
| R004 | `junta_menores:4c099e8ea4efb914` | 1019/ISE/2022/SE SERVICIO TRANSPORTE ESCOLAR SEVILLA | 0.8424 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14881.78, "proporcion_del_umbral": 0.9921} |
| R004 | `junta_menores:4d46ccabbac22baa` | USTEKINUMAB 90MG/JERINGA PRECARGADA | 0.9594 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14969.55, "proporcion_del_umbral": 0.998} |
| R004 | `junta_menores:4e70570ab29a69af` | MATERIAL SANITARIO PARA CONSUMO INTERNO | 0.04 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14280.0, "proporcion_del_umbral": 0.952} |
| R004 | `junta_menores:4f7aa1cabc892cfe` | HEMOSTÁTICO ABSORBIBLE GELATINA Y TROMBINA | 0.8572 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14892.89, "proporcion_del_umbral": 0.9929} |
| R004 | `junta_menores:4fe7436124a70f46` | PRODUCTOS FARMACÉUTICOS PARA PACIENTES EXTERNOS | 0.9678 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14975.87, "proporcion_del_umbral": 0.9984} |
| R004 | `junta_menores:5238f2d7cdebe6f4` | Coagulación | 0.4808 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14610.61, "proporcion_del_umbral": 0.974} |
| R004 | `junta_menores:54f9da47c797e2b8` | Menor de suministro e instalación de sistema de aire acondicionado BCIII | 0.32 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14490.0, "proporcion_del_umbral": 0.966} |
| R004 | `junta_menores:567799d185ad20f0` | SOMATROPINA 15MG/CARTUCHO | 0.8 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14850.0, "proporcion_del_umbral": 0.99} |
| R004 | `junta_menores:56b625c1998af355` | CONEXION LUER-LOCK 1 VIA CON MUELLE-VALVULA BIDIRECCIONAL | 0.6 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14700.0, "proporcion_del_umbral": 0.98} |
| R004 | `junta_menores:5702eb89019ff110` | PRODUCTOS FARMACÉUTICOS DE CONSUMO INTERNO | 0.3932 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14544.9, "proporcion_del_umbral": 0.9697} |
| R004 | `junta_menores:58ed53950aa3e69e` | APALUTAMIDA 240MG, COMPRIMIDOS | 0.7531 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14814.8, "proporcion_del_umbral": 0.9877} |
| R004 | `junta_menores:5b38f098b7c38aed` | ADALIMUMAB 40MG/PLUMA PRECARGADA 0,80 ML | 0.95 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14962.5, "proporcion_del_umbral": 0.9975} |
| R004 | `junta_menores:641cf5fec0570a3c` | APALUTAMIDA 240MG, COMPRIMIDOS | 0.7531 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14814.8, "proporcion_del_umbral": 0.9877} |
| R004 | `junta_menores:652273073134ad8a` | PRODUCTOS FARMACÉUTICOS PARA PACIENTES EXTERNOS | 0.7333 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14800.0, "proporcion_del_umbral": 0.9867} |
| R004 | `junta_menores:68e0eb5fe76703dc` | INFLIXIMAB 100MG/INYECTABLE IV | 0.9833 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14987.44, "proporcion_del_umbral": 0.9992} |
| R004 | `junta_menores:698e10d92beb42e3` | Paños quirúrgicos desechables | 0.3198 | {"umbral": 15000, "base_legal": "Ley 9/2017 (LCSP), art. 118.1", "importe_sin_iva": 14489.87, "proporcion_del_umbral": 0.966} |

## 6. Validación con expedientes conocidos — PENDIENTE

No se dispone de un conjunto de expedientes con resultado conocido (informes de órganos de control, sentencias, auditorías) enlazable a estos datos. Sin él no se puede estimar la precisión ni calibrar umbrales ni pesos. Es requisito previo a la publicación (ver `06-estado-y-publicacion.md`).

## 7. Revisión manual de casos extremos (vista previa interna, 2026-12-08)

Para comprobar la presentación se activó un momento `VISTA_PREVIA_INTERNA` en local y se volvió a `PENDIENTE` (capturas en
`docs/risk/screenshots/`). Se revisó a mano el caso con **IRC 100**, `junta_menores:c817bff767e4cef3`: "Transporte escolar IES …",
Agencia Pública Andaluza de Educación, 2022.

| Señal | Evidencia | Explicación estructural plausible |
|---|---|---|
| R006 Concentración temporal | 759 adjudicaciones en la semana del 21/11/2022 frente a una media de 44 | Las rutas de transporte escolar se adjudican en bloque al empezar el curso |
| R009 Fragmentación potencial | Contratos menores relacionados del mismo proveedor y objeto similar | Un contrato por ruta escolar: el título se repite por diseño |
| R010 Dependencia del proveedor | 66 de 66 adjudicaciones del proveedor proceden de este órgano | Las empresas de transporte escolar trabajan para un único comprador público |

**Conclusión:** el índice resume correctamente señales que existen, pero las tres tienen una explicación estructural. Un IRC 100
no indica un caso más relevante que uno de 30. Esto confirma que:
1. no deben publicarse puntuaciones sin validación con casos de resultado conocido;
2. R006 necesita controlar la estacionalidad propia del sector (p. ej. comparar con la misma semana de otros años), no solo la media anual;
3. R009 y R010 deberían excluir o tratar aparte los objetos recurrentes por naturaleza (rutas, medicamentos, suministros periódicos);
4. con menos de 3 familias evaluables, la API marca la puntuación como de **fiabilidad baja**. Nunca se marca como "alta" sin validación externa.

Estos puntos son la agenda de la versión 0.3 de la metodología.

## v0.3 (2026-12-09) — todas las comunidades

Ejecución `20261209T032937Z` sobre las vistas vigentes `lp_rel` (Andalucía + fuentes autonómicas + PLACSP nacional): 9.479.853 procesos.
Primera ejecución (`20261208T231958Z`, conservada y no publicada) rechazada por tasas implausibles:

| Hallazgo | Causa | Corrección |
|---|---|---|
| R001 85 % en Cataluña (31–46 % en el resto) | comparación con NULL: procesos sin procedimiento se evaluaban | sin procedimiento → no evaluable |
| R006 12–17 % en Asturias y menores de La Rioja | fechas de relleno (06/01/2024; 30/12) y fechas registradas por lotes | fecha de relleno → no plausible; órgano-año con fechas por lotes → R006 no evaluable |
| R010 39 % en Melilla | la fuente publica la ciudad como un único órgano | fuente con < 5 órganos → R010 no evaluable |

Fechas de relleno detectadas (fuente | fecha | procesos):

```
as_contratacion | 2024-01-06 | 10731
ri_contratos_menores | 2025-12-30 | 8294
ri_contratos_menores | 2018-12-30 | 6918
ri_contratos_menores | 2019-12-30 | 5400
ri_contratos_menores | 2022-12-30 | 5263
junta_licitaciones | 2018-03-08 | 795
```

Resultado por territorio (territorio | procesos | con índice | p90 del IRC):

```
CT | 1783082 | 36 % | 25.5
AN | 1563950 | 56 % | 28.0
VC | 1013368 | 84 % | 25.3
MD | 853484 | 91 % | 29.5
MC | 634410 | 47 % | 19.8
CL | 589527 | 77 % | 29.3
CM | 565716 | 94 % | 29.9
CN | 480689 | 88 % | 26.4
AS | 422774 | 17 % | 20.6
RI | 396207 | 11 % | 21.7
EX | 260358 | 49 % | 22.5
PV | 191801 | 65 % | 29.0
GA | 188379 | 79 % | 25.7
AR | 169278 | 95 % | 25.1
IB | 136711 | 94 % | 28.9
CB | 119768 | 92 % | 26.7
NC | 32978 | 78 % | 32.8
CE | 32873 | 97 % | 24.4
(sin región, PLACSP interno) | 23062 | 93 % | 25.3
ML | 21438 | 43 % | 22.5
```

Tras las correcciones, R001 31–46 %, R006 2–7 % y R010 ≤ 11 % en todos los territorios. Cobertura baja en Asturias, Melilla y
menores de Cataluña: proveedores sin NIF válido, importes no comparables (con IVA o desconocido) y fechas por lotes; se muestran como «no calculable», nunca como cero.
La comprobación de correlaciones entre indicadores se reescribió en una sola pasada (resultados idénticos a la versión anterior: 28 pares).
