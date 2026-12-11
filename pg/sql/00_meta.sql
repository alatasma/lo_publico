-- Metadatos operativos de la base local (idempotente). No contiene datos de contratación.
CREATE SCHEMA IF NOT EXISTS lp_meta;
REVOKE ALL ON SCHEMA lp_meta FROM PUBLIC;
CREATE TABLE IF NOT EXISTS lp_meta.load_log (
  load_id bigserial PRIMARY KEY, loaded_at timestamptz NOT NULL DEFAULT now(),
  schema_name text NOT NULL, table_name text NOT NULL, derived_version text NOT NULL,
  rows_parquet bigint NOT NULL, rows_loaded bigint NOT NULL, input_manifest_sha256 char(64) NOT NULL,
  code_sha256 char(64) NOT NULL, seconds numeric);
CREATE TABLE IF NOT EXISTS lp_meta.code_snapshot (code_sha256 char(64) PRIMARY KEY, taken_at timestamptz NOT NULL DEFAULT now(), files jsonb NOT NULL);
