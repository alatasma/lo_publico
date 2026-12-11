"""Utilidades comunes para la base PostgreSQL LOCAL de LO PÚBLICO (ADR-010).

Conexión exclusivamente por socket Unix dentro de data/pg/run (sin TCP, autenticación peer, sin contraseñas).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
SOCK = ROOT / "data" / "pg" / "run"
DBNAME = os.environ.get("LOPUBLICO_PGDATABASE", "lopublico_v3")   # BD con locale builtin C.UTF-8 (mayúsculas Unicode)
VER = os.environ.get("LOPUBLICO_DERIVED_VERSION", "v3")
DERIVED = ROOT / "data" / "derived" / VER
P = DERIVED / "processed" / "andalucia"
S = DERIVED / "staging"
MIRROR = f"lp_mirror_{VER}"          # copia 1:1 de la versión Parquet (para auditoría y comparación)

# Tablas de la versión derivada: nombre -> patrón Parquet
SOURCES = {t: f"{P}/{t}/*.parquet" for t in
           ["processes", "awards", "award_suppliers", "contracts", "lots", "contract_events", "documents",
            "organizations", "suppliers", "entity_identifiers", "entry_versions", "ted_notices"]}
SOURCES.update({
    "idx": f"{S}/codice/*/*/*/index-*.parquet",
    "stg": f"{S}/codice/*/*/*/{'records' if VER not in ('v1', 'v2', 'v3') else 'andalucia'}-*.parquet",
    "jm": f"{S}/junta_menores/*/*/rows.parquet",
    "ted_stg": f"{S}/ted/notices.parquet",
})
SOURCES["codelists"] = f"{DERIVED}/processed/codelists.parquet"
if (P / "validation_errors").exists():
    SOURCES["validation_errors"] = f"{P}/validation_errors/*.parquet"


def connect(autocommit: bool = False) -> psycopg.Connection:
    # Production/local default remains the Unix socket. Explicit host/user/password
    # overrides allow isolated CI jobs to exercise the exact PostgreSQL SQL harness.
    host = os.environ.get("LOPUBLICO_PGHOST")
    kwargs = {}
    if host:
        kwargs["host"] = host
        if os.environ.get("LOPUBLICO_PGUSER"):
            kwargs["user"] = os.environ["LOPUBLICO_PGUSER"]
        if os.environ.get("LOPUBLICO_PGPASSWORD"):
            kwargs["password"] = os.environ["LOPUBLICO_PGPASSWORD"]
    else:
        host = str(SOCK)
        if not SOCK.exists():
            raise SystemExit(f"no existe el socket local {SOCK}: ejecutar scripts/pg.sh start")
        kwargs["host"] = host
    return psycopg.connect(**kwargs, dbname=DBNAME, autocommit=autocommit, application_name="lopublico")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def code_fingerprint() -> dict:
    """sha256 de cada fichero de código relevante (sustituye al commit mientras el repositorio no tenga historia)."""
    files = sorted([*ROOT.glob("connectors/connector-es-andalucia/connector_es_andalucia/*.py"), *ROOT.glob("pg/*.py"),
                    *ROOT.glob("pg/sql/*.sql"), *ROOT.glob("audit/*.py"), *ROOT.glob("scripts/*.sh")])
    per = {str(f.relative_to(ROOT)): sha256_file(f) for f in files}
    agg = hashlib.sha256(json.dumps(per, sort_keys=True).encode()).hexdigest()
    return {"sha256": agg, "files": per}
