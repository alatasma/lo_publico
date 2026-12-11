"""Acceso a datos: pool de conexiones de solo lectura, consultas SIEMPRE parametrizadas."""
from contextlib import contextmanager

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config

_pool: ConnectionPool | None = None


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=f"host='{config.PG_SOCKET_DIR}' dbname={config.PG_DB} user={config.PG_USER} application_name=lopublico_api",
            min_size=1, max_size=8, kwargs={"row_factory": dict_row, "autocommit": True}, open=True)
    return _pool


def fetch_all(sql: str, params: dict | tuple | None = None) -> list[dict]:
    with pool().connection() as c:
        return c.execute(sql, params or {}).fetchall()


def fetch_one(sql: str, params: dict | tuple | None = None) -> dict | None:
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def close() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None
