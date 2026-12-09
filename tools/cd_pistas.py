#!/usr/bin/env python3
"""Saca las pistas de audio de una imagen de CD (MDF + MDS, sueltos o dentro de un zip) para el CD de audio de la
plataforma (core/platform/src/cdaudio.cpp): <destino>/CDAUDIO/TRACKnn.MP3 y <destino>/CDAUDIO/TOC.TXT.

  python3 tools/cd_pistas.py <imagen.zip | imagen.mdf> <destino (la carpeta del CD: <trabajo>/iso)> [kbps]

TOC.TXT lleva una línea por pista («n inicio sectores [datos]», en sectores desde el principio del disco) y el final
del disco («fin sectores»): lo que MSCDEX cuenta al juego. Hace falta ffmpeg.
"""
import os
import struct
import subprocess
import sys
import zipfile


def main():
    src, dst = sys.argv[1], os.path.join(sys.argv[2], "CDAUDIO")
    kbps = sys.argv[3] if len(sys.argv) > 3 else "160"
    os.makedirs(dst, exist_ok=True)
    if src.lower().endswith(".zip"):
        z = zipfile.ZipFile(src)
        mds = z.read(next(n for n in z.namelist() if n.lower().endswith(".mds")))
        mdf = z.open(next(n for n in z.namelist() if n.lower().endswith(".mdf")))
    else:
        mds = open(src[:-1] + "s", "rb").read()
        mdf = open(src, "rb")
    ses = struct.unpack_from("<I", mds, 0x50)[0]
    _ini, fin, _n, nblk, _nt, _pt, _ut, _pad, toff = struct.unpack_from("<iiHBBHHII", mds, ses)
    pistas = []
    for i in range(nblk):
        o = toff + 80 * i
        modo, punto = mds[o], mds[o + 4]
        extra, ssize = struct.unpack_from("<IH", mds, o + 0x0C)
        inicio = struct.unpack_from("<I", mds, o + 0x24)[0]
        foff = struct.unpack_from("<Q", mds, o + 0x28)[0]
        if punto >= 0xA0:
            continue
        largo = struct.unpack_from("<I", mds, extra + 4)[0]
        pistas.append((punto, modo & 0x0F == 9, inicio, largo, foff, ssize))
    pos = 0
    with open(os.path.join(dst, "TOC.TXT"), "w") as toc:
        toc.write("# pista inicio sectores (sectores de 1/75 s desde el principio del disco)\n")
        for (n, audio, inicio, largo, foff, ssize) in pistas:
            toc.write("%d %d %d%s\n" % (n, inicio, largo, "" if audio else " datos"))
            if not audio:
                continue
            if ssize != 2352:
                raise SystemExit("pista %d con sectores de %d bytes" % (n, ssize))
            while pos < foff:   # (dentro de un zip solo se puede leer hacia delante)
                pos += len(mdf.read(min(1 << 20, foff - pos)))
            out = os.path.join(dst, "TRACK%02d.MP3" % n)
            p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", "44100", "-ac", "2", "-i", "-",
                                  "-codec:a", "libmp3lame", "-b:a", kbps + "k", out], stdin=subprocess.PIPE)
            falta = largo * 2352
            while falta:
                b = mdf.read(min(1 << 20, falta))
                if not b:
                    raise SystemExit("la imagen se acaba en la pista %d" % n)
                p.stdin.write(b)
                falta -= len(b)
                pos += len(b)
            p.stdin.close()
            if p.wait():
                raise SystemExit("ffmpeg ha fallado en la pista %d" % n)
            print("pista %2d: %6d sectores (%d:%02d) -> %s" % (n, largo, largo // 75 // 60, largo // 75 % 60, out), flush=True)
        toc.write("fin %d\n" % fin)


if __name__ == "__main__":
    main()
