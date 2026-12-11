"""Configuración. Conexión SOLO por socket Unix local con el rol de solo lectura lopublico_app (sin contraseña: peer + mapa)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PG_SOCKET_DIR = os.environ.get("LOPUBLICO_PG_SOCKET", str(ROOT / "data" / "pg" / "run"))
PG_DB = os.environ.get("LOPUBLICO_PG_DB", "lopublico_v3")
PG_USER = "lopublico_app"           # fijo: la aplicación nunca usa el usuario administrador
POLICY_FILE = ROOT / "config" / "publication-policy.yaml"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
MAX_PAGE_SIZE = 100
MAX_OFFSET = 10_000                 # protección frente a paginación profunda costosa: usar filtros
EXPORT_MAX_ROWS = 1_000             # descargas masivas deshabilitadas (publication-policy)
EXTERNAL_PUBLICATION = os.environ.get("LOPUBLICO_EXTERNAL_PUBLICATION", "0") == "1"   # debe seguir en 0 hasta autorización
