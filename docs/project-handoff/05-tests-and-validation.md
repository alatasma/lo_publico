# 05 — Pruebas y validación

## 1. Ejecutado hoy (2026-12-09), solo pruebas sin escritura en la BD ni en `data/`

Se ejecutaron con `PYTHONDONTWRITEBYTECODE=1` y `-p no:cacheprovider` para no dejar rastro.

| Conjunto | Comando | Resultado | Por qué es seguro |
|---|---|---|---|
| Conector Andalucía | `cd connectors/connector-es-andalucia && ../../.venv/bin/python -m pytest -q tests` | **30 passed** (0,44 s) | Fixtures sintéticos; `monkeypatch` redirige `DATA/RAW/METADATA` a `tmp_path` |
| Conector CCAA | `cd connectors/connector-es-ccaa && PYTHONPATH=. ../../.venv/bin/python -m pytest -q tests` | **11 passed** (0,08 s) | `tmp_path` |
| Backend (seguridad, funcionales, IRC API, rendimiento) | `cd app/backend && ../../.venv/bin/python -m pytest -q tests` | **59 passed, 1 skipped** (43,7 s) | Usa el rol `lopublico_app` (solo lectura) y una conexión de administrador solo para lecturas de preparación. El test que intenta `CREATE TABLE` lo hace con el rol de solo lectura y espera el fallo |

Avisos: 3 `DeprecationWarning` (FastAPI `on_event`, alias de anyio). El motivo de la prueba omitida no se ha identificado (NV).

## 2. No ejecutado (y por qué)

| Conjunto | Motivo | Último resultado conocido |
|---|---|---|
| IRC sintético `risk/tests/` (11 funciones; el doc. habla de 48 casos parametrizados) | El *fixture* ejecuta `risk/run.py synthetic`, que **escribe** en `lp_risk_synth` y añade filas en `lp_risk.run` | Última ejecución sintética registrada en `lp_risk.run`: `20261209T032837Z-synth` (irc-0.3.0); resultado de pytest no registrado en la BD (NV) |
| Auditoría de 49 comprobaciones (`scripts/run_audit.sh v3`) | Escribe en `audit/out/` y `docs/audit/evidencias-v3.md` | **49/49** idénticas, DuckDB y PostgreSQL, tras los borrados B1–B5 (2026-12-08; `docs/fase3/03-informe-borrado.md`) |
| Auditoría sobre v4 / CCAA | No existe una ejecución documentada | — |
| `app/backend/perf_report.py` | Reescribe `docs/frontend/performance.md` | Medido sobre 825.243 procesos (v1) |
| `pg/verify_mirror.py` (espejo fila a fila) | Escribe resultados en `audit/out/` | v3: idéntico (PG-CMP-02) |
| Frontend: `npm run lint`, `tsc`, `next build` | Escriben `.next`/`tsbuildinfo` | No hay tests de frontend en el repositorio |
| Pruebas de accesibilidad | No existen | — |
| Pruebas de integración de extremo a extremo (navegador) | No existen | Capturas manuales en `docs/*/screenshots/` |

## 3. Comprobaciones de solo lectura hechas hoy

- `count(*)` exacto de las 17 tablas de `lp_mirror_v3`: **27.460.165** ✔ (coincide con la fase 3).
- Rol de la app: solo lectura, `statement_timeout 8s`, acceso a 3 esquemas ✔.
- Smoke test HTTP sobre la instancia ya en marcha: 13 rutas web 200, 1 ruta inexistente 404, 9 endpoints API probados 200.
- Contenido real en el HTML (cifra de portada y cronología de ficha) ✔.
- Hallado: pie del CSV con atribución fija a la Junta (✘, ver `04-security-and-legal.md`).
- Hallado: `scripts/app.sh status` no detecta procesos en marcha (✘).

### Cobertura por fuente de la capa pública (consulta usada)

```sql
SELECT p.source, min(extract(year FROM reference_date))::int y0, max(extract(year FROM reference_date))::int y1,
       count(*) n, count(r.process_id) FILTER (WHERE r.calculable) irc_calculable
FROM lp_public_v2.mv_process p LEFT JOIN lp_public_v2.mv_risk_score r ON r.process_id = p.id
GROUP BY 1 ORDER BY 1;
```

| Fuente | Años | Procesos | IRC calculable |
|---|---|---|---|
| ar_registro_encargos | 2020–2026 | 479 | 479 |
| ar_registro_mayores | 202–2026 | 10.460 | 10.396 |
| ar_registro_menores | 2022–2026 | 15.663 | 15.552 |
| as_contratacion | 19–2024 | 357.226 | 10.107 |
| cl_acuerdo_marco | 2018–2026 | 2.294 | 2.280 |
| cl_menores | 2019–2026 | 131.197 | 53.095 |
| cl_ordinarios | 2019–2026 | 9.969 | 9.742 |
| cn_contratos_gobcan | 2020–2026 | 94.556 | 67.297 |
| ct_pscp_publicacions | 2023–2025 | 1.381.711 | 342.482 |
| ct_pscp_publicacions_2019_2022 | 2019–2022 | 114.631 | 57.903 |
| ib_contratos_caib | 1996–2028 | 31.954 | 31.860 |
| junta_licitaciones | 2016–2023 | 27.639 | 20.938 |
| junta_menores | 201–5384 | 797.604 | 213.383 |
| mc_contratos_menores_2014_2022 | 2014–2022 | 159.045 | 37.224 |
| mc_contratos_menores_2023_2025 | 2023–2025 | 38.639 | 15.937 |
| mc_registro_contratos | 1936–2042 | 8.818 | 7.425 |
| mc_registro_contratos_2014_2018 | 2014–2018 | 6.018 | 5.729 |
| md_ayto_madrid_contratos | 2020–2026 | 8.221 | 8.205 |
| md_ayto_madrid_contratos_2023 | 2021–2023 | 1.661 | 1.651 |
| md_ayto_madrid_menores | 2020–2026 | 27.123 | 21.943 |
| md_ayto_madrid_menores_2023 | 2021–2023 | 5.755 | 4.220 |
| ml_contratacion_menor | 2019–2024 | 13.245 | 1.469 |
| nc_registro_contratos | 2017–2025 | 11.138 | 10.386 |
| ri_contratacion_electronica | 2009–2029 | 6.553 | 6.016 |
| vc_roc_contratos | 202–2026 | 303.259 | 198.392 |

## 4. Validación de datos documentada (último estado conocido, v3 Andalucía)

- Integridad estructural: 0 duplicados de clave, 0 huérfanos, procedencia completa (INT-01…07).
- Recuentos: 1.563.950 procesos; 1.738.938 resultados; 886.011 contratos; 0 rechazos pydantic.
- Semántica: importes agregados **no válidos**; `first_publication_date` mal derivada (TMP-05); fechas implausibles contadas, causa NV.
- TED: 98 % de enlaces UUID reproducidos; 0 falsos positivos en `placsp_licitaciones`.
- Privacidad: PRV-01/02/03 (ver `04-security-and-legal.md`).
- Evidencia: `docs/audit/evidencias-v3.md`, `audit/out/v3/`, `audit/out/pg_v3/`.

## 5. Validación del IRC

- Sintética: conjunto de casos normales, anómalos, incompletos y límite (`risk/tests/synthetic.py`).
- Real: ejecuciones registradas en `lp_risk.run`; la vigente `20261209T032937Z` (irc-0.3.0, entrada `lp_rel`): 9.479.853 procesos, 5.848.422 calculables, IRC p50/p90/p99 = 0 / 27,1 / 50,0.
- **Sin validación externa** con casos de resultado conocido (Cámara/Tribunal de Cuentas, tribunales de recursos): `docs/risk/04-validacion.md` §6 y `docs/risk/05-indice-compuesto.md`.
