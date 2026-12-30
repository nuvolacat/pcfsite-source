#!/bin/bash
# publicar.sh — publica la release de la app (los cuatro paquetes) en nuvolacat/pcfsite-source, y SOLO si todo cuadra.
# Es la única forma de publicar la app: no se hace «gh release create» a mano (foro t/497: con la 1.26.1230.1054 se
# publicó un zip de Windows con la versión buena en el nombre y una app de otra pasada dentro, y la app ofrecía la
# actualización en bucle).
#
#   app/publicar.sh            comprueba todo y publica la versión de app/VERSION como la última
#   app/publicar.sh --seco     comprueba todo y dice qué publicaría, sin subir nada
#   app/publicar.sh --comprobar-publicada   solo el paso de después: baja los cuatro paquetes de v<V> y los comprueba
#
# Antes de subir comprueba (si algo falla, no sube nada):
#   1. están los cuatro paquetes de la versión (dmg Apple e Intel, zip Windows x64 y ARM64): todas las plataformas a la vez;
#   2. cada paquete lleva DENTRO esa versión (tools/comprobar_publicacion.sh: lanzador, VERSION, Info.plist);
#   3. los dmg están notarizados y grapados; en los zip, el exe, SDL3.dll y las DLL llevan firma Authenticode;
#   4. CHANGELOG.md tiene la entrada de la versión (son las notas de la release);
#   5. lo de app/ está en un commit que ya está en origin/main (lo publicado se puede rehacer desde GitHub);
#   6. la release v<V> no existe todavía;
#   7. cada paquete de programas de programas-publicados.json está en su release con el mismo SHA-256.
# Después de subir: baja los cuatro paquetes de GitHub, los compara con los locales, los vuelve a comprobar por dentro y
# mira que v<V> sea la última.
set -uo pipefail
cd "$(dirname "$0")/.."
export PATH=$HOME/.local/bin:/opt/homebrew/bin:$PATH
REPO_GH=nuvolacat/pcfsite-source
SECO=0
SOLO_DESPUES=0
for a in "$@"; do case "$a" in --seco) SECO=1 ;; --comprobar-publicada) SOLO_DESPUES=1 ;; *) echo "opción desconocida: $a" >&2; exit 2 ;; esac; done
V=$(tr -d '\r\n ' < app/VERSION)
B=core/build
PAQ=("$B/mac-arm64/PCFSite-Source-$V-macos-apple-silicon.dmg" "$B/mac-x86_64/PCFSite-Source-$V-macos-intel.dmg"
     "$B/win-x86_64/PCFSite-Source-$V-windows-x64.zip" "$B/win-aarch64/PCFSite-Source-$V-windows-arm64.zip")
MAL=0
mal() { echo "  ✗ $*"; MAL=1; }
ok() { echo "  ✓ $*"; }
despues() {
  echo "== compruebo lo publicado"
  T=$(mktemp -d); MAL=0
  for f in "${PAQ[@]}"; do
    n=$(basename "$f")
    curl -fsSL -o "$T/$n" "https://github.com/$REPO_GH/releases/download/v$V/$n" && cmp -s "$T/$n" "$f" \
      && ok "$n: lo bajado es idéntico" || mal "$n: lo bajado NO es lo subido"
  done
  bash app/tools/comprobar_publicacion.sh "$V" "$T"/* 2>&1 | grep -v deprecated | sed 's/^/  /'; [ "${PIPESTATUS[0]}" = 0 ] || MAL=1
  L=$(curl -fsSL "https://api.github.com/repos/$REPO_GH/releases/latest" | python3 -I -c 'import json,sys; print(json.load(sys.stdin)["tag_name"])')
  [ "$L" = "v$V" ] && ok "la última es v$V" || mal "la última es $L, no v$V"
  rm -rf "$T"
  [ $MAL = 0 ] && echo "PUBLICADA v$V y comprobada" || { echo "PUBLICADA v$V PERO CON FALLOS: revísalo ya"; return 1; }
}
if [ $SOLO_DESPUES = 1 ]; then despues; exit $?; fi

echo "== PCFSite - Source $V"

echo "1. paquetes"
for f in "${PAQ[@]}"; do [ -s "$f" ] && ok "$(basename "$f") ($(du -h "$f" | cut -f1))" || mal "falta $f"; done
[ $MAL = 0 ] || { echo "NO SE PUBLICA: faltan paquetes (se publican las cuatro plataformas a la vez)"; exit 1; }

echo "2. versión dentro de cada paquete"
bash app/tools/comprobar_publicacion.sh "$V" "${PAQ[@]}" 2>&1 | grep -v deprecated | sed 's/^/  /'
[ "${PIPESTATUS[0]}" = 0 ] || MAL=1

echo "3. firmas"
for f in "${PAQ[@]:0:2}"; do
  xcrun stapler validate "$f" >/dev/null 2>&1 && spctl -a -t open --context context:primary-signature "$f" 2>/dev/null \
    && ok "$(basename "$f"): notarizado y grapado" || mal "$(basename "$f"): sin notarizar o sin grapar"
done
for f in "${PAQ[@]:2:2}"; do
  R=$(python3 -I - "$f" <<'P'
import sys, zipfile, struct
z = zipfile.ZipFile(sys.argv[1]); sin = []; n = 0
for i in z.infolist():
    if not i.filename.lower().endswith((".exe", ".dll")): continue
    d = z.read(i); n += 1
    try:
        pe = struct.unpack_from("<I", d, 0x3C)[0]; assert d[pe:pe + 4] == b"PE\0\0"
        mag = struct.unpack_from("<H", d, pe + 24)[0]
        dd = pe + 24 + (96 if mag == 0x10B else 112)          # directorios de datos; el 5.º es el de seguridad
        off, tam = struct.unpack_from("<II", d, dd + 4 * 8)
        if not (off and tam): sin.append(i.filename)
    except Exception:
        sin.append(i.filename)
print(f"{n} {len(sin)} {' | '.join(sin)}")
P
)
  set -- $R
  [ "${2:-1}" = 0 ] && ok "$(basename "$f"): $1 exe/DLL firmados" || mal "$(basename "$f"): sin firma: ${*:3}"
done

echo "4. notas (CHANGELOG.md)"
NOTAS=$(awk -v v="## $V " 'index($0, v) == 1 {d = 1; next} d && /^## / {exit} d' app/CHANGELOG.md | sed -e '/./,$!d')
[ -n "$NOTAS" ] && ok "entrada «## ${V}» ($(printf '%s\n' "$NOTAS" | wc -l | tr -d ' ') líneas)" || mal "CHANGELOG.md no tiene la entrada «## $V — …»"

echo "5. git"
git fetch -q origin main
SUC=$(git status --porcelain -- app | grep -v '^??' | wc -l | tr -d ' ')
[ "$SUC" = 0 ] && ok "app/ sin cambios sin commit" || mal "app/ tiene $SUC ficheros cambiados sin commit"
grep -q "$V" <(git show HEAD:app/VERSION) && ok "app/VERSION de HEAD es $V" || mal "app/VERSION de HEAD no es $V"
git merge-base --is-ancestor HEAD origin/main && ok "HEAD ($(git rev-parse --short HEAD)) ya está en origin/main" \
  || mal "HEAD no está en origin/main: haz push antes"

echo "6. release"
gh release view "v$V" -R "$REPO_GH" >/dev/null 2>&1 && mal "la release v$V ya existe" || ok "v$V no existe todavía"

echo "7. programas de los juegos"
R=$(python3 -I - app/programas-publicados.json "$REPO_GH" <<'P'
import json, subprocess, sys
pub = json.load(open(sys.argv[1])); repo = sys.argv[2]
por_tag = {}
for plat, juegos in pub.items():
    for jid, e in juegos.items():
        por_tag.setdefault(e["tag"], []).append((e["fichero"], e["sha256"]))
malos = 0; total = 0
for tag, fs in sorted(por_tag.items()):
    r = subprocess.run(["gh", "release", "view", tag, "-R", repo, "--json", "assets"], capture_output=True, text=True)
    if r.returncode:
        print(f"MAL release {tag} no existe ({len(fs)} paquetes)"); malos += len(fs); continue
    hay = {a["name"]: (a.get("digest") or "") for a in json.loads(r.stdout)["assets"]}
    for f, sha in fs:
        total += 1
        if f not in hay: print(f"MAL {tag}/{f} no está"); malos += 1
        elif hay[f] and hay[f] != "sha256:" + sha: print(f"MAL {tag}/{f} SHA-256 distinto"); malos += 1
print(f"FIN {total} {malos} {len(por_tag)}")
P
)
printf '%s\n' "$R" | grep '^MAL' | sed 's/^MAL /  ✗ /'
set -- $(printf '%s\n' "$R" | grep '^FIN')
[ "${3:-1}" = 0 ] && ok "$2 paquetes de programas en $4 releases, todos con su SHA-256" || { MAL=1; echo "  ✗ ${3:-?} paquetes de programas mal"; }

if [ $MAL != 0 ]; then echo "NO SE PUBLICA: arregla lo marcado con ✗"; exit 1; fi
if [ $SECO = 1 ]; then echo "TODO OK (--seco): publicaría v$V como la última con los cuatro paquetes"; exit 0; fi

echo "== subo v$V"
gh release create "v$V" -R "$REPO_GH" --latest --title "PCFSite - Source $V" --notes "$NOTAS" "${PAQ[@]}" || { echo "FALLO al crear la release"; exit 1; }
despues
