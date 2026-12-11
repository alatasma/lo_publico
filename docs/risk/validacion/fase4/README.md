# Fase 4 — material de reproducción (interno)

Material interno de investigación; no forma parte de la capa pública. Informe: `../../10-evaluacion-descriptiva-fase4.md`.
Ejecución IRC evaluada: `lp_risk_run_20261209t032937z` (no recalculada). Prerregistro: `../diseno-controles-prerregistro.md` (SHA-256 `a8acfd56a4d5377b36a65dd83fbd41a911d31bacf9d1cb9ac183c71b0334b446`).

Los ficheros son copias byte a byte de los usados en el análisis (huellas en `HUELLAS.sha256`, comprobadas tras la copia). Las rutas absolutas del directorio temporal original se conservan sin editar en los scripts para no alterar su huella; para reproducir, ajústalas.

| Fichero | Papel |
|---|---|
| `operacionalizacion_f4.md` | Decisiones O1–O19 que concretan el prerregistro (O17–O18 añadidas antes de ver puntuaciones; O19 describe un filtro ya aplicado). |
| `positives.py` → `pos.json` | Positivos (H1, H1b, H2, H3) desde las tablas de cohortes, y conjunto de exclusión. Sin nombres; `exp` es el expediente público. |
| `q_univ.sql`, `q_lev.sql`, `load_univ.py` | Extracción de solo lectura del universo de procesos y carga a memoria. |
| `select.py`, `q_sup.sql`, `sanction.py` | Selección determinista de controles (md5 + semilla `lp-irc-val-2026-12-09`) y filtro de empresas de la resolución. |
| `sel_final.json` | Selección congelada antes de consultar puntuaciones (SHA-256 `99d7e122…48fc2`). |
| `q_scores.sql` | Consulta de solo lectura de `score` y `signal` para positivos y controles. |
| `analyze.py`, `cat.py` | Script exacto del análisis descriptivo. |
| `build_table.py` → `fase4_positivos_controles.tsv` | Tabla positivo/control con identificadores internos, nivel de relajación, puntuación y estado de R001–R010. |

No se incluyen (datos derivados de la base o con nombres): `univ.tsv`/`univ.pkl`, `lev_by_name.tsv`, `scores.tsv`, `signals.tsv` y `b2_sup.tsv` (contiene nombres de adjudicatarios), ni las listas de participantes de las resoluciones. Sus huellas se registran abajo para comprobar una regeneración.

Huellas de entradas no incluidas (SHA-256):
- scores.tsv `d740827471414956a66142f4753962b695669599ed525a77888e1c0c065ebfc1`
- signals.tsv `1b61eca25aca3552c86af3c9f146585c306fb57c94f47d5e7304ce1262f14a12`
- univ.tsv `c92c0cba791f175fc001f39f3060d82d9118a2d868fec6b54bde5de9ead4ea86`
- lev_by_name.tsv `b18a3a458aa42bc4bed75f3043db9b496c3e66e5559980cdcaaab3aa23af61e1`
- b2_sup.tsv `f425af2f8a7e9252414bf202061ee7f94324fa86ab45c8a443986b6b98162f38`

Nota: en `fase4_positivos_controles.tsv`, `b2_adjudicatario_registrado = no` aparece en 58 plazas (11 controles únicos).
