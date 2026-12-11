#!/usr/bin/env bash
# Copia de seguridad / recuperación de la clave de seudonimización (HMAC) de LO PÚBLICO.
#   export : scripts/pseudonym_key_backup.sh export  <destino.enc>     (pide frase de paso; nunca la guarda)
#   restore: scripts/pseudonym_key_backup.sh restore <origen.enc>      (no sobrescribe una clave existente)
#   check  : scripts/pseudonym_key_backup.sh verify-backup <copia.enc> (descifra en memoria y compara huellas; no escribe la clave)
#   verify : scripts/pseudonym_key_backup.sh fingerprint               (huella SHA-256 de la clave, no la clave)
# Cifrado: openssl AES-256-CBC + PBKDF2 (600.000 iteraciones, sal aleatoria). Guardar el .enc FUERA de este equipo
# (soporte offline) y la frase de paso por separado (gestor de contraseñas). Ver docs/audit/05-privacidad.md.
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KEY="${LOPUBLICO_KEY_PATH:-$ROOT/data/metadata/.pseudonym_key}"
cmd="${1:-}"; file="${2:-}"
fp() { shasum -a 256 "$1" | awk '{print $1}'; }
case "$cmd" in
  export)
    [[ -f "$KEY" && -n "$file" ]] || { echo "uso: $0 export <destino.enc>"; exit 2; }
    [[ ! -e "$file" ]] || { echo "ya existe $file; no se sobrescribe"; exit 3; }
    openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -in "$KEY" -out "$file" ${LOPUBLICO_KEY_PASS_ENV:+-pass env:$LOPUBLICO_KEY_PASS_ENV}
    echo "huella de la clave (anótela junto a la copia): $(fp "$KEY")" ;;
  restore)
    [[ -n "$file" && -f "$file" ]] || { echo "uso: $0 restore <origen.enc>"; exit 2; }
    [[ ! -e "$KEY" ]] || { echo "ya existe una clave en $KEY; muévala manualmente antes de restaurar"; exit 3; }
    tmp="$(mktemp)"; trap 'rm -f "$tmp"' EXIT
    openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in "$file" -out "$tmp" ${LOPUBLICO_KEY_PASS_ENV:+-pass env:$LOPUBLICO_KEY_PASS_ENV}
    install -m 600 "$tmp" "$KEY"; echo "restaurada; huella: $(fp "$KEY")" ;;
  verify-backup)
    [[ -n "$file" && -f "$file" && -f "$KEY" ]] || { echo "uso: $0 verify-backup <copia.enc>"; exit 2; }
    got="$(openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in "$file" ${LOPUBLICO_KEY_PASS_ENV:+-pass env:$LOPUBLICO_KEY_PASS_ENV} | shasum -a 256 | awk '{print $1}')"
    [[ "$got" == "$(fp "$KEY")" ]] && echo "OK: la copia descifra a la clave vigente" || { echo "ERROR: la copia NO coincide con la clave vigente"; exit 4; } ;;
  fingerprint) fp "$KEY" ;;
  *) echo "uso: $0 export|restore|verify-backup|fingerprint [fichero]"; exit 2 ;;
esac
