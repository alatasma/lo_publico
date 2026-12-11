# Fase 6 — Preparación operativa para un piloto controlado

Fecha: 2026-12-10. Material interno. Guía de uso: `docs/operacion/README.md`.

## Decisiones del responsable (2026-12-10)

- Acceso solo desde este equipo.
- Usuarios, sesiones y auditoría en ficheros locales 0600. La base sigue siendo de solo lectura para la aplicación.
- Perfiles Consulta / Analista / Administrador.
- Copias cifradas con contraseña.

## Ajustes autorizados

- **Periodo en el análisis por órgano.** Un selector único aplica el mismo intervalo a las cifras, los gráficos, las tablas, la comparación entre periodos y las exportaciones. Para la tabla de expedientes se añaden `year_from` y `year_to` en `/risk/explore`.
- **Importes en las evidencias.** Pasan a euros con dos decimales y formato español (por ejemplo, 65.388,09 €), con la misma regla en pantalla y en PDF.

## Implementado

| Área | Qué hay |
|---|---|
| Usuarios y permisos | `auth.py`: contraseñas con scrypt (mínimo 12 caracteres), bloqueo tras 5 fallos, cambio obligatorio de la contraseña inicial y protección del último administrador. Herramienta `scripts/users.py` y panel de administración |
| Sesiones | Token de 256 bits en cookie HttpOnly y SameSite=Strict; en disco solo su SHA-256. Caducan a los 30 minutos de inactividad y a las 8 horas. Se revocan al cambiar perfil, contraseña o estado |
| API | Sesión obligatoria salvo `/health` y el inicio de sesión. Permisos por ruta (`datos`, `irc`, `exportar_irc`, `admin`). Campos del IRC retirados para el perfil Consulta. `/api/docs` solo para administración. Comprobación de origen en las operaciones que modifican algo. Cabeceras de seguridad. Límite de exportaciones por usuario |
| Auditoría | `audit.py`: JSONL 0600 con cadena de huellas verificable y bloqueo entre procesos. Registra accesos, consultas relevantes con parámetros, inicios de sesión, accesos denegados, exportaciones con usuario, cambios de usuarios, copias y restauraciones. Sin contraseñas, tokens ni claves internas |
| Errores | Identificador de petición en cada respuesta y en cada error, con códigos (`auth_required`, `forbidden_role`, `must_change_password`, `query_timeout`, `db_unavailable`…). Las sesiones caducadas llevan a la página de acceso. Cada perfil recibe un aviso claro sobre lo que no puede ver |
| Rendimiento | Pruebas de carga contra el servidor real. Las respuestas que dependen del perfil no entran en la caché compartida de Next |
| Instalación | `scripts/install.sh` (con `--check`) y dependencias fijadas: `requirements.txt` y `requirements-dev.txt` |
| Copias | `scripts/backup.py`: crear, verificar, restaurar en un directorio vacío y reponer el estado con copia del estado anterior |
| Salud | `scripts/healthcheck.py` y `/admin/status` |
| Experiencia de uso | Acceso, «Mi cuenta», menú de usuario, navegación según el perfil, administración, página de acceso sin elementos que requieran sesión, fechas legibles e icono |

## Incidencias encontradas y corregidas durante la entrega

- **Clave interna en la auditoría.** Con una URL antigua de empresa, la auditoría guardaba la clave interna en la ruta. Ahora la sustituye por la referencia opaca. Las 4 entradas que ya existían, generadas por las pruebas, se sanearon y la cadena se recalculó antes del inicio del piloto. El evento `auditoria_saneada` deja constancia.
- **Redirección a otro host.** La redirección de acceso iba a `localhost` en lugar de `127.0.0.1`, lo que separaba la cookie entre dos hosts. Se resolvió desde el layout del servidor.
- **Bucles de redirección.** Ocurrían en la página de acceso, con sesión caducada, y en «Mi cuenta», con cambio obligatorio de contraseña. Corregidos.
- **Cadena de auditoría entre procesos.** La API y `users.py` podían romperla al escribir a la vez. Ahora se usa un bloqueo de fichero y la última huella se lee del propio fichero.
- **Prueba de carga inestable.** Compartía el cupo de exportaciones con otras pruebas; ahora tiene usuario propio.

## Qué no cambia

Reglas, umbrales, metodología, política de publicación (huella `5275392…`), ejecución congelada (9.479.853 puntuaciones) y estado del IRC (`VISTA_PREVIA_INTERNA`). Sin migraciones nuevas.

## Pruebas

| Suite | Resultado |
|---|---|
| Backend | 190 superadas y 1 omitida |
| Nuevas en backend: perfiles, sesiones, CSRF, almacenamiento, auditoría, administración, ajustes | 24, en `test_phase6_ops.py` |
| Nuevas en backend: herramientas (copias, manipulación, restauración, instalación, salud, usuarios) | 7, en `test_phase6_ops_tools.py` |
| Interfaz y carga | 39 superadas, incluidas 7 de acceso y administración y 3 de concurrencia |

Con 33 peticiones simultáneas (12 en paralelo), el total fue de 1,2 s y el p95 de 0,85 s, sin errores. El límite de exportaciones se respeta bajo concurrencia.
