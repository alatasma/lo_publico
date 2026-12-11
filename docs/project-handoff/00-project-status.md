# 00 — Estado real del proyecto (resumen ejecutivo)

**Fecha de la auditoría:** 2026-12-09 (13:00–14:30 CET) · **Tipo:** solo inspección. No se ha modificado código, datos, base de datos ni configuración.
**Raíz del proyecto:** `/Users/andres/Documents/lo publico` (todas las rutas de estos documentos son relativas a ella).

Leyenda: **V** = verificado hoy · **VD** = verificado en un documento del proyecto, no repetido hoy · **NV** = no verificado.

## Qué es LO PÚBLICO

Infraestructura abierta para adquirir, conservar, normalizar y mostrar datos de contratación pública española. Lema que muestra la web:
**"El dinero público, a la vista de todos."** (V, cabecera del portal). Empezó con Andalucía como primer módulo territorial
(`README.md`, fase 1) y, a fecha de hoy, el portal local ya muestra 13 territorios.

## Fotografía en una tabla

| Ámbito | Estado real | Fuente de la afirmación |
|---|---|---|
| Repositorio Git | Existe, **0 commits**, todo sin seguimiento (`??`) en la rama `main` | V (`git status`) |
| Conectores | 2: `connector-es-andalucia` (PLACSP, Junta, TED, DIR3) y `connector-es-ccaa` (29 fuentes YAML autonómicas/municipales) | V |
| Datos RAW | 31 GB en `data/raw` (PLACSP 12 GB, TED 16 GB, CCAA 1,9 GB, Junta 0,8 GB) | V (`du`) |
| PostgreSQL | 17.12 local, sin TCP, base `lopublico_v3` de **263 GB**, 26 esquemas, 280 tablas/vistas | V |
| 27.460.165 registros | **Siguen ahí**: `lp_mirror_v3` suma exactamente 27.460.165 filas. Pero la base ha crecido mucho desde entonces (v4 nacional, CCAA, IRC) | V (count exacto) |
| Capa pública | `lp_public_v2`: **3.564.858 procesos** de 25 fuentes y 13 territorios. Es la que usa la API | V |
| Portal web | Next.js + FastAPI, **funcionando en local** (127.0.0.1:3000 / :8765) con datos reales; estaba en marcha desde las 06:09 de hoy | V |
| IRC (índice de riesgo) | **Implementado y calculado** (8 de 10 indicadores; R005 y R007 no calculables). Estado `VISTA_PREVIA_INTERNA`: visible en el portal local con aviso, **no autorizado para publicación externa** | V |
| Publicación externa | **No existe.** Todo escucha en 127.0.0.1. `external_publication_enabled: false` | V |
| Pruebas | Conectores 41/41 ✔ · backend 59 ✔ + 1 omitida · IRC (sintético) **no ejecutadas** (escriben en la BD) | V |
| Seguridad del equipo | **FileVault desactivado** (comprobado hoy). Copia de la clave de seudonimización: no verificable | V / NV |
| Licencias | Junta de Andalucía (2 conjuntos) y otras 23 fuentes autonómicas/municipales **AUTORIZADO** (más INE e IGN); PLACSP, TED, DIR3 y 6 fuentes autonómicas **PENDIENTE**; Registro de Contratos y SiREC **NO_PUBLICABLE** | V (política + BD) |

## Terminado, probado, pendiente

**Hecho y probado (con evidencia hoy):**
- Adquisición reproducible con procedencia (`data/metadata/downloads.jsonl`) y tests de conector (41 en verde).
- Carga 1:1 de la versión v3 en PostgreSQL (27.460.165 filas) y release modelada `lp_r2026_12_v3` con PK/FK/CHECK.
- Capa pública con rol de solo lectura `lopublico_app`, doble barrera de publicación (vistas filtradas por política + proyección de campos en la API).
- API REST de solo lectura (21 endpoints GET) y portal con 13 rutas que devuelven 200 con datos reales.

**Hecho pero con verificación incompleta o desactualizada:**
- Auditoría de 49 comprobaciones: último resultado 49/49 (2026-12-08) **solo sobre v3 (Andalucía)**; no se ha repetido sobre v4 ni sobre CCAA.
- IRC: el código y la ejecución existen; las pruebas sintéticas no se han ejecutado en esta auditoría; **no hay validación con casos reales** ni revisión jurídica.
- Fuentes autonómicas: integradas y visibles; varias con licencia "AUTORIZADO" que sus propios documentos califican de dudosa (ver `04-security-and-legal.md`).

**Diseñado/documentado pero no hecho:**
- Publicación externa (despliegue, revisión de seguridad, condiciones legales).
- Validación del IRC con casos conocidos; procedimiento de alegaciones.
- Semántica de importes para poder sumar (acuerdos marco, lotes, duplicados).
- Cartas a la Junta (Registro de Contratos/SiREC) y a la DGPE (PLACSP): redactadas en `docs/audit/cartas/`, **no consta envío**.

**No existe:**
- Commits en Git, CI, fichero `LICENSE`, autenticación de usuarios, descargas masivas, mapa municipal, despliegue público.

## Las 5 cosas que debe saber quien continúe

1. **La documentación está desfasada respecto al estado real** en varios puntos (IRC "no publicado", "solo Andalucía", métricas de rendimiento con 825 k procesos). Ver lista completa en `HANDOFF.md` §6. Lo que dicen la base de datos y la política vigente prevalece.
2. **No sumar importes como gasto.** Es una regla del proyecto (acuerdos marco, lotes, importes repetidos sin resolver).
3. **PLACSP está cargado a escala nacional (5,38 M procesos) pero no es publicable** hasta que la DGPE responda.
4. **Nada está en Git.** Un fallo de disco o un borrado accidental perdería todo el código. FileVault está apagado.
5. **El disco va justo:** `data/` ocupa 314 GB, la BD 263 GB, quedan 256 GB libres; ~200 GB son esquemas superados (ejecuciones antiguas del IRC, espejos CCAA intermedios) cuyo borrado requiere autorización.

Siguiente paso recomendado: ver `06-decisions-and-roadmap.md` §2 (primer bloque: hacer el primer commit y poner en orden la documentación, antes de cualquier funcionalidad nueva).
