"""Streaming parser for PLACSP Atom/CODICE syndication files.

Each Atom <entry> carries one `ContractFolderStatus` (one procurement file /
expediente, in the state it had when the snapshot was generated). The same
entry id appears many times across snapshots; we never collapse them here -
de-duplication happens in `normalize.py`, keeping every version linked.

Personal data minimisation: contact person names, e-mails, phone and fax
numbers of the contracting body are NOT extracted (they stay only in RAW).
"""
from __future__ import annotations

import unicodedata
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from lxml import etree

ATOM = "http://www.w3.org/2005/Atom"
TOMB = "http://purl.org/atompub/tombstones/1.0"
NS = {
    "a": ATOM,
    "cac": "urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2",
    "pe": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2",
    "pbe": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2",
}
ANDALUCIA_HIERARCHY_NAMES = {"ANDALUCIA", "JUNTA DE ANDALUCIA"}
ANDALUCIA_PLATFORM_HOSTS = ("juntadeandalucia.es",)
ANDALUCIA_POSTAL_PREFIXES = {"04", "11", "14", "18", "21", "23", "29", "41"}  # AL CA CO GR H J MA SE


def _t(el: etree._Element | None, path: str) -> str | None:
    if el is None:
        return None
    v = el.findtext(path, namespaces=NS)
    if v is None:
        return None
    v = v.strip()
    return v or None


def _amount(el: etree._Element | None, path: str) -> dict[str, Any] | None:
    if el is None:
        return None
    x = el.find(path, NS)
    if x is None or x.text is None or not x.text.strip():
        return None
    return {"raw": x.text.strip(), "currency": x.get("currencyID")}


def _ids(party: etree._Element | None) -> list[dict[str, str | None]]:
    if party is None:
        return []
    return [{"scheme": i.get("schemeName"), "id": (i.text or "").strip()}
            for i in party.findall("cac:PartyIdentification/cbc:ID", NS) if (i.text or "").strip()]


def _address(addr: etree._Element | None) -> dict[str, Any] | None:
    if addr is None:
        return None
    return {
        "line": _t(addr, "cac:AddressLine/cbc:Line"),
        "street": _t(addr, "cbc:StreetName"),
        "city": _t(addr, "cbc:CityName"),
        "postal_zone": _t(addr, "cbc:PostalZone"),
        "country_code": _t(addr, "cac:Country/cbc:IdentificationCode"),
        "country_name": _t(addr, "cac:Country/cbc:Name"),
    }


def _location(loc: etree._Element | None) -> dict[str, Any] | None:
    if loc is None:
        return None
    return {
        "nuts_code": _t(loc, "cbc:CountrySubentityCode"),
        "nuts_name": _t(loc, "cbc:CountrySubentity"),
        "address": _address(loc.find("cac:Address", NS)),
    }


def _project(pp: etree._Element | None) -> dict[str, Any] | None:
    if pp is None:
        return None
    dur = pp.find("cac:PlannedPeriod/cbc:DurationMeasure", NS)
    return {
        "name": _t(pp, "cbc:Name"),
        "type_code": _t(pp, "cbc:TypeCode"),
        "subtype_code": _t(pp, "cbc:SubTypeCode"),
        "estimated_overall_amount": _amount(pp, "cac:BudgetAmount/cbc:EstimatedOverallContractAmount"),
        "budget_tax_exclusive": _amount(pp, "cac:BudgetAmount/cbc:TaxExclusiveAmount"),
        "budget_total": _amount(pp, "cac:BudgetAmount/cbc:TotalAmount"),
        "cpv": [c.text.strip() for c in pp.findall(
            "cac:RequiredCommodityClassification/cbc:ItemClassificationCode", NS) if c.text and c.text.strip()],
        "location": _location(pp.find("cac:RealizedLocation", NS)),
        "duration": {"value": dur.text.strip(), "unit": dur.get("unitCode")} if dur is not None and dur.text else None,
        "planned_start": _t(pp, "cac:PlannedPeriod/cbc:StartDate"),
        "planned_end": _t(pp, "cac:PlannedPeriod/cbc:EndDate"),
        "mix_contract": _t(pp, "cbc:MixContractIndicator"),
    }


def _docs(cfs: etree._Element) -> list[dict[str, Any]]:
    out = []
    for kind in ("LegalDocumentReference", "TechnicalDocumentReference", "AdditionalDocumentReference"):
        for d in cfs.findall(f"cac:{kind}", NS):
            out.append({
                "kind": kind, "id": _t(d, "cbc:ID"),
                "uri": _t(d, "cac:Attachment/cac:ExternalReference/cbc:URI"),
                "hash": _t(d, "cac:Attachment/cac:ExternalReference/cbc:DocumentHash"),
                "file_name": _t(d, "cac:Attachment/cac:ExternalReference/cbc:FileName"),
                "type_code": None,
            })
    for d in cfs.findall("pe:GeneralDocument/pe:GeneralDocumentDocumentReference", NS):
        out.append({
            "kind": "GeneralDocument", "id": _t(d, "cbc:ID"),
            "uri": _t(d, "cac:Attachment/cac:ExternalReference/cbc:URI"),
            "hash": _t(d, "cac:Attachment/cac:ExternalReference/cbc:DocumentHash"),
            "file_name": _t(d, "cac:Attachment/cac:ExternalReference/cbc:FileName"),
            "type_code": _t(d, "cbc:DocumentTypeCode"),
        })
    return out


def _notices(cfs: etree._Element) -> list[dict[str, Any]]:
    out = []
    for vni in cfs.findall("pe:ValidNoticeInfo", NS):
        ntype = _t(vni, "pbe:NoticeTypeCode")
        for aps in vni.findall("pe:AdditionalPublicationStatus", NS):
            media = _t(aps, "pbe:PublicationMediaName")
            dates = [x.text.strip() for x in aps.findall(
                "pe:AdditionalPublicationDocumentReference/cbc:IssueDate", NS) if x.text]
            uris = [x.text.strip() for x in aps.findall(
                "pe:AdditionalPublicationDocumentReference/cac:Attachment/cac:ExternalReference/cbc:URI", NS) if x.text]
            out.append({"notice_type_code": ntype, "media": media, "issue_dates": dates, "uris": uris})
        if not vni.findall("pe:AdditionalPublicationStatus", NS):
            out.append({"notice_type_code": ntype, "media": None, "issue_dates": [], "uris": []})
    return out


def _results(cfs: etree._Element) -> list[dict[str, Any]]:
    out = []
    for tr in cfs.findall("cac:TenderResult", NS):
        winners = []
        for wp in tr.findall("cac:WinningParty", NS):
            loc = wp.find("cac:PhysicalLocation", NS)
            winners.append({
                "name": _t(wp, "cac:PartyName/cbc:Name"),
                "ids": _ids(wp),
                "nuts_code": _t(loc, "cbc:CountrySubentityCode"),
                "address": _address(loc.find("cac:Address", NS)) if loc is not None else None,
            })
        atp = tr.find("cac:AwardedTenderedProject", NS)
        out.append({
            "result_code": _t(tr, "cbc:ResultCode"),
            "description": _t(tr, "cbc:Description"),
            "award_date": _t(tr, "cbc:AwardDate"),
            "start_date": _t(tr, "cbc:StartDate"),
            "received_tender_quantity": _t(tr, "cbc:ReceivedTenderQuantity"),
            "smes_received_tender_quantity": _t(tr, "cbc:SMEsReceivedTenderQuantity"),
            "lower_tender_amount": _amount(tr, "cbc:LowerTenderAmount"),
            "higher_tender_amount": _amount(tr, "cbc:HigherTenderAmount"),
            "sme_awarded": _t(tr, "cbc:SMEAwardedIndicator"),
            "abnormally_low": _t(tr, "cbc:AbnormallyLowTendersIndicator"),
            "lot_id": _t(atp, "cbc:ProcurementProjectLotID"),
            "awarded_tax_exclusive": _amount(atp, "cac:LegalMonetaryTotal/cbc:TaxExclusiveAmount"),
            "awarded_payable": _amount(atp, "cac:LegalMonetaryTotal/cbc:PayableAmount"),
            "contract_id": _t(tr, "cac:Contract/cbc:ID"),
            "contract_issue_date": _t(tr, "cac:Contract/cbc:IssueDate"),
            "winners": winners,
        })
    return out


def _parents(lcp: etree._Element | None) -> list[dict[str, Any]]:
    out = []
    p = lcp.find("pe:ParentLocatedParty", NS) if lcp is not None else None
    while p is not None:
        out.append({"name": _t(p, "cac:PartyName/cbc:Name"), "ids": _ids(p)})
        p = p.find("pe:ParentLocatedParty", NS)
    return out


def norm_text(s: str | None) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.upper().split())


def andalucia_flags(rec: dict[str, Any]) -> dict[str, bool]:
    """Four independent signals; we keep all of them (see ADR-005)."""
    buyer = rec.get("buyer") or {}
    hier = any(norm_text(p.get("name")) in ANDALUCIA_HIERARCHY_NAMES for p in buyer.get("parents", []))
    addr = buyer.get("address") or {}
    pz = (addr.get("postal_zone") or "").strip()
    cc = (addr.get("country_code") or "ES").upper()
    postal = cc == "ES" and len(pz) == 5 and pz.isdigit() and pz[:2] in ANDALUCIA_POSTAL_PREFIXES
    nuts = []
    proj = rec.get("project") or {}
    if proj.get("location"):
        nuts.append(proj["location"].get("nuts_code") or "")
    for lot in rec.get("lots", []):
        if lot.get("project") and lot["project"].get("location"):
            nuts.append(lot["project"]["location"].get("nuts_code") or "")
    exe = any(n.upper().startswith("ES61") for n in nuts)
    host = (rec.get("link") or "").split("/")[2].lower() if "://" in (rec.get("link") or "") else ""
    plat = any(host == h or host.endswith("." + h) for h in ANDALUCIA_PLATFORM_HOSTS)
    return {"and_hierarchy": hier, "and_buyer_postal": postal, "and_execution_nuts": exe, "and_source_platform": plat}


def parse_entry(el: etree._Element) -> dict[str, Any]:
    cfs = el.find("pe:ContractFolderStatus", NS)
    root_kind = "ContractFolderStatus"
    if cfs is None:
        cfs = el.find("pe:PreliminaryMarketConsultationStatus", NS)
        root_kind = "PreliminaryMarketConsultationStatus"
    lcp = cfs.find("pe:LocatedContractingParty", NS) if cfs is not None else None
    party = lcp.find("cac:Party", NS) if lcp is not None else None
    rec: dict[str, Any] = {
        "entry_id": _t(el, "a:id"),
        "link": (el.find("a:link", NS).get("href") if el.find("a:link", NS) is not None else None),
        "updated": _t(el, "a:updated"),
        "title": _t(el, "a:title"),
        "summary": _t(el, "a:summary"),
    }
    if cfs is None:
        rec["parse_warning"] = "entry without ContractFolderStatus/PreliminaryMarketConsultationStatus"
        return rec
    rec.update({
        "root_kind": root_kind,
        "folder_id": _t(cfs, "cbc:ContractFolderID") or _t(cfs, "cbc:PreliminaryMarketConsultationID"),
        "status_code": _t(cfs, "pbe:ContractFolderStatusCode") or _t(cfs, "pbe:PreliminaryMarketConsultationStatusCode"),
        "uuid": _t(cfs, "cbc:UUID"),
        "buyer": {
            "name": _t(party, "cac:PartyName/cbc:Name"),
            "ids": _ids(party),
            "type_code": _t(lcp, "cbc:ContractingPartyTypeCode"),
            "activity_codes": [a.text.strip() for a in lcp.findall("cbc:ActivityCode", NS) if a.text] if lcp is not None else [],
            "profile_uri": _t(lcp, "cbc:BuyerProfileURIID"),
            "website": _t(party, "cbc:WebsiteURI"),
            "address": _address(party.find("cac:PostalAddress", NS)) if party is not None else None,
            "parents": _parents(lcp),
        },
        "project": _project(cfs.find("cac:ProcurementProject", NS)),
        "lots": [{"id": _t(lot, "cbc:ID"), "project": _project(lot.find("cac:ProcurementProject", NS))}
                 for lot in cfs.findall("cac:ProcurementProjectLot", NS)],
        "process": {
            "procedure_code": _t(cfs, "cac:TenderingProcess/cbc:ProcedureCode"),
            "urgency_code": _t(cfs, "cac:TenderingProcess/cbc:UrgencyCode"),
            "submission_method_code": _t(cfs, "cac:TenderingProcess/cbc:SubmissionMethodCode"),
            "contracting_system_code": _t(cfs, "cac:TenderingProcess/cbc:ContractingSystemCode"),
            "over_threshold": _t(cfs, "cac:TenderingProcess/cbc:OverThresholdIndicator"),
            "tender_deadline_date": _t(cfs, "cac:TenderingProcess/cac:TenderSubmissionDeadlinePeriod/cbc:EndDate"),
            "tender_deadline_time": _t(cfs, "cac:TenderingProcess/cac:TenderSubmissionDeadlinePeriod/cbc:EndTime"),
            "funding_program_codes": [f.text.strip() for f in cfs.findall("cac:TenderingTerms/cbc:FundingProgramCode", NS) if f.text],
            "legislation_code": _t(cfs, "cac:TenderingTerms/cbc:ProcurementNationalLegislationCode"),
        },
        "results": _results(cfs),
        "modifications": [{
            "id": _t(m, "cbc:ID"), "contract_id": _t(m, "cbc:ContractID"), "note": _t(m, "cbc:Note"),
            "modification_amount": _amount(m, "cac:ContractModificationLegalMonetaryTotal/cbc:TaxExclusiveAmount"),
            "final_amount": _amount(m, "cac:FinalLegalMonetaryTotal/cbc:TaxExclusiveAmount"),
            "modification_duration": _t(m, "cbc:ContractModificationDurationMeasure"),
            "final_duration": _t(m, "cbc:FinalDurationMeasure"),
        } for m in cfs.findall("pe:ContractModification", NS)],
        "notices": _notices(cfs),
        "documents": _docs(cfs),
    })
    rec.update(andalucia_flags(rec))
    return rec


def iter_zip(path: Path) -> Iterator[tuple[str, int, str, dict[str, Any], bytes | None]]:
    """Yield (member, position, kind, record, entry_xml) for every entry/tombstone.

    kind = "entry" | "deleted". entry_xml is the exact serialized element.
    """
    with zipfile.ZipFile(path) as zf:
        for member in sorted(zf.namelist()):
            if not member.endswith((".atom", ".xml")):
                continue
            with zf.open(member) as fh:
                pos = 0
                for _, el in etree.iterparse(fh, events=("end",), tag=(f"{{{ATOM}}}entry", f"{{{TOMB}}}deleted-entry"),
                                             huge_tree=True, resolve_entities=False, no_network=True):
                    if el.tag == f"{{{TOMB}}}deleted-entry":
                        rec = {"entry_id": el.get("ref"), "deleted_when": el.get("when")}
                        yield member, pos, "deleted", rec, None
                    else:
                        yield member, pos, "entry", parse_entry(el), etree.tostring(el)
                    pos += 1
                    el.clear()
                    while el.getprevious() is not None:
                        del el.getparent()[0]
