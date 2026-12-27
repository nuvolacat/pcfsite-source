#!/bin/bash
# Los paquetes de programas de Windows (ver app/lanzador/programas.h): firma con Authenticode las DLL de los juegos que
# se digan (recién compiladas por app/win/empaquetar.sh, en core/build/win-<arch>/app-<id>), las deja en
# core/build/win-<arch>/firmados y hace sus paquetes y la lista (core/build/win-<arch>/paquetes: los .zip que se suben
# a la release y programas.json, que entra en la app). Los juegos que no se digan siguen como están publicados.
#
#   FIRMA_SSH=<host> FIRMA_HUELLA=<SHA-1 del certificado> app/win/paquetes.sh --tag <versión> --solo "id id…" [x86_64] [aarch64]
#
# La firma se hace en una máquina Windows con el certificado y signtool, por SSH (como app/win/firmar.sh).
set -euo pipefail
cd "$(dirname "$0")/../.."
# FIRMA_PREVIA=1: las DLL ya vienen firmadas (p. ej. con ~/firma-win/firmar-win en otra máquina): no se firma aquí
if [ -z "${FIRMA_PREVIA:-}" ]; then
: "${FIRMA_SSH:?falta FIRMA_SSH (la máquina Windows que firma)}"
: "${FIRMA_HUELLA:?falta FIRMA_HUELLA (huella SHA-1 del certificado)}"
fi
SELLO="${FIRMA_SELLO:-http://time.certum.pl}"
TAG=""; SOLO=""; ARCHS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tag) TAG="$2"; shift ;;
    --solo) SOLO="$2"; shift ;;
    *) ARCHS="$ARCHS $1" ;;
  esac
  shift
done
[ -n "$TAG" ] && [ -n "$SOLO" ] || { echo "uso: app/win/paquetes.sh --tag <versión> --solo \"id id…\" [x86_64] [aarch64]"; exit 1; }
ARCHS="${ARCHS:- x86_64 aarch64}"
REMOTO='C:\pcfsite-firma'
for a in $ARCHS; do
  B="core/build/win-$a"; F="$B/firmados"
  mkdir -p "$F"
  T=$(mktemp -d); mkdir "$T/programas"
  n=0
  for j in $SOLO; do
    for dll in "$B/app-$j/$j.dll" "$B/app-$j/$j"-*.dll; do
      [ -f "$dll" ] || continue
      cp "$dll" "$T/programas/"; n=$((n + 1))
    done
  done
  [ "$n" -gt 0 ] || { echo "$a: no hay DLL de «$SOLO» en $B/app-<id>"; exit 1; }
  if [ -z "${FIRMA_PREVIA:-}" ]; then
  echo "== $a: subiendo $n DLL"
  ssh "$FIRMA_SSH" "powershell -NoProfile -Command \"Remove-Item -Recurse -Force $REMOTO -ErrorAction SilentlyContinue; New-Item -ItemType Directory $REMOTO | Out-Null\""
  scp -q -r "$T/programas" "$FIRMA_SSH:C:/pcfsite-firma/"
  cat > "$B/firmar.ps1" <<EOF
\$ErrorActionPreference = 'Stop'
\$signtool = Get-ChildItem "\${env:ProgramFiles(x86)}\\Windows Kits\\10\\bin\\*\\x64\\signtool.exe" | Sort-Object FullName | Select-Object -Last 1 -ExpandProperty FullName
\$f = @(Get-ChildItem "$REMOTO\\programas\\*.dll" | ForEach-Object FullName)
& \$signtool sign /sha1 $FIRMA_HUELLA /tr $SELLO /td sha256 /fd sha256 /d "PCFSite - Source" /du https://source.pcfsite.com \$f
if (\$LASTEXITCODE -ne 0) { exit 1 }
& \$signtool verify /pa /q \$f
exit \$LASTEXITCODE
EOF
  scp -q "$B/firmar.ps1" "$FIRMA_SSH:C:/pcfsite-firma/firmar.ps1"; rm -f "$B/firmar.ps1"
  echo "== $a: firmando"
  ssh "$FIRMA_SSH" "powershell -NoProfile -ExecutionPolicy Bypass -File $REMOTO\\firmar.ps1" | tail -3
  echo "== $a: bajando"
  rm -rf "$T/programas"
  scp -q -r "$FIRMA_SSH:C:/pcfsite-firma/programas" "$T/"
  m=$(ls "$T/programas" | wc -l)
  [ "$m" -eq "$n" ] || { echo "han vuelto $m DLL de $n"; exit 1; }
  fi
  cp "$T/programas/"*.dll "$F/"
  rm -rf "$T"
  case "$a" in x86_64) PLAT=windows-x64 ;; aarch64) PLAT=windows-arm64 ;; esac
  python3 app/tools/paquetes.py "$PLAT" "$F" "$B/paquetes" --tag "$TAG" --solo "$SOLO"
done
