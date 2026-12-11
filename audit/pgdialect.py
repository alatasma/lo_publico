"""Traducción del SQL de auditoría (dialecto DuckDB) a PostgreSQL, para repetir la auditoría sobre la base local.

Orden: 1) si hay una traducción manual revisada en PG_OVERRIDES[cid], se usa esa; 2) si no, se traduce con sqlglot
(DuckDB → Postgres) tras expandir GROUP BY ALL a posiciones. Las consultas traducidas se guardan junto a cada resultado
(results.json: sql y sql_pg) para que la equivalencia pueda revisarse a mano.
"""
from __future__ import annotations

import re

import sqlglot
from sqlglot import exp


def _expand_group_by_all(tree: exp.Expression) -> exp.Expression:
    for sel in tree.find_all(exp.Select):
        g = sel.args.get("group")
        if g is not None and g.args.get("all"):
            pos = [i + 1 for i, e in enumerate(sel.expressions) if not list(e.find_all(exp.AggFunc))]
            sel.set("group", exp.Group(expressions=[exp.Literal.number(p) for p in pos]))
    return tree


def _round_numeric(tree: exp.Expression) -> exp.Expression:
    # DuckDB admite round(double, n); PostgreSQL solo round(numeric, n): se convierte el argumento a numeric
    for r in list(tree.find_all(exp.Round)):
        if r.args.get("decimals") is not None:
            r.set("this", exp.Cast(this=r.this, to=exp.DataType.build("numeric")))
    return tree


def _lists(tree: exp.Expression) -> exp.Expression:
    # list_contains(l, v) -> v = ANY(l);  len(l) de lista -> cardinality(l);  try_cast -> funciones seguras lp_audit.*
    for n in list(tree.find_all(exp.Anonymous)):
        if n.name.lower() == "list_contains":
            lst, val = n.expressions
            n.replace(exp.EQ(this=val.copy(), expression=exp.Any(this=exp.Paren(this=lst.copy()))))
    for n in list(tree.find_all(exp.Year)):
        n.replace(exp.Cast(this=exp.Extract(this=exp.var("year"), expression=n.this.copy()), to=exp.DataType.build("int")))
    for n in list(tree.find_all(exp.ArrayContains)):
        n.replace(exp.EQ(this=n.expression.copy(), expression=exp.Any(this=exp.Paren(this=n.this.copy()))))
    for n in list(tree.find_all(exp.ArraySize)):
        n.replace(exp.Anonymous(this="cardinality", expressions=[n.this.copy()]))
    for n in list(tree.find_all(exp.TryCast)):
        t = n.to.sql(dialect="postgres").lower()
        fn = {"date": "try_date", "int": "try_int", "integer": "try_int", "bigint": "try_int", "double precision": "try_double"}[t]
        n.replace(exp.Anonymous(this=f"lp_audit.{fn}", expressions=[n.this.copy()]))
    return tree


def to_pg(sql: str) -> str:
    # len(lista) de DuckDB -> cardinality(); length(texto) se mantiene. Lecturas directas de Parquet -> tabla del espejo.
    sql = re.sub(r"(?<![A-Za-z_])len\(", "cardinality(", sql)
    sql = re.sub(r"read_parquet\('[^']*/processed/codelists\.parquet'\)", "codelists", sql)
    trees = sqlglot.parse(sql, read="duckdb")
    return ";\n".join(_lists(_round_numeric(_expand_group_by_all(t))).sql(dialect="postgres") for t in trees if t is not None)
