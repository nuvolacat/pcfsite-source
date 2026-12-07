#!/usr/bin/env python3
"""Páginas HTML de un juego para la versión web (juegos/<id>/juego.json, «web.paginas»).

Algunos juegos (PC Real Madrid 2000, PC Atlético de Madrid 2000) enseñan su «Historia» con el control WebBrowser
del sistema: páginas HTML con marcos, tablas e imágenes guardadas en un PKF. En el navegador esas páginas las pinta
el propio navegador, encima de la zona del control (web/inicio.js, pcfNavegador; platform/src/webbrowser.cpp). Aquí
se sacan del PKF y se dejan como las necesita un servidor web: nombres en minúsculas, enlaces con «/» y con el
nombre real del fichero (el PKF corta los nombres a 19 caracteres) y texto en UTF-8.

«web.paginas»: {"historia.pkf": "historia"} = el PKF (bajo la carpeta del juego) y la carpeta de primer nivel suya
que se publica en <sitio>/paginas/<carpeta>/. Si en vez de un PKF es una carpeta del juego ({"HISTORIA": "historia"}, PC River
2000), se publican sus ficheros sueltos.

Uso: PCF_JUEGO=<id> python3 tools/web_paginas.py [destino]      (web_datos.py lo llama solo)
     python3 tools/web_paginas.py -l <fichero.pkf>                (lista un PKF)"""
import os
import re
import shutil
import struct
import sys
import urllib.parse

CLAVE = bytes.fromhex("dfc0a3886f5843301f1003f8efe8e3e0dfe0e3e8")   # los nombres van con XOR de esta clave


def pkf_leer(ruta):
    """[(carpeta, nombre, datos)] de un PKF de Dinamic: el índice va a trozos (carpetas de 29 B, ficheros de 38 B)
    intercalados con los datos, y cada trozo acaba en un enlace (tipo 4) al siguiente."""
    b = open(ruta, "rb").read()
    nom = lambda raw: bytes(x ^ k for x, k in zip(raw, CLAVE)).split(b"\0")[0].decode("latin1")
    o, dirs, fich = 0, {}, []
    while 0 <= o < len(b):
        t = b[o]
        if t == 1:
            ident, padre = struct.unpack_from("<II", b, o + 21)
            dirs[ident] = (nom(b[o + 1:o + 21]), padre)
            o += 29
        elif t == 2:
            off, tam, padre = struct.unpack_from("<III", b, o + 26)
            fich.append((nom(b[o + 1:o + 21]), off, tam, padre))
            o += 38
        elif t == 4:
            sig = struct.unpack_from("<I", b, o + 1)[0]
            if sig <= o:
                break
            o = sig
        else:
            break

    def camino(p):
        s = []
        while p and p in dirs:
            s.append(dirs[p][0])
            p = dirs[p][1]
        return "/".join(reversed(s))
    return [(camino(p), n, b[off:off + tam]) for n, off, tam, p in fich]


ATRIB = re.compile(r"""(\b(?:src|href|background|lowsrc)\s*=\s*)("[^"]*"|'[^']*'|[^\s>"']+)""", re.I)
CADENA = re.compile(r"""(["'])([^"'\n<>]*\.(?:bmp|gif|jpe?g|html?))\1""", re.I)   # rutas en el JavaScript (imágenes al pasar)
META = re.compile(r"<meta[^>]*http-equiv\s*=\s*[\"']?content-type[^>]*>", re.I)


def carpeta_leer(raiz, carpeta):
    """Como pkf_leer, pero de una carpeta suelta del juego (PC River 2000: HISTORIA\\*.htm en el disco)."""
    for d, _, fs in os.walk(raiz):
        rel = os.path.relpath(d, raiz).replace(os.sep, "/")
        for n in fs:
            with open(os.path.join(d, n), "rb") as fh:
                yield carpeta + ("" if rel == "." else "/" + rel), n, fh.read()


def paginas(pkf, carpeta, destino):
    ficheros = {}   # ruta en minúsculas relativa a la carpeta publicada -> datos
    for d, n, datos in (carpeta_leer(pkf, carpeta) if os.path.isdir(pkf) else pkf_leer(pkf)):
        partes = [p for p in d.split("/") if p]
        if not partes or partes[0].lower() != carpeta.lower():
            continue
        ficheros["/".join(partes[1:] + [n]).lower()] = datos
    if not ficheros:
        sys.exit(f"{pkf}: no tiene la carpeta {carpeta}")
    sin = set()

    def resolver(pagina, valor):
        """el enlace «valor» de la página, como ruta relativa a ella de un fichero que existe (None: se deja igual)"""
        v = valor.strip()
        if not v or v.startswith("#") or re.match(r"[a-z][a-z0-9+.-]*:", v, re.I) and not re.match(r"[a-z]:[\\/]", v, re.I):
            return None
        v, _, resto = v.partition("#")
        v = urllib.parse.unquote(re.sub(r"[\\/]+", "/", v))
        base = pagina.split("/")[:-1]
        for desde in ([base, []] if v.startswith("/") else [base]):
            ruta = list(desde)
            for p in v.strip("/").split("/"):
                if p == "..":
                    ruta = ruta[:-1]
                elif p and p != ".":
                    ruta.append(p.lower())
            for cand in ("/".join(ruta), "/".join(ruta[:-1] + [ruta[-1][:19]]) if ruta else ""):
                if cand in ficheros:
                    rel = os.path.relpath("/" + cand, "/" + "/".join(base)) if base else cand
                    return urllib.parse.quote(rel.replace(os.sep, "/")) + ("#" + resto if resto else "")
        sin.add(f"{pagina}: {valor}")
        return None

    shutil.rmtree(destino, ignore_errors=True)
    for ruta, datos in sorted(ficheros.items()):
        dst = os.path.join(destino, *ruta.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if ruta.endswith((".htm", ".html")):
            t = datos.decode("cp1252", "replace")

            def atrib(m):
                v = m.group(2)
                r = resolver(ruta, v.strip("\"'"))
                return m.group(0) if r is None else f'{m.group(1)}"{r}"'

            def cadena(m):
                r = resolver(ruta, m.group(2).replace("\\\\", "/").replace("\\", ""))   # "\gfx\\a.bmp" en JS = gfx\a.bmp
                return m.group(0) if r is None else f"{m.group(1)}{r}{m.group(1)}"
            trozos = re.split(r"(<script\b.*?</script>)", t, flags=re.I | re.S)
            t = "".join(CADENA.sub(cadena, x) if i % 2 else ATRIB.sub(atrib, x) for i, x in enumerate(trozos))
            t = META.sub("", t)
            m = re.search(r"<head[^>]*>", t, re.I) or re.search(r"<html[^>]*>", t, re.I)
            pos = m.end() if m else 0
            t = t[:pos] + '<meta charset="utf-8">' + t[pos:]
            datos = t.encode("utf-8")
        with open(dst, "wb") as fh:
            fh.write(datos)
    print(f"{destino}: {len(ficheros)} ficheros de {os.path.basename(pkf)}" + (f"; {len(sin)} enlaces sin fichero" if sin else ""))
    if sin and os.environ.get("VERBOSE"):
        print("\n".join(sorted(sin)))


def main(destino=None):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "recomp"))
    import juego as J
    cfg = J.CFG.get("web", {}).get("paginas", {})
    if not cfg:
        return
    raiz = os.path.join(J.TRABAJO, "game", J.CARPETA)
    for pkf, carpeta in cfg.items():
        real = next((n for n in os.listdir(raiz) if n.lower() == pkf.lower()), None)
        if not real:
            sys.exit(f"web.paginas: no está {pkf} en {raiz}")
        paginas(os.path.join(raiz, real), carpeta, os.path.join(destino, carpeta.lower()))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "-l":
        for d, n, datos in pkf_leer(sys.argv[2]):
            print(f"{len(datos):9d}  {d}/{n}")
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else None)
