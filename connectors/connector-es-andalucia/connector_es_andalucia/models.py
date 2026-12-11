"""Pydantic models of the LO PÚBLICO common model (processed layer).

OCDS is the interoperability reference (process ~ contracting process,
tender, lots, awards, contracts, parties), but we keep source-native fields
(`*_raw`, `*_code`) instead of forcing them into OCDS codelists. Codes are
kept exactly as published (CODICE codelists); mapping to labels is a separate
lookup, never a lossy rewrite.
"""
from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Provenance(_M):
    source_id: str
    entry_id: str
    entry_updated: str | None
    raw_path: str
    raw_sha256: str = Field(min_length=64, max_length=64)
    member: str
    position: int = Field(ge=0)


class Process(_M):
    process_id: str
    source_id: str
    entry_id: str
    folder_id: str | None
    ted_uuid: str | None
    status_code: str | None
    root_kind: str | None
    title: str | None
    buyer_org_key: str | None
    buyer_name_raw: str | None
    contract_type_code: str | None
    contract_subtype_code: str | None
    procedure_code: str | None
    urgency_code: str | None
    budget_tax_exclusive: float | None
    budget_total: float | None
    estimated_value: float | None
    currency: str | None
    cpv_main: str | None
    cpv_all: list[str]
    execution_nuts: str | None
    tender_deadline_date: dt.date | None
    first_publication_date: dt.date | None
    n_lots: int
    n_awards: int
    n_versions: int
    first_seen_updated: str | None
    last_updated: str | None
    is_deleted: bool
    link: str | None
    and_hierarchy: bool
    and_buyer_postal: bool
    and_execution_nuts: bool
    and_source_platform: bool
    scope_class: Literal["andalusian_buyer", "junta_platform", "execution_only", "other_region"]
    region_code: str | None = None            # solo en ámbito nacional (v4+)
    region_province_ine: str | None = None
    region_basis: str | None = None
    prov_raw_path: str
    prov_raw_sha256: str
    prov_member: str
    prov_position: int

    @field_validator("currency")
    @classmethod
    def _cur(cls, v: str | None) -> str | None:
        if v is not None and len(v) != 3:
            raise ValueError(f"currency must be ISO-4217 alpha-3, got {v!r}")
        return v


class Award(_M):
    award_id: str
    process_id: str
    lot_id: str | None
    result_code: str | None
    award_date: dt.date | None
    awarded_tax_exclusive: float | None
    awarded_payable: float | None
    currency: str | None
    received_tender_quantity: int | None
    sme_awarded: bool | None
    contract_id_raw: str | None
    contract_issue_date: dt.date | None
    n_suppliers: int
