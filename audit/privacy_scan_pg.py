"""PRV-03: búsqueda de DNI/NIE válidos en la base PostgreSQL local (release y extensiones), columna a columna.

Prefiltro en el servidor (expresión regular amplia) y validación de la letra de control en Python con el mismo detector que el
conector. Se informa por columna: filas con DNI/NIE válido y si la columna es de texto libre o de código. No imprime valores.
    .venv/bin/python -I audit/privacy_scan_pg.py  ->  audit/out/PRV-03.json
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pg")); sys.path.insert(0, str(ROOT / "connectors/connector-es-andalucia"))
from common import connect  # noqa: E402
from connector_es_andalucia.identifiers import _DNI_ANY, _valid_dni_nie  # noqa: E402

L = "TRWAGMYFPDXBNJZSQVHLCKE"; t = f"a 12345678{L[12345678 % 23]} b"
assert any(_valid_dni_nie(m.group(1), m.group(2)) for m in _DNI_ANY.finditer(t)), "detector roto"
PRE = r"[0-9]{7}[0-9]?[ -]?[A-Za-z]"
res = {}
with connect() as pg:
    cols = pg.execute("""SELECT table_schema, table_name, column_name, data_type FROM information_schema.columns
        WHERE (table_schema LIKE 'lp_r20%%' OR table_schema LIKE 'lp_ext_%%' OR table_schema = 'lp_restricted')
          AND data_type IN ('text','ARRAY','character varying') ORDER BY 1,2,3""").fetchall()
    for s, tb, c, ty in cols:
        expr = f'array_to_string("{c}", \' | \')' if ty == "ARRAY" else f'"{c}"'
        n = 0
        with pg.cursor(name="scan") as cur:
            cur.itersize = 50000
            cur.execute(f'SELECT {expr} FROM {s}."{tb}" WHERE {expr} ~ %s', (PRE,))
            for (v,) in cur:
                if v and any(_valid_dni_nie(m.group(1), m.group(2)) for m in _DNI_ANY.finditer(v)):
                    n += 1
        if n:
            res[f"{s}.{tb}.{c}"] = n
        print(f"{s}.{tb}.{c}", n, flush=True) if n else None
json.dump({"columns_scanned": len(cols), "columns_with_hits": res}, open(ROOT / "audit/out/PRV-03.json", "w"), indent=1)
print("columnas:", len(cols), "con coincidencias:", len(res))
