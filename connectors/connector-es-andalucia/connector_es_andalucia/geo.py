"""Geometrías oficiales de las provincias andaluzas (IGN, servicio WFS INSPIRE de unidades administrativas, CC BY 4.0).

    python -m connector_es_andalucia.geo acquire   -> RAW data/raw/otros/geo_ign_provincias/<fecha>/… (GML, con procedencia)
    python -m connector_es_andalucia.geo build     -> app/backend/data/andalucia_provincias.geojson (simplificada, EPSG:4326 lon/lat)
Código de unidad IGN: 34 + CCAA (01 = Andalucía) + provincia INE (2 dígitos) + 00000. Se relaciona con NUTS3 ES61x por código INE.
"""
from __future__ import annotations

import json
import sys
import urllib.parse
import uuid
from pathlib import Path

from lxml import etree

from .acquire import download_one, make_session, read_downloads, utcnow
from .paths import DATA

INE_NUTS = {"04": ("ES611", "Almería"), "11": ("ES612", "Cádiz"), "14": ("ES613", "Córdoba"), "18": ("ES614", "Granada"),
            "21": ("ES615", "Huelva"), "23": ("ES616", "Jaén"), "29": ("ES617", "Málaga"), "41": ("ES618", "Sevilla")}
WFS = "https://www.ign.es/wfs-inspire/unidades-administrativas"
LICENSE = "IGN/CNIG — CC BY 4.0 (AccessConstraints del servicio WFS: 'CC BY 4.0 ign.es'). Atribución: © Instituto Geográfico Nacional."


def url() -> str:
    eqs = "".join(f"<fes:PropertyIsEqualTo><fes:ValueReference>au:nationalCode</fes:ValueReference><fes:Literal>3401{p}00000</fes:Literal>"
                  f"</fes:PropertyIsEqualTo>" for p in INE_NUTS)
    flt = ('<fes:Filter xmlns:fes="http://www.opengis.net/fes/2.0" xmlns:au="http://inspire.ec.europa.eu/schemas/au/4.0">'
           f"<fes:Or>{eqs}</fes:Or></fes:Filter>")
    q = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": "au:AdministrativeUnit", "FILTER": flt}
    return WFS + "?" + urllib.parse.urlencode(q)


def acquire() -> None:
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    s, hist = make_session(), read_downloads()
    r = download_one(s, run_id=run_id, source_id="geo_ign_provincias", source_name="IGN — unidades administrativas (provincias de Andalucía)",
                     landing_url=WFS + "?service=WFS&request=GetCapabilities", url=url(), raw_dir="otros",
                     period=utcnow().strftime("%Y-%m-%d"), license_=LICENSE, history=hist,
                     filename="provincias_andalucia.gml")
    print(r["status"], r.get("size_bytes"), r.get("errors") or "")


def _dp(pts, tol):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1; den = (dx * dx + dy * dy) ** .5 or 1e-12
    dmax, idx = 0.0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / den
        if d > dmax:
            dmax, idx = d, i
    if dmax > tol:
        return _dp(pts[:idx + 1], tol)[:-1] + _dp(pts[idx:], tol)
    return [pts[0], pts[-1]]


def build(tol: float = 0.003) -> None:
    sys.setrecursionlimit(100000)
    src = sorted((DATA / "raw/otros/geo_ign_provincias").glob("*/*/*"))[-1]
    root = etree.parse(str(src)).getroot()
    ns = {"au": "http://inspire.ec.europa.eu/schemas/au/4.0", "gml": "http://www.opengis.net/gml/3.2"}
    feats = []
    for u in root.iter("{%s}AdministrativeUnit" % ns["au"]):
        code = u.findtext("au:nationalCode", namespaces=ns)
        ine = code[4:6]
        nuts, name = INE_NUTS[ine]
        polys = []
        for poly in u.iter("{%s}Polygon" % ns["gml"]):
            rings = []
            for pl in poly.iter("{%s}posList" % ns["gml"]):
                v = list(map(float, pl.text.split()))
                ring = [[round(v[i + 1], 5), round(v[i], 5)] for i in range(0, len(v), 2)]   # EPSG:4258 lat,lon -> lon,lat
                h = len(ring) // 2   # anillo cerrado: se simplifica en dos mitades (DP necesita extremos distintos)
                ring = _dp(ring[:h + 1], tol)[:-1] + _dp(ring[h:], tol)
                if len(ring) >= 4:
                    rings.append(ring)
            if rings:
                polys.append(rings)
        feats.append({"type": "Feature", "properties": {"nuts3": nuts, "ine_province": ine, "name": name, "ign_code": code},
                      "geometry": {"type": "MultiPolygon", "coordinates": polys}})
    out = Path(__file__).resolve().parents[3] / "app/backend/data/andalucia_provincias.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"type": "FeatureCollection", "attribution": "© Instituto Geográfico Nacional (CC BY 4.0). Geometría simplificada.",
               "source_file_sha256": __import__("hashlib").sha256(src.read_bytes()).hexdigest(), "features": sorted(feats, key=lambda f: f["properties"]["nuts3"])},
              open(out, "w"), ensure_ascii=False)
    print(len(feats), "provincias ->", out, out.stat().st_size, "bytes")






CCAA_INE = {"04": "01", "11": "01", "14": "01", "18": "01", "21": "01", "23": "01", "29": "01", "41": "01", "22": "02", "44": "02", "50": "02",
            "33": "03", "07": "04", "35": "05", "38": "05", "39": "06", "05": "07", "09": "07", "24": "07", "34": "07", "37": "07", "40": "07",
            "42": "07", "47": "07", "49": "07", "02": "08", "13": "08", "16": "08", "19": "08", "45": "08", "08": "09", "17": "09", "25": "09",
            "43": "09", "03": "10", "12": "10", "46": "10", "06": "11", "10": "11", "15": "12", "27": "12", "32": "12", "36": "12", "28": "13",
            "30": "14", "31": "15", "01": "16", "20": "16", "48": "16", "26": "17", "51": "18", "52": "19"}


def acquire_spain() -> None:
    # patrón corto: 34 + CCAA(2) + provincia(2) + 00000 (también casa con las comunidades, 34CC0000000, que se descartan al construir)
    flt = ('<fes:Filter xmlns:fes="http://www.opengis.net/fes/2.0" xmlns:au="http://inspire.ec.europa.eu/schemas/au/4.0">'
           '<fes:PropertyIsLike wildCard="*" singleChar="_" escapeChar="!"><fes:ValueReference>au:nationalCode</fes:ValueReference>'
           '<fes:Literal>34____00000</fes:Literal></fes:PropertyIsLike></fes:Filter>')
    import urllib.parse as up
    q = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": "au:AdministrativeUnit", "FILTER": flt}
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    s, hist = make_session(), read_downloads()
    r = download_one(s, run_id=run_id, source_id="geo_ign_provincias_es", source_name="IGN — unidades administrativas (provincias de España)",
                     landing_url=WFS + "?service=WFS&request=GetCapabilities", url=WFS + "?" + up.urlencode(q), raw_dir="otros",
                     period=utcnow().strftime("%Y-%m-%d"), license_=LICENSE, history=hist, filename="provincias_espana.gml")
    print(r["status"], r.get("size_bytes"), str(r.get("errors") or "")[:200])


def build_spain(tol: float = 0.004) -> None:
    sys.setrecursionlimit(100000)
    src = sorted((DATA / "raw/otros/geo_ign_provincias_es").glob("*/*/*"))[-1]
    root = etree.parse(str(src)).getroot()
    ns = {"au": "http://inspire.ec.europa.eu/schemas/au/4.0", "gml": "http://www.opengis.net/gml/3.2"}
    names = {"04": "Almería", "11": "Cádiz", "14": "Córdoba", "18": "Granada", "21": "Huelva", "23": "Jaén", "29": "Málaga", "41": "Sevilla"}
    feats = []
    for u in root.iter("{%s}AdministrativeUnit" % ns["au"]):
        code = u.findtext("au:nationalCode", namespaces=ns)
        ine = code[4:6]
        if ine == "00" or ine not in CCAA_INE:
            continue
        nm = u.find(".//{http://inspire.ec.europa.eu/schemas/gn/4.0}text")
        polys = []
        for poly in u.iter("{%s}Polygon" % ns["gml"]):
            rings = []
            for pl in poly.iter("{%s}posList" % ns["gml"]):
                v = list(map(float, pl.text.split()))
                ring = [[round(v[i + 1], 5), round(v[i], 5)] for i in range(0, len(v), 2)]
                h = len(ring) // 2
                ring = _dp(ring[:h + 1], tol)[:-1] + _dp(ring[h:], tol)
                if len(ring) >= 4:
                    rings.append(ring)
            if rings:
                polys.append(rings)
        feats.append({"type": "Feature", "properties": {"ine_province": ine, "ccaa_ine": CCAA_INE.get(ine), "name": names.get(ine, nm.text if nm is not None else ine),
                      "nuts3": INE_NUTS.get(ine, (None,))[0], "ign_code": code}, "geometry": {"type": "MultiPolygon", "coordinates": polys}})
    out = Path(__file__).resolve().parents[3] / "app/backend/data/espana_provincias.geojson"
    json.dump({"type": "FeatureCollection", "attribution": "© Instituto Geográfico Nacional (CC BY 4.0). Geometría simplificada.",
               "source_file_sha256": __import__("hashlib").sha256(src.read_bytes()).hexdigest(),
               "features": sorted(feats, key=lambda f: f["properties"]["ine_province"])}, open(out, "w"), ensure_ascii=False)
    print(len(feats), "provincias ->", out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    {"acquire": acquire, "build": build, "acquire_spain": acquire_spain, "build_spain": build_spain}[sys.argv[1]]()
