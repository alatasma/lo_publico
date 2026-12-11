# IRC — presentación y estado de publicación (fases 6–7)

## Estado actual (verificado 2026-12-09): **VISTA_PREVIA_INTERNA — NO PUBLICADO EXTERNAMENTE**
- `config/publication-policy.yaml` → `features.irc: VISTA_PREVIA_INTERNA` (decisión del responsable del 2026-12-08, "ver el IRC en la web").
- `lp_public_v2.mv_risk_*` **contiene resultados** (3.565.269 filas de puntuación; ejecución `20261209T032937Z`, `irc-0.3.0-experimental`,
  calculada sobre `lp_rel`: 9.479.853 procesos de todas las fuentes, publicables o no). Solo se muestran para procesos de fuentes publicables.
- El portal **local** muestra el análisis en la ficha, el histograma en la portada y los filtros por IRC, siempre con el aviso
  "vista previa interna — no publicable". Con `LOPUBLICO_EXTERNAL_PUBLICATION=1` la API responde 403.
- El test que comprueba las vistas vacías con `PENDIENTE` se **omite** en este entorno (la política no está en `PENDIENTE`).
- Nada de esto es una publicación: la web solo escucha en 127.0.0.1. El IRC **no está validado** (requisitos abajo).
- La metodología es pública: `/api/v1/risk/methodology` y la página de metodología del portal.
- Los resultados se calculan internamente (`lp_risk_run_*`), incluidas las fuentes no publicables, para que las comparaciones sean completas.

## Vista previa interna (para revisión)
Con `features.irc: VISTA_PREVIA_INTERNA`, `.venv/bin/python -I app/db/migrate.py` y después `risk/publish.py`, la ficha muestra el
análisis con un aviso visible de "vista previa interna, no publicable":
- solo con `LOPUBLICO_EXTERNAL_PUBLICATION=0` (si no, la API responde 403);
- solo para procesos de fuentes publicables.

Vuelta atrás (decisión del responsable; modifica la base de datos): poner `PENDIENTE`, ejecutar `migrate.py` y `publish.py` (las vistas se vacían).

## Presentación en la ficha ("Análisis de señales de riesgo")
- Aviso permanente: no determina ilegalidad ni corrupción.
- IRC (o "Índice no calculable: información insuficiente"), con la calidad de los datos y la cobertura **por separado**.
- Indicadores activados, no activados y no evaluables, cada uno con su explicación, evidencia y grupo de comparación.
- Versión de la metodología, identificador de la ejecución y fecha de cálculo.
- Lenguaje neutral: "señal estadística detectada", "patrón que merece revisión", "concentración inusual", "información insuficiente",
  "resultado no concluyente".

## Requisitos para pasar a AUTORIZADO (decisión del responsable, no automática)
1. Validación con un conjunto de expedientes de resultado conocido (informes de la Cámara de Cuentas o del Tribunal de Cuentas,
   resoluciones de tribunales de recursos contractuales, auditorías) y estimación de la precisión por indicador.
2. Revisión jurídica:
   - protección de datos y del honor de terceros (las señales recaen indirectamente en proveedores y órganos identificables);
   - redacción de los avisos;
   - procedimiento de rectificación.
3. Revisión de umbrales y grupos de comparación por especialistas en contratación pública.
4. Procedimiento de alegaciones y corrección publicado.
5. Una decisión documentada en la política (versión nueva), y tests en verde.
