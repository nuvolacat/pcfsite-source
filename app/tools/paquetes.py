#!/usr/bin/env python3
"""Los paquetes de programas de la app (ver app/lanzador/programas.h): un .zip por juego y plataforma con sus programas
traducidos ya firmados, que se suben como ficheros de la release de GitHub, y programas.json, la lista que va dentro de
la app de esa plataforma (fichero, release, tamaño y SHA-256 de cada paquete y de cada programa).

  paquetes.py <plataforma> <carpeta de programas firmados> <salida> --tag <versión> [--solo "id id…"]

  plataforma  macos-apple-silicon | macos-intel | windows-x64 | windows-arm64
  carpeta     los programas ya firmados: <id> y <id>-<programa> (macOS) o <id>.dll y <id>-<programa>.dll (Windows)
  salida      donde se dejan los .zip nuevos y programas.json
  --tag       la release en la que se publican los paquetes que se hacen ahora
  --solo      solo se rehacen esos paquetes; los demás se toman como están publicados (app/programas-publicados.json)

Un paquete que no cambia NO se rehace ni se vuelve a subir: sigue apuntando a la release donde se publicó. Por eso lo
publicado queda apuntado en app/programas-publicados.json (versionado): es lo que dice qué hay en GitHub.
"""
import hashlib
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PUBLICADOS = os.environ.get("PCF_PUBLICADOS") or os.path.join(ROOT, "app", "programas-publicados.json")   # (PCF_PUBLICADOS: pruebas)
URL = "https://github.com/nuvolacat/pcfsite-source/releases/download"
PLATAFORMAS = ("macos-apple-silicon", "macos-intel", "windows-x64", "windows-arm64")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in PLATAFORMAS:
        raise SystemExit(__doc__)
    plat, origen, salida = a[0], a[1], a[2]
    tag = a[a.index("--tag") + 1] if "--tag" in a else None
    solo = a[a.index("--solo") + 1].split() if "--solo" in a else None
    if not tag:
        raise SystemExit("falta --tag")
    win = plat.startswith("windows")
    pub = json.load(open(PUBLICADOS, encoding="utf-8")) if os.path.exists(PUBLICADOS) else {}
    de_plat = pub.setdefault(plat, {})
    # los programas de la carpeta, por paquete (el id es lo que va antes del primer guion)
    por_id = {}
    for n in sorted(os.listdir(origen)):
        p = os.path.join(origen, n)
        if not os.path.isfile(p) or n.startswith("."):
            continue
        if win:
            if not n.lower().endswith(".dll"):
                continue
            base = n[:-4]
        else:
            if "." in n or not os.access(p, os.X_OK) or n == "lanzador":
                continue
            base = n
        por_id.setdefault(base.split("-")[0], []).append(n)
    hacer = sorted(por_id) if solo is None else solo
    for i in hacer:
        if i not in por_id:
            raise SystemExit(f"{plat}: no hay programas de «{i}» en {origen}")
    os.makedirs(salida, exist_ok=True)
    for i in hacer:
        fichero = f"programas-{plat}-{i}.zip"
        z = os.path.join(salida, fichero)
        ficheros = []
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for n in por_id[i]:
                p = os.path.join(origen, n)
                info = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if not win else 0o644) << 16
                with open(p, "rb") as f, zf.open(info, "w") as o:
                    for b in iter(lambda: f.read(1 << 20), b""):
                        o.write(b)
                ficheros.append([n, os.path.getsize(p), sha(p)])
        de_plat[i] = dict(fichero=fichero, tag=tag, tam=os.path.getsize(z), sha256=sha(z), ficheros=ficheros)
        print(f"  {fichero}: {len(ficheros)} programas, {os.path.getsize(z) / 1e6:.0f} MB")
    lista = dict(plataforma=plat, url=URL, paquetes=[dict(id=i, **de_plat[i]) for i in sorted(de_plat)])
    with open(os.path.join(salida, "programas.json"), "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)
    with open(PUBLICADOS, "w", encoding="utf-8") as f:
        json.dump(pub, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    total = sum(de_plat[i]["tam"] for i in de_plat)
    print(f"{plat}: {len(de_plat)} paquetes ({len(hacer)} hechos ahora), {total / 1e9:.2f} GB; el mayor, "
          f"{max(de_plat[i]['tam'] for i in de_plat) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
