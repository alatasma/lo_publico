"""(Re)crea las vistas vigentes lp_rel.* uniendo: release andaluza (v3), release nacional PLACSP (v4, solo procesos que no están
ya en v3) y release autonómica (puntero 'ccaa'). Nunca DROP … CASCADE: CREATE OR REPLACE (mismas columnas).
    .venv/bin/python -I pg/build_rel.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect  # noqa: E402

AN, NAT, NAT_M = "lp_r2026_12_v3", "lp_r2026_12_v4", "lp_mirror_v4"
AN_PROV = ("CASE left(p.execution_nuts,5) WHEN 'ES611' THEN '04' WHEN 'ES612' THEN '11' WHEN 'ES613' THEN '14' WHEN 'ES614' THEN '18' "
           "WHEN 'ES615' THEN '21' WHEN 'ES616' THEN '23' WHEN 'ES617' THEN '29' WHEN 'ES618' THEN '41' END")
with connect() as pg:
    R = pg.execute("SELECT schema_name FROM lp_rel.pointer WHERE name = 'ccaa'").fetchone()[0]
    M = R.replace("lp_r_ccaa_", "lp_mirror_ccaa_")
    has_nat = bool(pg.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", (NAT,)).fetchone())
    nat = (f"""UNION ALL
        SELECT p.*, m.region_code::text, m.region_province_ine::text, NULL::boolean FROM {NAT}.procurement_process p
        JOIN {NAT_M}.processes m USING (process_id) WHERE NOT EXISTS (SELECT 1 FROM {AN}.procurement_process a WHERE a.process_id = p.process_id)"""
           if has_nat else "")
    pg.execute(f"""CREATE OR REPLACE VIEW lp_rel.procurement_process AS
        SELECT p.*, 'AN'::text AS region_code, {AN_PROV}::text AS province_ine, NULL::boolean AS is_minor_flag FROM {AN}.procurement_process p
        UNION ALL
        SELECT p.*, m.region_code::text, m.province_ine::text, m.is_minor_flag FROM {R}.procurement_process p JOIN {M}.processes m USING (process_id)
        {nat}""")
    excl = (lambda t: f"UNION ALL SELECT * FROM {NAT}.{t} x WHERE NOT EXISTS (SELECT 1 FROM {AN}.procurement_process a WHERE a.process_id = x.process_id)") if has_nat else (lambda t: "")
    for t in ("tender_result", "process_event"):
        pg.execute(f"CREATE OR REPLACE VIEW lp_rel.{t} AS SELECT * FROM {AN}.{t} UNION ALL SELECT * FROM {R}.{t} {excl(t)}")
    rs_nat = (f"""UNION ALL SELECT rs.* FROM {NAT}.result_supplier rs JOIN {NAT}.tender_result t USING (result_id)
                  WHERE NOT EXISTS (SELECT 1 FROM {AN}.procurement_process a WHERE a.process_id = t.process_id)""" if has_nat else "")
    pg.execute(f"CREATE OR REPLACE VIEW lp_rel.result_supplier AS SELECT * FROM {AN}.result_supplier UNION ALL SELECT * FROM {R}.result_supplier {rs_nat}")
    sup_nat = f"UNION ALL SELECT *, 2 FROM {NAT}.supplier" if has_nat else ""
    pg.execute(f"""CREATE OR REPLACE VIEW lp_rel.supplier AS SELECT DISTINCT ON (supplier_key) supplier_key, key_basis, nif, nif_kind, names, sources,
                   n_awards FROM (SELECT *, 0 AS ord FROM {AN}.supplier UNION ALL SELECT *, 1 FROM {R}.supplier {sup_nat}) u ORDER BY supplier_key, ord""")
    body_nat = f"UNION ALL SELECT *, 2 FROM {NAT}.contracting_body" if has_nat else ""
    cols = [r[0] for r in pg.execute(f"SELECT column_name FROM information_schema.columns WHERE table_schema = '{AN}' AND table_name = 'contracting_body' ORDER BY ordinal_position").fetchall()]
    pg.execute(f"""CREATE OR REPLACE VIEW lp_rel.contracting_body AS SELECT DISTINCT ON (body_key) {", ".join(cols)} FROM
                   (SELECT *, 0 AS ord FROM {AN}.contracting_body UNION ALL SELECT *, 1 FROM {R}.contracting_body {body_nat}) u ORDER BY body_key, ord""")
    asr_nat = f"UNION ALL SELECT award_id, position, name_raw FROM {NAT_M}.award_suppliers" if has_nat else ""
    pg.execute(f"""CREATE OR REPLACE VIEW lp_rel.award_suppliers_raw AS SELECT DISTINCT ON (award_id, position) award_id, position, name_raw FROM
                   (SELECT award_id, position, name_raw FROM lp_mirror_v3.award_suppliers UNION ALL SELECT award_id, position, name_raw FROM {M}.award_suppliers
                    {asr_nat}) u ORDER BY award_id, position""")
    print("lp_rel actualizado:", AN, R, NAT if has_nat else "(sin nacional)")
