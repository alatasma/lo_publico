"""Comprobación de salud de LO PÚBLICO (para uso manual o programado).

    .venv/bin/python -I scripts/healthcheck.py          # código de salida: 0 ok · 1 avisos · 2 fallos

Comprueba: API y web responden; base de datos en solo lectura; integridad de la ejecución del IRC frente a la metodología y el
código; cadena de huellas de la auditoría; espacio en disco; antigüedad de la última copia; publicación externa desactivada."""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))
from lopublico_api import ops  # noqa: E402


def http(url: str) -> bool:
    try:
        return urllib.request.urlopen(url, timeout=10).status < 400
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    s = ops.status()
    checks = [{"name": "API", "status": "ok" if http("http://127.0.0.1:8765/api/v1/health") else "fallo", "detail": "http://127.0.0.1:8765"},
              {"name": "Web", "status": "ok" if http("http://127.0.0.1:3000/acceso") else "fallo", "detail": "http://127.0.0.1:3000"}] + s["checks"]
    for c in checks:
        print(f"[{c['status'].upper():5}] {c['name']}: {c['detail']}")
    worst = "fallo" if any(c["status"] == "fallo" for c in checks) else ("aviso" if any(c["status"] == "aviso" for c in checks) else "ok")
    print(f"Resultado: {worst}")
    return {"ok": 0, "aviso": 1, "fallo": 2}[worst]


if __name__ == "__main__":
    raise SystemExit(main())
