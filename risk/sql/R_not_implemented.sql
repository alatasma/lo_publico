-- R005 y R007: definidos pero no implementados en esta versión: 'no_evaluable' para todos, con motivo explícito.
INSERT INTO {S}.signal
SELECT process_id, 'R005', 'no_evaluable', NULL,
       'No evaluable: las fuentes disponibles no informan de los importes de las modificaciones (indicador no implementado en esta versión)', NULL, NULL FROM {S}.proc;
INSERT INTO {S}.signal
SELECT process_id, 'R007', 'no_evaluable', NULL,
       'No evaluable: no hay cantidades, unidades ni objetos normalizados que permitan comparar precios con rigor (indicador no implementado)', NULL, NULL FROM {S}.proc;
