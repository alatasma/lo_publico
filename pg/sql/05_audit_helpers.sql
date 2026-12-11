-- Funciones auxiliares de auditoría (equivalentes a TRY_CAST de DuckDB: devuelven NULL si el valor no es convertible).
CREATE SCHEMA IF NOT EXISTS lp_audit;
REVOKE ALL ON SCHEMA lp_audit FROM PUBLIC;
CREATE OR REPLACE FUNCTION lp_audit.try_date(t text) RETURNS date LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN RETURN t::date; EXCEPTION WHEN others THEN RETURN NULL; END $$;
CREATE OR REPLACE FUNCTION lp_audit.try_int(t text) RETURNS integer LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN RETURN t::integer; EXCEPTION WHEN others THEN RETURN NULL; END $$;
CREATE OR REPLACE FUNCTION lp_audit.try_double(t text) RETURNS double precision LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN RETURN t::double precision; EXCEPTION WHEN others THEN RETURN NULL; END $$;
