# LO PÚBLICO — operación del piloto controlado

Uso **solo desde este equipo**: web en http://127.0.0.1:3000 y API en 127.0.0.1:8765. El IRC es una **vista previa interna** y no se
publica fuera del equipo. Todas las órdenes se ejecutan desde la carpeta del proyecto.

## 1. Instalar o comprobar

```bash
scripts/install.sh --check      # solo comprueba (no cambia nada)
scripts/install.sh              # dependencias fijadas, web, directorios privados (0700) y migraciones
```

**Requisitos:**
- Python 3.12, Node.js 20 o superior, OpenSSL y PostgreSQL 17.
- El clúster de datos ya construido. La base no se reconstruye en la instalación.

**Si se instala en otro equipo**, restaure primero el estado de la copia: `scripts/backup.py restore <copia> --apply-state`. Así se conservan los usuarios y la clave de los identificadores opacos.

## 2. Primer administrador y usuarios

```bash
.venv/bin/python -I scripts/users.py add <usuario> --role admin     # pide la contraseña (mínimo 12 caracteres)
```

Después, el administrador gestiona las cuentas desde **Administración** en la web: crear, cambiar perfil, desactivar, desbloquear y restablecer contraseña.

**Perfiles:**

| Perfil | Puede |
|---|---|
| Consulta | Ver el portal de datos públicos. No ve el IRC |
| Analista | Lo anterior, más el IRC: explorador, fichas, comparación, análisis por órgano y exportaciones |
| Administrador | Lo anterior, más usuarios, auditoría, estado del servicio y documentación de la API |

**Contraseñas y sesiones:**
- **Contraseña inicial:** debe cambiarse en el primer acceso.
- **Bloqueo:** 5 intentos fallidos bloquean la cuenta 15 minutos.
- **Sesión:** se cierra tras 30 minutos de inactividad y, como máximo, a las 8 horas.
- **Cierre forzoso:** al cambiar el perfil o la contraseña, o al desactivar al usuario, se cierran sus sesiones.

## 3. Arrancar, parar y comprobar

```bash
scripts/pg.sh start && scripts/app.sh start
scripts/app.sh status | stop
.venv/bin/python -I scripts/healthcheck.py     # 0 ok · 1 avisos · 2 fallos
```

La comprobación de salud revisa:
- que la API y la web responden;
- que la base está en solo lectura;
- la integridad de la ejecución del IRC (metodología y código idénticos a los del cálculo);
- la cadena de la auditoría;
- el espacio en disco;
- la antigüedad de la última copia;
- que la publicación externa está desactivada.

## 4. Copias de seguridad y recuperación

```bash
.venv/bin/python -I scripts/backup.py create                 # en data/backups; pide la contraseña de la copia
.venv/bin/python -I scripts/backup.py verify <copia.enc>     # comprueba todas las huellas
.venv/bin/python -I scripts/backup.py restore <copia.enc> --target <directorio vacío>
.venv/bin/python -I scripts/backup.py restore <copia.enc> --apply-state   # repone usuarios, clave, auditoría y registros
```

**Cifrado:** AES-256 con PBKDF2 (600.000 iteraciones). La contraseña no se guarda: anótela en un gestor de contraseñas. Copie el fichero `.enc` fuera del equipo.

**Contenido:**
- código y configuración;
- usuarios (solo las huellas de las contraseñas) y clave de los identificadores opacos;
- auditoría y registros;
- definición de la base y metadatos de las ejecuciones.

**No incluye:**
- los datos de la base, que se regeneran desde las fuentes;
- los datos de la ejecución congelada, que contienen claves de proveedor y requieren autorización expresa;
- la clave de seudonimización, que tiene su propio procedimiento: `scripts/pseudonym_key_backup.sh`.

**Frecuencia recomendada:** una copia semanal y otra antes de cualquier cambio. La comprobación de salud avisa a partir de 7 días.

## 5. Auditoría

Se registran accesos, consultas del IRC con sus parámetros, inicios de sesión (incluidos los fallidos), accesos denegados, exportaciones, cambios de usuarios, copias y restauraciones.

**Dónde:** `data/app-run/audit/` (fichero 0600). Se consulta en **Administración → Registro de auditoría**.

**Cadena de huellas:** cualquier alteración se detecta con `scripts/users.py verify-audit`, y también en el panel.

**Qué no se registra:** contraseñas, tokens ni claves internas de proveedor. Si alguien usa una URL antigua con clave, se anota su referencia opaca.

## 6. Incidencias frecuentes

| Síntoma | Qué hacer |
|---|---|
| «La base de datos local no está disponible» | `scripts/pg.sh start` |
| La web no carga | `scripts/app.sh status`, después `scripts/app.sh stop && scripts/app.sh start`. Registros en `data/app-run/web.log` y `api.log` |
| «Cuenta bloqueada» | El administrador la desbloquea en Administración, o se espera 15 minutos |
| Nadie puede entrar (sin administradores) | `scripts/users.py add <usuario> --role admin` |
| «Máximo 30 exportaciones por minuto» | Esperar un minuto (límite por usuario) |
| Comprobación de salud con fallo en «Ejecución del IRC» | **No usar el IRC.** La metodología o el código no coinciden con los del cálculo; avisar al responsable |
| Los errores muestran una referencia | Buscarla en Administración → auditoría (columna Ref.) o en `data/app-run/api.log` |

## 7. Comprobación operativa final (antes y después del piloto)

Con la aplicación en marcha:

```bash
.venv/bin/python -I scripts/final_check.py
```

La comprobación:
- verifica las condiciones del piloto: sin publicación externa, IRC en vista previa, solo 127.0.0.1 y PostgreSQL sin TCP;
- inicia sesión de verdad con su cuenta de administrador;
- comprueba los permisos de los tres perfiles con pruebas aisladas, sin crear usuarios reales;
- verifica la integridad de la auditoría;
- verifica la última copia y la restaura en un entorno separado: una API temporal en 127.0.0.1:8799 sobre el estado restaurado, en la que vuelve a iniciar sesión;
- ejecuta la comprobación de salud completa;
- compara la huella de contenido de la ejecución congelada con `linea-base-ejecucion-congelada.json`.

Pide su contraseña de administrador y la de la copia; no se guardan en ningún sitio. Genera un informe sin secretos en `data/app-run/checks/` y deja un evento en la auditoría.

Las pruebas de interfaz (`app/e2e`) crean usuarios temporales en el almacén real. Solo se ejecutan con
`LOPUBLICO_E2E_ALLOW_TEMP_USERS=1` y requieren autorización del responsable.

## 8. Recuperar los datos de la ejecución congelada

No están en la copia de seguridad. Las opciones (recalcular; copia cifrada del esquema, que requiere autorización; copia del clúster, que también la requiere) y su verificación están en `docs/operacion/recuperacion-ejecucion-congelada.md`.

Procedencia de la línea base de integridad (fecha, método, huellas y relación con las verificaciones anteriores): `docs/operacion/linea-base-ejecucion-congelada.procedencia.md`.
