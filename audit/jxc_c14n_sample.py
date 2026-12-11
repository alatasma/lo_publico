"""JXC-05: muestra aleatoria (semilla fija) de versiones Junta XML vs agregación comparadas en XML canónico (C14N 2.0),
excluyendo solo diferencias de espacios en blanco entre elementos. Lee RAW en solo lectura."""
import json, random, sys, zipfile
from pathlib import Path
import duckdb
from lxml import etree
ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "data/derived/v3/staging/codice"
ATOM = "{http://www.w3.org/2005/Atom}entry"
con = duckdb.connect()
pairs = con.sql(f"""
  WITH j AS (SELECT entry_id, updated, any_value(raw_path) rp, any_value(member) m, any_value(position) pos
             FROM read_parquet('{S}/junta_licitaciones/*/*/andalucia-*.parquet') GROUP BY 1,2),
       a AS (SELECT entry_id, updated, any_value(raw_path) rp, any_value(member) m, any_value(position) pos
             FROM read_parquet('{S}/placsp_agregacion/*/*/andalucia-*.parquet') GROUP BY 1,2)
  SELECT j.rp, j.m, j.pos, a.rp, a.m, a.pos FROM j JOIN a USING (entry_id, updated)""").fetchall()
random.seed(20261208)
sample = random.sample(pairs, 300)
parser = etree.XMLParser(remove_blank_text=True, resolve_entities=False, no_network=True, huge_tree=True)
def entry(rp, m, pos):
    with zipfile.ZipFile(ROOT / rp) as zf, zf.open(m) as fh:
        for i, (_, el) in enumerate(etree.iterparse(fh, events=("end",), tag=(ATOM, "{http://purl.org/atompub/tombstones/1.0}deleted-entry"), huge_tree=True, resolve_entities=False, no_network=True)):
            if i == pos:
                return etree.fromstring(etree.tostring(el), parser)
            el.clear()
same = diff = 0; examples = []
for jr, jm, jp, ar, am, ap in sample:
    x, y = entry(jr, jm, jp), entry(ar, am, ap)
    cx = etree.tostring(x, method="c14n2", strip_text=True); cy = etree.tostring(y, method="c14n2", strip_text=True)
    if cx == cy: same += 1
    else:
        diff += 1
        if len(examples) < 3: examples.append({"junta": [jr, jm, jp], "agregacion": [ar, am, ap], "len": [len(cx), len(cy)]})
res = {"population_pairs": len(pairs), "sample": len(sample), "seed": 20261208, "identical_c14n": same, "different": diff, "examples": examples}
(ROOT / "audit/out/JXC-05.json").write_text(json.dumps(res, indent=1)); print(res)
