#!/usr/bin/env python3
"""Genera app/versiones.json: lo que la app necesita saber de cada versión soportada para reconocer un CD (o una
instalación) del usuario, reproducir la instalación y encontrar los binarios. Se calcula desde las carpetas de trabajo
(~/<id>-work: iso/, game/, drive_c/, bin/) de los juegos ya traducidos; no copia ningún fichero, solo nombres y SHA-256.

  python3 app/tools/versiones.py            → app/versiones.json
  python3 app/tools/versiones.py pcf7 pcf6  → solo esos (los demás se conservan del fichero actual)

Por versión:
  discos      los CD que hacen falta, con sus firmas (ficheros de la raíz y su SHA-256), cómo se instala desde cada uno
              (guiones .nfo/.NFC del instalador original, árbol entero, o nada) y qué parte se copia como D:
  instalada   firmas de una carpeta ya instalada (C:\\<carpeta>), para aceptarla en vez del CD
  binarios    los ficheros que la plataforma reconstruye en memoria (nombre, tamaño, SHA-256) y dónde están
  necesita_cd si con la carpeta instalada aún hace falta el CD (D:)
  solo_instalada  la instalación no se reproduce desde el CD (InstallShield, parches): hace falta la carpeta instalada
"""
import hashlib
import json
import os
import struct
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORE = os.path.join(ROOT, "core")
SALIDA = os.path.join(ROOT, "app", "versiones.json")
CACHE = os.path.join(CORE, "build", "firmas-cache.json")
H = os.path.expanduser("~")

# lo que no se saca de juego.json: texto para el usuario (anio, corto, portada —carátula de app/assets/portadas— y etiqueta van en la tarjeta), discos y cómo se
# instala desde cada uno
RUNAWAY_INI = "[GUIDS]\r\nVIDEO={0,0,0,0,0,0,0,0,0,0,0}\r\n"   # lo que dejaba el configurador de Runaway sin tarjeta elegida
VERSIONES = [
    ("pcf4", dict(detalle="versión 4.1 del CD (MS-DOS)", anio=1995, corto="4.0", portada="1995.jpg", necesita_cd=False,
                  discos=[dict(rol="cd", nombre="CD de PC Fútbol 4.0", iso="pcf4-work/iso", instalar=[["arbol", "FILES", ""]])])),
    ("pcf5", dict(detalle="diciembre de 1996", anio=1996, corto="5.0", portada="1996.jpg",
                  discos=[dict(rol="cd", nombre="CD de PC Fútbol 5.0", iso="pcf5-work/iso", instalar="nfo")])),
    ("pcf5oro", dict(detalle="Edición de Oro, octubre de 1997", anio=1997, corto="5.0 ORO", portada="1996.jpg", etiqueta="Edición de Oro",
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol 5.0 Edición de Oro", iso="pcf5oro-work/iso", instalar="nfo")])),
    ("pcf5arg", dict(detalle="Apertura 97, edición argentina (noviembre de 1997)", anio=1997, corto="5.0 ARG", portada="1996.jpg", etiqueta="Argentina",
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol 5.0 Apertura 97", iso="pcf5arg-work/iso", instalar="nfo")])),
    ("pcf6", dict(detalle="diciembre de 1997", anio=1997, corto="6.0", portada="1997.jpg",
                  discos=[dict(rol="cd", nombre="CD de PC Fútbol 6.0", iso="pcf6-work/iso", instalar="nfo")])),
    ("pcf6oro", dict(detalle="Edición de Oro (recopilatorio), noviembre de 1999", anio=1999, corto="6.0 ORO", portada="1997.jpg", etiqueta="Edición de Oro",
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol 6.0 Edición de Oro", iso="pcf6oro-work/iso", instalar="nfo")])),
    ("pcf6arg", dict(detalle="Apertura 98, edición argentina (1998)", anio=1998, corto="6.0 ARG", portada="1997.jpg", etiqueta="Argentina",
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol 6.0 Apertura 98", iso="pcf6arg-work/iso", instalar="nfo")])),
    ("pcf7", dict(detalle="CD del 28 de diciembre de 1998", anio=1998, corto="7", portada="1998.jpg",
                  discos=[dict(rol="cd", nombre="CD de PC Fútbol 7", iso="pcf7-work/iso", instalar="nfc")])),
    ("pcf7plus", dict(detalle="PC Fútbol 7 con el CD del Plus (septiembre de 1999)", anio=1999, corto="7 PLUS", portada="1998.jpg", etiqueta="Plus", extra="pcf7plus",
                      extra_copias=[["SIMULDAT/TEXTURAS/OTROS/vallas.bmp", "SIMULDAT/TEXTURAS/OTROS/vallas%s.bmp" % x] for x in ("esp", "mun", "bar", "arg", "fra", "ita", "ing")],
                      discos=[dict(rol="cd", nombre="CD de PC Fútbol 7", iso="pcf7-work/iso", instalar="nfc"),
                              dict(rol="cd2", nombre="CD de PC Fútbol 7 Plus", iso="pcf7plus-work/iso_plus", instalar="nfo")])),
    ("pcf2000", dict(detalle="con la Extensión (InstallShield)", anio=1999, corto="2000", portada="2000.jpg",
                     nota="Hacen falta los dos CD: el de PC Fútbol 2000 y el de su Extensión (valen sus ISO). Si ya lo tienes "
                          "instalado, también vale la carpeta C:\\PCF2000 de la instalación con la Extensión, junto con el CD de PC Fútbol 2000.",
                     # la instalación de InstallShield 5 de los dos CD (base y Extensión), deducida comparando con una instalación
                     # real en Windows 98: grupos de cada CAB a su carpeta, y la Utils.dll con MMX de cada CD (el instalador la
                     # copiaba si la CPU lo tenía: siempre, aquí)
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol 2000", iso="pcf2000src-work/iso",
                                  instalar=[["is6", "Program DLLs", ""], ["is6", "Program Executable Files", ""], ["is6", "Help Files", "AYUDA"],
                                            ["copia", "MMX/UTILS.DLL", "Utils.dll"],
                                            ["carpeta", "Goles"], ["carpeta", "GOLESEXT"], ["carpeta", "Notas"], ["carpeta", "Save"], ["carpeta", "SAVEEXT"]],
                                  sistema_is6="Shared DLLs"),
                             # solo para instalar (el juego no lo lee como D:); con la carpeta instalada no hace falta
                             dict(rol="ext", nombre="CD de la Extensión de PC Fútbol 2000", iso="pcf2000src-work/iso_ext", solo_instalar=True,
                                  instalar=[["is6", "DataBase Files", "DBDAT"], ["is6", "Dll Extension", "Extension"], ["is6", "Exe Extension", "Extension"],
                                            ["is6", "SimulDat", "Simuldat"], ["is6", "Graphics Files", ""], ["is6", "Root Extension", ""],
                                            ["is6", "Help Files", "AYUDA"], ["copia", "MMX/Utils.dll", "Extension/Utils.dll"]])])),
    ("pcf2001", dict(detalle="con las 13 actualizaciones oficiales (versión 3.6)", anio=2000, corto="2001", portada="2001.jpg",
                     nota="Hacen falta el CD y la carpeta ACTUALIZ con las 13 actualizaciones oficiales (PCFACT01 a PCFACT12 y PCFPATCH; "
                          "vale su ISO). La app reproduce la instalación de InstallShield y aplica las actualizaciones con el parcheador "
                          "original (RTPatch) traducido.",
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol 2001", iso="pcf2001src-work/iso",
                                  # la instalación de InstallShield 6 (lo que SETUP.INX hacía con DATA1.CAB y el CD), deducida comparando
                                  # con una instalación real: grupos del CAB a la raíz y carpetas del CD
                                  instalar=[["is6", "Exe & Dll", ""], ["is6", "Root", ""], ["arbol", "DBDAT", "DBDAT"], ["arbol", "SIMULDAT", "Simuldat"],
                                            ["arbol", "SFX", "SFX"], ["copia", "GRAFICOS.PAK", "GRAFICOS.PAK"], ["copia", "RC_DBASE.PAK", "rc_dbase.pak"],
                               ["carpeta", "Goles"], ["carpeta", "Notas"], ["carpeta", "Save/actual"], ["carpeta", "Save/Manager"]],
                                  sistema_is6="Shared DLLs")],
                     # las 13 actualizaciones oficiales, en su orden (cada EXE es un paquete con el .RTP y el parcheador); la 05
                     # trae además la Utils.dll con MMX, que el parcheador original copiaba si la CPU lo tenía (siempre, aquí), y al
                     # acabar queda update.ini con la versión
                     parches=dict(nombre="la carpeta ACTUALIZ con las 13 actualizaciones oficiales (o su ISO)", carpeta="pcfpatch-work/actualiz",
                                  orden=[("PCFACT01.exe", "PCFACT01.RTP"), ("PCFACT02.exe", "PCFACT02.RTP"), ("PCFACT03.exe", "PCFACT03.RTP"),
                                         ("PCFACT04.exe", "PCFACT04.RTP"), ("PCFPATCH.EXE", "PCFPATCH36.RTP"), ("PCFACT05.exe", "PCFACT05.RTP"),
                                         ("PCFACT06.exe", "PCFACT06.RTP"), ("PCFACT07.exe", "PCFACT07.RTP"), ("PCFACT08.exe", "PCFACT08.RTP"),
                                         ("PCFACT09.exe", "PCFACT09.RTP"), ("PCFACT10.exe", "PCFACT10.RTP"), ("PCFACT11.exe", "PCFACT11.RTP"),
                                         ("PCFACT12.exe", "PCFACT12.RTP")],
                                  copias={"PCFPATCH.EXE": [["UtilsMMX.dll", "Utils.dll"]]},
                                  escribe=[["update.ini", "V3.6\r\n"]]))),
    # ---- PC Basket
    ("pcbasket45", dict(detalle="edición para usuarios registrados (MS-DOS)", anio=1996, corto="4.5", sigla="PCB", necesita_cd=False,
                        discos=[dict(rol="cd", nombre="CD de PC Basket 4.5", iso="pcbasket45-work/iso", instalar=[["arbol", "BASKET4", ""]])])),
    ("pcbasket6", dict(detalle="temporada 97/98", anio=1998, corto="6.0", sigla="PCB",
                       discos=[dict(rol="cd", nombre="CD de PC Basket 6.0", iso="pcbasket6-work/iso", instalar="nfo")])),
    ("pcbasket65", dict(detalle="con la Extensión, febrero de 1999", anio=1999, corto="6.5", sigla="PCB",
                        # el lanzador y el reproductor de vídeo del CD no se usan (los sustituye la plataforma):
                        # no se copian
                        omitir=["PCB6.EXE", "PLAYVID.EXE"],
                        discos=[dict(rol="cd", nombre="CD de PC Basket 6.5", iso="pcbasket65-work/iso", instalar="nfo")])),
    # ---- PC Fútbol Selección Española
    ("pcsel96", dict(detalle="Eurocopa '96 (MS-DOS)", anio=1996, corto="EURO 96", sigla="SEL", necesita_cd=False,
                     discos=[dict(rol="cd", nombre="CD de PC Selección Española de Fútbol Eurocopa '96", iso="sel96-work/iso", instalar=[["arbol", "FILES", ""]])])),
    ("pcsel98", dict(detalle="Mundial '98", anio=1998, corto="MUNDIAL 98", sigla="SEL",
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol Selección Española Mundial '98", iso="sel98-work/iso", instalar="nfo")])),
    ("pcsel98act", dict(detalle="Mundial '98 con la Actualización Era Camacho (abril de 1999)", anio=1999, corto="MUNDIAL 98", sigla="SEL", etiqueta="Era Camacho", instalacion_base="sel98-work/game/PCSEL98",
                        nota="Hacen falta el CD de PC Fútbol Selección Española Mundial '98 y el de la Actualización Era Camacho (valen sus ISO). "
                             "La app instala el juego y aplica la actualización con el parcheador original (RTPatch) traducido.",
                        discos=[dict(rol="cd", nombre="CD de PC Fútbol Selección Española Mundial '98", iso="sel98-work/iso", instalar="nfo")],
                        parches=dict(nombre="el CD de la Actualización Era Camacho (o su ISO)", carpeta="sel98act-work/camacho",
                                     orden=[("PCFSel.rtp", "PCFSel.rtp")], programa="pcfpatch98", parcheador=["Patch.exe", "patchw32.dll"]))),
    ("pcsel2000", dict(detalle="Europa 2000 (InstallShield)", anio=2000, corto="EUROPA 2000", sigla="SEL",
                       discos=[dict(rol="cd", nombre="CD de PC Fútbol Selección Española Europa 2000", iso="sel2000-work/iso",
                                    instalar=[["is6", "Program DLLs", ""], ["is6", "Program Executable Files", ""], ["is6", "Help Files", "AYUDA"]],
                                    sistema_is6="Shared DLLs")])),
    ("pcbarca", dict(detalle="PC Barça (1997), en castellano", anio=1997, corto="PC BARÇA", sigla="FCB", etiqueta="Castellano",
                     discos=[dict(rol="cd", nombre="CD de PC Barça", iso="barca-work/iso", instalar="nfo")])),
    ("pcbarcacat", dict(detalle="PC Barça (1997), en catalán", anio=1997, corto="PC BARÇA", sigla="FCB", etiqueta="Català",
                        discos=[dict(rol="cd", nombre="CD de PC Barça", iso="barca-work/iso", instalar="nfo")])),
    ("pcbarca99", dict(detalle="PC Barça '99, en castellano", anio=1998, corto="PC BARÇA 99", sigla="FCB", etiqueta="Castellano",
                       discos=[dict(rol="cd", nombre="CD de PC Barça '99", iso="barca99-work/iso", instalar="nfo")])),
    ("pcbarca99cat", dict(detalle="PC Barça '99, en catalán", anio=1998, corto="PC BARÇA 99", sigla="FCB", etiqueta="Català",
                          discos=[dict(rol="cd", nombre="CD de PC Barça '99", iso="barca99-work/iso", instalar="nfo")])),
    ("pcbarcabasket99", dict(detalle="PC Barça Basket '99, en castellano", anio=1998, corto="BARÇA BASKET 99", sigla="FCB", etiqueta="Castellano",
                             discos=[dict(rol="cd", nombre="CD de PC Barça Basket '99", iso="barcabasket99-work/iso", instalar="nfo")])),
    ("pcbarcabasket99cat", dict(detalle="PC Barça Basket '99, en catalán", anio=1998, corto="BARÇA BASKET 99", sigla="FCB", etiqueta="Català",
                                discos=[dict(rol="cd", nombre="CD de PC Barça Basket '99", iso="barcabasket99-work/iso", instalar="nfo")])),
    ("pcrm", dict(detalle="PC Real Madrid '99", anio=1998, corto="REAL MADRID 99", sigla="RM",
                  discos=[dict(rol="cd", nombre="CD de PC Real Madrid '99", iso="rm-work/iso", instalar="nfo")])),
    ("pcrmbasket99", dict(detalle="PC Real Madrid Basket '99", anio=1998, corto="R. MADRID BASKET 99", sigla="RM",
                          discos=[dict(rol="cd", nombre="CD de PC Real Madrid Basket '99", iso="rmbasket99-work/iso", instalar="nfo")])),
    ("pcrm2000", dict(detalle="PC Real Madrid 2000", anio=1999, corto="REAL MADRID 2000", sigla="RM",
                      discos=[dict(rol="cd", nombre="CD de PC Real Madrid 2000", iso="rm2000-work/iso", instalar="nfo")])),
    ("pcatm2000", dict(detalle="PC Atlético de Madrid 2000", anio=1999, corto="ATLÉTICO 2000", sigla="ATM",
                       discos=[dict(rol="cd", nombre="CD de PC Atlético de Madrid 2000", iso="atm2000-work/iso", instalar="nfo")])),
    # ---- PC Calcio, PC Premier, PC France, PC River y las ediciones de Argentina e Italia
    ("pccalcio4", dict(detalle="temporada 95/96, edición en castellano (MS-DOS)", anio=1996, corto="CALCIO 4.0", sigla="PCC", necesita_cd=False,
                       discos=[dict(rol="cd", nombre="CD de PC Calcio 4.0", iso="pccalcio4-work/iso", instalar=[["arbol", "FILES", ""]])])),
    ("pccalcio5", dict(detalle="temporada 96/97, edición en castellano", anio=1997, corto="CALCIO 5.0", sigla="PCC",
                       discos=[dict(rol="cd", nombre="CD de PC Calcio 5.0", iso="calcio5-work/iso", instalar="nfo")])),
    ("pccalcio6", dict(detalle="temporada 97/98, edición en castellano", anio=1998, corto="CALCIO 6.0", sigla="PCC",
                       discos=[dict(rol="cd", nombre="CD de PC Calcio 6.0", iso="calcio6-work/mnt", base="Calcio6", instalar="nfo")])),
    ("pcarg5", dict(detalle="Apertura 97 revisado (abril de 1998), en el CD de PC Calcio 6.0", anio=1998, corto="ARGENTINA 5.0", sigla="PCF", etiqueta="Argentina",
                    discos=[dict(rol="cd", nombre="CD de PC Calcio 6.0", iso="pcarg5-work/iso", instalar="nfo")])),
    ("pcpremier5", dict(detalle="temporada 96/97", anio=1997, corto="PREMIER 5.0", sigla="PCP",
                        discos=[dict(rol="cd", nombre="CD de PC Premier 5.0", iso="premier5-work/iso", instalar="nfo")])),
    ("pcpremier6", dict(detalle="temporada 97/98, en el CD de PC France", anio=1998, corto="PREMIER 6.0", sigla="PCP",
                        discos=[dict(rol="cd", nombre="CD de PC France y PC Premier 6.0", iso="pf6-work/mnt", base="PREMIER6", instalar="nfo")])),
    ("pcfrance", dict(detalle="PC France 5.0, temporada 97/98", anio=1998, corto="FRANCE", sigla="PCF",
                      discos=[dict(rol="cd", nombre="CD de PC France y PC Premier 6.0", iso="pcfrance-work/iso", instalar="nfo")])),
    ("pcriver", dict(detalle="Clausura 2000", anio=2000, corto="PC RIVER", sigla="CARP",
                     discos=[dict(rol="cd", nombre="CD de PC River", iso="pcriver-work/iso", instalar="nfc")])),
    ("pcf4arg", dict(detalle="Apertura 96, edición argentina (MS-DOS)", anio=1996, corto="4.0 ARG", etiqueta="Argentina", necesita_cd=False,
                     discos=[dict(rol="cd", nombre="CD de PC Fútbol 4.0 Apertura 96", iso="ap96-work/iso", instalar=[["arbol", "FILES", ""]])])),
    ("pccalcio4it", dict(detalle="stagione 95/96, edición italiana (MS-DOS)", anio=1996, corto="CALCIO 4.0", sigla="PCC", etiqueta="Italia", necesita_cd=False,
                         discos=[dict(rol="cd", nombre="CD de PC Calcio 4.0 (Italia)", iso="calcio4it-work/iso", instalar=[["arbol", "FILES", ""]])])),
    ("pccalcio5it", dict(detalle="stagione 96/97, edición italiana", anio=1997, corto="CALCIO 5.0", sigla="PCC", etiqueta="Italia",
                         discos=[dict(rol="cd", nombre="CD de PC Calcio 5.0 (Italia)", iso="calcio5it-work/iso", instalar="nfo")])),
    ("pccalcio6it", dict(detalle="stagione 97/98, edición italiana", anio=1998, corto="CALCIO 6.0", sigla="PCC", etiqueta="Italia",
                         discos=[dict(rol="cd", nombre="CD de PC Calcio 6.0 (Italia)", iso="calcio6it-work/iso", instalar="nfo")])),
    ("pccalcio6plusit", dict(detalle="PC Calcio 6.0 con el CD del Plus (noviembre de 1998, stagione 98/99)", anio=1998, corto="CALCIO 6.0 PLUS", sigla="PCC", etiqueta="Plus",
                             nota="Hacen falta los dos CD: el de PC Calcio 6.0 (Italia), que es el que el juego lee, y el de PC Calcio 6.0 Plus (valen sus ISO).",
                             discos=[dict(rol="cd", nombre="CD de PC Calcio 6.0 (Italia)", iso="calcio6it-work/mnt", instalar="nfo"),
                                     dict(rol="cd2", nombre="CD de PC Calcio 6.0 Plus (Italia)", iso="calcio6plusit-work/mnt", instalar="nfo", solo_instalar=True)])),
    ("pccalcio7it", dict(detalle="stagione 98/99, edición italiana", anio=1999, corto="CALCIO 7", sigla="PCC", etiqueta="Italia", extra="pccalcio7it",
                         discos=[dict(rol="cd", nombre="CD de PC Calcio 7 (Italia)", iso="calcio7it-work/iso", instalar="nfo")])),
    ("pccalcio7plusit", dict(detalle="PC Calcio 7 con el CD del Plus (agosto de 1999, stagione 99/00)", anio=1999, corto="CALCIO 7 PLUS", sigla="PCC", etiqueta="Plus", extra="pccalcio7plusit",
                             nota="Hacen falta los dos CD: el de PC Calcio 7 (Italia), que es el que el juego lee, y el de PC Calcio 7 Plus (valen sus ISO).",
                             discos=[dict(rol="cd", nombre="CD de PC Calcio 7 (Italia)", iso="calcio7it-work/mnt", instalar="nfo"),
                                     dict(rol="cd2", nombre="CD de PC Calcio 7 Plus (Italia)", iso="calcio7plusit-work/mnt", instalar="nfo", solo_instalar=True)])),
    # ---- familia PC Fútbol 2000/2001 (InstallShield 5/6)
    ("pccalcio2000it", dict(detalle="edición italiana del PC Fútbol 2000 (InstallShield)", anio=1999, corto="CALCIO 2000", sigla="PCC", etiqueta="Italia",
                            discos=[dict(rol="cd", nombre="CD de PC Calcio 2000", iso="calcio2000it-work/iso",
                                         instalar=[["is6", "Program DLLs", ""], ["is6", "Program Executable Files", ""], ["is6", "Help Files", "AYUDA"]],
                                         sistema_is6="Shared DLLs")])),
    ("pccalcio2000plusit", dict(detalle="PC Calcio 2000 con el CD del Plus (septiembre de 2000)", anio=2000, corto="CALCIO 2000 PLUS", sigla="PCC", etiqueta="Italia · Plus",
                                nota="Hacen falta los dos CD: el de PC Calcio 2000 y el de PC Calcio 2000 Plus (valen sus ISO).",
                                discos=[dict(rol="cd", nombre="CD de PC Calcio 2000", iso="calcio2000it-work/iso",
                                             instalar=[["is6", "Program DLLs", ""], ["is6", "Program Executable Files", ""], ["is6", "Help Files", "AYUDA"]],
                                             sistema_is6="Shared DLLs"),
                                        dict(rol="ext", nombre="CD de PC Calcio 2000 Plus", iso="calcio2000plusit-work/mnt", solo_instalar=True,
                                             instalar=[["is6", "DataBase Files", "DBDAT"], ["is6", "Dll Extension", "Extension"], ["is6", "Exe Extension", "Extension"],
                                                       ["is6", "SimulDat", "Simuldat"], ["is6", "Graphics Files", ""], ["is6", "Root Extension", ""],
                                                       ["is6", "Help Files", "AYUDA"], ["copia", "MMX/Utils.dll", "Extension/Utils.dll"]])])),
    ("pccalcio2000eurit", dict(detalle="Europei 2000, edición italiana del Selección Española Europa 2000 (InstallShield)", anio=2000, corto="EUROPEI 2000", sigla="PCC", etiqueta="Italia",
                               discos=[dict(rol="cd", nombre="CD de PC Calcio 2000 Europei", iso="calcio2000eurit-work/iso",
                                            instalar=[["is6", "Program DLLs", ""], ["is6", "Program Executable Files", ""], ["is6", "Help Files", "AYUDA"]],
                                            sistema_is6="Shared DLLs")])),
    ("elf", dict(detalle="edición inglesa del PC Fútbol 2000 (febrero de 2000)", anio=2000, corto="EURO LEAGUE", sigla="ELF", etiqueta="Inglaterra",
                 discos=[dict(rol="cd", nombre="CD de Euro League Football", iso="elf-work/iso",
                              instalar=[["is6", "Program DLLs", ""], ["is6", "Program Executable Files", ""], ["is6", "Help Files", "AYUDA"]],
                              sistema_is6="Shared DLLs")])),
    ("elf2000", dict(detalle="edición alemana del PC Fútbol 2000 (septiembre de 2000)", anio=2000, corto="EURO LEAGUE 2000", sigla="ELF", etiqueta="Alemania",
                     discos=[dict(rol="cd", nombre="CD de Euro League Football 2000", iso="elf2000-work/iso",
                                  instalar=[["is6", "Exe & Dll", ""], ["is6", "Root", ""], ["copia", "MMX/UTILS.DLL", "Utils.dll"]],
                                  sistema_is6="Shared DLLs")])),
    ("pccalcio2001it", dict(detalle="edición italiana del PC Fútbol 2001 (InstallShield)", anio=2000, corto="CALCIO 2001", sigla="PCC", etiqueta="Italia",
                            discos=[dict(rol="cd", nombre="CD de PC Calcio 2001", iso="calcio2001it-work/iso",
                                         instalar=[["is6", "Exe & Dll", ""], ["is6", "Root", ""], ["arbol", "DBDAT", "DBDAT"], ["arbol", "SIMULDAT", "Simuldat"],
                                                   ["arbol", "SFX", "SFX"], ["copia", "GRAFICOS.PAK", "GRAFICOS.PAK"], ["copia", "RC_DBASE.PAK", "rc_dbase.pak"],
                                                   ["copia", "MMX/Utils.dll", "utils.dll"]],
                                         sistema_is6="Shared DLLs")])),
    # ---- Premier Manager (Gremlin Interactive; familia PC Fútbol 5.0/6.0, en inglés)
    ("premiermanager97", dict(detalle="temporada 1996/97, en inglés (abril de 1997)", anio=1997, corto="PREMIER MANAGER 97", sigla="PM",
                              discos=[dict(rol="cd", nombre="CD de Premier Manager 97", iso="pm97-work/iso", instalar="nfo")])),
    ("premiermanager98", dict(detalle="temporada 1997/98, en inglés (junio de 1998)", anio=1998, corto="PREMIER MANAGER 98", sigla="PM",
                              discos=[dict(rol="cd", nombre="CD de Premier Manager 98", iso="pm98-work/iso", instalar="nfo")])),
    ("premiermanager99", dict(detalle="temporada 1998/99, en inglés (febrero de 1999)", anio=1999, corto="PREMIER MANAGER 99", sigla="PM",
                              discos=[dict(rol="cd", nombre="CD de Premier Manager 99", iso="pm99-work/iso", instalar="nfo")])),
    # ---- Catálogo (juegos de Dinamic Multimedia que no son PC Fútbol)
    # Los Justicieros (MS-DOS): INST.EXE copiaba FILES\*.* a C:\JUSTIC y escribía ZORTON.CFG con la ruta del vídeo en el
    # CD; el programa (ZORTON.EXE) y el vídeo (SN00002.VIP, 246 MB) se quedan en el CD
    ("justicieros", dict(detalle="Zorton Brothers, febrero de 1996 (MS-DOS)", anio=1996, corto="LOS JUSTICIEROS", sigla="DM",
                         discos=[dict(rol="cd", nombre="CD de Los Justicieros", iso="justicieros-work/iso",
                                      instalar=[["arbol", "FILES", ""], ["escribe", "ZORTON.CFG", "D:\\sn00002.VIP"]],
                                      copiar=["SN00002.VIP", "ZORTON.EXE"])])),
    # EuroTour Cycling (InstallShield 6): el grupo «root» del CAB es la instalación entera; setup.ini (lo que dejaba el
    # diálogo de configuración del original) sale de core/juegos/eurotour/datos_extra
    ("eurotour", dict(detalle="abril de 2001 (InstallShield)", anio=2001, corto="EUROTOUR CYCLING", sigla="DM", extra="eurotour",
                      discos=[dict(rol="cd", nombre="CD de EuroTour Cycling", iso="eurotour-work/iso", instalar=[["is6", "root", ""]])])),
    # PC Atletismo 2000 (InstallShield 5): los grupos «Data» y «Program Executable Files» van a la raíz y los demás a
    # la carpeta de su nombre; la música (MUSICA\*.mp3) se lee del CD
    ("pcatletismo2000", dict(detalle="noviembre de 1999 (InstallShield)", anio=1999, corto="PC ATLETISMO 2000", sigla="PCA",
                             discos=[dict(rol="cd", nombre="CD de PC Atletismo 2000", iso="atletismo-work/iso",
                                          instalar=[["is6", "Program Executable Files", ""], ["is6", "Data", ""], ["is6", "Manager", "Manager"],
                                                    ["is6", "Models", "Models"], ["is6", "Sonidos", "Sonidos"], ["is6", "SaveGame", "SaveGame"]])])),
    # la Extended Edition se instala ENCIMA del juego original: primero lo del CD de PC Atletismo 2000 (operaciones
    # «de base»: se ejecutan con ese disco, que solo hace falta para instalar) y encima los grupos del CD de la Extended,
    # que es el que el juego lee como D: (musica\*.mp3)
    ("pcatletismo2000ext", dict(detalle="Extended Edition, septiembre de 2000 (InstallShield)", anio=2000, corto="PC ATLETISMO 2000", sigla="PCA", etiqueta="Extended Edition",
                                nota="Hacen falta los dos CD: el de PC Atletismo 2000 y el de la Extended Edition (valen sus ISO). Si ya lo tienes "
                                     "instalado, también vale la carpeta C:\\PCA2000 de la instalación con la Extended Edition, junto con el CD de la Extended Edition.",
                                discos=[dict(rol="cd", nombre="CD de PC Atletismo 2000 Extended Edition", iso="atletismoext-work/iso",
                                             instalar=[["de", "base", "is6", "Program Executable Files", ""], ["de", "base", "is6", "Data", ""],
                                                       ["de", "base", "is6", "Manager", "Manager"], ["de", "base", "is6", "Models", "Models"],
                                                       ["de", "base", "is6", "Sonidos", "Sonidos"], ["de", "base", "is6", "SaveGame", "SaveGame"],
                                                       ["is6", "Program Executable Files", ""], ["is6", "Data", ""], ["is6", "Manager", "Manager"],
                                                       ["is6", "Models", "Models"], ["is6", "Models2", "Models2"], ["is6", "Sonidos", "Sonidos"]]),
                                        dict(rol="base", nombre="CD de PC Atletismo 2000", iso="atletismo-work/iso", solo_instalar=True, instalar=[])])),
    # Hollywood Monsters, segunda edición (el programa de Windows): instalador de Dinamic con guiones; las escenas y las
    # voces (MONSTERS\RESOURCE.A00… y RESOURCE.004) se leen siempre del CD
    ("hollywoodmonsters", dict(detalle="segunda edición, abril de 1999 (Windows)", anio=1997, corto="HOLLYWOOD MONSTERS", sigla="DM",
                               discos=[dict(rol="cd", nombre="CD de Hollywood Monsters (segunda edición)", iso="hm-work/cd", instalar="nfo",
                                            copiar=["MONSTERS"])])),
    # Igor: Objetivo Uikokahonia (MS-DOS, la reedición de 1998): el guion IGOR.NFO del instalador y el IGOR.CFG que
    # escribía IRQ.EXE (la interrupción de la tarjeta de sonido; sin él no arranca). Las voces (IGOR\IGOR.DAT) se leen
    # del CD y la música son sus pistas de audio: hace falta la imagen completa (.mdf con su .mds, o .bin con su .cue)
    ("igor", dict(detalle="la reedición de Dinamic Multimedia, 1998 (MS-DOS)", anio=1994, corto="IGOR", sigla="DM",
                  nota="La música del juego son las pistas de audio del CD: para oírla hace falta una imagen completa del disco "
                       "(.mdf con su .mds al lado, o .bin con su .cue). Con una ISO, que solo lleva los datos, el juego funciona sin música.",
                  discos=[dict(rol="cd", nombre="CD de Igor: Objetivo Uikokahonia", iso="igor-work/cd",
                               instalar=[["nfo", "IGOR.NFO"], ["escribe", "IGOR.CFG", "IRQ = 5\r\n"]], copiar=["IGOR", "CDAUDIO"])])),
    # Runaway: A Road Adventure (tres CD, InstallShield 6): instalación completa. Del CAB del primer disco salen los
    # programas y los primeros ficheros de cada carpeta; RESOURCE, DATAA y DATAV de los tres discos van enteras a la
    # instalación. El instalador marcaba el tipo de instalación en el byte 0 de RESOURCE\RESOURCE.000 (3 = completa) y
    # el configurador dejaba RUNAWAY.INI en la carpeta de Windows. El juego solo comprueba que el CD esté puesto: busca
    # un fichero testigo de cada disco, que se dejan en la carpeta del CD enlazados a los de la instalación
    ("runaway", dict(detalle="Péndulo Studios, 2001 (tres CD, InstallShield)", anio=2001, corto="RUNAWAY", sigla="DM",
                     nota="Hacen falta los tres CD (valen sus ISO): se hace la instalación completa, unos 2 GB, y después ya no se necesitan.",
                     despues=[["bytes", "RESOURCE/RESOURCE.000", "0", "03"], ["windows", "RUNAWAY.INI", RUNAWAY_INI],
                              ["enlace_cd", "DATAA/DATAACA2.000", "DATAA/DATAACA2.000"], ["enlace_cd", "DATAA/DATAACA4.000", "DATAA/DATAACA4.000"],
                              ["enlace_cd", "DATAA/DATAACA6.000", "DATAA/DATAACA6.000"]],
                     discos=[dict(rol="cd", nombre="CD 1 de Runaway", iso="runaway-work/cd1", solo_instalar=True,
                                  instalar=[["is6", "App Executables", ""], ["is6", "Resource group", "RESOURCE"], ["is6", "Dataa group", "DATAA"],
                                            ["is6", "Datav group", "DATAV"], ["arbol", "RESOURCE", "RESOURCE"], ["arbol", "DATAA", "DATAA"],
                                            ["arbol", "DATAV", "DATAV"], ["carpeta", "SAVEGAME"], ["escribe", "RUNAWAY.INI", RUNAWAY_INI]]),
                             dict(rol="cd2", nombre="CD 2 de Runaway", iso="runaway-work/cd2", solo_instalar=True, firmas=["DATAV/DATAVE06.002"],
                                  instalar=[["arbol", "RESOURCE", "RESOURCE"], ["arbol", "DATAA", "DATAA"], ["arbol", "DATAV", "DATAV"]]),
                             dict(rol="cd3", nombre="CD 3 de Runaway", iso="runaway-work/cd3", solo_instalar=True, firmas=["DATAV/DATAVH03.001"],
                                  instalar=[["arbol", "RESOURCE", "RESOURCE"], ["arbol", "DATAA", "DATAA"], ["arbol", "DATAV", "DATAV"]])])),
]
NO_SE_INSTALA = {"proquini"}   # programas que la app no lanza (ProQuinielas: el lanzador del juego no lo abre)

# ---------------------------------------------------------------- utilidades
_cache = {}


def sha(p):
    st = os.stat(p)
    k = (p, st.st_size, int(st.st_mtime))
    c = _cache.get(p)
    if c and c[0] == st.st_size and c[1] == int(st.st_mtime):
        return c[2]
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    _cache[p] = (st.st_size, int(st.st_mtime), h.hexdigest())
    return _cache[p][2]


def resuelve(base, rel):
    """ruta real bajo base sin distinguir mayúsculas (None si no existe)"""
    p = base
    for parte in rel.replace("\\", "/").split("/"):
        if not parte:
            continue
        try:
            nombres = os.listdir(p)
        except (NotADirectoryError, FileNotFoundError):
            return None
        m = next((n for n in nombres if n.lower() == parte.lower()), None)
        if m is None:
            return None
        p = os.path.join(p, m)
    return p


def ficheros(raiz):
    out = {}
    for d, _, fs in os.walk(raiz):
        for f in fs:
            p = os.path.join(d, f)
            out[os.path.relpath(p, raiz)] = os.path.getsize(p)
    return out


def cpr_miembros(path):
    """[(nombre, tamaño, crc)] de un contenedor .CPR (entradas ZIP locales, sin directorio central)"""
    data = open(path, "rb").read()
    off, out = 0, []
    while off + 30 <= len(data) and data[off:off + 4] == b"PK\x03\x04":
        (_, _, flags, method, _, _, crc, csize, usize, nlen, xlen) = struct.unpack_from("<4sHHHHHIIIHH", data, off)
        name = data[off + 30:off + 30 + nlen].decode("cp850")
        if not name.endswith(("/", "\\")):
            out.append((name.replace("\\", "/"), usize, crc))
        off = off + 30 + nlen + xlen + csize
    return out


def lee_guion(path):
    """líneas de un .nfo (cp1252) o .NFC (cifrado: u16 longitud + bytes XOR 0xA5)"""
    d = open(path, "rb").read()
    if path.lower().endswith(".nfc"):
        o, lineas = 0, []
        while o + 2 <= len(d):
            n = struct.unpack_from("<H", d, o)[0]
            o += 2
            lineas.append(bytes(b ^ 0xA5 for b in d[o:o + n]).decode("cp1252", "replace"))
            o += n
        return lineas
    return d.decode("cp1252", "replace").splitlines()


def simula_guion(cd, path):
    """qué deja un guion del instalador: {destino relativo (minúsculas): (origen en el CD, miembro de CPR o None)}"""
    out = {}
    for linea in lee_guion(path):
        linea = linea.strip()
        if not linea or linea.startswith("*"):
            continue
        orden, resto = linea[0].upper(), linea[1:].strip()
        if orden == "D" or orden not in "FX":
            continue
        src, _, dst = (x.strip() for x in resto.partition(">"))
        dst = (dst or src).replace("\\", "/")
        real = resuelve(cd, src)
        if not real:
            continue
        if src.lower().endswith(".cpr"):
            carpeta = "" if orden == "F" else os.path.splitext(os.path.basename(dst))[0]
            for nombre, usize, crc in cpr_miembros(real):
                out[(os.path.join(carpeta, nombre)).lower()] = (os.path.relpath(real, cd), nombre)
            continue
        if os.path.isdir(real):
            for raiz, _, fs in os.walk(real):
                for f in fs:
                    o = os.path.join(raiz, f)
                    out[os.path.join(dst, os.path.relpath(o, real)).lower()] = (os.path.relpath(o, cd), None)
        else:
            out[dst.lower()] = (os.path.relpath(real, cd), None)
    return out


def guiones_del_cd(cd):
    """los guiones del instalador en la raíz del CD (INST_1xx, Ins6_1xx, InsF_…: por edición), en orden de nombre"""
    return sorted((n for n in os.listdir(cd) if n.lower().endswith((".nfo", ".nfc"))), key=str.lower)


# ---------------------------------------------------------------- por versión
def version(jid, cfg):
    J = json.load(open(os.path.join(CORE, "juegos", jid, "juego.json"), encoding="utf-8"))
    W = os.path.join(H, os.path.basename(os.path.expanduser(J["trabajo"])))
    game = os.path.join(W, "game", J["carpeta"])
    if cfg.get("instalacion_base"):   # con actualizaciones: los guiones se comparan con la instalación sin actualizar
        game = os.path.join(H, cfg["instalacion_base"])
    omitir = [o.lower() for o in cfg.get("omitir", [])]
    gf = ficheros(game)
    gl = {k.lower(): k for k in gf}
    principal = J["principal"].lower()
    # los programas: el principal y los que tienen C generado (build/<id>/gen-<programa>)
    gen = os.path.join(CORE, "build") if jid == "pcf7" else os.path.join(CORE, "build", jid)
    otros = sorted(n[4:] for n in os.listdir(gen) if n.startswith("gen-") and os.path.exists(os.path.join(gen, n, "funcs.h"))
                   and n[4:] not in NO_SE_INSTALA)
    programas = [jid] + [f"{jid}-{p}" for p in otros]
    v = dict(id=jid, nombre=J["nombre"], detalle=cfg.get("detalle", ""), anio=cfg.get("anio", 0), corto=cfg.get("corto", ""),
             portada=cfg.get("portada", ""), etiqueta=cfg.get("etiqueta", ""), sigla=cfg.get("sigla", "PCF"),
             carpeta=J["carpeta"], programas=programas,
             dos=bool(J.get("dos")), necesita_cd=cfg.get("necesita_cd", True), solo_instalada=cfg.get("solo_instalada", False))
    if cfg.get("nota"):
        v["nota"] = cfg["nota"]
    if omitir:
        v["omitir"] = omitir
    if cfg.get("despues"):   # operaciones para después de instalar (app/lanzador/versiones.h)
        v["despues"] = cfg["despues"]
    if cfg.get("extra"):
        v["extra"] = cfg["extra"]
        v["extra_copias"] = cfg.get("extra_copias", [])   # (origen, destino) dentro de la instalación, tras copiar extra
    # ---- binarios: los módulos que la plataforma reconstruye en memoria: el EXE de cada programa y las DLL (bin/)
    bindir = os.path.join(W, "bin")
    binarios = []
    for n in [principal] + [p + ".exe" for p in otros] + [d for d, _ in J["dlls"]]:
        p = resuelve(bindir, n)
        if not p:
            raise SystemExit(f"{jid}: falta {n} en {bindir}")
        mapa = p + ".le.map.json"
        if os.path.exists(mapa):   # 4.0: el PE es la conversión del LE original (.DAT)
            mp = json.load(open(mapa))
            binarios.append(dict(nombre=mp["origen"], tam=mp["tam"], sha256=mp["sha256"]))
        else:
            binarios.append(dict(nombre=os.path.basename(p), tam=os.path.getsize(p), sha256=sha(p)))
    # ---- discos: primero se simulan todos los guiones de todos los discos (en orden), para saber qué tapa qué
    raices = [os.path.join(H, d["iso"]) for d in cfg["discos"]]
    # «base»: el juego ocupa una subcarpeta del CD (el PC Calcio 6.0 en Calcio6\\ del suyo): guiones y firmas salen de ahí
    cds = [os.path.join(r, d["base"]) if d.get("base") else r for r, d in zip(raices, cfg["discos"])]
    todos = []   # (índice de disco, guion, salidas)
    for di, d in enumerate(cfg["discos"]):
        if d.get("instalar") in ("nfo", "nfc"):
            for g in guiones_del_cd(cds[di]):
                if g.lower().endswith("." + d["instalar"]):
                    sim = {k: val for k, val in simula_guion(cds[di], os.path.join(cds[di], g)).items() if k not in omitir}
                    if sim and not all("proquini" in k for k in sim):
                        todos.append((di, g, sim))
    final = {}   # destino → (cd, (origen, miembro)) tras los guiones elegidos, en orden
    elegidos = {di: [] for di in range(len(cfg["discos"]))}
    for i, (di, g, sim) in enumerate(todos):
        cd = cds[di]
        hay = [k for k in sim if k in gl]
        sobra = [k for k in sim if k not in gl]
        # ficheros distintos de los de la instalación valen si un guion posterior (sin sobras) los vuelve a dejar
        tapados = set()
        for dj, g2, sim2 in todos[i + 1:]:
            if all(k in gl for k in sim2):
                tapados |= set(sim2)
        distinto = [k for k in hay if sim[k][1] is None and k not in tapados
                    and sha(os.path.join(cd, sim[k][0])) != sha(os.path.join(game, gl[k]))]
        ok = len(hay) >= 0.8 * len(sim) and not sobra and not distinto
        nuevo = any(k not in final or final[k][1] != val for k, val in sim.items())
        motivo = "" if ok and nuevo else " (no aporta nada)" if ok else f" ({len(sobra)} que la instalación no tiene, {len(distinto)} distintos)"
        print(f"  {jid}: {g}: {len(sim)} salidas, {len(hay)} en la instalación → {'SÍ' if ok and nuevo else 'no'}{motivo}")
        if ok and nuevo:
            elegidos[di].append([cfg["discos"][di]["instalar"], g])
            for k, val in sim.items():
                final[k] = (cd, val)
    if final:   # comprobación: lo que dejan los guiones elegidos es lo que hay en la instalación de trabajo
        mal = [k for k, (cd, (src, miembro)) in final.items()
               if k in gl and miembro is None and sha(os.path.join(cd, src)) != sha(os.path.join(game, gl[k]))]
        faltan = [k for k in final if k not in gl]
        sin = [k for k in gl if k not in final and not k.startswith("proquini/")]
        print(f"  {jid}: guiones: {len(final)} ficheros; {len(mal)} distintos de la instalación, {len(faltan)} que la instalación no tiene, "
              f"{len(sin)} de la instalación que no salen de los guiones")
        for k in mal[:10]:
            print(f"     distinto: {k}")
        for k in faltan[:10]:
            print(f"     sobra: {k}")
        for k in sin[:12]:
            print(f"     falta: {k}")
    discos = []
    for di, d in enumerate(cfg["discos"]):
        cd = cds[di]
        cf = ficheros(cd)
        por_tam = {}
        for rel, tam in cf.items():
            por_tam.setdefault(tam, []).append(rel)

        def en_cd(tam, h):
            for rel in por_tam.get(tam, []):
                if sha(os.path.join(cd, rel)) == h:
                    return rel
            return None
        # binarios que están en este CD (por hash); las DLL se copian a WINDOWS\SYSTEM
        sistema = []
        en_este = {}
        for b in binarios:
            rel = en_cd(b["tam"], b["sha256"])
            if rel:
                en_este[b["nombre"].lower()] = rel
                b.setdefault("origen", []).append([d["rol"], rel])
                if b["nombre"].lower().endswith(".dll"):
                    sistema.append([rel, b["nombre"].upper()])
        # firmas: el identificador del disco, el programa principal si está en el CD y el primer guion
        raiz = [n for n in os.listdir(cd) if os.path.isfile(os.path.join(cd, n))]
        cand = [n for n in raiz if n.lower() == "disk.id"]
        if principal in en_este:
            cand.append(en_este[principal])
        elif binarios[0]["nombre"].lower() in en_este:
            cand.append(en_este[binarios[0]["nombre"].lower()])
        cand += [n for n in raiz if n.lower() in ("inst_100.nfo", "inst_100.nfc", "install.dat", "layout.bin", "autorun.inf")]
        cand += d.get("firmas", [])   # discos sin nada reconocible en la raíz (los CD 2 y 3 de Runaway): ficheros que se dicen
        firmas = []
        pre = d["base"] + "/" if d.get("base") else ""   # las firmas van desde la raíz del CD
        for r in cand:
            if len(firmas) < 3 and pre + r not in [f[0] for f in firmas]:
                firmas.append([pre + r, sha(os.path.join(cd, r)), os.path.getsize(os.path.join(cd, r))])
        inst = d.get("instalar")
        if d.get("sistema_is6"):   # las DLL compartidas van dentro del CAB de InstallShield: el grupo entero a WINDOWS\SYSTEM
            sistema = [["is6:" + d["sistema_is6"], ""]]
        if d.get("solo_instalar"):   # un disco que solo hace falta para instalar: nada a D: ni a WINDOWS\SYSTEM
            sistema = []
        disco = dict(rol=d["rol"], nombre=d["nombre"], firmas=firmas,
                     instalar=elegidos[di] if inst in ("nfo", "nfc") else (inst or []),
                     copiar=[] if d.get("solo_instalar") else d["copiar"] if "copiar" in d else J.get("web", {}).get("cd", "*") if d["rol"] == "cd" else "*",
                     sistema=sistema)
        if d.get("solo_instalar"):
            disco["solo_instalar"] = True
        if d.get("base"):
            disco["base"] = d["base"]
        discos.append(disco)
    v["discos"] = discos
    if cfg.get("parches"):   # las actualizaciones oficiales: nombre, SHA-256 y tamaño de cada paquete, y qué hacer con cada uno
        pc = cfg["parches"]
        pdir = os.path.join(H, pc["carpeta"])
        lista_p = []
        for exe, rtp in pc["orden"]:
            r = resuelve(pdir, exe)
            if not r:
                print(f"  {jid}: AVISO: falta {exe} en {pdir}")
                continue
            lista_p.append(dict(nombre=exe, sha256=sha(r), tam=os.path.getsize(r), rtp=rtp, copias=pc.get("copias", {}).get(exe, [])))
        v["parches"] = dict(nombre=pc["nombre"], ficheros=lista_p, escribe=pc.get("escribe", []))
        if pc.get("programa"):   # otro parcheador traducido (por defecto, pcfpatch) y, si las actualizaciones vienen sueltas, sus ficheros
            v["parches"]["programa"] = pc["programa"]
            v["parches"]["parcheador"] = pc.get("parcheador", [])
    # binarios que deja la instalación (o que vienen en ella) y los de WINDOWS\SYSTEM
    gpor_tam = {}
    for rel, tam in gf.items():
        gpor_tam.setdefault(tam, []).append(rel)
    dc = os.path.join(W, "drive_c")
    for b in binarios:
        for rel in gpor_tam.get(b["tam"], []):
            if sha(os.path.join(game, rel)) == b["sha256"]:
                b.setdefault("origen", []).append(["instalacion", rel])
                break
        r = resuelve(dc, "WINDOWS/SYSTEM/" + b["nombre"])
        if r and os.path.getsize(r) == b["tam"] and sha(r) == b["sha256"]:
            b.setdefault("origen", []).append(["sistema", os.path.basename(r)])
        if not any(o[0] != "sistema" for o in b.get("origen", [])):
            print(f"  {jid}: AVISO: {b['nombre']} no está en ningún CD ni en la instalación: el usuario tendrá que aportarlo")
    # un programa que el instalador no copiaba (INFOSURF.EXE en los PC Calcio italianos) se reconstruye desde el CD: si del CD
    # solo se copia una parte (web.cd), tiene que ir en ella (con la ISO montada no hace falta: se lee el CD entero)
    for b in binarios:
        og = b.get("origen", [])
        if b["nombre"].lower().endswith(".dll") or any(o[0] == "instalacion" for o in og):
            continue
        for rol, rel in og:
            dd = next((x for x in discos if x["rol"] == rol), None)
            if dd and not dd.get("base") and isinstance(dd["copiar"], list) and not dd.get("solo_instalar"):
                arriba = rel.replace("\\", "/").split("/")[0]
                if arriba.lower() not in [c.lower() for c in dd["copiar"]]:
                    dd["copiar"] = dd["copiar"] + [arriba]
                    print(f"  {jid}: {arriba} no se instala: se copia con el CD")
    v["binarios"] = binarios
    # firmas de una carpeta instalada: el programa principal y el siguiente binario que deje la instalación
    inst_firmas = []
    for b in binarios:
        o = next((x for x in b.get("origen", []) if x[0] == "instalacion"), None)
        if o and len(inst_firmas) < 2:
            inst_firmas.append([o[1], b["sha256"], b["tam"]])
    v["instalada"] = dict(firmas=inst_firmas)
    # mods con programa propio (core/juegos/<id>/juego.json con «mod_de»: este juego): la app los reconoce por su EXE
    # principal y, si el mod activo lo trae, arranca su traducción en vez de la de esta versión
    mp = []
    for d in sorted(os.listdir(os.path.join(CORE, "juegos"))):
        jj = os.path.join(CORE, "juegos", d, "juego.json")
        if not os.path.exists(jj):
            continue
        M = json.load(open(jj, encoding="utf-8"))
        if M.get("mod_de") != jid:
            continue
        exe = os.path.join(H, os.path.basename(os.path.expanduser(M["trabajo"])), "bin", M["principal"])
        mp.append(dict(programa=M["id"], nombre=M.get("mod_nombre", M["nombre"]), fichero=M["principal"],
                       sha256=M["sha256"][M["principal"]], tam=os.path.getsize(exe)))
        if sha(exe) != M["sha256"][M["principal"]]:
            raise SystemExit(f"{M['id']}: {exe} no es el de juego.json")
    if mp:
        v["mods_programa"] = mp
    return v


def main():
    global _cache
    if os.path.exists(CACHE):
        _cache = {k: tuple(v) for k, v in json.load(open(CACHE)).items()}
    solo = set(sys.argv[1:])
    actual = {}
    if os.path.exists(SALIDA):
        actual = {v["id"]: v for v in json.load(open(SALIDA, encoding="utf-8"))["versiones"]}
    out = []
    for jid, cfg in VERSIONES:
        if solo and jid not in solo:
            if jid in actual:
                out.append(actual[jid])
            continue
        print(f"== {jid}")
        t = time.time()
        out.append(version(jid, cfg))
        print(f"   {time.time() - t:.0f} s")
        json.dump({k: list(v) for k, v in _cache.items()}, open(CACHE, "w"))
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump({"generado": time.strftime("%Y-%m-%d"), "versiones": out}, f, ensure_ascii=False, indent=1)
    print(f"{SALIDA}: {len(out)} versiones")


if __name__ == "__main__":
    main()
