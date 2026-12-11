# FileVault y copia cifrada offline de la clave de seudonimización

Estado comprobado el 2026-12-08: `fdesetup status` → **FileVault is Off**. La clave HMAC (`data/metadata/.pseudonym_key`,
64 bytes, permisos 600) **no tiene copia**. Si se pierde, los seudónimos dejan de ser reproducibles: las personas físicas
de nuevas cargas no casarían con las existentes.

Ninguno de estos pasos requiere ni guarda contraseñas en el repositorio, en logs ni en informes. Los dos necesitan que
intervengas tú en este equipo.

## 1. Activar FileVault (cifrado de disco)

Lo hace el usuario administrador de macOS. No lo ejecuta el asistente.

1. Ajustes del Sistema → Privacidad y seguridad → FileVault → **Activar**.
2. Elegir cómo se guarda la clave de recuperación:
   - en la cuenta de iCloud, o
   - como clave de recuperación local, anotada fuera del equipo (gestor de contraseñas o papel en lugar seguro).

   **No** la pegues en este proyecto, en el chat ni en ningún fichero del repositorio.
3. El cifrado inicial corre en segundo plano y puede tardar horas (unos 16 GB usados, más el proyecto: unos 35 GB). Se puede seguir trabajando
   mientras tanto.
4. Comprobación posterior, que no muestra secretos: `fdesetup status` → `FileVault is On.`

Alternativa por terminal: `sudo fdesetup enable`. Pide la contraseña e **imprime la clave de recuperación en pantalla**, así
que úsala solo en una terminal tuya sin registro de sesión, nunca a través del asistente.

## 2. Copia cifrada offline de la clave

Requisitos:
- un soporte externo (USB o disco) que se guardará desconectado;
- una frase de paso larga guardada **por separado** del soporte, en el gestor de contraseñas.

```bash
cd "/Users/andres/Documents/lo publico"
# 1) huella de la clave vigente (no es la clave; anótala junto a la copia)
scripts/pseudonym_key_backup.sh fingerprint
# 2) exportar: pide la frase de paso dos veces de forma interactiva (no se muestra ni se guarda)
scripts/pseudonym_key_backup.sh export "/Volumes/<SOPORTE>/lopublico-pseudonym-key-2026-12-08.enc"
# 3) verificar que la copia descifra a la clave vigente (descifra en memoria; no escribe la clave en disco)
scripts/pseudonym_key_backup.sh verify-backup "/Volumes/<SOPORTE>/lopublico-pseudonym-key-2026-12-08.enc"
# 4) expulsar el soporte y guardarlo desconectado
diskutil eject "/Volumes/<SOPORTE>"
```

- Cifrado: AES-256-CBC con PBKDF2 (600.000 iteraciones, sal aleatoria), mediante openssl.
- El script no sobrescribe un `.enc` existente.
- Recuperación: `scripts/pseudonym_key_backup.sh restore <copia.enc>`. Se niega a actuar si ya existe una clave.
- Probado con una clave ficticia en una carpeta temporal: exportar → verificar OK; verificar contra otra clave → ERROR. Así se
  comprueba que la verificación detecta una copia que no corresponde.

Cuando ejecutes estos pasos, pide al asistente que registre solo el **resultado**: "FileVault On", "copia verificada OK" y la
fecha. Nunca la frase de paso, la clave de recuperación ni la huella.
