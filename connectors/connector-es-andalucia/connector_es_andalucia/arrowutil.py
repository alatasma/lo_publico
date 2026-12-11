"""Build Arrow tables whose all-null columns still get a concrete type.

Without this, a Parquet part where e.g. `raw_line` is always null is written
with type `null` and multi-file readers fail (observed with DuckDB 2.0).
"""
from __future__ import annotations

import re
from typing import Any

import pyarrow as pa

_FLOAT = re.compile(r"(^budget_|^awarded_|^estimated_value$|^importe_|^valor_estimado$|^total_value$|_meur$)")
_INT = re.compile(r"(^n_|_quantity$|^position$|^record_number$|^prov_position$|^page$)")
_DATE = re.compile(r"(_date$|^fecha_)")
_BOOL = re.compile(r"(^and_|^is_|^malformed$|natural_person|^sme_awarded$|^skipped$)")
_LIST = re.compile(r"(^cpv_all$|_ids$|^names$|^sources$|^parents$|^cpv$|^place_of_performance$|^buyer_nuts$|"
                   r"^contract_nature$|^winner_names$|^activity_codes$|^issue_dates$|^uris$)")


def hint(name: str) -> pa.DataType:
    if _LIST.search(name):
        return pa.list_(pa.string())
    if _BOOL.search(name):
        return pa.bool_()
    if _DATE.search(name):
        return pa.date32()
    if _INT.search(name):
        return pa.int64()
    if _FLOAT.search(name):
        return pa.float64()
    return pa.string()


def table(rows: list[dict[str, Any]]) -> pa.Table:
    t = pa.Table.from_pylist(rows)
    for i, f in enumerate(t.schema):
        if pa.types.is_null(f.type):
            t = t.set_column(i, pa.field(f.name, hint(f.name)), t.column(i).cast(hint(f.name)))
        elif pa.types.is_list(f.type) and pa.types.is_null(f.type.value_type):
            t = t.set_column(i, pa.field(f.name, pa.list_(pa.string())), t.column(i).cast(pa.list_(pa.string())))
    return t
