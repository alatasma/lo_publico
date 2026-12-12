import type {} from "geojson";
export interface Indicator {
  key: string;
  value: number;
  label: string;
  definition: string;
  denominator: string;
  limitations: string;
  source: string;
  period: string;
  updated_at: string;
}
export interface Overview {
  policy_version: string;
  indicators: Indicator[];
  money_note: string;
}
export interface Health {
  status: string;
  db_role?: string;
  read_only?: boolean;
  policy_version: string;
  external_publication_enabled: boolean;
}
export interface TimeseriesRow {
  year: number;
  key: string | boolean;
  n_processes: number;
  n_results: number;
  n_formalized: number;
}
export interface Timeseries {
  definition: string;
  split: string;
  rows: TimeseriesRow[];
}
export interface DistRow {
  key: string;
  n: number;
  share: number;
}
export interface Distribution {
  dimension: string;
  denominator: number;
  denominator_label: string;
  period: string;
  rows: DistRow[];
}
export interface CpvResponse {
  denominator: number;
  denominator_label: string;
  rows: { key: string; n: number }[];
}
export interface TopBody {
  id: string;
  name: string;
  n_processes: number;
  first_year: number | null;
  last_year: number | null;
}
export interface TopBodies {
  order: string;
  items: TopBody[];
}
export interface ProcessItem {
  id: string;
  source: string;
  file_number: string | null;
  title: string | null;
  contracting_body_id: string | null;
  contracting_body_name: string | null;
  contract_type: string | null;
  procedure: string | null;
  status: string | null;
  is_minor: boolean;
  reference_date: string | null;
  reference_date_basis: string | null;
  province_code: string | null;
  province_name: string | null;
  region_code?: string | null;
  n_results: number;
  n_awarded: number;
  has_formalization: boolean;
  suppliers_preview: string[] | null;
  award_amount_single: number | null;
  suppliers_links?: { id: string | null; name: string | null; is_natural_person: boolean }[] | null;
  irc?: number | null;
  irc_calculable?: boolean | null;
  irc_reliability?: "baja" | "media" | null;
  source_label: string;
  license: string;
  attribution: string;
}
export interface ProcessList {
  total: number;
  total_is_capped: boolean;
  page: number;
  page_size: number;
  match_mode: "texto" | "aproximada";
  items: ProcessItem[];
  coverage_note: string;
}
export interface ProcessFull extends ProcessItem {
  execution_place_scope?: string | null;
  budget_tax_exclusive?: number | null;
  original_url?: string | null;
  cpv_main?: string | null;
  region_code?: string | null;
  reference_year?: number | null;
}
export interface ResultSupplier {
  supplier_id: string | null;
  name: string | null;
  tax_id: string | null;
  is_natural_person: boolean;
}
export interface ProcessResult {
  id: string;
  lot_id: string | null;
  result_kind: string;
  award_date: string | null;
  contract_issue_date: string | null;
  contract_number: string | null;
  awarded_tax_exclusive: number | null;
  awarded_payable: number | null;
  currency: string | null;
  amount_scope: string | null;
  amount_publishable: boolean;
  is_exact_duplicate: boolean;
  suppliers: ResultSupplier[];
}
export interface Provenance {
  source: string;
  source_label: string;
  license: string;
  attribution: string;
  publisher_dataset_url: string | null;
  original_record_url: string | null;
  file_name: string | null;
  file_sha256: string | null;
  file_period: string | null;
  file_download_url: string | null;
  acquired_at: string | null;
  record_versions: number | null;
}
export interface ProcessDetail {
  process: ProcessFull;
  results: ProcessResult[];
  timeline: {
    events: { type: string; label: string; date: string | null }[];
    not_available: string[];
  };
  provenance: Provenance;
  notes: string[];
}
export interface BodyItem {
  id: string;
  name: string;
  n_processes: number;
  first_year: number | null;
  last_year: number | null;
  sources: string[];
  source_labels?: string[];
  region_code?: string | null;
}
export interface BodyList {
  total: number;
  page: number;
  page_size: number;
  items: BodyItem[];
  model_note: string;
}
export interface YearCount {
  y: number;
  n: number;
}
export interface KeyCount {
  key: string;
  n: number;
}
export interface BodyDetail {
  body: BodyItem & { key_basis: string };
  by_year: YearCount[];
  by_contract_type: KeyCount[];
  suppliers_by_processes: {
    id: string;
    name: string;
    tax_id: string | null;
    n_processes: number;
  }[];
  natural_person_processes: number;
  ranking_note: string;
}
export interface SupplierItem {
  id: string;
  tax_id: string | null;
  n_results: number;
  n_processes: number;
  n_bodies: number;
  first_year: number | null;
  last_year: number | null;
  name: string;
  names: string[];
}
export interface SupplierList {
  total: number;
  page: number;
  page_size: number;
  items: SupplierItem[];
  identity_note: string;
}
export interface SupplierDetail {
  supplier: SupplierItem;
  names_detail: { name: string; n_results: number }[];
  by_year: YearCount[];
  bodies: { id: string; name: string; n_processes: number }[];
  by_procedure: KeyCount[];
}
export interface ProvinceCount {
  code: string;
  name: string;
  n_processes: number;
}
export interface Provinces {
  period: string;
  contract_type: string | null;
  denominator: number;
  provinces: ProvinceCount[];
  without_province: number;
  definition: string;
  limitations: string;
}
export interface Geometry {
  type: "FeatureCollection";
  attribution: string;
  features: GeoJSON.Feature[];
}
export interface SourceInfo {
  id: string;
  status: "AUTORIZADO" | "PENDIENTE" | "RESTRINGIDO" | "NO_PUBLICABLE" | string;
  license: string | null;
  license_note?: string | null;
  label?: string | null;
  landing?: string | null;
  attribution: string | null;
  reason: string | null;
  frequency?: string;
}
export interface Methodology {
  generated_at: string;
  model: Record<string, unknown> & {
    release?: string;
    release_status?: string;
    derived_version?: string;
    release_date?: string;
    parsers?: Record<string, string>;
    public_layer_migrations?: string[];
    policy_version?: string;
    policy_synced?: string;
  };
  sources: SourceInfo[];
  source_labels?: Record<string, string>;
  date_rule?: string;
  acquisition_history: {
    source: string;
    files_downloaded: number;
    unchanged_checks: number;
    failed: number;
    first_request: string | null;
    last_request: string | null;
    formats: string;
  }[];
  data_layers: {
    published: {
      description: string;
      processes: number;
      results: number;
      contracting_bodies: number;
      sources: string[];
    };
    internal_available: {
      description: string;
      by_source: { source: string; processes: number; years: string; status: string }[];
    };
    not_authorized: string[];
    pending_validation: string[];
  };
  coverage_by_year: { source: string; year: number; processes: number }[];
  missing_fields: {
    source: string;
    processes: number;
    without_file_number: number;
    without_body: number;
    without_province: number;
    without_reference_date: number;
    without_results: number;
  }[];
  bodies_by_size: { bucket: string; bodies: number }[];
  quality: { key: string; value: number; label: string; action: string }[];
  normalization: string[];
  limitations: string[];
}
export interface Policy {
  version: string;
  sha256: string;
  decided_by: string;
  sources: SourceInfo[];
  fields: Record<string, Record<string, string[]>>;
  external_publication_enabled: boolean;
}

/* ---------- Índice de Riesgo en la Contratación (IRC) ---------- */

export interface RiskIndicatorDef {
  id: string;
  name: string;
  status: "implementado" | "no_implementado";
  family: string;
  hypothesis: string;
  definition: string;
  formula: string;
  variables: string[];
  reference_period: string;
  comparison_group: string;
  activation_threshold: string;
  justification: string;
  limitations: string;
  data_requirements: string;
  level?: RuleLevel;
  validation_note?: string | null;
}

export interface RiskMinorThreshold {
  from: string;
  to: string | null;
  legal_basis: string;
  obras: number;
  servicios: number;
  suministros: number;
}

export interface RiskMethodology {
  name: string;
  methodology_version: string;
  status: string;
  publication_status: string;
  disclaimer: string;
  unit: string;
  indicators: RiskIndicatorDef[];
  composite: {
    families: Record<string, string[]>;
    family_aggregation: string;
    weights: string;
    weights_justification: string;
    score: string;
    min_evaluable_families: number;
    missing_is_not_zero?: boolean;
    correlation_check?: string;
    [k: string]: unknown;
  };
  minor_thresholds: RiskMinorThreshold[];
}

export type RuleLevel = "estable" | "experimental" | "no_implementado";
export type NotEvaluableKind = "no_aplica" | "datos_insuficientes" | "no_implementado" | "otro";

export interface RiskExplanation {
  what_it_measures: string | null;
  why_it_matters: string | null;
  activation_threshold: string | null;
  comparison_group: string | null;
  reference_period: string | null;
  formula: string | null;
  limitations: string | null;
  what_it_does_not_mean: string;
  level: RuleLevel;
  level_label: string;
  validation_note: string | null;
}

export interface RiskSignal {
  indicator: string;
  name: string;
  family: string;
  status: string;
  intensity: number | null;
  reason: string;
  evidence: Record<string, unknown> | null;
  comparison: Record<string, unknown> | null;
  explanation?: RiskExplanation;
  rule_files?: { path: string; sha256: string }[];
  not_evaluable_kind?: NotEvaluableKind;
  not_evaluable_kind_label?: string;
}

export interface RiskBreakdownFamily {
  family: string;
  indicators: { indicator: string; status: string; value: number | null }[];
  evaluable: boolean;
  score: number | null;
  determined_by: string | null;
  points: number | null;
}

export interface RiskBreakdown {
  families: RiskBreakdownFamily[];
  families_evaluable: number;
  families_total: number;
  min_evaluable_families: number;
  sum_of_family_scores: number;
  calculable: boolean;
  irc_recomputed: number | null;
  irc_stored: number | null;
  consistent_with_stored: boolean;
  formula: string;
  family_aggregation: string;
  weights: string;
  missing_is_not_zero: boolean;
}

export interface RiskTraceability {
  run_id: string | null;
  run_schema?: string | null;
  calculated_at: string | null;
  methodology_version: string | null;
  methodology_sha256_run: string | null;
  methodology_sha256_current: string;
  code_sha256_run: string | null;
  code_sha256_current: string;
  input_release: string | null;
  frozen: boolean;
  composite_level: RuleLevel;
  composite_note: string | null;
  checks: Record<string, boolean>;
  integrity_ok: boolean;
  methodology_file: string;
}

export interface RiskFamilies {
  competencia: number | null;
  concentracion: number | null;
  importe_umbral: number | null;
  temporal: number | null;
  modificaciones: number | null;
  precio: number | null;
}

export interface RiskScore {
  calculable: boolean;
  irc: number | null;
  message?: string;
  reliability?: "baja" | "media";
  reliability_note?: string;
  families: RiskFamilies;
  families_evaluable: number;
  signals_activated: number;
  signals_not_activated: number;
  signals_not_evaluable: number;
  coverage: number;
  data_quality: number;
}

interface RiskBase {
  publication_status: string;
  methodology_version: string;
  disclaimer: string;
}

export interface RiskUnavailable extends RiskBase {
  available: false;
  message?: string;
}

export interface RiskAvailable extends RiskBase {
  available: true;
  preview: boolean;
  run_id: string;
  calculated_at: string;
  interpretation: string;
  score: RiskScore;
  activated: RiskSignal[];
  not_activated: RiskSignal[];
  not_evaluable: RiskSignal[];
  not_evaluable_groups?: { kind: NotEvaluableKind; label: string; indicators: string[] }[];
  breakdown?: RiskBreakdown;
  traceability?: RiskTraceability;
}

export type ProcessRisk = RiskUnavailable | RiskAvailable;


export interface RiskBin { from: number; to: number; n: number; n_low_reliability: number }
export interface RiskDistribution {
  available: boolean;
  publication_status: string;
  disclaimer: string;
  preview?: boolean;
  methodology_version?: string;
  processes?: number;
  calculable?: number;
  not_calculable?: number;
  denominator_label?: string;
  bins?: RiskBin[];
  by_source?: { source: string; processes: number; calculable: number; p50: number | null; p90: number | null }[];
  note?: string;
}

/* ---------- Comunidades autónomas ---------- */

export type RegionStatus = "publicado" | "incorporada_no_publicada" | "fuente_identificada" | "sin_fuente_publicable";
export interface RegionItem {
  code: string;
  name: string;
  status: RegionStatus;
  published_processes: number;
  published_sources: { id: string; label: string }[];
  internal_placsp_entries: number;
  internal_regional_processes?: number;
  internal_regional_sources?: { id: string; label: string; reason: string | null }[];
  regional_source: string | null;
  blockers: string[];
}
export interface RegionsResponse {
  items: RegionItem[];
  note: string;
}


export interface RiskExploreItem {
  id: string;
  source: string;
  source_label: string;
  file_number: string | null;
  title: string | null;
  contracting_body_id: string | null;
  contracting_body_name: string | null;
  is_minor: boolean | null;
  reference_date: string | null;
  reference_date_basis: string | null;
  contract_type: string | null;
  irc: number | null;
  calculable: boolean;
  reliability: "baja" | "media" | null;
  families_evaluable: number;
  families_total: number;
  coverage_ok: boolean;
  data_quality: number | null;
  n_activated: number;
  n_not_activated: number;
  n_not_evaluable: number;
  activated: string[];
  not_evaluable_data: string[];
  not_applicable: string[];
}

interface RiskExploreBase {
  publication_status: string;
  preview: boolean;
  disclaimer: string;
  methodology_version: string;
}

export interface RiskExploreList extends RiskExploreBase {
  total: number;
  page: number;
  page_size: number;
  sort: string;
  items: RiskExploreItem[];
}

export interface RiskExploreStats extends RiskExploreBase {
  processes: number;
  calculable: number;
  not_calculable: number;
  coverage_ok: number;
  by_families_evaluable: { families: number; n: number }[];
  irc_mean: number | null;
  irc_p50: number | null;
  irc_p90: number | null;
  bins: { from: number; to: number; n: number }[];
  by_signal_count: { label: string; min: number; n: number }[];
  indicators: { id: string; activated: number; not_evaluable_data: number; not_applicable: number; evaluated: number }[];
  top_bodies: { id: string; name: string | null; processes: number; with_signal: number; with_multiple: number }[];
  note: string;
}


export interface RiskCompareAvailability {
  budget: boolean;
  award_amount: boolean;
  procedure: boolean;
  contract_type: boolean;
  cpv: boolean;
  date_ok: boolean;
  date_basis: string | null;
  supplier_identified: boolean;
  natural_person: boolean;
}

export interface RiskCompareItem {
  process: {
    id: string; source: string; source_label: string; file_number: string | null; title: string | null;
    contracting_body_id: string | null; contracting_body_name: string | null; contract_type: string | null; procedure: string | null;
    is_minor: boolean | null; reference_date: string | null; reference_date_basis: string | null; status: string | null;
  };
  risk: ProcessRisk;
  availability: RiskCompareAvailability;
}

export interface RiskCompare {
  publication_status: string;
  preview: boolean;
  disclaimer: string;
  methodology_version: string;
  items: RiskCompareItem[];
  missing: string[];
  max: number;
  availability_labels: Record<string, string>;
  shared_activated: string[];
  any_activated: string[];
  same_run: boolean;
  note: string;
}


export interface RiskBodyIndicator {
  id: string; activated: number; not_activated: number; not_evaluable_data: number; not_applicable: number; evaluated: number;
  activation_rate: number | null; missing_data_rate: number | null;
}

export interface RiskBodyAnalysis {
  publication_status: string;
  preview: boolean;
  disclaimer: string;
  methodology_version: string;
  body: { id: string; name: string; n_processes: number; first_year: number | null; last_year: number | null; source_labels: string[] };
  processes: number;
  calculable: number;
  not_calculable: number;
  with_signal: number;
  without_signal: number;
  with_multiple_signals: number;
  signals: number;
  coverage_ok: number;
  evaluable_indicator_share: number;
  irc_mean: number | null;
  irc_p50: number | null;
  irc_p90: number | null;
  bins: { from: number; to: number; n: number }[];
  by_families_evaluable: { families: number; n: number }[];
  by_year: { year: number | null; processes: number; calculable: number; with_signal: number; signals: number; coverage_ok: number;
             irc_mean: number | null; irc_p50: number | null; indicators: RiskBodyIndicator[] }[];
  indicators: RiskBodyIndicator[];
  contributions: { id: string; n_activated: number; mean_intensity: number | null; n_determines_family: number; points: number; share_of_points: number | null }[];
  irc_points_total: number;
  by_type: { is_minor: boolean | null; contract_type: string | null; processes: number; calculable: number; with_signal: number; signals: number;
             irc_mean: number | null; activations: Record<string, number> }[];
  notes: Record<string, string>;
}


export interface SessionUser {
  username: string;
  name: string;
  role: "consulta" | "analista" | "admin";
  role_label: string;
  permissions: string[];
  must_change: boolean;
}

export interface Me {
  user: SessionUser;
  roles: Record<string, { label: string; permissions: string[] }>;
  permission_labels: Record<string, string>;
  irc_publication_status: string;
}

export interface AdminCheck { name: string; status: "ok" | "aviso" | "fallo"; detail: string }
export interface AdminStatus {
  overall: "ok" | "aviso" | "fallo"; checks: AdminCheck[]; version: string; policy_version: string; methodology_version: string;
  irc_publication_status: string; run_id: string | null; users: { total: number; active: number; by_role: Record<string, number> };
  active_sessions: number; exports_today: number; last_backup: { file: string; at: string; bytes: number } | null; generated_at: string;
}
export interface AdminUser { username: string; name: string | null; role: string; role_label: string; active: boolean; created: string | null;
  last_login: string | null; locked: boolean; must_change: boolean }
export interface AdminUsers { items: AdminUser[]; roles: Record<string, { label: string; permissions: string[] }>; permission_labels: Record<string, string> }
export interface AuditEntry { ts: string; event: string; user?: string; role?: string; method?: string; route?: string; path?: string; query?: string;
  status?: number; ms?: number; rid?: string; target?: string; export_id?: string; code?: string; [k: string]: unknown }

/* R011 v2: diagnóstico independiente, fuera del IRC compuesto (GET /processes/{id}/risk/r011). */
export type R011State =
  | "con_antecedentes" | "sin_antecedentes_observados" | "no_evaluable_cobertura" | "datos_insuficientes" | "no_aplica"
  | "sin_antecedentes_cobertura_verificada";
export type R011Kind = "antecedentes" | "ausencia_observada" | "falta_cobertura" | "datos_insuficientes" | "no_aplica" | "verificada" | "desconocido";
export interface R011Reason { code: string; label: string }
export interface R011Coverage { level: string | null; label: string; reasons: R011Reason[] }
export interface R011StateInfo { state: R011State; state_label: string; state_kind: R011Kind; summary: string }
export interface R011Antecedent { ref_date: string; same_buyer: boolean; same_cpv: boolean; published: boolean; process_id: string | null; source_label: string | null }
export interface R011Supplier extends R011StateInfo {
  position: number;
  supplier_id: string | null;
  name: string | null;
  published: boolean;
  identified: boolean;
  is_ute: boolean;
  reasons: R011Reason[];
  history: { prior_total: number | null; prior_same_buyer: number | null; prior_same_cpv: number | null; prior_without_cpv: number | null } | null;
  antecedents: R011Antecedent[];
  antecedents_total: number | null;
  antecedents_shown: number;
}
export interface R011Process extends R011StateInfo {
  reasons: R011Reason[];
  v1_status: string | null;
  ref_date: string | null;
  window: { start: string; end: string } | null;
  buyer: { basis: string | null; basis_label: string | null; coverage: R011Coverage } | null;
  sector: { coverage: R011Coverage } | null;
  n_suppliers: number | null;
  n_identified: number | null;
}
interface R011Base {
  indicator: "R011";
  name: string;
  version: string;
  publication_status: string;
  disclaimer: string;
  candidate_only: boolean;
  included_in_composite: boolean;
  independence_note: string;
  interpretation: string;
  legend: { state: R011State; label: string; kind: R011Kind; summary: string }[];
  verified_available: boolean;
  verified_note: string;
}
export interface R011Unavailable extends R011Base { available: false; message?: string }
export interface R011Available extends R011Base {
  available: true;
  preview: boolean;
  run: { id: string; version: string; buyer_rule: string; buyer_rule_label: string; fingerprint: string; computed_at: string; attestations: number };
  process: R011Process;
  suppliers: R011Supplier[];
}
export type ProcessR011 = R011Unavailable | R011Available;
