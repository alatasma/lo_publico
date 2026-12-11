"""Motor de publicación. Se aplica en el backend a TODA respuesta:
1) solo se devuelven campos marcados AUTORIZADO en config/publication-policy.yaml para la entidad;
2) solo registros de fuentes AUTORIZADO (además del filtro SQL de las vistas lp_public);
3) todo texto pasa por el detector de DNI/NIE (letra de control) y por un filtro de rutas locales.
Si un campo no está expresamente autorizado, no sale."""
from __future__ import annotations

import hashlib
import re
from functools import lru_cache
from typing import Any

import yaml

from . import config

_DNI = re.compile(r"(?<![A-Za-z0-9])(\d{8}|[XYZxyz]\d{7})[\s\-]?([A-Za-z])(?![A-Za-z0-9])")
_L = "TRWAGMYFPDXBNJZSQVHLCKE"
_LOCAL = re.compile(r"(/Users/|/home/|/private/|/var/folders/|/tmp/|[A-Za-z]:\\\\|data/raw/|\.pseudonym_key)")


def _valid(num: str, letter: str) -> bool:
    num = num.upper()
    n = int(str("XYZ".index(num[0])) + num[1:]) if num[0] in "XYZ" else int(num)
    return _L[n % 23] == letter.upper()


def mask_text(s: str) -> str:
    s = _DNI.sub(lambda m: "[DNI/NIE]" if _valid(m.group(1), m.group(2)) else m.group(0), s)
    return _LOCAL.sub("[ruta interna]", s)


@lru_cache(maxsize=1)
def load() -> dict:
    raw = config.POLICY_FILE.read_bytes()
    pol = yaml.safe_load(raw)
    pol["_sha256"] = hashlib.sha256(raw).hexdigest()
    return pol


def authorized_sources() -> list[str]:
    return sorted(k for k, v in load()["sources"].items() if v["status"] == "AUTORIZADO")


def allowed_fields(entity: str) -> set[str]:
    return set(load()["fields"].get(entity, {}).get("AUTORIZADO", []))


def _clean(v: Any) -> Any:
    if isinstance(v, str):
        return mask_text(v)
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


def project(entity: str, row: dict) -> dict:
    """Devuelve SOLO los campos autorizados de la entidad, saneados. Campo no listado = descartado."""
    allowed = allowed_fields(entity)
    if "source" in row and row["source"] is not None and row["source"] not in authorized_sources():
        raise PermissionError("registro de una fuente no autorizada")
    return {k: _clean(v) for k, v in row.items() if k in allowed}


# Licencia MOSTRABLE: solo un identificador estándar de licencia (p. ej. "CC BY 4.0", "CC BY 3.0 ES"). El campo `license` de
# varias fuentes de la política contiene texto libre truncado con notas internas (docs/stabilization/03-data-attribution.md):
# no se presenta como licencia. En su lugar se remite a las condiciones del publicador y a su ficha. La política no se modifica.
_STD_LICENSE = re.compile(r"^CC BY(-SA)? \d\.\d( ES)?$")
PUBLISHER_TERMS = "Condiciones de reutilización propias del publicador (sin licencia estándar verificada en la política): consulte la ficha de origen"


def license_display(src: str | None) -> str | None:
    """Licencia estándar declarada para la fuente, o None si la política no declara una licencia estándar."""
    lic = ((load()["sources"].get(src or "") or {}).get("license") or "").strip()
    return lic if _STD_LICENSE.match(lic) else None


def license_text(src: str | None) -> str:
    return license_display(src) or PUBLISHER_TERMS


def public_summary() -> dict:
    pol = load()
    return {"version": pol["version"], "sha256": pol["_sha256"], "decided_by": pol.get("decided_by"),
            "sources": [{"id": k, "status": v["status"], "license": license_display(k), "license_standard": license_display(k) is not None,
                         "license_note": None if license_display(k) else PUBLISHER_TERMS,
                         "label": v.get("label"), "landing": v.get("landing"), "attribution": v.get("attribution"),
                         "reason": v.get("reason")} for k, v in sorted(pol["sources"].items())],
            "fields": pol["fields"], "external_publication_enabled": config.EXTERNAL_PUBLICATION}
