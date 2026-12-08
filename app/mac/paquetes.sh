#!/bin/bash
# Los paquetes de programas de macOS (ver app/lanzador/programas.h): firma (Developer ID, hardened runtime) y notariza
# los ejecutables de los juegos que se digan (recién compilados por app/mac/empaquetar.sh, en
# core/build/mac-<arch>/app-<id>), los deja en core/build/mac-<arch>/firmados y hace sus paquetes y la lista
# (core/build/mac-<arch>/paquetes: los .zip que se suben a la release y programas.json, que entra en la app). Los juegos
# que no se digan siguen como están publicados.
#
#   app/mac/paquetes.sh --tag <versión> --solo "id id…" --firma "Developer ID Application: …" [--notarizar] [--arch arm64|x86_64]
#
# Cada ejecutable lleva el rpath @executable_path/../Frameworks: la app deja los programas bajados en
# <base>/programas/Contents/MacOS, con Frameworks y Resources enlazados a los suyos.
set -euo pipefail
cd "$(dirname "$0")/../.."
TAG=""; SOLO=""; FIRMA="${APP_FIRMA:--}"; NOTARIZAR=0; ARCHS="arm64 x86_64"
while [ $# -gt 0 ]; do
  case "$1" in
    --tag) TAG="$2"; shift ;;
    --solo) SOLO="$2"; shift ;;
    --firma) FIRMA="$2"; shift ;;
    --notarizar) NOTARIZAR=1 ;;
    --arch) [ "$2" = todas ] || ARCHS="$2"; shift ;;
    *) echo "opción desconocida: $1"; exit 1 ;;
  esac
  shift
done
[ -n "$TAG" ] && [ -n "$SOLO" ] || { echo "uso: app/mac/paquetes.sh --tag <versión> --solo \"id id…\" [--firma …] [--notarizar] [--arch …]"; exit 1; }
W="${PCF_MAC:-$HOME/pcfsite-mac}"
SELLO=(); [ "$FIRMA" = - ] || SELLO=(--timestamp)
for a in $ARCHS; do
  B="core/build/mac-$a"; F="$B/firmados"; SDLD="$W/sdl3-$a"
  mkdir -p "$F"
  T=$(mktemp -d)
  n=0
  for j in $SOLO; do
    for exe in "$B/app-$j/$j" "$B/app-$j/$j"-*; do
      [ -f "$exe" ] && [ -x "$exe" ] || continue
      case "$(basename "$exe")" in *.*) continue ;; esac
      o="$T/$(basename "$exe")"
      cp "$exe" "$o"
      dep=$(otool -L "$o" | awk '/libSDL3/{print $1; exit}')
      [ -n "$dep" ] && [ "$dep" != "@rpath/libSDL3.0.dylib" ] && install_name_tool -change "$dep" "@rpath/libSDL3.0.dylib" "$o"
      install_name_tool -delete_rpath "$SDLD/lib" "$o" 2>/dev/null || true
      install_name_tool -add_rpath "@executable_path/../Frameworks" "$o" 2>/dev/null || true
      codesign --force --sign "$FIRMA" ${SELLO[@]+"${SELLO[@]}"} --options runtime --entitlements app/mac/entitlements.plist "$o" 2>/dev/null
      [ "$(lipo -archs "$o")" = "$a" ] || { echo "$o no es $a"; exit 1; }
      n=$((n + 1))
    done
  done
  [ "$n" -gt 0 ] || { echo "$a: no hay ejecutables de «$SOLO» en $B/app-<id>"; exit 1; }
  echo "== $a: $n ejecutables firmados ($FIRMA)"
  if [ "$NOTARIZAR" = 1 ]; then   # todos juntos en un zip: el tíquet de Apple vale para cada ejecutable
    Z="$B/notarizar-programas.zip"; rm -f "$Z"
    (cd "$T" && zip -q -1 "$OLDPWD/$Z" *)
    ( source ~/.appstoreconnect/config
      xcrun notarytool submit "$Z" --key "$ASC_KEY_PATH" --key-id "$ASC_KEY_ID" --issuer "$ASC_ISSUER_ID" --wait ) | tee "$B/notarizar-programas.log" | tail -4
    grep -q "status: Accepted" "$B/notarizar-programas.log" || { echo "$a: Apple no ha aceptado los programas"; exit 1; }
    rm -f "$Z"
  fi
  cp "$T"/* "$F/"
  rm -rf "$T"
  case "$a" in arm64) PLAT=macos-apple-silicon ;; x86_64) PLAT=macos-intel ;; esac
  python3 app/tools/paquetes.py "$PLAT" "$F" "$B/paquetes" --tag "$TAG" --solo "$SOLO"
done
