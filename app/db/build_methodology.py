"""Genera app/backend/data/methodology.json: metodología, cobertura y calidad PARA PUBLICAR.
Lee metadatos internos con el usuario administrador local, pero solo escribe agregados y textos curados:
sin rutas locales, sin run_id, sin identificadores personales. Ejecutar tras cada release o refresco de vistas.
"""
import json, sys, time
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pg"))
from common import connect  # noqa: E402

pol = yaml.safe_load((ROOT / "config/publication-policy.yaml").read_text())
auth = [k for k, v in pol["sources"].items() if v["status"] == "AUTORIZADO"]
Q = lambda pg, sql, p=None: pg.execute(sql, p or ()).fetchall()  # noqa: E731

with connect() as pg:
    rel = Q(pg, "SELECT release_id, schema_name, derived_version, status, created_at::date, parser_versions FROM lp_meta.release ORDER BY created_at DESC LIMIT 1")[0]
    # releases que alimentan hoy las vistas vigentes lp_rel (Andalucía v3 + autonómica vigente + PLACSP nacional v4, este último no publicable)
    in_use = Q(pg, """SELECT release_id, status FROM lp_meta.release WHERE schema_name IN ('lp_r2026_12_v3', 'lp_r2026_12_v4',
                      (SELECT schema_name FROM lp_rel.pointer WHERE name = 'ccaa')) ORDER BY created_at""")
    acq = Q(pg, """SELECT doc->>'source_id', count(*) FILTER (WHERE doc->>'status'='downloaded'), count(*) FILTER (WHERE doc->>'status'='skipped_unchanged'),
                          count(*) FILTER (WHERE doc->>'status'='failed'), min((doc->>'requested_at')::date), max((doc->>'requested_at')::date),
                          string_agg(DISTINCT doc->>'format', ',')
                   FROM lp_meta.download_log_raw WHERE doc->>'source_id' NOT LIKE 'legal\\_%%'
                   GROUP BY 1 ORDER BY 1""")
    # todo lo cargado en las vistas vigentes (publicable o no); solo se publican recuentos
    internal = Q(pg, "SELECT source_id, count(*), min(left(last_updated,4)), max(left(last_updated,4)) FROM lp_rel.procurement_process GROUP BY 1 ORDER BY 1")
    cov = Q(pg, """SELECT source, year, sum(n_processes) FROM lp_public_v2.mv_cube WHERE year BETWEEN 2012 AND extract(year FROM now())
                   GROUP BY 1, 2 ORDER BY 1, 2""")
    qual = Q(pg, """SELECT
        (SELECT count(*) FROM lp_public_v2.mv_result WHERE is_exact_duplicate),
        (SELECT count(*) FROM lp_public_v2.mv_result WHERE amount_scope = 'total_repetido'),
        (SELECT count(*) FROM lp_public_v2.mv_result WHERE amount_scope = 'desconocido'),
        (SELECT count(*) FROM lp_public_v2.mv_result WHERE result_kind IN ('desierto','desistimiento','renuncia','otro','desconocido')),
        (SELECT count(*) FROM lp_public_v2.mv_result_supplier WHERE is_natural_person),
        (SELECT count(*) FROM lp_public_v2.mv_supplier WHERE tax_id IS NULL),
        (SELECT count(*) FROM lp_public_v2.mv_process_extra WHERE NOT reference_date_plausible),
        (SELECT count(*) FROM lp_public_v2.mv_process WHERE province_code IS NULL),
        (SELECT count(*) FROM lp_public_v2.mv_process WHERE reference_date_basis <> 'adjudicación'),
        (SELECT count(*) FROM lp_public_v2.mv_process),
        (SELECT count(*) FROM lp_public_v2.mv_result),
        (SELECT count(*) FROM lp_public_v2.mv_body)""")[0]
    missing = Q(pg, """SELECT source, count(*) n, count(*) FILTER (WHERE file_number IS NULL), count(*) FILTER (WHERE contracting_body_id IS NULL),
                              count(*) FILTER (WHERE province_code IS NULL), count(*) FILTER (WHERE reference_date IS NULL),
                              count(*) FILTER (WHERE n_results = 0)
                       FROM lp_public_v2.mv_process GROUP BY 1 ORDER BY 1""")
    provcov = Q(pg, """SELECT source, year, sum(n_processes) FILTER (WHERE province_code <> 'SIN'), sum(n_processes) FROM lp_public_v2.mv_cube
                       WHERE year BETWEEN 2016 AND extract(year FROM now()) GROUP BY 1, 2 ORDER BY 1, 2""")
    by_body = Q(pg, """SELECT width_bucket(n_processes, ARRAY[1,10,100,1000,10000]) b, count(*) FROM lp_public_v2.mv_body GROUP BY 1 ORDER BY 1""")
    pv = Q(pg, "SELECT version, synced_at::date FROM lp_public.policy_version ORDER BY synced_at DESC LIMIT 1")[0]
    mig = Q(pg, "SELECT version FROM lp_public.schema_migration ORDER BY 1")

FREQ = {"junta_licitaciones": "Anual (un fichero por año en el portal de datos abiertos de la Junta)",
        "junta_menores": "Anual / trimestral según el año (CSV en el portal de datos abiertos)",
        "placsp_licitaciones": "Mensual (ZIP de sindicación Atom/CODICE) + incremental", "placsp_agregacion": "Mensual",
        "placsp_menores": "Mensual", "placsp_encargos": "Mensual", "placsp_cpm": "Mensual",
        "ted_es61": "Diaria (API de búsqueda de TED)", "ted_bulk_monthly": "Mensual (paquetes XML)", "dir3": "Mensual aprox. (SGAD)",
        "geo_ign_provincias": "Estable (servicio WFS del IGN)", "ine_municipios": "Anual (INE)"}
out = {
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "model": {"release": rel[0], "release_status": rel[3], "derived_version": rel[2], "release_date": str(rel[4]),
              "releases_in_use": [{"release": r[0], "status": r[1]} for r in in_use], "public_layer": "lp_public_v2",
              "parsers": rel[5], "public_layer_migrations": [m[0] for m in mig], "policy_version": pv[0], "policy_synced": str(pv[1])},
    "sources": [{"id": k, "status": v["status"], "license": v.get("license"), "attribution": v.get("attribution"),
                 "reason": v.get("reason"), "frequency": FREQ.get(k)} for k, v in pol["sources"].items()],
    "acquisition_history": [{"source": a[0], "files_downloaded": a[1], "unchanged_checks": a[2], "failed": a[3],
                             "first_request": str(a[4]), "last_request": str(a[5]), "formats": a[6]} for a in acq],
    "data_layers": {
        "published": {"description": "Datos que superan la política de publicación y se sirven en esta web.",
                      "processes": qual[9], "results": qual[10], "contracting_bodies": qual[11], "sources": auth},
        "internal_available": {"description": "Datos disponibles internamente (no publicados). Solo se muestran recuentos.",
                               "by_source": [{"source": r[0], "processes": r[1], "years": f"{r[2]}–{r[3]}",
                                              "status": pol["sources"].get(r[0], {}).get("status", "PENDIENTE")} for r in internal]},
        "not_authorized": [k for k, v in pol["sources"].items() if v["status"] in ("NO_PUBLICABLE", "RESTRINGIDO")],
        "pending_validation": ["Totales de importes (acuerdos marco, lotes e importes repetidos)", "Nivel de entidad DIR3 (licencia)",
                               "Enlaces con TED (apuntan a procesos PLACSP no publicados)", "Datos municipales"]},
    "coverage_by_year": [{"source": c[0], "year": c[1], "processes": int(c[2])} for c in cov],
    "missing_fields": [{"source": m[0], "processes": m[1], "without_file_number": m[2], "without_body": m[3],
                        "without_province": m[4], "without_reference_date": m[5], "without_results": m[6]} for m in missing],
    "province_coverage_by_year": [{"source": r[0], "year": r[1], "with_province": int(r[2] or 0), "processes": int(r[3]),
                                   "share": round(int(r[2] or 0) / int(r[3]), 3)} for r in provcov],
    "bodies_by_size": [{"bucket": ["<1", "1–9", "10–99", "100–999", "1.000–9.999", "≥10.000"][b[0]], "bodies": b[1]} for b in by_body],
    "quality": [
        {"key": "exact_duplicates", "value": qual[0], "label": "Resultados repetidos de forma idéntica en la fuente", "action": "Se conservan y se marcan; no se cuentan dos veces en los indicadores de procesos."},
        {"key": "repeated_amounts", "value": qual[1], "label": "Resultados cuyo importe es el total repetido del acuerdo marco o de todos los lotes", "action": "El importe no se muestra por resultado ni se agrega."},
        {"key": "amount_unknown", "value": qual[2], "label": "Resultados sin importe positivo", "action": "Se muestran como 'sin importe'."},
        {"key": "results_without_award", "value": qual[3], "label": "Resultados sin adjudicación (desierto, desistimiento, renuncia, otros estados)", "action": "No se cuentan como adjudicaciones."},
        {"key": "natural_person_results", "value": qual[4], "label": "Resultados adjudicados a personas físicas", "action": "Nombre e identificador no se publican."},
        {"key": "suppliers_without_tax_id", "value": qual[5], "label": "Proveedores identificados solo por nombre (sin NIF válido)", "action": "Se muestran por separado; no se fusionan con otros por parecido."},
        {"key": "implausible_dates", "value": qual[6], "label": "Procesos con fecha de referencia no verificable (anterior al 01/01/2000 o posterior a la fecha de consulta + 366 días; p. ej. años 19, 201, 2042 o 5384)", "action": "Se muestran con su valor original y marcados; excluidos de series, gráficos por año, filtros por fecha y de la cabecera de los listados por fecha."},
        {"key": "without_province", "value": qual[7], "label": "Procesos sin provincia de ejecución identificable", "action": "Se cuentan aparte en el mapa."},
        {"key": "reference_date_not_award", "value": qual[8], "label": "Procesos cuya fecha de referencia no es la de adjudicación", "action": "Se indica la base de la fecha en cada ficha."}],
    "normalization": [
        "Procesos: un registro por expediente y fuente (última versión publicada). Se conservan todas las versiones para la trazabilidad.",
        "Resultados: cada resultado de licitación (por lote cuando lo hay). 'Adjudicado' y 'formalizado' son tipos de resultado; desierto, desistimiento y renuncia no son adjudicaciones.",
        "Contrato formalizado: resultado con fecha de formalización o número de contrato.",
        "Tipo de contrato: códigos CODICE y literales de cada fuente se agrupan en categorías comunes.",
        "Organismos: nivel 'órgano de contratación' tal como lo identifica la fuente; no se fusionan por parecido de nombre.",
        "Proveedores: clave por NIF con dígito de control válido o, si no, por nombre dentro de la fuente. Personas físicas: no se publican.",
        "Provincia: lugar de ejecución declarado por la fuente (NUTS3 o código de provincia), no sede del organismo.",
        "DNI/NIE: se enmascaran en cualquier texto publicado (comprobación de la letra de control)."],
    "limitations": [
        "La cobertura pública se limita a las fuentes autonómicas y municipales con publicación autorizada (13 territorios). Los datos de la Plataforma de Contratación del Sector Público (ayuntamientos, diputaciones, universidades, Estado…), cargados internamente para toda España, no se publican hasta aclarar sus condiciones de reutilización.",
        "Los contratos menores publicados son solo los de las fuentes autorizadas; en la Región de Murcia son pagos contabilizados, no contratos.",
        "No se publican totales de importes: no equivalen a gasto ejecutado y pueden duplicar acuerdos marco y lotes.",
        "Adjudicación, contrato, pago y gasto ejecutado son magnitudes distintas; esta plataforma no contiene pagos.",
        "Las fuentes difieren en qué fecha informan: la fecha de referencia es la primera adjudicación; si no consta, la formalización; si no, el primer anuncio. Algunas fuentes (p. ej. licitaciones de la Junta) no informan la adjudicación.",
        "Los importes de Castilla y León y Asturias se publican con IVA y no se presentan como importes sin IVA; en otras fuentes la base del importe es desconocida.",
        "Los procedimientos y estados se muestran como los publica cada fuente (en castellano o catalán y con grafías distintas); todavía no están normalizados entre fuentes.",
        "El código DIR3 y el nivel de entidad pública no se publican todavía (licencia del directorio pendiente de verificar).",
        "Sin datos municipales fiables: el mapa es provincial.",
        "Lugar de ejecución (Junta de Andalucía): en los contratos menores de 2022 y 2023 la fuente casi nunca informa la provincia (6 % y 9 %), frente a más del 98 % en 2024–2026. Las comparaciones territoriales entre años no son homogéneas."],
}
p = ROOT / "app/backend/data/methodology.json"
p.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))
print("escrito", p, len(p.read_text()), "bytes")
