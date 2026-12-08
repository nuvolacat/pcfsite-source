#!/usr/bin/env python3
"""Runaway: pone la cabecera de cada vídeo (DATAV\\DATAV*.001), como hace el juego justo antes de reproducirlo.

Los primeros 0x400 bytes de cada vídeo vienen cifrados en el CD. La cabecera real es A − B byte a byte, con A y B en
DATAV\\DATAVC00.001 (vídeo i: A en i·0x800 y B en i·0x800 + 0x400), en el orden de la tabla de nombres de Runaway.exe
(0x5b37bc). El juego la escribe en el propio fichero cada vez (FUN_0041e020); en la web los datos son de solo
lectura, así que se dejan ya escritos.

  .venv/bin/python tools/runaway_videos.py <Runaway.exe> <carpeta DATAV>
"""
import os
import struct
import sys

import pefile

exe, carpeta = sys.argv[1], sys.argv[2]
pe = pefile.PE(exe)
img = pe.get_memory_mapped_image()
base = pe.OPTIONAL_HEADER.ImageBase
tabla = open(os.path.join(carpeta, "DATAVC00.001"), "rb").read()
n = 0
for i in range(len(tabla) // 0x800):
    p = struct.unpack_from("<I", img, 0x5B37BC - base + 4 * i)[0]
    if not base <= p < base + len(img):
        break
    nombre = img[p - base:img.index(b"\0", p - base)].decode("latin-1")
    if not nombre.upper().startswith("DATAV"):
        break
    a, b = tabla[i * 0x800:i * 0x800 + 0x400], tabla[i * 0x800 + 0x400:i * 0x800 + 0x800]
    cab = bytes((x - y) & 0xFF for x, y in zip(a, b))
    ruta = os.path.join(carpeta, nombre.upper())
    if not os.path.exists(ruta):
        print("falta", nombre)
        continue
    with open(ruta, "r+b") as f:
        if f.read(0x400) != cab:
            f.seek(0)
            f.write(cab)
            n += 1
        print(nombre, cab[:4], cab[8:12])
print(n, "cabeceras escritas")
