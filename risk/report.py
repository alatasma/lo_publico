"""Genera la documentación del IRC a partir de la metodología (YAML) y de la última ejecución real (uso interno).
    .venv/bin/python -I risk/report.py  ->  docs/risk/01-definicion-indicadores.md, 02-disponibilidad-datos.md, 04-validacion.md
Las muestras de revisión manual solo incluyen procesos de fuentes publicables (Junta) y no muestran personas físicas."""
import json, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pg"))
from common import connect  # noqa: E402

m = yaml.safe_load((ROOT / "config/risk-methodology.yaml").read_text())
D = ROOT / "docs/risk"; D.mkdir(parents=True, exist_ok=True)
FIELDS = [("hypothesis", "Hipótesis"), ("definition", "Definición"), ("formula", "Fórmula"), ("variables", "Variables"),
          ("reference_period", "Periodo de referencia"), ("comparison_group", "Grupo de comparación"),
          ("activation_threshold", "Umbral de activación"), ("justification", "Justificación"), ("limitations", "Limitaciones"),
          ("data_requirements", "Datos necesarios y calidad")]
out = [f"# IRC — definición formal de los indicadores ({m['methodology_version']})", "",
       "Generado desde `config/risk-methodology.yaml` (fuente única, versionada). **Ningún indicador determina ilegalidad, fraude ni corrupción.**", ""]
for k, v in m["indicators"].items():
    out += [f"## {k} — {v['name']}  ·  estado: `{v['status']}`  ·  familia: `{v['family']}`", ""]
    out += [f"- **{lab}:** {', '.join(v[f]) if isinstance(v[f], list) else v[f]}" for f, lab in FIELDS] + [""]
out += ["## Umbrales legales por fecha (R004, R009)", "", "| Desde | Hasta | Base legal | Obras | Servicios | Suministros |", "|---|---|---|---|---|---|"]
out += [f"| {t['from']} | {t['to'] or '—'} | {t['legal_basis']} | {t['obras']:,} € | {t['servicios']:,} € | {t['suministros']:,} € |".replace(",", ".") for t in m["minor_thresholds"]]
(D / "01-definicion-indicadores.md").write_text("\n".join(out) + "\n")

with connect() as pg:
    run = pg.execute("SELECT run_id, schema_name, methodology_version, finished_at, validation FROM lp_risk.run WHERE mode='real' AND finished_at IS NOT NULL ORDER BY finished_at DESC LIMIT 1").fetchone()
    rid, S, mv, fin, val = run
    if mv != m["methodology_version"]:
        raise SystemExit(
            f"la última ejecución es {mv}, pero la metodología vigente es {m['methodology_version']}; "
            "no generar documentación con resultados obsoletos"
        )
    av = pg.execute(f"""SELECT p.source_id, s.indicator, count(*) n, count(*) FILTER (WHERE s.status='activada') act,
                               count(*) FILTER (WHERE s.status='no_activada') noact, count(*) FILTER (WHERE s.status='no_evaluable') ne,
                               count(*) FILTER (WHERE s.reason LIKE 'No aplica%') na, count(*) FILTER (WHERE s.reason LIKE 'Información insuficiente%') insuf
                        FROM {S}.signal s JOIN {S}.proc p USING (process_id) GROUP BY 1, 2 ORDER BY 2, 1""").fetchall()
    reasons = pg.execute(f"""SELECT indicator, reason, count(*) FROM {S}.signal WHERE status='no_evaluable' GROUP BY 1, 2 ORDER BY 1, 3 DESC""").fetchall()
    sc = pg.execute(f"""SELECT p.source_id, count(*), count(*) FILTER (WHERE calculable), round(avg(irc), 1),
                               percentile_cont(ARRAY[0.5, 0.9, 0.99]) WITHIN GROUP (ORDER BY irc), round(avg(coverage), 3), round(avg(applicability), 3), round(avg(data_quality), 3)
                        FROM {S}.score s JOIN {S}.proc p USING (process_id) GROUP BY 1 ORDER BY 1""").fetchall()
    hist = pg.execute(f"""SELECT width_bucket(irc, 0, 100, 10) b, count(*) FROM {S}.score WHERE calculable GROUP BY 1 ORDER BY 1""").fetchall()
    bunch = pg.execute(f"""SELECT comparison->>'grupo', p.source_id, p.contract_type, p.year, max((comparison->>'contratos')::int),
                                  max((comparison->>'en_banda_95_100')::int), max((comparison->>'en_banda_85_90')::int), max((comparison->>'ratio_acumulacion')::numeric)
                           FROM {S}.signal s JOIN {S}.proc p USING (process_id) WHERE indicator='R004' AND comparison IS NOT NULL
                           GROUP BY 1, 2, 3, 4 ORDER BY 2, 3, 4""").fetchall()
    sample = pg.execute(f"""SELECT s.indicator, s.process_id, left(p.title, 90), s.intensity, s.evidence, s.comparison
                            FROM {S}.signal s JOIN {S}.proc p USING (process_id)
                            WHERE s.status='activada' AND p.source_id LIKE 'junta%%' AND s.indicator IN ('R001','R002','R003','R004','R006','R008','R009','R010','R011')
                              AND hashtext(s.process_id || s.indicator) % 997 = 0
                            ORDER BY s.indicator, s.process_id""").fetchall()

out = [f"# IRC — disponibilidad y calidad de los datos por indicador", "", f"Ejecución `{rid}` ({mv}), terminada {fin:%Y-%m-%d %H:%M} UTC. Uso interno: incluye fuentes no publicables.", "",
       "| Indicador | Fuente | Procesos | Activada | No activada | No aplica | No evaluable (información insuficiente) |", "|---|---|---|---|---|---|---|"]
for src, ind, n, a, na_, ne, napp, ins in av:
    out.append(f"| {ind} | {src} | {n:,} | {a:,} ({100*a/n:.1f} %) | {na_:,} | {napp:,} | {ins:,} |".replace(",", "."))
out += ["", "## Motivos de 'no evaluable'", "", "| Indicador | Motivo | Procesos |", "|---|---|---|"]
out += [f"| {i} | {r} | {n:,} |".replace(",", ".") for i, r, n in reasons]
(D / "02-disponibilidad-datos.md").write_text("\n".join(out) + "\n")

V = val
out = [f"# IRC — validación ({mv})", "", "## 1. Conjunto sintético", "",
       "`risk/tests/synthetic.py` incluye casos normales, anómalos, incompletos y límite para cada indicador implementado: umbral exacto, "
       "un céntimo por debajo, cambio legal del 09/03/2018, fechas imposibles, grupos pequeños, falta de ofertas, falta de NIF, proveedor sin "
       "datos y proceso vacío. Ejecutar con `pytest risk/tests`. Se cargan solo en el esquema `lp_risk_synth` y una prueba comprueba que "
       "ninguna ejecución real contiene identificadores sintéticos.", "",
       "Hallazgo de las pruebas: R008 se activaba con un único uso del negociado sin publicidad cuando casi ningún par lo usaba (p90 ≈ 0). "
       "Se añadió un mínimo absoluto (0,25) y se documentó en la metodología.", "",
       "## 2. Distribución del índice en datos reales (interna)", "",
       "| Fuente | Procesos | Calculable | IRC medio | p50 / p90 / p99 | Cobertura media (aplicables) | Aplicabilidad media | Calidad media |", "|---|---|---|---|---|---|---|"]
for src, n, c, avg, pct, cov, app, q in sc:
    pct = [round(x, 1) for x in pct] if pct else []
    out.append(f"| {src} | {n:,} | {c:,} ({100*c/n:.0f} %) | {avg} | {' / '.join(map(str, pct))} | {cov} | {app} | {q} |".replace(",", "."))
out += ["", "Histograma del IRC (procesos calculables, tramos de 10): " + ", ".join(f"{(b-1)*10}–{b*10}: {n:,}".replace(",", ".") for b, n in hist), "",
        "## 3. Independencia de los indicadores (phi entre activaciones)", "",
        "Se calcula sobre los procesos donde ambos indicadores son evaluables. Si |phi| > 0,7 entre indicadores de familias distintas, el índice no debe publicarse sin revisar la redundancia.", "",
        "| A | B | Procesos con ambos evaluables | phi |", "|---|---|---|---|"]
fam_of = {i: f for f, inds in m["composite"]["families"].items() for i in inds}
blocking = []
for c in V["correlations"]:
    flag = ""
    if c["phi"] is not None and abs(c["phi"]) > 0.7:
        flag = " **misma familia (se agrega por máximo)**" if fam_of[c["a"]] == fam_of[c["b"]] else " **BLOQUEANTE**"
        if fam_of[c["a"]] != fam_of[c["b"]]:
            blocking.append(c)
    out.append(f"| {c['a']} | {c['b']} | {c['n_both_evaluable']:,} | {c['phi']}{flag} |".replace(",", "."))
out += ["", f"Pares bloqueantes: {len(blocking)}.", "", "## 4. Acumulación bajo el umbral del contrato menor (R004, contexto de grupo)", "",
        "Ratio = contratos en [0,95·U, U) / contratos en [0,85·U, 0,90·U). Sin acumulación, cabría esperar un valor cercano o inferior a 1 (la densidad suele decrecer con el importe).", "",
        "| Fuente | Tipo | Año | Contratos | Banda 95–100 % | Banda 85–90 % | Ratio |", "|---|---|---|---|---|---|---|"]
out += [f"| {s} | {t} | {y} | {n:,} | {b:,} | {r:,} | {ra} |".replace(",", ".") for _, s, t, y, n, b, r, ra in bunch if n and n >= 500]
out += ["", "## 5. Muestra para revisión manual (fuentes Junta, muestreo determinista)", "",
        "Muestreo por hash del identificador (≈ 1/1000 de las activaciones). Sirve para comprobar que la explicación y la evidencia son coherentes con el expediente; "
        "**no es una validación contra casos conocidos**.", "", "| Indicador | Proceso | Objeto | Intensidad | Evidencia |", "|---|---|---|---|---|"]
for ind, pid, title, inten, ev, comp in sample[:60]:
    evs = json.dumps(ev, ensure_ascii=False)[:160].replace("|", "/")
    out.append(f"| {ind} | `{pid}` | {(title or '').replace('|','/')} | {inten} | {evs} |")
out += ["", "## 6. Validación con expedientes conocidos — PENDIENTE", "",
        "No se dispone de un conjunto de expedientes con resultado conocido (informes de órganos de control, sentencias, auditorías) enlazable "
        "a estos datos. Sin él no se puede estimar la precisión ni calibrar umbrales ni pesos. Es requisito previo a la publicación (ver `06-estado-y-publicacion.md`)."]
(D / "04-validacion.md").write_text("\n".join(out) + "\n")
print("docs/risk generados; pares bloqueantes:", len(blocking))
