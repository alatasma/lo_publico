"""CODICE code lists (Genericode .gc) -> data/processed/codelists.parquet.

Labels are a lookup, never a rewrite of source codes (ADR-004).
"""
from __future__ import annotations

import uuid

from lxml import etree

from .acquire import download_one, make_session, read_downloads, utcnow
from .arrowutil import table as arrow_table
from .paths import DATA, PROCESSED

BASE = "https://contrataciondelestado.es/codice/cl"
LISTS = {
    "SyndicationContractFolderStatusCode": "2.04", "SyndicationTenderingProcessCode": "2.07",
    "ContractCode": "2.08", "TenderResultCode": "2.09", "TenderingNoticeTypeCode": "2.11",
    "ContractingAuthorityCode": "2.10", "ContractingAuthorityActivityCode": "2.10",
    "ContractingSystemTypeCode": "2.08", "FundingProgramCode": "2.08", "GeneralContractDocuments": "2.08",
    "ServiceContractCode": "1.04", "GoodsContractCode": "1.04", "WorksContractCode": "1.04",
    "DiligenceTypeCode": "1.04", "TenderDeliveryCode": "1.04", "ProcurementNationalLegislationCode": "2.08",
}


def parse_gc(path) -> list[dict[str, str]]:
    root = etree.parse(str(path), etree.XMLParser(resolve_entities=False, no_network=True)).getroot()
    rows = []
    for row in root.iter("{*}Row"):
        vals = {v.get("ColumnRef"): (v.findtext("{*}SimpleValue") or "").strip() for v in row.iter("{*}Value")}
        code = vals.get("code") or vals.get("Code")
        label = vals.get("nombre") or vals.get("name") or vals.get("Name") or next(
            (x for k, x in vals.items() if k not in ("code", "Code")), None)
        if code:
            rows.append({"code": code, "label": label})
    return rows


def main() -> int:
    import pyarrow.parquet as pq
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    s, hist, out = make_session(), read_downloads(), []
    for name, ver in LISTS.items():
        url = f"{BASE}/{ver}/{name}-{ver}.gc"
        rec = download_one(s, run_id=run_id, source_id="placsp_codelists", source_name="CODICE code lists",
                           landing_url="https://contrataciondelestado.es/wps/portal/CODICEInfo", url=url,
                           raw_dir="placsp", period=name, license_="CODICE (DGPE) - documentación técnica pública",
                           history=hist, pause=0.5)
        path = rec.get("local_path") or rec.get("previous_path")
        if not path:
            print("FAILED", name, rec.get("errors"))
            continue
        for r in parse_gc(DATA.parent / path):
            out.append({"list": name, "version": ver, **r})
    PROCESSED.mkdir(parents=True, exist_ok=True)
    pq.write_table(arrow_table(out), PROCESSED / "codelists.parquet")
    print(len(out), "codes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
