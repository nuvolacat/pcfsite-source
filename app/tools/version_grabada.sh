#!/bin/bash
# version_grabada.sh BINARIO VERSION — sale con error si el lanzador no lleva grabada exactamente VERSION.
# El lanzador lleva su versión compilada dentro (-DPCF_VERSION, «Acerca de» y el actualizador la usan). Si no es la del
# paquete (compilado en otra pasada y empaquetado luego con --sin-compilar y otra VERSION), la app se cree vieja y
# ofrece la actualización una y otra vez (foro t/497, Windows de la 1.26.1230.1054).
set -euo pipefail
[ $# -eq 2 ] && [ -f "$1" ] || { echo "uso: version_grabada.sh BINARIO VERSION" >&2; exit 2; }
G=$(LC_ALL=C strings -a "$1" | grep -oE '^1\.[0-9]{2}\.[0-9]{4}\.[0-9]{4}$' | sort -u | tr '\n' ' ' | sed 's/ $//')
if [ "$G" != "$2" ]; then
  echo "VERSIÓN MAL: $1 lleva grabada «${G:-ninguna}» y el paquete es $2 (compila el lanzador con VERSION=$2, sin --sin-compilar)" >&2
  exit 1
fi
echo "versión grabada OK ($2): $(basename "$1")"
