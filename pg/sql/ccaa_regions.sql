-- Tabla de referencia: provincia INE (2 dígitos) y NUTS2 → comunidad/ciudad autónoma (códigos INE de CCAA y códigos cortos del proyecto)
CREATE SCHEMA IF NOT EXISTS lp_ref;
REVOKE ALL ON SCHEMA lp_ref FROM PUBLIC;
CREATE TABLE IF NOT EXISTS lp_ref.ccaa (code text PRIMARY KEY, ine char(2) NOT NULL UNIQUE, nuts2 text NOT NULL UNIQUE, name text NOT NULL);
INSERT INTO lp_ref.ccaa VALUES
 ('AN','01','ES61','Andalucía'),('AR','02','ES24','Aragón'),('AS','03','ES12','Principado de Asturias'),('IB','04','ES53','Illes Balears'),
 ('CN','05','ES70','Canarias'),('CB','06','ES13','Cantabria'),('CL','07','ES41','Castilla y León'),('CM','08','ES42','Castilla-La Mancha'),
 ('CT','09','ES51','Cataluña'),('VC','10','ES52','Comunitat Valenciana'),('EX','11','ES43','Extremadura'),('GA','12','ES11','Galicia'),
 ('MD','13','ES30','Comunidad de Madrid'),('MC','14','ES62','Región de Murcia'),('NC','15','ES22','Comunidad Foral de Navarra'),
 ('PV','16','ES21','País Vasco'),('RI','17','ES23','La Rioja'),('CE','18','ES63','Ciudad Autónoma de Ceuta'),('ML','19','ES64','Ciudad Autónoma de Melilla')
ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS lp_ref.province (ine char(2) PRIMARY KEY, ccaa_code text NOT NULL REFERENCES lp_ref.ccaa, name text NOT NULL);
INSERT INTO lp_ref.province VALUES
 ('04','AN','Almería'),('11','AN','Cádiz'),('14','AN','Córdoba'),('18','AN','Granada'),('21','AN','Huelva'),('23','AN','Jaén'),('29','AN','Málaga'),('41','AN','Sevilla'),
 ('22','AR','Huesca'),('44','AR','Teruel'),('50','AR','Zaragoza'),('33','AS','Asturias'),('07','IB','Illes Balears'),('35','CN','Las Palmas'),('38','CN','Santa Cruz de Tenerife'),
 ('39','CB','Cantabria'),('05','CL','Ávila'),('09','CL','Burgos'),('24','CL','León'),('34','CL','Palencia'),('37','CL','Salamanca'),('40','CL','Segovia'),('42','CL','Soria'),
 ('47','CL','Valladolid'),('49','CL','Zamora'),('02','CM','Albacete'),('13','CM','Ciudad Real'),('16','CM','Cuenca'),('19','CM','Guadalajara'),('45','CM','Toledo'),
 ('08','CT','Barcelona'),('17','CT','Girona'),('25','CT','Lleida'),('43','CT','Tarragona'),('03','VC','Alicante/Alacant'),('12','VC','Castellón/Castelló'),('46','VC','Valencia/València'),
 ('06','EX','Badajoz'),('10','EX','Cáceres'),('15','GA','A Coruña'),('27','GA','Lugo'),('32','GA','Ourense'),('36','GA','Pontevedra'),('28','MD','Madrid'),
 ('30','MC','Murcia'),('31','NC','Navarra'),('01','PV','Araba/Álava'),('20','PV','Gipuzkoa'),('48','PV','Bizkaia'),('26','RI','La Rioja'),('51','CE','Ceuta'),('52','ML','Melilla')
ON CONFLICT DO NOTHING;
