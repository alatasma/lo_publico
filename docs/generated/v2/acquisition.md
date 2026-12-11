# Resumen de adquisición (generado)

Descargas correctas: 438 · sin cambios (omitidas): 15 · fallidas: 8

| source_id | ficheros | MB | registros al adquirir (entradas Atom / anuncios TED) | registros en staging (parser) | periodos | inválidos | sin validar |
|---|---|---|---|---|---|---|---|
| ine_municipios | 1 | 0.3 | 0 | 0 | 2026 … 2026 (1) | 0 | 0 |
| junta_licitaciones | 6 | 240.7 | 0 | 144,595 | 2018 … 2023 (6) | 0 | 0 |
| junta_menores | 9 | 577.5 | 0 | 797,701 | 2018 … 2026 (9) | 0 | 0 |
| legal_boe_lcsp_9_2017 | 1 | 2.0 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_boe_ley_1_2014_andalucia | 1 | 0.2 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_boe_ley_37_2007 | 1 | 0.2 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_boe_rd_1495_2011 | 1 | 0.1 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_datosgob_aviso_legal | 1 | 0.1 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_datosgob_placsp_643 | 2 | 0.0 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 2 |
| legal_hacienda_aviso_legal | 2 | 0.1 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 2 |
| legal_hacienda_datos_abiertos | 2 | 0.1 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 2 |
| legal_junta_aviso_legal | 2 | 0.3 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 2 |
| legal_junta_ckan_licitaciones_2022 | 2 | 0.0 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 2 |
| legal_junta_ckan_menores_2025 | 2 | 0.0 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 2 |
| legal_robots_junta | 1 | 0.0 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_robots_placsp_estado | 1 | 0.0 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_robots_placsp_gob | 1 | 0.0 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_ted_fair_usage_wayback | 1 | 0.2 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| legal_ted_legal_notice_wayback | 1 | 0.2 | 0 | 0 | 20261208 … 20261208 (1) | 0 | 1 |
| placsp_agregacion | 22 | 864.9 | 1,983,679 | 1,983,679 | 2016 … 202612 (22) | 0 | 0 |
| placsp_codelists | 16 | 0.1 | 0 | 0 | ContractCode … WorksContractCode (16) | 0 | 16 |
| placsp_cpm | 5 | 3.0 | 4,160 | 4,160 | 2022 … 2026 (5) | 0 | 0 |
| placsp_doc_resumen | 1 | 0.3 | 0 | 0 | static … static (1) | 0 | 0 |
| placsp_doc_sindicacion | 1 | 2.4 | 0 | 0 | static … static (1) | 0 | 0 |
| placsp_encargos | 5 | 9.3 | 18,361 | 18,361 | 2022 … 2026 (5) | 0 | 0 |
| placsp_licitaciones | 26 | 10,789.2 | 4,287,362 | 4,287,362 | 2012 … 202612 (26) | 0 | 0 |
| placsp_menores | 20 | 1,696.9 | 3,765,376 | 3,765,376 | 2018 … 202612 (20) | 0 | 0 |
| placsp_organos | 1 | 1.5 | 0 | 0 | static … static (1) | 0 | 0 |
| ted_bulk_daily | 2 | 28.2 | 0 | 0 | 202000100 … 202000100 (1) | 0 | 2 |
| ted_es61 | 301 | 632.5 | 71,211 | 0 | 2016 … 2026 (11) | 0 | 0 |

**Total RAW: 14.85 GB** en 438 ficheros. Inventario completo con SHA-256: `data/metadata/raw_inventory.csv`.


## Fallos

| source_id | periodo | URL | error |
|---|---|---|---|
| ine_municipios | 2026 | https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx | SSLError: HTTPSConnectionPool(host='www.ine.es', port=443): Max retries exceeded with url: /daco/daco42/codmun/diccionario26.xlsx (Caused by SSLError(SSLCertVerificationError(1, '[SSL: CERTIFICATE_VER |
| legal_datosgob_aviso_legal | 20261208 | https://datos.gob.es/es/aviso-legal | ValueError: expected a file, got HTML (text/html; charset=utf-8) - resource probably missing |
| legal_ted_legal_notice_wayback | 20261208 | https://web.archive.org/web/2025/https://ted.europa.eu/en/legal-notice | ValueError: expected a file, got HTML (text/html;charset=utf-8) - resource probably missing |
| legal_ted_fair_usage_wayback | 20261208 | https://web.archive.org/web/2025/https://ted.europa.eu/en/fair-usage-policy-on-ted | ValueError: expected a file, got HTML (text/html;charset=utf-8) - resource probably missing |
| legal_boe_ley_37_2007 | 20261208 | https://www.boe.es/buscar/act.php?id=BOE-A-2007-19814 | ValueError: expected a file, got HTML (text/html; charset=utf-8) - resource probably missing |
| legal_boe_rd_1495_2011 | 20261208 | https://www.boe.es/buscar/act.php?id=BOE-A-2011-17560 | ValueError: expected a file, got HTML (text/html; charset=utf-8) - resource probably missing |
| legal_boe_lcsp_9_2017 | 20261208 | https://www.boe.es/buscar/act.php?id=BOE-A-2017-12902 | ValueError: expected a file, got HTML (text/html; charset=utf-8) - resource probably missing |
| legal_boe_ley_1_2014_andalucia | 20261208 | https://www.boe.es/buscar/act.php?id=BOE-A-2014-7534 | ValueError: expected a file, got HTML (text/html; charset=utf-8) - resource probably missing |

## Ficheros (excluye páginas TED)

| source_id | periodo | MB | entradas (adquisición) | registros (staging) | sha256 (12) | validación |
|---|---|---|---|---|---|---|
| ine_municipios | 2026 | 0.3 |  |  | 07f8e8d64eba | valid |
| junta_licitaciones | 2018 | 26.5 |  | 16,240 | f27877516bac | valid |
| junta_licitaciones | 2019 | 44.4 |  | 27,103 | 813a153cb2c1 | valid |
| junta_licitaciones | 2020 | 44.2 |  | 27,046 | 64bbdeed2c7b | valid |
| junta_licitaciones | 2021 | 53.7 |  | 32,943 | 22529b649d41 | valid |
| junta_licitaciones | 2022 | 51.2 |  | 29,251 | 38ce56b19090 | valid |
| junta_licitaciones | 2023 | 20.7 |  | 12,012 | cd91fcf3b55b | valid |
| junta_menores | 2018 | 2.3 |  | 50,526 | 42b8ae19ef97 | valid |
| junta_menores | 2019 | 2.9 |  | 74,407 | a14559efb261 | valid |
| junta_menores | 2020 | 3.6 |  | 84,184 | 22cdcb92b61e | valid |
| junta_menores | 2021 | 5.9 |  | 96,800 | c507afb8469b | valid |
| junta_menores | 2022 | 4.9 |  | 85,510 | 5a74471e4210 | valid |
| junta_menores | 2023 | 10.2 |  | 101,336 | fbe5f0b87c4b | valid |
| junta_menores | 2024 | 208.5 |  | 116,328 | 16c4bf6a4726 | valid |
| junta_menores | 2025 | 224.4 |  | 124,824 | 272a329b4a79 | valid |
| junta_menores | 2026 | 114.7 |  | 63,786 | 169d20e855e0 | valid |
| legal_boe_lcsp_9_2017 | 20261208 | 2.0 |  |  | dd82eaaacd38 | unchecked |
| legal_boe_ley_1_2014_andalucia | 20261208 | 0.2 |  |  | 24965e026bd0 | unchecked |
| legal_boe_ley_37_2007 | 20261208 | 0.2 |  |  | d16081d8cb85 | unchecked |
| legal_boe_rd_1495_2011 | 20261208 | 0.1 |  |  | d61886085ad3 | unchecked |
| legal_datosgob_aviso_legal | 20261208 | 0.1 |  |  | 2aecbe08dfb6 | unchecked |
| legal_datosgob_placsp_643 | 20261208 | 0.0 |  |  | ec85f5a871f8 | unchecked |
| legal_datosgob_placsp_643 | 20261208 | 0.0 |  |  | ec85f5a871f8 | unchecked |
| legal_hacienda_aviso_legal | 20261208 | 0.1 |  |  | 5c2302dbf9e7 | unchecked |
| legal_hacienda_aviso_legal | 20261208 | 0.1 |  |  | a8a8c0af0979 | unchecked |
| legal_hacienda_datos_abiertos | 20261208 | 0.1 |  |  | 737160e584b5 | unchecked |
| legal_hacienda_datos_abiertos | 20261208 | 0.1 |  |  | 2d356b219063 | unchecked |
| legal_junta_aviso_legal | 20261208 | 0.1 |  |  | ed3c459d62a8 | unchecked |
| legal_junta_aviso_legal | 20261208 | 0.1 |  |  | ed3c459d62a8 | unchecked |
| legal_junta_ckan_licitaciones_2022 | 20261208 | 0.0 |  |  | f42bbbbae43a | unchecked |
| legal_junta_ckan_licitaciones_2022 | 20261208 | 0.0 |  |  | f42bbbbae43a | unchecked |
| legal_junta_ckan_menores_2025 | 20261208 | 0.0 |  |  | 14fddec1334a | unchecked |
| legal_junta_ckan_menores_2025 | 20261208 | 0.0 |  |  | 14fddec1334a | unchecked |
| legal_robots_junta | 20261208 | 0.0 |  |  | 815c94d81889 | unchecked |
| legal_robots_placsp_estado | 20261208 | 0.0 |  |  | a8f31103361f | unchecked |
| legal_robots_placsp_gob | 20261208 | 0.0 |  |  | a8f31103361f | unchecked |
| legal_ted_fair_usage_wayback | 20261208 | 0.2 |  |  | f7fd714faa19 | unchecked |
| legal_ted_legal_notice_wayback | 20261208 | 0.2 |  |  | 2a471123b1e6 | unchecked |
| placsp_agregacion | 2016 | 4.1 | 11,154 | 11,154 | 6ca8dbf3171b | valid |
| placsp_agregacion | 2017 | 9.3 | 24,209 | 24,209 | 5a2eeff3a1bd | valid |
| placsp_agregacion | 2018 | 54.9 | 146,088 | 146,088 | e2bd3ab8c520 | valid |
| placsp_agregacion | 2019 | 68.7 | 196,285 | 196,285 | c6917134c803 | valid |
| placsp_agregacion | 2020 | 59.1 | 174,129 | 174,129 | a028ad076684 | valid |
| placsp_agregacion | 2021 | 75.6 | 208,204 | 208,204 | 3acf7070b202 | valid |
| placsp_agregacion | 2022 | 82.7 | 220,568 | 220,568 | 428b9ee5c380 | valid |
| placsp_agregacion | 2023 | 88.2 | 239,202 | 239,202 | bf14cc120432 | valid |
| placsp_agregacion | 2024 | 127.9 | 242,265 | 242,265 | 73fe89271424 | valid |
| placsp_agregacion | 2025 | 139.3 | 250,652 | 250,652 | 51ab7fdb3e92 | valid |
| placsp_agregacion | 202601 | 11.9 | 20,172 | 20,172 | 6ba469a758b3 | valid |
| placsp_agregacion | 202602 | 11.6 | 19,939 | 19,939 | 43b7ad4bf404 | valid |
| placsp_agregacion | 202603 | 13.4 | 24,708 | 24,708 | be24f465e68b | valid |
| placsp_agregacion | 202604 | 13.0 | 22,460 | 22,460 | 1ec5f017f729 | valid |
| placsp_agregacion | 202605 | 13.5 | 23,698 | 23,698 | 1d71b27ba126 | valid |
| placsp_agregacion | 202606 | 14.9 | 26,118 | 26,118 | 7a703a16eaf8 | valid |
| placsp_agregacion | 202607 | 15.1 | 26,268 | 26,268 | dc714145acfa | valid |
| placsp_agregacion | 202608 | 10.2 | 17,181 | 17,181 | 3d8c9fa8cfbd | valid |
| placsp_agregacion | 202609 | 20.1 | 34,501 | 34,501 | 3c1a06337d66 | valid |
| placsp_agregacion | 202610 | 14.8 | 26,853 | 26,853 | 2419be204a2d | valid |
| placsp_agregacion | 202611 | 14.0 | 24,245 | 24,245 | e5289439fe31 | valid |
| placsp_agregacion | 202612 | 2.7 | 4,780 | 4,780 | 053743278dd9 | valid |
| placsp_codelists | ContractCode | 0.0 |  |  | c55712ae6118 | unchecked |
| placsp_codelists | ContractingAuthorityActivityCode | 0.0 |  |  | b49c782741a7 | unchecked |
| placsp_codelists | ContractingAuthorityCode | 0.0 |  |  | 18adcc45e0c2 | unchecked |
| placsp_codelists | ContractingSystemTypeCode | 0.0 |  |  | b3603865cba8 | unchecked |
| placsp_codelists | DiligenceTypeCode | 0.0 |  |  | 90e5e8b32d06 | unchecked |
| placsp_codelists | FundingProgramCode | 0.0 |  |  | 909b0bb886b8 | unchecked |
| placsp_codelists | GeneralContractDocuments | 0.0 |  |  | 903df5a46563 | unchecked |
| placsp_codelists | GoodsContractCode | 0.0 |  |  | a0f2e39e763b | unchecked |
| placsp_codelists | ProcurementNationalLegislationCode | 0.0 |  |  | ce05184e29ad | unchecked |
| placsp_codelists | ServiceContractCode | 0.0 |  |  | 760ce334d55c | unchecked |
| placsp_codelists | SyndicationContractFolderStatusCode | 0.0 |  |  | 48de24e4693e | unchecked |
| placsp_codelists | SyndicationTenderingProcessCode | 0.0 |  |  | 9042c435a091 | unchecked |
| placsp_codelists | TenderDeliveryCode | 0.0 |  |  | 3714bea02dc5 | unchecked |
| placsp_codelists | TenderResultCode | 0.0 |  |  | 4a748a803757 | unchecked |
| placsp_codelists | TenderingNoticeTypeCode | 0.0 |  |  | 07cc1bd56c0e | unchecked |
| placsp_codelists | WorksContractCode | 0.0 |  |  | 4dbf90cc6b31 | unchecked |
| placsp_cpm | 2022 | 0.3 | 345 | 345 | 15c0020d31c9 | valid |
| placsp_cpm | 2023 | 0.6 | 853 | 853 | bd31cb07dad3 | valid |
| placsp_cpm | 2024 | 0.7 | 912 | 912 | 4f3373e50505 | valid |
| placsp_cpm | 2025 | 0.7 | 1,023 | 1,023 | 707eb44ff659 | valid |
| placsp_cpm | 2026 | 0.7 | 1,027 | 1,027 | 967bf683c821 | valid |
| placsp_doc_resumen | static | 0.3 |  |  | 84d34851df2c | valid |
| placsp_doc_sindicacion | static | 2.4 |  |  | e18e3aa19a15 | valid |
| placsp_encargos | 2022 | 1.6 | 3,199 | 3,199 | 96c6473a86fd | valid |
| placsp_encargos | 2023 | 1.7 | 3,470 | 3,470 | cea787f52287 | valid |
| placsp_encargos | 2024 | 1.9 | 3,711 | 3,711 | 53c0309592d8 | valid |
| placsp_encargos | 2025 | 2.0 | 3,998 | 3,998 | 423c5a01e69a | valid |
| placsp_encargos | 2026 | 2.0 | 3,983 | 3,983 | ec73d948e0e6 | valid |
| placsp_licitaciones | 2012 | 16.0 | 19,000 | 19,000 | de130e278de9 | valid |
| placsp_licitaciones | 2013 | 20.6 | 23,452 | 23,452 | 1fbc453887a4 | valid |
| placsp_licitaciones | 2014 | 26.2 | 29,428 | 29,428 | 85c6b884dfa0 | valid |
| placsp_licitaciones | 2015 | 37.2 | 41,901 | 41,901 | 4f8d6e29fcd7 | valid |
| placsp_licitaciones | 2016 | 58.2 | 61,778 | 61,778 | ddeea4f453a7 | valid |
| placsp_licitaciones | 2017 | 95.9 | 93,068 | 93,068 | 585b5ba2df1a | valid |
| placsp_licitaciones | 2018 | 276.3 | 156,186 | 156,186 | 6c027f8704b9 | valid |
| placsp_licitaciones | 2019 | 466.5 | 235,168 | 235,168 | b3e4cc9c7d34 | valid |
| placsp_licitaciones | 2020 | 445.6 | 249,111 | 249,111 | d04655278446 | valid |
| placsp_licitaciones | 2021 | 605.7 | 333,430 | 333,430 | 1a77ca3f9a40 | valid |
| placsp_licitaciones | 2022 | 947.6 | 423,656 | 423,656 | c6a10117857a | valid |
| placsp_licitaciones | 2023 | 1,668.0 | 614,269 | 614,269 | 39e7ab384113 | valid |
| placsp_licitaciones | 2024 | 1,792.8 | 633,995 | 633,995 | 2b0bff734c49 | valid |
| placsp_licitaciones | 2025 | 2,172.6 | 693,088 | 693,088 | 3248179d8726 | valid |
| placsp_licitaciones | 202601 | 159.0 | 48,913 | 48,913 | 7ce450e8acae | valid |
| placsp_licitaciones | 202602 | 168.0 | 52,156 | 52,156 | b3414e3c08da | valid |
| placsp_licitaciones | 202603 | 194.6 | 60,717 | 60,717 | 82146676d60a | valid |
| placsp_licitaciones | 202604 | 183.1 | 57,893 | 57,893 | 0ee7d079f41a | valid |
| placsp_licitaciones | 202605 | 198.3 | 62,022 | 62,022 | 318179b51f52 | valid |
| placsp_licitaciones | 202606 | 215.9 | 67,698 | 67,698 | bedeeaa85527 | valid |
| placsp_licitaciones | 202607 | 191.8 | 60,329 | 60,329 | 30f65786e0d0 | valid |
| placsp_licitaciones | 202608 | 160.1 | 51,819 | 51,819 | 8102117be989 | valid |
| placsp_licitaciones | 202609 | 302.9 | 95,910 | 95,910 | 1d3730f0c8c7 | valid |
| placsp_licitaciones | 202610 | 193.8 | 61,638 | 61,638 | ff33e8c0bd02 | valid |
| placsp_licitaciones | 202611 | 191.9 | 60,554 | 60,554 | 37f6ba6f65c2 | valid |
| placsp_licitaciones | 202612 | 0.6 | 183 | 183 | 0eed4fb1ce7f | valid |
| placsp_menores | 2018 | 50.3 | 164,000 | 164,000 | 178f7d799741 | valid |
| placsp_menores | 2019 | 87.2 | 297,155 | 297,155 | 14a7a63e7f54 | valid |
| placsp_menores | 2020 | 84.2 | 284,539 | 284,539 | aae936fb102b | valid |
| placsp_menores | 2021 | 155.4 | 405,067 | 405,067 | 978b1c554b51 | valid |
| placsp_menores | 2022 | 206.7 | 493,115 | 493,115 | 16a197bf99c0 | valid |
| placsp_menores | 2023 | 251.2 | 512,227 | 512,227 | 43b2a3238bb3 | valid |
| placsp_menores | 2024 | 268.7 | 523,852 | 523,852 | 1e3ba0fc70c7 | valid |
| placsp_menores | 2025 | 297.1 | 550,102 | 550,102 | 586ed8b448f2 | valid |
| placsp_menores | 202601 | 25.6 | 51,681 | 51,681 | fb5ad46ad27f | valid |
| placsp_menores | 202602 | 29.1 | 54,691 | 54,691 | 794eef3f4d9f | valid |
| placsp_menores | 202603 | 25.1 | 45,911 | 45,911 | 44c955b0c70f | valid |
| placsp_menores | 202604 | 25.3 | 46,949 | 46,949 | 5f2505c90808 | valid |
| placsp_menores | 202605 | 26.3 | 46,599 | 46,599 | 981701f2fc50 | valid |
| placsp_menores | 202606 | 25.7 | 44,713 | 44,713 | 64087eef9f21 | valid |
| placsp_menores | 202607 | 24.4 | 41,936 | 41,936 | d84b2d5a2db6 | valid |
| placsp_menores | 202608 | 16.8 | 28,043 | 28,043 | bea1bb67dbd8 | valid |
| placsp_menores | 202609 | 36.9 | 67,623 | 67,623 | 033cc85e3b13 | valid |
| placsp_menores | 202610 | 25.3 | 43,894 | 43,894 | 5f312d1b5f03 | valid |
| placsp_menores | 202611 | 27.7 | 48,603 | 48,603 | 1d0759ed94e3 | valid |
| placsp_menores | 202612 | 7.9 | 14,676 | 14,676 | 7f1caddce491 | valid |
| placsp_organos | static | 1.5 |  |  | b9c5b51a9b28 | valid |
