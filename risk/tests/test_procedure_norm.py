"""v0.3: normalización de literales de procedimiento autonómicos a CODICE (función de 10_inputs_from_release.sql)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pg"))
from common import connect  # noqa: E402

CASES = [
    ("1", False, "1"), ("6", False, "6"), ("1", True, "1"),
    ("Abierto", False, "1"), ("Obert", False, "1"), ("ABIERTO SIMPLIFICADO", False, "9"), ("Obert simplificat abreujat", False, "9"),
    ("Abierto supersimplificado", False, "9"), ("Restringit", False, "2"), ("Negociat sense publicitat", False, "3"),
    ("Negociado/Negociado sin publicidad", True, "3"), ("Negociado sin convocatoria de licitación", False, "3"),
    ("Negociación con publicidad", False, "4"), ("Diàleg competitiu", False, "5"), ("Contracte menor", False, "6"),
    ("Contrato basado A.M", False, "7"), ("Derivado de acuerdo marco", False, "7"), ("Concurs de projectes", False, "8"),
    ("Asociación para la innovación", False, "10"), ("Específic de sistema dinàmic d'adquisició", False, "12"),
    ("Licitació amb negociació", False, "13"), ("Normas internas", False, "100"),
    # el literal prevalece sobre la marca del conjunto de menores
    ("Abierto", True, "1"), ("Adjudicacions directes no menors", True, None),
    # sin equivalente: la marca decide; sin marca -> sin código (no evaluable)
    ("DIRECTO", True, "6"), (None, True, "6"), ("DIRECTO", False, None), ("Negociado", False, None),
    ("Otros", False, None), ("Emergencia", False, None), (None, False, None),
]


@pytest.fixture(scope="module")
def pg():
    s = (ROOT / "risk/sql/10_inputs_from_release.sql").read_text()
    fn = s[s.index("CREATE FUNCTION"):s.index("$f$;") + 4].replace("{S}.proc_norm", "pg_temp.proc_norm")
    with connect() as c:
        c.execute(fn)
        yield c
        c.rollback()


@pytest.mark.parametrize("raw,flag,expected", CASES)
def test_proc_norm(pg, raw, flag, expected):
    assert pg.execute("SELECT pg_temp.proc_norm(%s, %s)", (raw, flag)).fetchone()[0] == expected
