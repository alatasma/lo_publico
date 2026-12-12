"""R011 v2 en la API (diagnóstico fuera del IRC compuesto).

- Unitarias: explicación de estados y motivos, proyección por la política, proveedores sin claves internas, antecedentes no
  publicables ocultos, estado verificado nunca ofrecido como resultado disponible (datos simulados, sin base de datos).
- Integración (base local, rol de solo lectura): permisos, 404, respuesta coherente tanto si R011 v2 está publicada como si no,
  y el IRC del expediente no cambia por la existencia de R011 v2."""
import pytest

from lopublico_api import refs, risk
from lopublico_api import risk_r011 as R11
from test_publication_security import assert_clean

RUN = {"id": "20261211T165637Z", "version": "r011-v2-irc-0.4.2", "buyer_rule": "dir3_estricto",
       "fingerprint": "e64ec22b", "computed_at": "2026-12-12T10:00:00+00:00", "attestations": 0}
PROCESS = {"process_id": "p1", "state": "sin_antecedentes_observados",
           "reasons": ["cobertura_comprador:parcial", "cobertura_sectorial:parcial"], "v1_status": "activada",
           "ref_date": "2020-04-01", "window_start": "2017-04-01", "buyer_basis": "nif_y_dir3_acreditado",
           "buyer_coverage": "parcial", "buyer_coverage_reasons": ["sin_atestacion_de_publicacion_completa",
                                                                   "ingesta_incompleta:placsp_menores:[2017]"],
           "sector_coverage": "parcial", "sector_coverage_reasons": ["sin_atestacion_nacional",
                                                                     "hueco:ar_contratos:sin_historial_sectorial_utilizable:[2017, 2018]"],
           "n_suppliers": 3, "n_identified": 2}
SUPPLIERS = [
    {"process_id": "p1", "ord": 1, "supplier_key": "sup:nif:B00000000", "identified": True, "is_ute": False,
     "state": "sin_antecedentes_observados", "reasons": ["cobertura_comprador:parcial", "cobertura_sectorial:parcial"],
     "prior_total": 0, "prior_cpv_known": 0, "prior_same_body": 0, "prior_same_buyer": 0, "prior_same_cpv": 0,
     "antecedents_total": 0, "antecedents": []},
    {"process_id": "p1", "ord": 2, "supplier_key": "sup:nif:A11111111", "identified": True, "is_ute": False,
     "state": "con_antecedentes", "reasons": ["antecedente_mismo_comprador"],
     "prior_total": 4, "prior_cpv_known": 4, "prior_same_body": 1, "prior_same_buyer": 3, "prior_same_cpv": 0,
     "antecedents_total": 3, "antecedents": [
         {"process_id": "pub:1", "ref_date": "2019-05-02", "source_id": "ar_contratos", "same_buyer": True, "same_cpv": False},
         {"process_id": "placsp_licitaciones:x", "ref_date": "2018-01-02", "source_id": "placsp_licitaciones",
          "same_buyer": True, "same_cpv": False}]},
    {"process_id": "p1", "ord": 3, "supplier_key": "sup:name:placsp:abc", "identified": False, "is_ute": False,
     "state": "datos_insuficientes", "reasons": ["proveedor_no_identificado"], "prior_total": None, "prior_cpv_known": None,
     "prior_same_body": None, "prior_same_buyer": None, "prior_same_cpv": None, "antecedents_total": None, "antecedents": None},
]


@pytest.fixture
def fake_db(monkeypatch):
    """Vistas públicas simuladas: solo 'sup:nif:A11111111' es un proveedor publicado y solo 'pub:1' un proceso publicable."""
    def one(sql, params=None):
        if "mv_risk_r011_v2_run" in sql:
            return dict(RUN)
        if "FROM mv_risk_r011_v2 " in sql:
            return dict(PROCESS) if params["id"] == "p1" else None
        raise AssertionError(sql)

    def all_(sql, params=None):
        if "mv_risk_r011_v2_supplier" in sql:
            return [dict(s) for s in SUPPLIERS]
        if "FROM mv_supplier s" in sql:
            return [{"id": "sup:nif:A11111111", "name": "Empresa Publicada SA"}] if "sup:nif:A11111111" in params["k"] else []
        if "FROM mv_process" in sql:
            return [{"id": "pub:1"}] if "pub:1" in params["ids"] else []
        raise AssertionError(sql)

    monkeypatch.setattr(risk, "feature_status", lambda: "VISTA_PREVIA_INTERNA")
    monkeypatch.setattr(R11, "published", lambda: True)
    monkeypatch.setattr(R11, "fetch_one", one)
    monkeypatch.setattr(R11, "fetch_all", all_)


# --- unitarias -------------------------------------------------------------------------------------------------------------

def test_reason_codes_are_explained_in_plain_language():
    assert R11.explain_reason("comprador_observado_desde:2019-03-01")["label"].startswith("El comprador solo aparece en las fuentes desde el 01/03/2019")
    assert "2016, 2017" in R11.explain_reason("ingesta_incompleta:placsp_menores:[2016, 2017]")["label"]
    assert "fuente troncal" in R11.explain_reason("ingesta_incompleta:placsp_licitaciones")["label"]
    assert "sin historial sectorial utilizable en 2017" in R11.explain_reason("hueco:x:sin_historial_sectorial_utilizable:[2017]")["label"]
    assert R11.explain_reason("cobertura_comprador:desconocida")["label"] == "Cobertura del comprador: desconocida."
    assert R11.explain_reason("proveedor_no_identificado") == {"code": "proveedor_no_identificado",
                                                               "label": "El proveedor no está identificado por un CIF válido."}
    for code in R11.REASONS:      # todo código conocido tiene texto propio
        assert R11.explain_reason(code)["label"] == R11.REASONS[code]


def test_observed_absence_is_not_real_absence():
    s = R11.state_info("sin_antecedentes_observados")
    assert s["state_label"] == "Sin trayectoria observada en las fuentes disponibles"
    assert "No es una ausencia real de antecedentes" in s["summary"]
    assert "no que el proveedor carezca de antecedentes reales" in R11.INTERPRETATION


def test_four_kinds_are_visually_distinct_and_verified_not_offered():
    kinds = {x["state"]: x["kind"] for x in R11.legend()}
    assert {kinds["con_antecedentes"], kinds["sin_antecedentes_observados"], kinds["no_evaluable_cobertura"],
            kinds["datos_insuficientes"]} == {"antecedentes", "ausencia_observada", "falta_cobertura", "datos_insuficientes"}
    assert R11.VERIFIED not in kinds          # el estado verificado no se presenta como resultado disponible
    assert "no se produce actualmente" in R11.VERIFIED_NOTE


def test_r011_is_candidate_only_and_outside_composite():
    m = risk.methodology()
    assert m["indicators"]["R011"]["candidate_only"] is True
    assert R11.in_composite(m) is False
    fake = {**m, "composite": {**m["composite"], "families": {**m["composite"]["families"], "x": ["R011"]}}}
    assert R11.in_composite(fake) is True     # la comprobación detectaría una inclusión


def test_process_payload_keeps_process_state_and_each_supplier(fake_db):
    r = R11.process_r011("p1")
    assert r["available"] and r["preview"] and r["included_in_composite"] is False and r["candidate_only"] is True
    assert r["process"]["state"] == "sin_antecedentes_observados" and r["process"]["state_kind"] == "ausencia_observada"
    assert r["process"]["window"] == {"start": "2017-04-01", "end": "2020-04-01"}
    assert r["process"]["buyer"]["coverage"]["level"] == "parcial"
    assert any("Falta ingesta" in x["label"] for x in r["process"]["buyer"]["coverage"]["reasons"])
    assert r["run"]["buyer_rule"] == "dir3_estricto"
    states = [s["state"] for s in r["suppliers"]]
    assert states == ["sin_antecedentes_observados", "con_antecedentes", "datos_insuficientes"]
    assert [s["position"] for s in r["suppliers"]] == [1, 2, 3]
    assert_clean(r)


def test_suppliers_never_expose_internal_keys(fake_db):
    r = R11.process_r011("p1")
    text = repr(r)
    assert "sup:nif" not in text and "sup:name" not in text and "B00000000" not in text and "A11111111" not in text
    unpublished, published, unidentified = r["suppliers"]
    assert unpublished["published"] is False and unpublished["name"] is None and unpublished["supplier_id"] is None
    assert published["published"] is True and published["name"] == "Empresa Publicada SA"
    assert published["supplier_id"] == refs.to_ref("sup:nif:A11111111")
    assert unidentified["identified"] is False and unidentified["history"] is None


def test_unpublished_antecedents_are_counted_but_not_linked(fake_db):
    s = R11.process_r011("p1")["suppliers"][1]
    assert s["antecedents_total"] == 3 and s["antecedents_shown"] == 2
    pub, hidden = s["antecedents"]
    assert pub["published"] and pub["process_id"] == "pub:1" and pub["source_label"]
    assert hidden == {"ref_date": "2018-01-02", "same_buyer": True, "same_cpv": False, "published": False,
                      "process_id": None, "source_label": None}
    assert s["history"]["prior_same_buyer"] == 3


def test_not_published_yet_is_explained(monkeypatch):
    monkeypatch.setattr(risk, "feature_status", lambda: "VISTA_PREVIA_INTERNA")
    monkeypatch.setattr(R11, "published", lambda: False)
    r = R11.process_r011("p1")
    assert r["available"] is False and "publish.py" in r["message"] and "process" not in r


def test_pending_feature_returns_no_results(monkeypatch):
    monkeypatch.setattr(risk, "feature_status", lambda: "PENDIENTE")
    r = R11.process_r011("p1")
    assert r["available"] is False and "process" not in r and "suppliers" not in r and r["disclaimer"]


def test_process_missing_from_run(fake_db):
    r = R11.process_r011("otro")
    assert r["available"] is False and "no figura" in r["message"]


# --- integración (base local, solo lectura) ------------------------------------------------------------------------------

def _pid(client):
    return client.get("/api/v1/processes", params={"page_size": 1}).json()["items"][0]["id"]


def test_endpoint_requires_irc_permission(client, consulta, anon):
    pid = _pid(client)
    assert anon.get(f"/api/v1/processes/{pid}/risk/r011").status_code == 401
    assert consulta.get(f"/api/v1/processes/{pid}/risk/r011").status_code == 403


def test_endpoint_404_for_unknown_process(client):
    assert client.get("/api/v1/processes/no-existe:0/risk/r011").status_code == 404


def test_endpoint_is_consistent_with_publication_state(client):
    pid = _pid(client)
    r = client.get(f"/api/v1/processes/{pid}/risk/r011")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["indicator"] == "R011" and d["included_in_composite"] is False and d["candidate_only"] is True
    assert d["verified_available"] is False
    assert_clean(d)
    if R11.published():
        assert d["available"] is True and d["process"]["state"] in R11.STATES
        assert d["process"]["state"] != R11.VERIFIED
    else:
        assert d["available"] is False and "process" not in d


def test_irc_payload_unaffected_by_r011_v2(client):
    """El IRC del expediente no incluye R011 v2 ni la usa: la respuesta de /risk no contiene sus campos y R011 no puntúa."""
    pid = _pid(client)
    r = client.get(f"/api/v1/processes/{pid}/risk").json()
    assert "r011_v2" not in r and "suppliers" not in r
    if r.get("available"):
        sig = [s for g in ("activated", "not_activated", "not_applicable", "not_evaluable") for s in r[g] if s["indicator"] == "R011"]
        assert all(s["included_in_composite"] is False and s["candidate_only"] is True for s in sig)
