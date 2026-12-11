-- Extensión: histórico TED 2016–2023 (XML masivo) y enlaces por regla órgano + expediente. Esquema {X}; release base {S}.
-- Regla de enlace (identificación sólida, sin nombres ni similitud):
--   NIF del poder adjudicador en TED (normalizado, persona jurídica)  =  NIF del comprador declarado en PLACSP
--   Y nº de referencia TED normalizado (mayúsculas, sin espacios)       =  nº de expediente PLACSP normalizado.
-- Confianza: 'alta' si el anuncio casa con un único proceso; 'media' si casa con varios (se guardan todos, no se elige).
CREATE SCHEMA {X};
REVOKE ALL ON SCHEMA {X} FROM PUBLIC;
-- {X}.ted_notice_hist se carga desde Parquet por build_ext.py antes de ejecutar este fichero.
ALTER TABLE {X}.ted_notice_hist ADD COLUMN ref_norm text, ADD COLUMN pub_date date;
UPDATE {X}.ted_notice_hist SET ref_norm = nullif(upper(regexp_replace(reference_number, '\s', '', 'g')), ''),
       pub_date = lp_audit.try_date(publication_date);
CREATE INDEX ON {X}.ted_notice_hist (buyer_id, ref_norm);

CREATE TABLE {X}.ted_link_hist (
  process_id text NOT NULL REFERENCES {S}.procurement_process, doc_id text NOT NULL,
  publication_number text, method text NOT NULL CHECK (method = 'organo+expediente'),
  confidence text NOT NULL CHECK (confidence IN ('alta','media')), n_candidates int NOT NULL,
  PRIMARY KEY (process_id, doc_id));
WITH m AS (
  SELECT p.process_id, t.doc_id, t.publication_number
  FROM {X}.ted_notice_hist t
  JOIN {S}.procurement_process p
    ON p.buyer_nif_declared = t.buyer_id
   AND upper(regexp_replace(p.folder_id, '\s', '', 'g')) = t.ref_norm
  WHERE t.parse_error IS NULL AND t.buyer_id IS NOT NULL AND t.ref_norm IS NOT NULL)
INSERT INTO {X}.ted_link_hist
SELECT process_id, doc_id, publication_number, 'organo+expediente',
       CASE WHEN count(*) OVER (PARTITION BY doc_id) = 1 THEN 'alta' ELSE 'media' END, count(*) OVER (PARTITION BY doc_id)
FROM (SELECT DISTINCT * FROM m) d;
ANALYZE {X}.ted_notice_hist; ANALYZE {X}.ted_link_hist;
