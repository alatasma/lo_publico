"""HK-03: inventario y clasificación de los ficheros temporales de descubrimiento (fase 1).

Uso: python scratch_inventory.py <dir_scratch> <salida.csv>
Para cada fichero: tamaño, sha256, y si es reproducible:
  raw_identical      = mismo sha256 que un fichero RAW registrado en downloads.jsonl
  raw_zip_member     = mismo nombre base + tamaño + CRC32 que un miembro de un ZIP RAW
  public_download    = descarga de una URL pública (discovery) sin copia en RAW
  own_script         = script propio de exploración
Señales de riesgo: contiene DNI/NIE válido, posibles credenciales (password/token/secret/apikey), clave privada.
No modifica ni borra nada. La salida no incluye contenido, solo rutas relativas y metadatos.
"""
import csv, hashlib, json, re, sys, zipfile, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "connectors/connector-es-andalucia"))
from connector_es_andalucia.identifiers import _DNI_ANY, _valid_dni_nie  # noqa

scr, out = Path(sys.argv[1]), Path(sys.argv[2])
raw_sha = set()
for line in open(ROOT / "data/metadata/downloads.jsonl"):
    d = json.loads(line)
    if d.get("sha256"):
        raw_sha.add(d["sha256"])
members = {}
for z in (ROOT / "data/raw").rglob("*.zip"):
    try:
        for i in zipfile.ZipFile(z).infolist():
            members[(Path(i.filename).name, i.file_size, i.CRC)] = str(z.relative_to(ROOT))
    except zipfile.BadZipFile:
        pass
CRED = re.compile(rb"(?i)(password|passwd|secret|api[_-]?key|token|BEGIN [A-Z ]*PRIVATE KEY)\s*[:=\"']")

def dni_count(b: bytes) -> int:
    n = 0
    for m in _DNI_ANY.finditer(b.decode("utf-8", "ignore")):
        if _valid_dni_nie(m.group(1), m.group(2)):
            n += 1
    return n

rows = []
for f in sorted(p for p in scr.rglob("*") if p.is_file()):
    b = f.read_bytes()
    sha = hashlib.sha256(b).hexdigest()
    crc = zlib.crc32(b) & 0xFFFFFFFF
    rel = str(f.relative_to(scr))
    if sha in raw_sha:
        cls, ref = "raw_identical", ""
    elif (f.name, len(b), crc) in members:
        cls, ref = "raw_zip_member", members[(f.name, len(b), crc)]
    elif f.suffix == ".py":
        cls, ref = "own_script", ""
    else:
        cls, ref = "public_download", ""
    inner_dni = 0
    if f.suffix == ".zip":
        try:
            for i in zipfile.ZipFile(f).infolist():
                inner_dni += dni_count(zipfile.ZipFile(f).read(i)[:50_000_000])
        except zipfile.BadZipFile:
            pass
    rows.append(dict(path=rel, top=rel.split("/")[0] if "/" in rel else ".", bytes=len(b), sha256=sha, cls=cls, raw_ref=ref,
                     dni_hits=dni_count(b) + inner_dni, cred_hits=len(CRED.findall(b))))
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
from collections import Counter
agg = Counter(); sz = Counter()
for r in rows:
    k = (r["top"] if r["top"] != "." else ".", r["cls"]); agg[k] += 1; sz[k] += r["bytes"]
for k in sorted(agg):
    print(k, agg[k], f"{sz[k]/1e6:.1f} MB")
print("files", len(rows), "MB", round(sum(r["bytes"] for r in rows) / 1e6, 1),
      "dni_files", sum(1 for r in rows if r["dni_hits"]), "cred_files", sum(1 for r in rows if r["cred_hits"]))
