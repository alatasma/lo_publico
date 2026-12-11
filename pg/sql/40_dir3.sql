-- Extensión: directorio oficial DIR3 (instantánea {SNAP}) y modelo de dos niveles entidad ⟶ órgano por CÓDIGO (sin nombres).
-- {D}.dir3_unit se carga desde Parquet por build_ext.py. Base: release {S}.
CREATE SCHEMA IF NOT EXISTS {D};
REVOKE ALL ON SCHEMA {D} FROM PUBLIC;
ALTER TABLE {D}.dir3_unit ADD PRIMARY KEY (c_id_ud_organica);
-- 1) unidad declarada por la fuente -> unidad oficial -> unidad principal (nivel entidad del directorio)
CREATE TABLE {D}.entity_official AS
SELECT e.entity_key, e.dir3 declared_dir3, u.c_id_ud_organica IS NOT NULL found_in_dir3,
       u.c_dnm_ud_organica official_name, u.c_id_nivel_admon nivel_admon, u.c_id_tipo_ent_publica tipo_ent_publica,
       u.n_nivel_jerarquico nivel_jerarquico, u.c_id_amb_provincia provincia, u.c_id_estado estado, u.nif_cif official_nif,
       u.c_id_dep_ud_principal principal_dir3, pu.c_dnm_ud_organica principal_name, pu.nif_cif principal_nif,
       e.n_processes
FROM {S}.public_entity e LEFT JOIN {D}.dir3_unit u ON u.c_id_ud_organica = e.dir3
LEFT JOIN {D}.dir3_unit pu ON pu.c_id_ud_organica = u.c_id_dep_ud_principal
WHERE e.key_basis = 'dir3';
ALTER TABLE {D}.entity_official ADD PRIMARY KEY (entity_key);
-- 2) entidad oficial (unidad principal DIR3)
CREATE TABLE {D}.official_entity AS
SELECT u.c_id_ud_organica principal_dir3, u.c_dnm_ud_organica name, u.c_id_nivel_admon nivel_admon, u.c_id_tipo_ent_publica tipo_ent_publica,
       u.c_id_amb_provincia provincia, u.nif_cif nif
FROM {D}.dir3_unit u WHERE u.c_id_ud_organica IN (SELECT principal_dir3 FROM {D}.entity_official WHERE principal_dir3 IS NOT NULL);
ALTER TABLE {D}.official_entity ADD PRIMARY KEY (principal_dir3);
-- 3) órgano de contratación -> entidad oficial: solo si TODAS las unidades DIR3 declaradas para el órgano llevan a la misma
--    unidad principal; si no, queda sin asignar y se listan las observaciones (revisión humana).
CREATE TABLE {D}.body_entity_official AS
WITH o AS (SELECT b.body_key, eo.principal_dir3, sum(b.n_processes) n
           FROM {S}.body_entity_observation b JOIN {D}.entity_official eo USING (entity_key)
           WHERE eo.principal_dir3 IS NOT NULL GROUP BY 1, 2)
SELECT body_key, CASE WHEN count(*) = 1 THEN min(principal_dir3) END principal_dir3,
       CASE WHEN count(*) = 1 THEN 'codigo_dir3_unico' ELSE 'conflicto_varias_entidades' END basis,
       array_agg(principal_dir3 ORDER BY n DESC) candidates, sum(n) n_processes
FROM o GROUP BY body_key;
ALTER TABLE {D}.body_entity_official ADD PRIMARY KEY (body_key);
