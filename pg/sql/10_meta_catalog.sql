-- Catálogo de procedencia (lp_meta) derivado de data/metadata/downloads.jsonl y runs/*.json, cargados en bruto por build_model.py
-- en lp_meta.download_log_raw / lp_meta.run_raw (jsonb). Idempotente: solo inserta lo que falte (nunca borra ni actualiza).
CREATE TABLE IF NOT EXISTS lp_meta.source (
  source_id text PRIMARY KEY, name text NOT NULL, publisher text, landing_url text,
  license_text text, license_regime text NOT NULL,
  reuse_status text NOT NULL CHECK (reuse_status IN ('permitida','condicionada','sin_licencia_explicita','pendiente_autorizacion','no_aplica')),
  redistribution_allowed boolean NOT NULL DEFAULT false,   -- false hasta aclaración legal (ver docs/audit/06-licencias…)
  coverage_note text);
CREATE TABLE IF NOT EXISTS lp_meta.ingestion_run (
  run_id text PRIMARY KEY, started_at timestamptz, finished_at timestamptz, connector text NOT NULL, detail jsonb);
CREATE TABLE IF NOT EXISTS lp_meta.raw_file (
  raw_sha256 char(64) PRIMARY KEY, source_id text NOT NULL REFERENCES lp_meta.source, period text, local_path text NOT NULL,
  download_url text, etag text, last_modified text, size_bytes bigint, record_count bigint, validation_status text,
  first_run_id text REFERENCES lp_meta.ingestion_run, downloaded_at timestamptz, n_download_events int NOT NULL);
CREATE TABLE IF NOT EXISTS lp_meta.release (
  release_id text PRIMARY KEY, schema_name text NOT NULL UNIQUE, derived_version text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
  code_sha256 char(64) NOT NULL REFERENCES lp_meta.code_snapshot, parser_versions jsonb NOT NULL, input_manifest_sha256 char(64) NOT NULL,
  raw_inventory_sha256 char(64) NOT NULL, audit_results jsonb,
  status text NOT NULL CHECK (status IN ('en_construccion','candidata','vigente','retirada')), notes text);

INSERT INTO lp_meta.ingestion_run (run_id, started_at, finished_at, connector, detail)
SELECT r.doc->>'run_id', (r.doc->>'started_at')::timestamptz, (r.doc->>'finished_at')::timestamptz, 'connector-es-andalucia', r.doc
FROM lp_meta.run_raw r WHERE r.doc ? 'run_id'
ON CONFLICT DO NOTHING;
-- ejecuciones citadas en downloads.jsonl sin fichero runs/*.json (p. ej. descargas de auditoría): se registran sin detalle
INSERT INTO lp_meta.ingestion_run (run_id, started_at, connector, detail)
SELECT d.doc->>'run_id', min((d.doc->>'requested_at')::timestamptz), 'connector-es-andalucia/audit', jsonb_build_object('nota','sin runs/*.json')
FROM lp_meta.download_log_raw d WHERE d.doc->>'run_id' IS NOT NULL GROUP BY 1
ON CONFLICT DO NOTHING;

INSERT INTO lp_meta.source (source_id, name, landing_url, license_text, license_regime, reuse_status, redistribution_allowed, coverage_note)
SELECT DISTINCT ON (doc->>'source_id') doc->>'source_id', coalesce(doc->>'source_name', doc->>'source_id'), doc->>'original_url', doc->>'license',
  CASE WHEN doc->>'source_id' LIKE 'junta_%' THEN 'CC-BY-4.0'
       WHEN doc->>'source_id' LIKE 'placsp_%' THEN 'Ley 37/2007 + RD 1495/2011 (modalidad general, sin licencia tipo explícita)'
       WHEN doc->>'source_id' LIKE 'ted_%' THEN 'Decisión 2011/833/UE'
       WHEN doc->>'source_id' LIKE 'ine_%' THEN 'INE aviso legal (reutilización citando la fuente)'
       WHEN doc->>'source_id' LIKE 'legal_%' THEN 'copia de referencia de texto legal'
       ELSE 'sin determinar' END,
  CASE WHEN doc->>'source_id' LIKE 'junta_%' OR doc->>'source_id' LIKE 'ted_%' OR doc->>'source_id' LIKE 'ine_%' THEN 'permitida'
       WHEN doc->>'source_id' LIKE 'placsp_%' THEN 'sin_licencia_explicita'
       WHEN doc->>'source_id' LIKE 'legal_%' THEN 'no_aplica' ELSE 'pendiente_autorizacion' END,
  false,
  CASE WHEN doc->>'source_id' LIKE 'placsp_%' THEN 'No redistribuir originales ni derivados hasta aclarar condiciones (decisión 2026-12-08).' END
FROM lp_meta.download_log_raw ORDER BY doc->>'source_id', doc->>'requested_at' DESC
ON CONFLICT DO NOTHING;

INSERT INTO lp_meta.raw_file (raw_sha256, source_id, period, local_path, download_url, etag, last_modified, size_bytes, record_count,
                              validation_status, first_run_id, downloaded_at, n_download_events)
SELECT DISTINCT ON (doc->>'sha256') doc->>'sha256', doc->>'source_id', doc->>'period', doc->>'local_path', doc->>'download_url',
       doc->>'etag', doc->>'last_modified', (doc->>'size_bytes')::bigint, (doc->>'record_count')::bigint, doc->>'validation_status',
       doc->>'run_id', coalesce(doc->>'downloaded_at', doc->>'requested_at')::timestamptz, count(*) OVER (PARTITION BY doc->>'sha256')
FROM lp_meta.download_log_raw WHERE doc->>'sha256' ~ '^[0-9a-f]{64}$'
ORDER BY doc->>'sha256', doc->>'requested_at'
ON CONFLICT DO NOTHING;
