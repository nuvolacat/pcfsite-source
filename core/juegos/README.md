# Juegos

Cada carpeta es un PC Fútbol traducido con el núcleo común (`recomp/` traduce, `platform/` reimplementa Windows y
DirectX, `web/` es el reproductor del navegador). Aquí va solo lo propio de cada juego:

- `juego.json`: la ficha técnica (abajo, clave a clave). Las claves `*_notas` son documentación: lo que se averiguó
  del juego al portarlo (instalación, lanzador, DLL, sonido, CD) y el estado.
- `unresolved.txt`: direcciones (hex, una por línea) de funciones que Ghidra no definió y el juego llama por puntero;
  el traductor las añade como entradas. `unresolved-<programa>.txt` para los demás programas del CD.
- `funciones/<binario>.txt`: las funciones que encontró Ghidra («dirección tamaño [marca]», `tools/funciones.py`). El
  traductor las usa cuando no está la exportación de Ghidra (`decomp/<binario>/functions.tsv`): así se traduce igual
  sin Ghidra. Sin ninguna de las dos, las funciones se descubren al traducir y los cortes salen distintos (no funciona).
- `precarga-caliente.txt`: ficheros que la web descarga primero (ver `tools/web_datos.py`). Con `web.precarga_en_orden` en `juego.json`
  se respeta su orden también con los de más de 50 MB, que si no van al final (Runaway lee dos de 100 MB nada más arrancar).

Se elige con `PCF_JUEGO=<id>` (por defecto `pcf7`) al traducir (`recomp/build.py`) y con `-DPCF_JUEGO=<id>` en CMake.
El C traducido va a `build/gen*` para `pcf7` y a `build/<id>/gen*` para los demás.

| id | Juego | Estado |
|---|---|---|
| `pcf4` | PC Fútbol 4.0 (versión 4.1 del CD, MS-DOS con DOS/4GW) | completado: Manager, Promanager, Historia, Base de datos; VGA 640x480x16, Sound Blaster; también en el navegador |
| `pcf5` | PC Fútbol 5.0 (dic-1996) | completado, también en el navegador |
| `pcf5oro` | PC Fútbol 5.0 Edición de Oro (oct-1997) | completado, también en el navegador |
| `pcf5arg` | PC Fútbol 5.0 Apertura 97, edición argentina (nov-1997) | completado: menú, Torneo Manager, oficina, partido 3D, Base de datos, grabar y cargar; también en el navegador |
| `pcf6` | PC Fútbol 6.0 (dic-1997) | completado, también en el navegador |
| `pcf6oro` | PC Fútbol 6.0 Edición de Oro (nov-1999) | completado, también en el navegador |
| `pcf6arg` | PC Fútbol 6.0 Apertura 98, edición argentina (1998) | completado: menú, Torneo Manager, oficina, Base de datos y Seguimiento, partido 3D, grabar y cargar; también en el navegador |
| `pcf7` | PC Fútbol 7 (CD del 28-dic-1998) | completado, también en el navegador |
| `pcf7plus` | PC Fútbol 7 Plus (sept-1999) | completado, también en el navegador |
| `pcf2000` | PC Fútbol 2000 + Extensión (dic-1999/sept-2000) | completado: menú, Euromanager, oficina y partido 3D (motor nuevo: DirectX 7); Historia, Base de datos, Seguimiento y FutbolQuiz (DBASEWIN, encadenado con `salida_menu`); música MIDI (DirectMusic, con reverberación) y panel de ayuda; en el navegador, datos en R2 (datos.pcfsite.com/pcf2000) |
| `pcf2001` | PC Fútbol 2001 con las 13 actualizaciones (3.6, jul-2001) | completado: menú, Euromanager (ofertas y contrato), oficina, partido en modo resultado y en 3D, música MP3 por DirectShow (dshow.cpp), partidas; en el navegador, datos en R2 (datos.pcfsite.com/pcf2001) |
| `pcf2001act` | PC Fútbol 2001 · Actualización 26/27: el mod de la comunidad (temporada 2026/27, de Fernandiyol) sobre el 3.6, con su `manager.exe` cambiado y código nuevo en el relleno de `.text` | completado en nativo y en la app (se arranca cuando el mod importado trae su `manager.exe`): menú, Euromanager, ofertas, pretemporada, oficina y partido; la versión web, preparada en la rama `pcf2001act-web` sin publicar |
| `pcf2001fran` | PCF 2001 Remastered 26/27: el mod de FranThebigboss84 (temporada 2026/27) sobre el 3.6, con código nuevo en el relleno de `.text` de `manager.exe` y de `gfxwin.dll` y una sección de datos `.names` | nativo: menú, Euromanager, oficina y partidos en modo resultado; en la web, en el apartado /mods |

| `pcfpatch` | (no es un juego) el parcheador RTPatch de las actualizaciones del 2001: `patchw32.dll` traducida, que la app llama con `PCF7_RTPATCH` (`platform/src/pcfpatch.cpp`) |

## La carpeta de trabajo (`trabajo`, fuera del repo)

```
~/<id>-work/
  iso/            el contenido del CD tal cual (lo que el juego ve como D:)
  game/<CARPETA>/ la instalación (C:\<CARPETA>): lo que el instalador original copiaba, reproducido con las
                  herramientas de tools/ (cpr.py, instalar_nfo.py, unshield) o sacado de una instalación real
  drive_c/        el resto del disco C: (WINDOWS/SYSTEM con las DLL compartidas que copiaba el instalador)
  bin/            los binarios que se traducen (EXE, DLL propias, MFC42/MSVCRT… del CD), en el nombre que usa juego.json
  decomp/<bin>/   la exportación de Ghidra (functions.tsv, imports.tsv, strings.tsv, decomp_*.c, callgraph.json)
  ghidra/proj/    el proyecto de Ghidra
  <id>.log        el registro de la última ejecución (PCF7_LOG lo cambia)
```

Las rutas se pueden cambiar sin tocar `juego.json`: `PCF7_WORK` (toda la carpeta), `PCF7_GAME`, `PCF7_CD`,
`PCF7_DRIVE_C`.

## `juego.json`, clave a clave

| Clave | Qué es |
|---|---|
| `id`, `nombre` | el identificador (carpeta, `PCF_JUEGO`, ejecutable, URL `/jugar/<id>/`) y el nombre |
| `carpeta` | la carpeta de instalación: `C:\<carpeta>` (el directorio de trabajo del juego al arrancar) |
| `trabajo` | la carpeta de trabajo (`~/…`) |
| `principal` | el programa principal (`manager.exe`, `pcfutbol.exe`); su C va a `gen/`, su ejecutable se llama `<id>` |
| `dos` | `true` en los juegos de MS-DOS: activa `dos.cpp`, `vga.cpp`, `sb.cpp` y la traducción de `int`/`in`/`out` |
| `dlls` | `[[nombre, base]]`: las DLL que se traducen con el programa y dónde se cargan (apiladas desde `0x2000000`, alineadas a 64 KB según `SizeOfImage`). El orden es el de carga (`DllMain`) |
| `programas` | los demás programas del CD que se traducen (`PCF7_TARGET=<programa>`): `{}` si usan las mismas DLL que el principal, o `{"carpeta", "apiladas": [...]}` si traen las suyas (ProQuinielas del 7, en Visual Basic) |
| `salida_menu` | dirección donde el menú deja el apartado elegido al salir: el lanzador la lee y arranca el programa que toque |
| `lanzador` | `{apartado: [programa, argumento]}`: la tabla del lanzador original (`PCF7.EXE`, `FUTBOL4.EXE`…); `""` termina |
| `argumentos` | (MS-DOS) los argumentos con que el lanzador original arranca cada programa; por defecto `0 C C` (PC Fútbol 4.0) |
| `lanzador_borra` | (MS-DOS) ficheros de la instalación que el lanzador original borra al arrancar (el estado de la sesión anterior) |
| `entorno` | variables de entorno propias del juego, además de las de un Windows 98 recién instalado |
| `cd_etiqueta` | la etiqueta de volumen del CD, para los juegos que buscan su CD por ella (EuroTour Cycling); por defecto `PCF7` |
| `registro` | `{clave: {valor: cadena}}`: lo que el instalador dejaba en el registro de Windows y el juego lee (EuroTour Cycling: la carpeta de instalación) |
| `ddraw_activa` | `true`: `SetCooperativeLevel` en modo exclusivo activa la aplicación (`WM_ACTIVATEAPP`) en ese momento, como en Windows, y no al mostrar la ventana (EuroTour Cycling) |
| `dialogo_ejecuta` | `true`: `DialogBoxParamA` ejecuta el procedimiento del diálogo sin ventana (`WM_INITDIALOG` y Aceptar) en vez de darlo por aceptado; además DirectDraw anuncia `DDCAPS_3D` (PC Atletismo 2000: su diálogo de configuración enumera ahí tarjetas y modos de vídeo) |
| `dinput_raton` | `{"x": dir, "y": dir}`: dónde guarda el juego su puntero. El ratón de DirectInput da entonces el movimiento y los botones del host, ajustado para que ese puntero quede debajo del del sistema (PC Atletismo 2000) |
| `ceder_bucles` | `true`: todos los bucles del juego sueltan el testigo de vez en cuando (como mucho una vez por ms), como si Windows los interrumpiera; para juegos que esperan en bucle a un temporizador o a otro hilo sin llamar a Windows (Hollywood Monsters; `recomp/README.md`) |
| `temporizadores` | `true`: `timeSetEvent` crea temporizadores de verdad, cada uno un hilo del juego (PC Atletismo 2000: su reproductor de MP3; Runaway; Hollywood Monsters, que lleva todo su tiempo con ellos) |
| `dos16p` | `true` (con `dos` y `dos16`): programa de MS-DOS de 16 bits en modo protegido, un ejecutable segmentado (NE) con extensor de DOS de 16 bits. `recomp/build16.py` carga los segmentos con selectores y la plataforma da los servicios del extensor (Igor: Objetivo Uikokahonia) |
| `pila` | (hex, opcional) tamaño de la pila del hilo principal si el juego necesita más |
| `parches` | `{binario: [[dirección, bytes hex, motivo]]}`: parches de bytes al binario antes de traducir (lo mínimo: anticopia) |
| `mod_de`, `mod_nombre` | en un mod con programa propio: la versión sobre la que va y su nombre. `app/tools/versiones.py` lo apunta en la ficha de esa versión (`mods_programa`) y la app, si el mod activo trae este EXE principal, arranca esta traducción en vez de la de la versión |
| `texto_relleno` | `[programas]` cuyo código sigue en el relleno de `.text`, tras su `VirtualSize` (Windows lo carga: la sección ocupa la página entera). Para los mods que meten código nuevo ahí (`pcf2001act`) |
| `funciones_de` | el juego cuyas listas `funciones/` valen también para este (un mod sobre el mismo EXE: `pcf2001fran` usa las de `pcf2001act`) |
| `web.excluir` | ficheros de los datos que no se publican (la partida de prueba, lo que el juego deja al usarse) |
| `web.cd` | la parte del CD que se publica (sin instalador, DirectX, vídeos de la intro…); sin la clave, todo |
| `sha256` | `{binario de bin/: SHA-256}`: los de la edición soportada. `recomp/build.py` se para si el binario es otro (otra edición del CD: necesita su propio `juegos/<id>/`); `PCF7_OTRA_EDICION=1` traduce igualmente |
| `*_notas` | documentación: `instalacion_notas`, `lanzador_notas`, `dlls_notas`, `sonido_notas`, `cd_notas`, `parches_notas`, `origen_notas`, `estado_notas` |

Las bases de las DLL las calcula uno con `SizeOfImage` de cada PE (`pefile`), 64 KB entre imágenes, y las escribe en
`dlls`; el montículo empieza por encima de la última (`PCF7_HEAP_LO`, lo fija CMake).

## Añadir un juego

1. Carpeta de trabajo con el CD, la instalación y los binarios (la instalación se reproduce con las herramientas del
   instalador original: `.CPR`/`.nfo` en los de Dinamic, `unshield` en los InstallShield del 2000 y 2001; los RTPatch del
   2001 los aplica la propia `patchw32.dll` traducida (`juegos/pcfpatch`), verificado contra una instalación real).
2. `juegos/<id>/juego.json` con lo de arriba. Las DLL propias se traducen con el EXE; las de Microsoft del CD (MFC42,
   MSVCRT, MSVCP60, MSVCIRT) también, porque el juego las llama de verdad.
3. Ghidra, traducción, compilación nativa (ver `core/README.md`). Arrancar sin ventana y leer el registro: lo
   primero que sale son las APIs que faltan (`stubs_default.c` avisa de cada una) y las funciones sin traducir.
4. Lo que el juego pide de Windows y no existe va en un fichero propio de la plataforma (`platform/src/<id>.cpp`), para
   no tocar el núcleo si no hace falta; lo que es general (un subsistema entero: DirectShow, DirectMusic) va en el suyo.
5. Versión web, datos (`tools/web_datos.py`, `web.cd`), prueba con `tools/web_guion.py`, R2 y despliegue.
6. Ficha en `data/juegos.json` del sitio con capturas reales, y una fila en esta tabla.
