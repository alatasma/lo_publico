"""Spanish entity identifiers: normalisation and check-digit validation.

We validate format + control character only. A valid NIF does not prove the
identity of a company (it may be mistyped into another valid NIF); entity
resolution confidence is documented in docs/architecture-decisions.md (ADR-006).
"""
from __future__ import annotations

import re

_DNI_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
_CIF_CONTROL_LETTERS = "JABCDEFGHI"
_CIF_RE = re.compile(r"^[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]$")
_DNI_RE = re.compile(r"^\d{8}[A-Z]$")
_NIE_RE = re.compile(r"^[XYZ]\d{7}[A-Z]$")
_KLM_RE = re.compile(r"^[KLM]\d{7}[A-Z]$")
_DIR3_RE = re.compile(r"^[A-Z]{1,2}\d{7,8}$|^[A-Z]\d{8}$|^[A-Z]{2}\d{7}$")


def normalize_nif(value: str | None) -> str | None:
    """Upper-case, strip spaces/dots/dashes and a leading 'ES' VAT prefix."""
    if not value:
        return None
    v = re.sub(r"[\s.\-_/]", "", value.upper())
    if v.startswith("ES") and len(v) == 11:
        v = v[2:]
    return v or None


def _cif_ok(v: str) -> bool:
    digits = v[1:8]
    even = sum(int(d) for d in digits[1::2])
    odd = 0
    for d in digits[0::2]:
        x = int(d) * 2
        odd += x // 10 + x % 10
    c = (10 - (even + odd) % 10) % 10
    ctrl = v[8]
    letter_first = v[0] in "KPQRSNW"
    digit_first = v[0] in "ABEH"
    if ctrl.isdigit():
        return not letter_first and int(ctrl) == c
    return not digit_first and ctrl == _CIF_CONTROL_LETTERS[c]


def classify_nif(value: str | None) -> tuple[str | None, str]:
    """Return (normalized_value, kind) where kind is one of
    cif_valid, dni_valid, nie_valid, klm_valid, cif_bad_check, dni_bad_check,
    nie_bad_check, masked_by_source, foreign_or_other, empty.

    DNI/NIE identify natural persons (personal data, see docs).
    """
    v = normalize_nif(value)
    if not v:
        return None, "empty"
    if "*" in v:
        return v, "masked_by_source"   # e.g. ***1234** : DNI already masked by the publisher
    if _CIF_RE.match(v):
        return v, "cif_valid" if _cif_ok(v) else "cif_bad_check"
    if _DNI_RE.match(v):
        return v, "dni_valid" if _DNI_LETTERS[int(v[:8]) % 23] == v[8] else "dni_bad_check"
    if _NIE_RE.match(v):
        n = int("XYZ".index(v[0]).__str__() + v[1:8])
        return v, "nie_valid" if _DNI_LETTERS[n % 23] == v[8] else "nie_bad_check"
    if _KLM_RE.match(v):
        return v, "klm_valid"
    return v, "foreign_or_other"


def is_natural_person_kind(kind: str) -> bool:
    return kind.startswith(("dni", "nie", "klm", "masked"))


def split_nifs(value: str | None) -> list[str]:
    """Some sources pack several NIFs in one field separated by ';' (and leave a
    trailing ';'). Returns the non-empty tokens, original order, stripped."""
    if not value:
        return []
    return [t.strip() for t in value.split(";") if t.strip()]


def looks_like_dir3(value: str | None) -> bool:
    return bool(value and _DIR3_RE.match(value.strip().upper()))


def _pseudonym_key() -> bytes:
    """Local secret for keyed pseudonyms (HMAC-SHA256). A plain hash of a DNI is
    reversible by brute force (10^8 space), a keyed one is not without the key.
    Key: env LOPUBLICO_PSEUDONYM_KEY or data/metadata/.pseudonym_key (created on
    first use, never committed). Losing the key only breaks linkage with
    previously produced pseudonyms."""
    import os
    import secrets

    from .paths import METADATA

    env = os.environ.get("LOPUBLICO_PSEUDONYM_KEY")
    if env:
        return env.encode()
    path = METADATA / ".pseudonym_key"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32))
        path.chmod(0o600)
    return path.read_text().strip().encode()


def pseudonym(value: str) -> str:
    import hashlib
    import hmac

    return hmac.new(_pseudonym_key(), value.encode(), hashlib.sha256).hexdigest()[:20]


def scrub_party_ids(ids: list[dict]) -> list[dict]:
    """Replace natural-person identifiers by a keyed pseudonym; keep the kind. Any DNI/NIE embedded in
    an otherwise non-personal identifier string (e.g. 'F)12345678Z') is masked."""
    out = []
    for i in ids or []:
        if i.get("pseudonym"):
            out.append(i)
            continue
        toks = split_nifs(i.get("id"))
        if (i.get("scheme") or "NIF").upper() in ("NIF", "UNKNOWN", "OTROS") and toks:
            n, k = classify_nif(toks[0])
            if is_natural_person_kind(k):
                out.append({"scheme": i.get("scheme"), "id": None, "kind": k, "pseudonym": pseudonym(n or toks[0])})
                continue
        out.append({**i, "id": sanitize_text(i.get("id"))} if i.get("id") else i)
    return out


# --------------------------------------------------------------------------- free-text sanitisation
_DNI_ANY = re.compile(r"(?<![A-Za-z0-9])(\d{8}|[XYZxyz]\d{7})[\s\-]?([A-Za-z])(?![A-Za-z0-9])")
MASK = "[DNI/NIE]"


def _valid_dni_nie(num: str, letter: str) -> bool:
    num = num.upper()
    n = int(str("XYZ".index(num[0])) + num[1:]) if num[0] in "XYZ" else int(num)
    return _DNI_LETTERS[n % 23] == letter.upper()


def sanitize_text(s: str | None) -> str | None:
    """Mask every DNI/NIE (valid control letter) inside free text. Used for titles, names, file names..."""
    if not s:
        return s
    return _DNI_ANY.sub(lambda m: MASK if _valid_dni_nie(m.group(1), m.group(2)) else m.group(0), s)


def sanitize_code(s: str | None) -> str | None:
    """Structured codes (expediente, contract number...): mask only when the WHOLE value is a DNI/NIE.
    A DNI-like token embedded in a longer code (e.g. '2021/ETSAE0226/0001234X') is kept: by context it is
    a sequence number, and masking it would break joins. Residuals are measured by audit/privacy_scan.py."""
    if not s:
        return s
    m = _DNI_ANY.fullmatch(s.strip().upper())
    return MASK if m and _valid_dni_nie(m.group(1), m.group(2)) else s


CODE_KEYS = {"entry_id", "folder_id", "contract_id", "id", "lot_id", "uuid", "link", "uri", "uris", "profile_uri",
             "website", "hash", "updated", "deleted_when", "award_date", "contract_issue_date", "start_date",
             "issue_dates", "planned_start", "planned_end", "tender_deadline_date", "tender_deadline_time",
             # TED field names
             "publication-number", "notice-identifier", "procedure-identifier", "internal-identifier-proc",
             "contract-identifier", "identifier-lot", "change-notice-version-identifier",
             "modification-previous-notice-identifier", "publication-date", "dispatch-date"}
PERSON_ID_KEYS = {"winner-identifier", "organisation-identifier-buyer"}


def scrub_record(obj, key: str | None = None):
    """Recursively sanitise a parsed record: party ids -> pseudonyms, code fields -> sanitize_code,
    any other string -> sanitize_text."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k == "ids" and isinstance(v, list):
                out[k] = scrub_party_ids(v)
            else:
                out[k] = scrub_record(v, k)
        return out
    if isinstance(obj, list):
        return [scrub_record(v, key) for v in obj]
    if isinstance(obj, str):
        if key in PERSON_ID_KEYS:
            n, k = classify_nif(obj)
            return f"[PERSONA_FISICA:{pseudonym(n or obj)}]" if is_natural_person_kind(k) else sanitize_text(obj)
        return sanitize_code(obj) if key in CODE_KEYS else sanitize_text(obj)
    return obj
