# Síntesis de las fases 4 y 5 de validación del IRC

> **Material interno de investigación.** No forma parte de la capa pública. Fecha: 2026-12-10.
>
> **Alcance:** las fases 4 y 5 son pruebas sobre casos y fuentes concretos. **No constituyen una validación general del IRC.**
>
> **Cómo leer los grupos:**
> - Un *positivo* es un procedimiento señalado por un órgano de control o de competencia. Que esté señalado no prueba una irregularidad.
> - Un *control* es un procedimiento comparable que la fuente no señala. No se presume libre de irregularidades.
> - Una señal del IRC, o de una variante experimental, no prueba fraccionamiento, colusión ni ninguna otra irregularidad.

| | Fase 4 | Fase 5 |
|---|---|---|
| Informe | `10-evaluacion-descriptiva-fase4.md` | `10-evaluacion-descriptiva-fase5-v2.md` (vigente; la v1 se conserva) |
| Material | `validacion/fase4/` (`README.md`, `REPRODUCCION.md`, `HUELLAS_v2.sha256`) | `validacion/fase5/` (`README.md`, `REPRODUCCION.md`, `HUELLAS_v2.sha256`) |
| Fuentes | TCu nº 1.333, 1.331 y 1.337; Consejo de Cuentas de Castilla y León (administración autonómica y diputaciones, 2021); CNMC S/0013/19 y S/0016/21 | Consejo de Cuentas de Castilla y León, contratos menores de 14 ayuntamientos, 2023 (Acuerdo 123/2025) |
| Prerregistro | `validacion/diseno-controles-prerregistro.md` (`a8acfd56…b446`) | `validacion/fase5/prereg_f5.md` (`bd1d0d28…41b4de`) |

**Ejecución evaluada en ambas fases:** `lp_risk_run_20261209t032937z` (`irc-0.3.0-experimental`), sin recalcular ni modificar.
Las selecciones de controles se congelaron antes de consultar puntuaciones.

## 1. Evidencia favorable

**R009 en la muestra de la CNMC (fase 4, H1; TCu nº 1.333):**
- Se activa en 9 de 16 positivos y en 0 de 14 controles en cada uno de los dos grupos de control.
- Los contratos que R009 agrupa coinciden con los que señala el Tribunal: mismo proveedor, objeto parecido y menos de 45 días.

**Alcance de esta evidencia:**
- Es una sola entidad y un solo año.
- La señal procede de dos cadenas, una de ellas de 9 contratos.
- Hay que leerla como evidencia de un caso, no como prueba de que R009 detecte el fraccionamiento en general.

## 2. Evidencia desfavorable o no concluyente

**Réplica municipal de R009 (fase 5):**
- De los 73 contratos señalados por el Consejo, 39 se localizaron con correspondencia exacta (12 de 17 cadenas). 30 tienen IRC
  calculable y 19 tienen R009 evaluable.
- R009 se activa en 2 de 19, frente a 1 de 60 (controles del mismo ayuntamiento), 0 de 30 (otros ayuntamientos) y 2 de 1.134 (resto
  de menores de los mismos órganos).
- Las dos activaciones pertenecen a una sola cadena de La Bañeza. Dependen de un contrato que el Consejo revisó y no incluyó en ella.
- **R009 no reproduce en este ámbito el resultado observado en la CNMC.**
- La diferencia de IRC entre señalados y controles procede íntegramente de R004 (10 de 39), que mide cercanía al umbral. Es en
  parte mecánica, porque el Consejo señala pares cuya suma supera el umbral.

**Sensibilidad de R009 (fase 5; 96 variantes calculadas fuera del IRC):**
- La regla original se replicó en 73.707 de 73.707 procesos.
- La ventana temporal, el umbral de similitud y el descuento de compras recurrentes no cambian la conclusión.
- La variante de dos contratos no es evidencia independiente, por dos motivos:
  - reproduce el criterio con el que el Consejo formó las cadenas;
  - dos de sus cinco cadenas son posibles registros duplicados.
- Eliminar la exigencia de mismo proveedor dispara las activaciones en todos los grupos de control.
- **Decisión de 2026-12-10:** no se modifica R009 ni el IRC a partir de estos resultados.

**Fiscalizaciones ordinarias (fase 4, H2; 4 casos, 219 positivos):**
- No hay diferencia descriptiva en R001, R008 ni en el IRC total.
- En los hallazgos de concurrencia, los positivos puntúan por debajo de sus controles.
- Es el resultado más repetido: aparece en 4 casos y en 3 niveles administrativos.

**Otros resultados que no apoyan la capacidad de detección:**
- **Fraccionamiento en los menores de alimentos (fase 4, H1b):** R009 y R004 se activan igual en los controles del mismo comprador.
  Reflejan cómo compra el órgano, no la conducta investigada.
- **Colusión con muchas ofertas (fase 4, H3):** la única diferencia, en R006, la causan las tandas de adjudicación del comprador.
  R001 no puede activarse con unas 32 ofertas por licitación.

## 3. Limitaciones de alcance

- **Casos independientes:**
  - H1 es una entidad y un año; H3 es un comprador;
  - la fase 5 tiene 12 cadenas localizadas (10 si se colapsan los posibles duplicados) y una sola con señal;
  - los controles se comparten entre positivos;
  - no hay inferencia estadística.
- **Cobertura de datos:**
  - no hay menores de la CNMC anteriores a 2017;
  - dos ayuntamientos auditados (22 contratos señalados) no publican sus menores como datos abiertos;
  - R005 y R007 no están implementados;
  - R004 y R009 solo se aplican a contratos menores.
- **Disponibilidad del adjudicatario:**
  - el 51 % de los señalados localizados en la fase 5 no tiene adjudicatario en la base, así que R009 no puede evaluarlos;
  - R010 no es evaluable en el 44–72 % de los casos según el grupo.
- **Criterios documentales frente a reglas automáticas:**
  - el Consejo agrupa por unidad funcional del gasto, aunque cambien el proveedor o el objeto, y con fechas alejadas;
  - R009 exige mismo proveedor, objeto parecido y cercanía temporal;
  - los informes señalan "al menos" ciertos casos, así que los controles pueden contener irregularidades no detectadas;
  - los propios informes contienen errores de edición.
- **Implementación:** la similitud de objeto de R009 trata las letras acentuadas y la ñ como separadores (colación `C` de la base).
  Afecta por igual a todos los grupos.

## 4. Conclusiones

1. La única evidencia favorable a R009 procede de un caso: la CNMC en 2017. No se ha reproducido en el ámbito municipal.
2. El límite de R009 frente al criterio del Consejo es conceptual y de disponibilidad de datos, no de parámetros.
3. R004 indica cercanía al umbral, no fraccionamiento.
4. En estas fuentes, el IRC no capta las irregularidades de las fiscalizaciones ordinarias ni la colusión con muchas ofertas.
5. Estas fases no autorizan a presentar el IRC como validado. Cualquier cambio de reglas exigiría una validación nueva, prerregistrada,
   sobre datos que no hayan motivado la variante.

## 5. Trazabilidad y protección de datos

- **Reproducibilidad.** Ambas fases son reproducibles con los scripts de sus directorios, siguiendo los pasos de `REPRODUCCION.md`:
  - el 2026-12-10 se regeneraron byte a byte la selección de controles y la tabla de la fase 4;
  - y, en la fase 5, el texto del informe, las correspondencias, los análisis, las tablas y la sensibilidad;
  - la selección de la fase 5 se comprobó por contenido, porque su huella byte a byte depende del orden accidental de claves de un
    conjunto de Python.
- **Dependencias externas.** La reproducción completa requiere la ejecución del IRC y las vistas de la base en el estado de la fase.
  Las entradas con NIF, claves de proveedor o nombres no están en el proyecto; sus huellas están documentadas.
  - No se ha copiado la base ni el esquema de la ejecución.
  - Conservar ese esquema es una decisión aparte, que requiere justificación operativa, autorización de acceso y garantías de
    protección de datos.
- **Incidencia de protección de datos.** El 2026-12-10 se retiró del material de la fase 5 un fichero derivado del Anexo 1 que
  identificaba adjudicatarios en 7 descripciones de objeto. El registro está en `validacion/fase5/README.md` y no reproduce los nombres.
