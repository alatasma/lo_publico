"""LO PÚBLICO — conector genérico de fuentes autonómicas de contratación (datos tabulares).
Cada fuente se describe en connectors/connector-es-ccaa/sources/<CODE>_<nombre>.yaml (descarga, licencia, mapeo de columnas).
Reutiliza la procedencia, la seudonimización y el saneado del conector andaluz (mismos ficheros de metadatos y misma clave)."""
import sys as _sys
from pathlib import Path as _P

_sys.path.insert(0, str(_P(__file__).resolve().parents[2] / "connector-es-andalucia"))
