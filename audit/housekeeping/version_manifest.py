"""HK-01/02: manifiesto de una versión de datos derivados (antes de retirarla o al publicarla).

Uso: python version_manifest.py <v1|v2|v3> <salida.json>
Registra por fichero: ruta relativa, bytes, sha256, filas y huella del esquema (Parquet). No copia contenido.
"""
import hashlib, json, sys, time
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
v, out = sys.argv[1], Path(sys.argv[2])
dirs = [ROOT / "data/staging", ROOT / "data/processed"] if v == "v1" else [ROOT / f"data/derived/{v}"]
files, tot_b, tables = [], 0, {}
for d in dirs:
    for f in sorted(p for p in d.rglob("*") if p.is_file()):
        h = hashlib.sha256()
        with open(f, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        e = {"path": str(f.relative_to(ROOT)), "bytes": f.stat().st_size, "sha256": h.hexdigest()}
        if f.suffix == ".parquet":
            md = pq.ParquetFile(f).metadata
            e["rows"] = md.num_rows
            e["schema_sha12"] = hashlib.sha256(str(md.schema.to_arrow_schema()).encode()).hexdigest()[:12]
            parts = f.relative_to(d).parts
            t = "/".join(parts[:3]) if "processed" in parts else "/".join(parts[:3])
            tables[t] = tables.get(t, 0) + md.num_rows
        files.append(e); tot_b += e["bytes"]
out.parent.mkdir(parents=True, exist_ok=True)
json.dump({"version": v, "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "dirs": [str(d.relative_to(ROOT)) for d in dirs],
           "n_files": len(files), "bytes": tot_b, "rows_by_prefix": tables, "files": files}, open(out, "w"), indent=1)
print(v, len(files), "files", round(tot_b / 1e9, 2), "GB")
