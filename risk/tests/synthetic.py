"""Conjunto de pruebas SINTÉTICO del IRC (situaciones normales, anómalas e incompletas).
Solo se carga en el esquema lp_risk_synth; nunca se mezcla con datos reales ni se publica. Identificadores 'SYN:'.
Cada escenario usa un año propio para que sus grupos de comparación no se contaminen entre sí.
EXPECTED: (process_id, indicador) -> estado esperado."""
from __future__ import annotations

from datetime import date, timedelta

P, A, EXPECTED = [], [], {}
_n = 0


def proc(pid, body, ctype, proc_code, d, minor=False, title="objeto", source="synthetic", basis=None,
         urgency_code="1", cpv_main="45000000"):
    P.append((pid, source, body, ctype, proc_code, minor, d,
              basis or ("adjudicacion" if d else None), title, urgency_code, cpv_main))


def award(pid, supplier, amount=None, ok=True, bids=None, d=None):
    global _n
    _n += 1
    A.append((f"{pid}:a{_n}", pid, supplier, supplier is not None, amount, ok, bids, d))


def exp(pid, ind, status):
    EXPECTED[(pid, ind)] = status


def build():
    P.clear(); A.clear(); EXPECTED.clear()
    # ---------------- R001 (2018): licitador único
    for i, bids in enumerate([1, 3, 3, 3, 2]):
        pid = f"SYN:R001:{i}"; proc(pid, "body:syn:1", "Servicios", "1", date(2018, 3, 1 + i)); award(pid, f"sup:nif:R001{i}", 1000, True, bids)
    exp("SYN:R001:0", "R001", "activada"); exp("SYN:R001:1", "R001", "no_activada")
    proc("SYN:R001:nobids", "body:syn:1", "Servicios", "1", date(2018, 4, 1)); award("SYN:R001:nobids", "sup:nif:R001x", 1000, True, None)
    exp("SYN:R001:nobids", "R001", "no_evaluable")
    proc("SYN:R001:nsp", "body:syn:1", "Servicios", "3", date(2018, 4, 2)); award("SYN:R001:nsp", "sup:nif:R001y", 1000, True, 1)
    exp("SYN:R001:nsp", "R001", "no_aplica")
    proc("SYN:R001:minor", "body:syn:1", "Servicios", "6", date(2018, 4, 3), minor=True); award("SYN:R001:minor", "sup:nif:R001z", 1000, True, 1)
    exp("SYN:R001:minor", "R001", "no_aplica")
    # ---------------- R002 (2021): concentración (20 de 25 al mismo proveedor) / grupo pequeño / grupo disperso
    for i in range(25):
        pid = f"SYN:R002:c{i}"; proc(pid, "body:syn:2", "Servicios", "1", date(2021, 1, 1) + timedelta(days=7 * i))
        award(pid, "sup:nif:DOM" if i < 20 else f"sup:nif:OTH{i}", 1000, True, 3)
    exp("SYN:R002:c0", "R002", "activada"); exp("SYN:R002:c22", "R002", "no_activada")
    for i in range(10):
        pid = f"SYN:R002:s{i}"; proc(pid, "body:syn:2s", "Servicios", "1", date(2021, 2, 1 + i)); award(pid, "sup:nif:SMALL", 1000, True, 3)
    exp("SYN:R002:s0", "R002", "no_evaluable")
    for i in range(25):
        pid = f"SYN:R002:d{i}"; proc(pid, "body:syn:2d", "Servicios", "1", date(2021, 3, 1) + timedelta(days=i)); award(pid, f"sup:nif:DISP{i}", 1000, True, 3)
    exp("SYN:R002:d0", "R002", "no_activada")
    proc("SYN:R002:nosup", "body:syn:2", "Servicios", "1", date(2021, 6, 1)); award("SYN:R002:nosup", None, 1000, True, 3)
    exp("SYN:R002:nosup", "R002", "no_evaluable")
    # ---------------- R003 (2022): repetición (15 adjudicaciones mismo órgano-proveedor) frente a 40 pares dispersos
    for i in range(15):
        pid = f"SYN:R003:r{i}"; proc(pid, "body:syn:3", "Suministros", "1", date(2022, 1, 3) + timedelta(days=20 * i)); award(pid, "sup:nif:REP", 500, True, 2)
    for i in range(40):
        pid = f"SYN:R003:n{i}"; proc(pid, f"body:syn:3n{i}", "Suministros", "1", date(2022, 2, 1) + timedelta(days=i)); award(pid, f"sup:nif:N{i}", 500, True, 2)
    exp("SYN:R003:r14", "R003", "activada"); exp("SYN:R003:r0", "R003", "no_activada"); exp("SYN:R003:n0", "R003", "no_activada")
    # ---------------- R004: umbral del contrato menor por fecha
    cases = [("a", "Servicios", 14500, date(2023, 5, 1), "activada"), ("b", "Servicios", 14999.99, date(2023, 5, 2), "activada"),
             ("c", "Servicios", 15000, date(2023, 5, 3), "no_activada"), ("d", "Servicios", 13000, date(2023, 5, 4), "no_activada"),
             ("e", "Obras", 39000, date(2023, 5, 5), "activada"), ("f", "Servicios", 17500, date(2017, 6, 1), "activada"),
             ("g", "Servicios", 14500, date(2017, 6, 2), "no_activada"), ("h", "Obras", 39000, date(2018, 3, 8), "no_activada"),
             ("i", "Obras", 39000, date(2018, 3, 9), "activada")]
    for k, ct, amt, d, st in cases:
        pid = f"SYN:R004:{k}"; proc(pid, "body:syn:4", ct, "6", d, minor=True); award(pid, f"sup:nif:R004{k}", amt, True, None, d); exp(pid, "R004", st)
    proc("SYN:R004:badamt", "body:syn:4", "Servicios", "6", date(2023, 6, 1), minor=True); award("SYN:R004:badamt", "sup:nif:R004x", 14800, False)
    exp("SYN:R004:badamt", "R004", "no_evaluable")
    proc("SYN:R004:priv", "body:syn:4", "Privado", "6", date(2023, 6, 2), minor=True); award("SYN:R004:priv", "sup:nif:R004y", 14800, True)
    exp("SYN:R004:priv", "R004", "no_evaluable")
    proc("SYN:R004:nodate", "body:syn:4", "Servicios", "6", None, minor=True); award("SYN:R004:nodate", "sup:nif:R004z", 14800, True)
    exp("SYN:R004:nodate", "R004", "no_evaluable")
    proc("SYN:R004:open", "body:syn:4", "Servicios", "1", date(2023, 6, 3)); award("SYN:R004:open", "sup:nif:R004w", 14800, True, 3)
    exp("SYN:R004:open", "R004", "no_aplica")
    # ---------------- R006 (2019): 52 semanas regulares + 12 en una misma semana
    for i in range(52):
        pid = f"SYN:R006:w{i}"; proc(pid, "body:syn:6", "Servicios", "1", date(2019, 1, 7) + timedelta(days=7 * i)); award(pid, f"sup:nif:W{i}", 100, True, 3)
    for i in range(12):
        pid = f"SYN:R006:p{i}"; proc(pid, "body:syn:6", "Servicios", "1", date(2019, 11, 12)); award(pid, f"sup:nif:P{i}", 100, True, 3)
    exp("SYN:R006:p0", "R006", "activada"); exp("SYN:R006:w3", "R006", "no_activada")
    proc("SYN:R006:bad", "body:syn:6", "Servicios", "1", date(5384, 1, 1)); award("SYN:R006:bad", "sup:nif:BAD", 100, True, 3)
    exp("SYN:R006:bad", "R006", "no_evaluable")
    # ---------------- R008 (2016): 11 órganos con 10 procesos; uno usa NSP en 8 de 10
    for b in range(11):
        for i in range(10):
            pid = f"SYN:R008:b{b}:{i}"; nsp = (b == 0 and i < 8) or (b == 1 and i == 0)
            proc(pid, f"body:syn:8:{b}", "Servicios", "3" if nsp else "1", date(2016, 1 + i, 1 + b)); award(pid, f"sup:nif:E{b}{i}", 100, True, 2)
    exp("SYN:R008:b0:0", "R008", "activada"); exp("SYN:R008:b1:0", "R008", "no_activada"); exp("SYN:R008:b0:9", "R008", "no_aplica")
    # ---------------- R009 (2024): 3 menores similares en 20 días al mismo proveedor (suma > 15.000) + uno lejano + uno distinto
    for i, d in enumerate([date(2024, 3, 1), date(2024, 3, 10), date(2024, 3, 20), date(2024, 10, 1)]):
        pid = f"SYN:R009:{i}"; proc(pid, "body:syn:9", "Servicios", "6", d, minor=True, title="Reparación de climatización del edificio A")
        award(pid, "sup:nif:FRAG", 6000, True, None, d)
    proc("SYN:R009:x", "body:syn:9", "Servicios", "6", date(2024, 3, 5), minor=True, title="Catering jornada técnica")
    award("SYN:R009:x", "sup:nif:FRAG", 6000, True, None, date(2024, 3, 5))
    exp("SYN:R009:0", "R009", "activada"); exp("SYN:R009:3", "R009", "no_activada"); exp("SYN:R009:x", "R009", "no_activada")
    proc("SYN:R009:nosup", "body:syn:9", "Servicios", "6", date(2024, 3, 2), minor=True, title="Reparación de climatización del edificio A")
    award("SYN:R009:nosup", None, 6000, True)
    exp("SYN:R009:nosup", "R009", "no_evaluable")
    # ---------------- R010 (2020): proveedor con 11 de 12 adjudicaciones de un órgano; otros proveedores repartidos
    for i in range(12):
        pid = f"SYN:R010:v{i}"; proc(pid, "body:syn:10" if i < 11 else "body:syn:10b", "Servicios", "1", date(2020, 1, 1) + timedelta(days=25 * i))
        award(pid, "sup:nif:DEP", 100, True, 3)
    for s in range(5):
        for i in range(12):
            pid = f"SYN:R010:o{s}:{i}"; proc(pid, f"body:syn:10o{i}", "Servicios", "1", date(2020, 2, 1) + timedelta(days=20 * i + s))
            award(pid, f"sup:nif:SPREAD{s}", 100, True, 3)
    exp("SYN:R010:v0", "R010", "activada"); exp("SYN:R010:o0:0", "R010", "no_activada")
    proc("SYN:R010:few", "body:syn:10", "Servicios", "1", date(2020, 5, 5)); award("SYN:R010:few", "sup:nif:FEW", 100, True, 3)
    exp("SYN:R010:few", "R010", "no_evaluable")
    # ---------------- v0.2: órgano agregado (> 10.000 procesos en el año, 2015) y fecha solo de anuncio (R006)
    for i in range(10001):
        pid = f"SYN:COARSE:{i}"; proc(pid, "body:syn:coarse", "Suministros", "6", date(2015, 1, 1) + timedelta(days=i % 365), minor=True)
        award(pid, "sup:nif:COARSESUP", 100, True)
    for ind in ("R002", "R003", "R006", "R009", "R010"):
        exp("SYN:COARSE:0", ind, "no_evaluable")
    for i in range(15):
        pid = f"SYN:R006:ann{i}"; proc(pid, "body:syn:6a", "Servicios", "1", date(2019, 5, 6), basis="anuncio"); award(pid, f"sup:nif:AN{i}", 100, True, 3)
    exp("SYN:R006:ann0", "R006", "no_evaluable")
    # ---------------- v0.3: procedimiento ausente (R001), fecha de relleno, fechas por lotes (R006), fuente con órgano agregado (R010)
    proc("SYN:R001:noproc", "body:syn:1", "Servicios", None, date(2018, 4, 4)); award("SYN:R001:noproc", "sup:nif:R001np", 1000, True, 1)
    exp("SYN:R001:noproc", "R001", "no_evaluable")
    for i in range(250):   # 250 procesos el 30/12/2016 en una fuente con ~0,8 procesos/día -> fecha de relleno
        pid = f"SYN:PH:{i}"; proc(pid, "body:syn:ph", "Servicios", "1", date(2016, 12, 30), source="syn_ph"); award(pid, f"sup:nif:PH{i}", 100, True, 3)
    for i in range(30):
        pid = f"SYN:PH:ok{i}"; proc(pid, "body:syn:ph", "Servicios", "1", date(2016, 1, 4) + timedelta(days=7 * i), source="syn_ph"); award(pid, f"sup:nif:PHOK{i}", 100, True, 3)
    exp("SYN:PH:0", "R006", "no_evaluable"); exp("SYN:PH:ok3", "R006", "no_activada")
    for d in range(4):     # órgano-año 2017 con el 80 % de sus procesos en 4 días de 10: fechas por lotes
        for i in range(10):
            pid = f"SYN:BATCH:{d}:{i}"; proc(pid, "body:syn:batch", "Servicios", "1", date(2017, 3 + 2 * d, 15)); award(pid, f"sup:nif:BT{d}{i}", 100, True, 3)
    for i in range(10):
        pid = f"SYN:BATCH:s{i}"; proc(pid, "body:syn:batch", "Servicios", "1", date(2017, 1, 9) + timedelta(days=30 * i)); award(pid, f"sup:nif:BTS{i}", 100, True, 3)
    exp("SYN:BATCH:0:0", "R006", "no_evaluable"); exp("SYN:BATCH:s0", "R006", "no_evaluable")
    for i in range(12):    # fuente con un único órgano (ciudad agregada): el proveedor "depende" de él por construcción
        pid = f"SYN:CITY:{i}"; proc(pid, "body:syn:city", "Servicios", "1", date(2022, 1, 3) + timedelta(days=20 * i), source="syn_city"); award(pid, "sup:nif:CITY", 100, True, 3)
    exp("SYN:CITY:0", "R010", "no_evaluable")
    # ---------------- R011 (2024): novedad de proveedor en expedientes de emergencia
    proc("SYN:R011:new", "body:syn:R011:new", "Suministros", "3", date(2024, 1, 15),
         urgency_code="3", cpv_main="33100000")
    award("SYN:R011:new", "sup:nif:R011NEW", 1000, True, 1)
    exp("SYN:R011:new", "R011", "activada")
    proc("SYN:R011:future", "body:syn:R011:future", "Suministros", "1", date(2025, 1, 15),
         urgency_code="1", cpv_main="33100000")
    award("SYN:R011:future", "sup:nif:R011NEW", 1000, True, 2)
    proc("SYN:R011:prior", "body:syn:R011:prior", "Suministros", "1", date(2022, 1, 15),
         urgency_code="1", cpv_main="33100000")
    award("SYN:R011:prior", "sup:nif:R011KNOWN", 1000, True, 2)
    proc("SYN:R011:known", "body:syn:R011:known", "Suministros", "3", date(2024, 1, 15),
         urgency_code="3", cpv_main="33100000")
    award("SYN:R011:known", "sup:nif:R011KNOWN", 1000, True, 1)
    exp("SYN:R011:known", "R011", "no_activada")
    proc("SYN:R011:buyer_prior", "body:syn:R011:buyer", "Servicios", "1", date(2022, 1, 15),
         urgency_code="1", cpv_main="45000000")
    award("SYN:R011:buyer_prior", "sup:nif:R011BUYER", 1000, True, 2)
    proc("SYN:R011:buyer", "body:syn:R011:buyer", "Suministros", "3", date(2024, 1, 15),
         urgency_code="3", cpv_main="33100000")
    award("SYN:R011:buyer", "sup:nif:R011BUYER", 1000, True, 1)
    exp("SYN:R011:buyer", "R011", "no_activada")
    proc("SYN:R011:prior_cpv_unknown", "body:syn:R011:prior_unknown", "Servicios", "1", date(2022, 1, 15),
         urgency_code="1", cpv_main=None)
    award("SYN:R011:prior_cpv_unknown", "sup:nif:R011UNKNOWN", 1000, True, 2)
    proc("SYN:R011:incomplete", "body:syn:R011:incomplete", "Suministros", "3", date(2024, 1, 15),
         urgency_code="3", cpv_main="33100000")
    award("SYN:R011:incomplete", "sup:nif:R011UNKNOWN", 1000, True, 1)
    exp("SYN:R011:incomplete", "R011", "no_evaluable")
    proc("SYN:R011:urgent", "body:syn:R011:urgent", "Suministros", "1", date(2024, 1, 15),
         urgency_code="2", cpv_main="33100000")
    award("SYN:R011:urgent", "sup:nif:R011URGENT", 1000, True, 1)
    exp("SYN:R011:urgent", "R011", "no_aplica")
    proc("SYN:R011:unknown", "body:syn:R011:unknown", "Suministros", "1", date(2024, 1, 15),
         urgency_code=None, cpv_main="33100000")
    award("SYN:R011:unknown", "sup:nif:R011UNKW", 1000, True, 1)
    exp("SYN:R011:unknown", "R011", "no_evaluable")
    proc("SYN:R011:unknown_code", "body:syn:R011:unknown_code", "Suministros", "1", date(2024, 1, 15),
         urgency_code="9", cpv_main="33100000")
    award("SYN:R011:unknown_code", "sup:nif:R011CODE", 1000, True, 1)
    exp("SYN:R011:unknown_code", "R011", "no_evaluable")
    proc("SYN:R011:old", "body:syn:R011:old", "Suministros", "1", date(2014, 1, 15),
         urgency_code="3", cpv_main="33100000")
    award("SYN:R011:old", "sup:nif:R011OLD", 1000, True, 1)
    exp("SYN:R011:old", "R011", "no_evaluable")

    # ---------------- campos de contexto conservados desde la fuente (emergencia y CPV)
    proc("SYN:INPUT:emergency", "body:syn:input", "Suministros", "3", date(2024, 1, 15),
         urgency_code="3", cpv_main="33100000")
    award("SYN:INPUT:emergency", "sup:nif:INPUT", 1000, True, 1)
    # ---------------- índice: proceso sin datos suficientes
    proc("SYN:IDX:empty", None, "Sin dato", None, None, urgency_code=None, cpv_main=None)
    return P, A, EXPECTED


def load_synthetic(pg, schema: str) -> None:
    build()
    pg.execute(f"""CREATE TABLE {schema}.in_proc (process_id text PRIMARY KEY, source_id text, body_key text, contract_type text,
                   procedure_code text, is_minor boolean, ref_date date, ref_date_basis text, title text,
                   urgency_code text, cpv_main text)""")
    pg.execute(f"""CREATE TABLE {schema}.in_award (result_id text PRIMARY KEY, process_id text, supplier_key text, supplier_identified boolean,
                   amount float8, amount_ok boolean, received_tenders int, award_date date)""")
    with pg.cursor() as c:
        c.executemany(f"INSERT INTO {schema}.in_proc VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", P)
        c.executemany(f"INSERT INTO {schema}.in_award VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", A)
