#!/usr/bin/env python3
"""Iconos y manifiestos para «Añadir a pantalla de inicio» (PWA) de cada juego en el navegador.

El icono es el original del programa principal de cada edición (el MANAGER.EXE, MANAGARG.EXE en las Apertura): su
imagen de 32x32 con más colores, ampliada píxel a píxel (sin suavizar) sobre fondo negro, que es como iOS pinta lo
transparente. El ejecutable se lee de los datos del juego (datos.pcfsite.com/<id>/) o de una carpeta local con --exe.
El PC Fútbol 4.0 es de MS-DOS y su ejecutable no trae icono: lleva el del PC Fútbol 2000.

Sale en site/pcf/pwa/: <id>-180.png (apple-touch-icon), <id>-192.png, <id>-512.png y <id>.webmanifest (nombre corto:
«PC Fútbol» y su versión). Lo enlazan la página del juego (core/web/index.html, deploy.sh pone el id) y la ficha.

    python3 tools/iconos_pwa.py            # necesita pefile y Pillow (pip install pefile pillow)
"""
import argparse, io, json, os, struct, sys, urllib.request

import pefile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(HERE, "..", "site", "pcf", "pwa")
DATOS = "https://datos.pcfsite.com"

# id del juego en /jugar/<id>/ → (programa principal dentro de sus datos, nombre para la pantalla de inicio); con
# «otro:ruta», el de los datos de otro juego
JUEGOS = {
    "pcf4": ("pcf2000:game/PCF2000/manager.exe", "PC Fútbol 4.0"),   # MS-DOS, sin icono: el del 2000
    "pcf5": ("game/FUTBOL5/MANAGER.EXE", "PC Fútbol 5.0"),
    "pcf5oro": ("game/FUTBOL5/MANAGER.EXE", "PC Fútbol 5.0 Oro"),
    "pcf5arg": ("game/APERTURA97/MANAGARG.EXE", "PC Fútbol 5.0 Apertura 97"),
    "pcf6": ("game/FUTBOL6/MANAGER.EXE", "PC Fútbol 6.0"),
    "pcf6oro": ("game/FUTBOL6/MANAGER.EXE", "PC Fútbol 6.0 Oro"),
    "pcf6arg": ("game/APERTURA98/MANAGARG.EXE", "PC Fútbol 6.0 Apertura 98"),
    "pcf7": ("game/FUTBOL7/MANAGER.EXE", "PC Fútbol 7"),
    "pcf7plus": ("game/FUTBOL7/MANAGER.EXE", "PC Fútbol 7 Plus"),
    "pcf2000": ("game/PCF2000/manager.exe", "PC Fútbol 2000"),
    "pcf2001": ("game/PCF2001/manager.exe", "PC Fútbol 2001"),
    "pcf2001act": ("game/PCF2001/manager.exe", "PC Fútbol 2001 26/27"),
    "pcf2001fran": ("game/PCF2001/manager.exe", "PCF 2001 Remastered"),
    "pcf2000base": ("game/PCF2000/manager.exe", "PC Fútbol 2000 base"),
    "pcbasket45": ("game/BASKET4/basket4.ico", "PC Basket 4.5"),
    "pcbasket6": ("game/PCB6/MANAGER.EXE", "PC Basket 6.0"),
    "pcbasket65": ("game/PCB6/MANAGER.EXE", "PC Basket 6.5"),
    "pcsel96": ("game/PCSEL96/PCSEL96.ICO", "Eurocopa '96"),
    "pcsel98": ("game/PCSEL98/MANAGSEL.EXE", "Mundial '98"),
    "pcsel98act": ("game/PCSEL98/MANAGSEL.EXE", "Mundial '98 Camacho"),
    "pcsel2000": ("game/PCSE2000/manager.exe", "Europa 2000"),
    "pcbarca": ("game/PCFCB/FUT5WIN.EXE", "PC Barça"),
    "pcbarcacat": ("game/PCFCB/FUT5CAT.EXE", "PC Barça català"),
    "pcbarcabasket99": ("game/PCBB99/PCBB.ICO", "Barça Basket '99"),
    "pcbarcabasket99cat": ("game/PCBB99/PCBB.ICO", "Barça Basket '99 català"),
    "pcrm": ("game/PCRM99/PCM6.ICO", "Real Madrid '99"),
    "pcrmbasket99": ("game/PCRMB99/PCBM.ICO", "R. Madrid Basket '99"),
    "pcrm2000": ("game/PCRM2000/PCRM2000.ICO", "Real Madrid 2000"),
    "pcatm2000": ("game/PCATMA/PCAT2000.ICO", "Atlético 2000"),
    "pccalcio4": ("pccalcio6:game/CALCIO6/CALCIO6.ICO", "PC Calcio 4.0"),   # MS-DOS, sin icono: el del 6.0
    "pccalcio5": ("game/CALCIO5/MANAGER.EXE", "PC Calcio 5.0"),
    "pccalcio6": ("game/CALCIO6/CALCIO6.ICO", "PC Calcio 6.0"),
    "pcarg5": ("game/APERTURA97/MANAGER.EXE", "PC Argentina 5.0"),
    "pcpremier5": ("game/PCPREMIER/MANAGER.EXE", "PC Premier 5.0"),
    "pcpremier6": ("game/PREMIER6/PREMIER6.ICO", "PC Premier 6.0"),
    "pcfrance": ("game/PCFRANCE/FUT5WIN.ICO", "PC France 5.0"),
    "pcriver": ("game/PCRIVER/PCRV2000.ICO", "PC River"),
    "pcf4arg": ("game/FUTBOL4A/FUTBOL4A.ICO", "PC Fútbol 4.0 Apertura 96"),
    "pccalcio4it": ("pccalcio6it:game/CALCIO6/CALCIO6.ICO", "PC Calcio 4.0 (Italia)"),   # MS-DOS, sin icono: el del 6.0
    "pccalcio5it": ("game/CALCIO5/MANAGER.EXE", "PC Calcio 5.0 (Italia)"),
    "pccalcio6it": ("game/CALCIO6/CALCIO6.ICO", "PC Calcio 6.0 (Italia)"),
    "pccalcio6plusit": ("game/CALCIO6/CALCIO6.ICO", "PC Calcio 6.0 Plus (Italia)"),
    "pccalcio7it": ("game/CALCIO7/CALCIO7.ICO", "PC Calcio 7 (Italia)"),
    "pccalcio7plusit": ("game/CALCIO7/CALCIO7.ICO", "PC Calcio 7 Plus (Italia)"),
    "pccalcio2000it": ("game/PCC2000/managcal.exe", "PC Calcio 2000 (Italia)"),
    "pccalcio2000plusit": ("game/PCC2000/managcal.exe", "PC Calcio 2000 Plus (Italia)"),
    "pccalcio2000eurit": ("game/PCSE2000/manager.exe", "PC Calcio 2000 Europei (Italia)"),
    "pccalcio2001it": ("game/PCC2001/managcal.exe", "PC Calcio 2001 (Italia)"),
    "elf": ("game/ELF/managpre.exe", "Euro League Football"),
    "elf2000": ("game/ELF2000/MANAGER.EXE", "Euro League Football 2000"),
    "pcbarca99": ("game/PCBAR/PCB6.ICO", "PC Barça '99"),
    "premiermanager97": ("game/PM97/PM97.EXE", "Premier Manager 97"),
    "premiermanager98": ("game/PM98/PM98.EXE", "Premier Manager 98"),
    "premiermanager99": ("game/PM99/PM99.EXE", "Premier Manager 99"),
    "runaway": ("game/RUNAWAY/Runaway.exe", "Runaway"),
    "hollywoodmonsters": ("game/MONSTERS/MONSTERS.ICO", "Hollywood Monsters"),   # el programa no lleva icono: el .ICO de la instalación
    "igor": ("game/IGOR/IGOR.ICO", "Igor"),   # MS-DOS: el icono que trae la reedición para Windows 95
    "pcbarca99cat": ("game/PCBAR/PCB6.ICO", "PC Barça '99 català"),   # MS-DOS: el icono suelto que trae el CD para Windows 95
}
# tamaño del PNG → aumento entero del icono de 32 px (el resto, fondo negro alrededor)
TAMANOS = {180: 4, 192: 5, 512: 12}


def icono(exe):
    """La imagen de 32x32 con más bits por píxel del primer grupo de iconos (RT_GROUP_ICON) del ejecutable."""
    if exe[:4] == b"\0\0\1\0":   # un .ico suelto (PC Basket 4.5): su imagen de 32x32
        im = Image.open(io.BytesIO(exe))
        im.size = (32, 32) if (32, 32) in im.info.get("sizes", {(32, 32)}) else max(im.info["sizes"])
        return im.convert("RGBA")
    pe = pefile.PE(data=exe)
    rec = {}
    for t in getattr(pe, "DIRECTORY_ENTRY_RESOURCE", type("", (), {"entries": []})).entries:
        for e in t.directory.entries:
            for l in e.directory.entries:
                rec.setdefault(t.id, {})[e.id] = pe.get_data(l.data.struct.OffsetToData, l.data.struct.Size)
    grupos, imagenes = rec.get(14, {}), rec.get(3, {})
    mejor = None
    for g in grupos.values():
        for i in range(struct.unpack_from("<H", g, 4)[0]):
            w, h, colores, _, planos, bpp, _, iid = struct.unpack_from("<BBBBHHIH", g, 6 + 14 * i)
            datos = imagenes.get(iid)
            if datos is None:
                continue
            # un .ico de una sola imagen con su cabecera, para que lo lea Pillow
            ico = struct.pack("<HHHBBBBHHII", 0, 1, 1, w, h, colores, 0, planos, bpp, len(datos), 22) + datos
            im = Image.open(io.BytesIO(ico)).convert("RGBA")
            clave = (im.size[0] == 32, bpp, im.size[0])
            if mejor is None or clave > mejor[0]:
                mejor = (clave, im)
        break
    return mejor[1] if mejor else None


def leer(id_, ruta, carpeta):
    if carpeta:
        with open(os.path.join(carpeta, id_ + ".exe"), "rb") as f:
            return f.read()
    if ":" in ruta:
        id_, ruta = ruta.split(":", 1)
    pide = urllib.request.Request(f"{DATOS}/{id_}/{ruta}", headers={"Origin": "https://source.pcfsite.com", "User-Agent": "Mozilla/5.0 (pcfsite-source iconos_pwa)"})
    with urllib.request.urlopen(pide, timeout=60) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", help="carpeta con <id>.exe en vez de bajarlos de los datos")
    a = ap.parse_args()
    os.makedirs(SALIDA, exist_ok=True)
    for id_, (ruta, nombre) in JUEGOS.items():
        if ruta and ruta.lower().endswith(".ico"):   # un .ICO suelto (con --exe, <id>.ico en esa carpeta)
            datos = open(os.path.join(a.exe, id_ + ".ico"), "rb").read() if a.exe else leer(id_, ruta, None)
            im = Image.open(io.BytesIO(datos)).convert("RGBA").resize((32, 32), Image.NEAREST)
        else:
            im = icono(leer(id_, ruta, a.exe)) if ruta else None
        iconos = []
        if im is not None:
            for tam, x in TAMANOS.items():
                lienzo = Image.new("RGBA", (tam, tam), (0, 0, 0, 255))
                grande = im.resize((im.size[0] * x, im.size[1] * x), Image.NEAREST)
                lienzo.alpha_composite(grande, ((tam - grande.size[0]) // 2, (tam - grande.size[1]) // 2))
                lienzo.convert("RGB").save(os.path.join(SALIDA, f"{id_}-{tam}.png"), optimize=True)
                if tam != 180:
                    iconos.append({"src": f"/pcf/pwa/{id_}-{tam}.png", "sizes": f"{tam}x{tam}", "type": "image/png"})
        else:
            iconos.append({"src": "/pcf/img/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"})
        manifiesto = {
            "name": nombre, "short_name": nombre, "lang": "es",
            "start_url": f"/jugar/{id_}/", "scope": f"/jugar/{id_}/", "id": f"/jugar/{id_}/",
            "display": "fullscreen", "display_override": ["fullscreen", "standalone"], "orientation": "landscape",
            "background_color": "#000000", "theme_color": "#000000", "icons": iconos,
        }
        with open(os.path.join(SALIDA, id_ + ".webmanifest"), "w", encoding="utf-8") as f:
            json.dump(manifiesto, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print(f"{id_:11} {nombre:24} {'icono del ' + ruta.rsplit('/', 1)[1] if im is not None else 'sin icono (el de la web)'}")


if __name__ == "__main__":
    sys.exit(main())
