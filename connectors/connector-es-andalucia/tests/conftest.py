"""Test fixtures: a small synthetic PLACSP Atom feed that mirrors the real
CODICE structure observed in licitacionesPerfilesContratanteCompleto3 and
PlataformasAgregadasSinMenores (element names/namespaces copied from real
files; values invented, contact data omitted)."""
from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("LOPUBLICO_PSEUDONYM_KEY", "test-only-key")

HEADER = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:cbc-place-ext="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2" xmlns:cac-place-ext="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2" xmlns:cbc="urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2" xmlns:cac="urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2" xmlns:at="http://purl.org/atompub/tombstones/1.0">
    <id>test</id>
    <title>test feed</title>
    <updated>2026-01-01T00:00:00+01:00</updated>
"""

ENTRY = """    <entry>
        <id>https://contrataciondelestado.es/sindicacion/licitacionesPerfilContratante/{num}</id>
        <link href="{link}"/>
        <summary type="text">Id licitación: {folder}</summary>
        <title>{title}</title>
        <updated>{updated}</updated>
        <cac-place-ext:ContractFolderStatus>
            <cbc:ContractFolderID>{folder}</cbc:ContractFolderID>
            <cbc-place-ext:ContractFolderStatusCode>{status}</cbc-place-ext:ContractFolderStatusCode>
            <cac-place-ext:LocatedContractingParty>
                <cbc:ContractingPartyTypeCode>3</cbc:ContractingPartyTypeCode>
                <cac:Party>
                    <cac:PartyIdentification><cbc:ID schemeName="DIR3">L01410917</cbc:ID></cac:PartyIdentification>
                    <cac:PartyIdentification><cbc:ID schemeName="NIF">P4100000A</cbc:ID></cac:PartyIdentification>
                    <cac:PartyName><cbc:Name>{buyer}</cbc:Name></cac:PartyName>
                    <cac:PostalAddress>
                        <cbc:CityName>Sevilla</cbc:CityName>
                        <cbc:PostalZone>{postal}</cbc:PostalZone>
                        <cac:Country><cbc:IdentificationCode>ES</cbc:IdentificationCode></cac:Country>
                    </cac:PostalAddress>
                    <cac:Contact><cbc:Name>Persona Contacto</cbc:Name><cbc:ElectronicMail>persona@example.org</cbc:ElectronicMail></cac:Contact>
                </cac:Party>
                <cac-place-ext:ParentLocatedParty>
                    <cac:PartyName><cbc:Name>Ayuntamientos</cbc:Name></cac:PartyName>
                    <cac-place-ext:ParentLocatedParty>
                        <cac:PartyName><cbc:Name>{region}</cbc:Name></cac:PartyName>
                    </cac-place-ext:ParentLocatedParty>
                </cac-place-ext:ParentLocatedParty>
            </cac-place-ext:LocatedContractingParty>
            <cac:ProcurementProject>
                <cbc:Name>{title}</cbc:Name>
                <cbc:TypeCode>2</cbc:TypeCode>
                <cac:BudgetAmount>
                    <cbc:EstimatedOverallContractAmount currencyID="EUR">200000</cbc:EstimatedOverallContractAmount>
                    <cbc:TaxExclusiveAmount currencyID="EUR">100000.50</cbc:TaxExclusiveAmount>
                    <cbc:TotalAmount currencyID="EUR">121000.61</cbc:TotalAmount>
                </cac:BudgetAmount>
                <cac:RequiredCommodityClassification><cbc:ItemClassificationCode>90513800</cbc:ItemClassificationCode></cac:RequiredCommodityClassification>
                <cac:RealizedLocation><cbc:CountrySubentityCode>{nuts}</cbc:CountrySubentityCode></cac:RealizedLocation>
            </cac:ProcurementProject>
            <cac:ProcurementProjectLot>
                <cbc:ID schemeName="ID_LOTE">1</cbc:ID>
                <cac:ProcurementProject><cbc:Name>Lote 1</cbc:Name>
                    <cac:BudgetAmount><cbc:TaxExclusiveAmount currencyID="EUR">60000</cbc:TaxExclusiveAmount></cac:BudgetAmount>
                </cac:ProcurementProject>
            </cac:ProcurementProjectLot>
            <cac:TenderingProcess>
                <cbc:ProcedureCode>1</cbc:ProcedureCode>
                <cac:TenderSubmissionDeadlinePeriod><cbc:EndDate>2025-02-01</cbc:EndDate></cac:TenderSubmissionDeadlinePeriod>
            </cac:TenderingProcess>
            {result}
            <cac-place-ext:ValidNoticeInfo>
                <cbc-place-ext:NoticeTypeCode>DOC_CN</cbc-place-ext:NoticeTypeCode>
                <cac-place-ext:AdditionalPublicationStatus>
                    <cbc-place-ext:PublicationMediaName>Perfil del contratante</cbc-place-ext:PublicationMediaName>
                    <cac-place-ext:AdditionalPublicationDocumentReference><cbc:IssueDate>2025-01-10</cbc:IssueDate></cac-place-ext:AdditionalPublicationDocumentReference>
                </cac-place-ext:AdditionalPublicationStatus>
            </cac-place-ext:ValidNoticeInfo>
        </cac-place-ext:ContractFolderStatus>
    </entry>
"""

RESULT = """<cac:TenderResult>
                <cbc:ResultCode>8</cbc:ResultCode>
                <cbc:AwardDate>2025-03-01</cbc:AwardDate>
                <cbc:ReceivedTenderQuantity>3</cbc:ReceivedTenderQuantity>
                <cbc:SMEAwardedIndicator>true</cbc:SMEAwardedIndicator>
                <cac:WinningParty>
                    <cac:PartyIdentification><cbc:ID schemeName="NIF">{winner_nif}</cbc:ID></cac:PartyIdentification>
                    <cac:PartyName><cbc:Name>{winner}</cbc:Name></cac:PartyName>
                </cac:WinningParty>
                <cac:AwardedTenderedProject>
                    <cbc:ProcurementProjectLotID>1</cbc:ProcurementProjectLotID>
                    <cac:LegalMonetaryTotal>
                        <cbc:TaxExclusiveAmount currencyID="EUR">55000</cbc:TaxExclusiveAmount>
                        <cbc:PayableAmount currencyID="EUR">66550</cbc:PayableAmount>
                    </cac:LegalMonetaryTotal>
                </cac:AwardedTenderedProject>
                <cac:Contract><cbc:ID>C-1</cbc:ID><cbc:IssueDate>2025-03-20</cbc:IssueDate></cac:Contract>
            </cac:TenderResult>"""


def entry(num=1, updated="2025-01-10T10:00:00+01:00", status="PUB", region="Andalucía", postal="41001",
          nuts="ES618", buyer="Ayuntamiento de Prueba", winner=None, winner_nif="B41632266",
          link="https://contrataciondelestado.es/wps/poc?x=1", folder=None):
    res = RESULT.format(winner=winner, winner_nif=winner_nif) if winner else ""
    return ENTRY.format(num=num, updated=updated, status=status, region=region, postal=postal, nuts=nuts,
                        buyer=buyer, result=res, link=link, folder=folder or f"EXP-{num}",
                        title=f"Servicio de prueba {num}")


def tombstone(num, when):
    return (f'    <at:deleted-entry ref="https://contrataciondelestado.es/sindicacion/licitacionesPerfilContratante/{num}"'
            f' when="{when}"/>\n')


def make_zip(path: Path, members: dict[str, str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, body in members.items():
            zf.writestr(name, HEADER + body + "</feed>\n")
    return path


@pytest.fixture
def feed_zip(tmp_path: Path) -> Path:
    """Two snapshot files. Entry 1 has two versions (PUB -> ADJ with award);
    entry 2 is outside Andalucía; entry 3 is Andalusian and later deleted;
    entry 4 is a natural-person winner (DNI)."""
    older = entry(1) + entry(2, region="Galicia", postal="15001", nuts="ES111", buyer="Concello") + entry(3)
    newer = (entry(1, updated="2025-03-25T09:00:00+01:00", status="ADJ", winner="EMPRESA SA")
             + entry(4, updated="2025-03-26T09:00:00+01:00", status="ADJ", winner="Juan Persona", winner_nif="12345678Z")
             + tombstone(3, "2025-04-01T00:00:00+02:00"))
    return make_zip(tmp_path / "raw" / "feed.zip", {"feed_20250101.atom": older, "feed.atom": newer})
