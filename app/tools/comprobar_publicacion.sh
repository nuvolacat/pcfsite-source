#!/bin/bash
# comprobar_publicacion.sh VERSION FICHERO... — ANTES de subir una release: abre cada paquete (zip de Windows, dmg de
# macOS) y comprueba que el lanzador de dentro lleva grabada VERSION y que el fichero VERSION / Info.plist coinciden.
# Sale con error si alguno no cuadra. También vale con los ficheros bajados de GitHub después de publicar.
set -uo pipefail
[ $# -ge 2 ] || { echo "uso: comprobar_publicacion.sh VERSION FICHERO..." >&2; exit 2; }
V=$1; shift
H="$(cd "$(dirname "$0")" && pwd)/version_grabada.sh"
MAL=0
for f in "$@"; do
  T=$(mktemp -d)
  case "$f" in
    *.zip)
      unzip -p "$f" "PCFSite - Source/PCFSite - Source.exe" > "$T/exe" 2>/dev/null && [ -s "$T/exe" ] || { echo "MAL: $f no lleva el exe"; MAL=1; rm -rf "$T"; continue; }
      bash "$H" "$T/exe" "$V" || MAL=1
      FV=$(unzip -p "$f" "PCFSite - Source/VERSION" 2>/dev/null | tr -d '\r\n ')
      [ "$FV" = "$V" ] || { echo "MAL: $f: VERSION dice «$FV»"; MAL=1; } ;;
    *.dmg)
      hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$T/m" "$f" >/dev/null || { echo "MAL: no se abre $f"; MAL=1; rm -rf "$T"; continue; }
      A=$(ls -d "$T/m/"*.app | head -1)
      bash "$H" "$A/Contents/MacOS/lanzador" "$V" || MAL=1
      PV=$(/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "$A/Contents/Info.plist" 2>/dev/null)
      [ "$PV" = "$V" ] || { echo "MAL: $f: Info.plist dice «$PV»"; MAL=1; }
      hdiutil detach "$T/m" >/dev/null || hdiutil detach -force "$T/m" >/dev/null ;;
    *) echo "MAL: no sé comprobar $f"; MAL=1 ;;
  esac
  rm -rf "$T"
done
[ $MAL = 0 ] && echo "PUBLICACIÓN OK: todo dice $V" || { echo "NO PUBLICAR: hay versiones que no cuadran"; exit 1; }
