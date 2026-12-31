# Runaway: A Road Adventure (Péndulo Studios, 2001)

Aventura gráfica en tres CD, publicada en España por Dinamic Multimedia. Un solo programa, `Runaway.exe` (Windows,
Visual C++ 6), a 1024×768 y 16 bits con DirectDraw 7, DirectSound, DirectInput y DirectShow. Publicado en la web
(`/runaway`, grupo Catálogo) el 9 de diciembre de 2026. En la app de escritorio se hace la instalación completa desde
los tres CD (ver «La app» más abajo).

## La carpeta de trabajo (`~/runaway-work`)

- `game/RUNAWAY/`: la instalación completa con los ficheros de los tres CD juntos (`RESOURCE\`, `DATAA\`, `DATAV\`,
  `SAVEGAME\`, `RUNAWAY.INI`). `Configuracion.exe` no se traduce ni se publica.
- `drive_c/WINDOWS/RUNAWAY.INI`: el juego lee de ahí la tarjeta elegida; sin él dice «adaptador no configurado».
- `iso/` (el CD, `D:`): basta con los tres ficheros testigo `DATAA\DATAACA2.000`, `DATAACA4.000` y `DATAACA6.000`
  (uno por disco, con su tamaño exacto). Con los tres a la vez el juego da por puesto el disco que pida.

## Lo que hay que saber del juego

- **Tipo de instalación**: el byte 0 de `RESOURCE\RESOURCE.000`. 0 = sin instalar («no fue instalado correctamente»),
  1 = mínima (lee del CD), 3 = completa (todo de la carpeta; el CD solo se comprueba). Aquí va a 3.
- **Estado dentro de un fichero de datos**: los bytes 1 a 9 de ese mismo fichero guardan el capítulo más alto alcanzado
  (byte 2; con ≥ 1 el juego se salta la presentación y ofrece «Jugar el capítulo 1») y las opciones (bytes 3 a 9).
  Además usa una zona de 9 MB del fichero como memoria temporal mientras muestra el menú. Por eso existen los
  «parches» de `platform/src/kfile.cpp`: en la web (y en nativo con `PCF7_PARCHES=1`) el fichero no se toca; lo escrito
  va a `RESOURCE.000.parche` (solo los trozos de hasta 64 KB: lo temporal se queda en memoria) y viaja con la partida.
  Los datos publicados tienen que salir con esos bytes como recién instalado (`03 01 00 01…`): antes de
  `tools/web_datos.py`, comprobar con `xxd -l 10` y que no haya ningún `*.parche` en `game/`.
- **El CD**: el juego reconoce su CD buscando una unidad con los ficheros testigo en la que **no** pueda crear
  `RESOURCE\RESOURCE.CFG`. Por eso crear un fichero en `D:` falla con `ERROR_WRITE_PROTECT`.
- **Vídeos** (`DATAV\*.001`, AVI con MS-MPEG4 v3 y algún MPEG-1): la cabecera de cada fichero está cifrada. El juego
  escribe la buena justo antes de abrirlo (sale de la tabla de `DATAVC00.001`) y la vuelve a cifrar al cerrarlo. Esas
  escrituras son parches «volátiles»: solo en memoria, y `amstream.cpp` lee a través de ellos. Reproduce con
  `AMMultiMediaStream`: `SetPositions(actual, final)` en fotogramas y `Update` de la muestra hasta llegar al final.
  Después de cada `Update` lee la posición y repite el vídeo hasta que llega a la parada. En `DATAVB03.001` (Brian deja
  la peluca en la cama del hospital, 76 fotogramas) la parada es 76, uno más que el último fotograma: con el último en
  pantalla, la posición tiene que dar ya la parada, como en DirectShow; si da 75, el juego pide el 75 sin fin y la
  imagen se congela (foro t/526, p/4732). Es el único vídeo con la parada fuera del fichero.
- **Sonido**: ocho hilos de voces y música, cada uno esperando los eventos de `IDirectSoundNotify` para rellenar su
  búfer, más un hilo de temporizador (`temporizadores` en `juego.json`; sin él, «Recursos insuficientes»).
- **Manejo**: botón izquierdo actúa, botón derecho cambia la acción del cursor (mirar / coger o usar), Esc abre el
  menú (cargar, salvar, borrar, opciones). Las partidas van a `SAVEGAME\`.

## Construir y probar

```bash
cd core
cmake -S . -B build/native-runaway -G Ninja -DCMAKE_BUILD_TYPE=Release -DPCF_JUEGO=runaway -DPCF_FFMPEG_DIR=/opt/homebrew
ninja -C build/native-runaway
PCF7_PARCHES=1 build/native-runaway/runaway            # siempre con PCF7_PARCHES: no ensucia la instalación

tools/ffmpeg_web.sh                                    # una vez: FFmpeg mínimo para WebAssembly
emcmake cmake -S . -B build/web-runaway -G Ninja -DPCF_JUEGO=runaway -DCMAKE_BUILD_TYPE=Release && ninja -C build/web-runaway
PCF_JUEGO=runaway python3 tools/web_datos.py           # 185 ficheros, 2,1 GB; precarga de 469 MB (precarga-caliente.txt)
```

La presentación no se puede saltar la primera vez: hay unos nueve minutos desde el arranque hasta la primera escena
jugable (la habitación del hospital), así que las pruebas automáticas tienen que ser largas.

## La app

- **Instalación** (`app/tools/versiones.py`): del CAB de InstallShield 6 del primer CD salen los grupos «App
  Executables», «Resource group», «Dataa group» y «Datav group»; las carpetas `RESOURCE`, `DATAA` y `DATAV` de los
  tres discos se copian enteras. Después (operaciones `despues` de `versiones.json`): el byte 0 de
  `RESOURCE\RESOURCE.000` pasa a 3 (instalación completa), se escribe `RUNAWAY.INI` en `C:\WINDOWS` y los tres
  ficheros testigo se dejan en la carpeta del CD como enlaces duros a los de la instalación. Queda idéntica a la
  instalación de referencia (salvo `default.pal`, que es del instalador y el juego no usa). Los tres discos son
  `solo_instalar`: después no hace falta ninguno.
- **Vídeo**: FFmpeg estático y recortado, `app/tools/ffmpeg.sh` (`"ffmpeg": true` en `juego.json`; CMake lo enlaza con
  `-DPCF_FFMPEG_APP`, que ponen los `empaquetar.sh`).
- En la app el juego escribe en sus ficheros como el original (el estado en `RESOURCE.000` y la cabecera de cada
  vídeo al abrirlo y cerrarlo): no se usan parches.

## Probado y pendiente

Probado (nativo en macOS y en Chromium): logotipos, presentación completa con sus vídeos y créditos, cinemáticas del
capítulo 1, la habitación del hospital, el menú de Esc. En nativo, con ratón de verdad, el principio del capítulo 1.

Pendiente:

- Recorrer el resto del juego; guardar y cargar partidas en la web; los capítulos de los discos 2 y 3.
- El sonido en el navegador no se ha comprobado de oído.
- Cerrar la ventana en mitad de una escena: el juego libera sus búferes con los hilos aún en marcha y acaba en una
  llamada a 0 o en un aserto del montículo. Lo mismo al final de toda prueba con `PCF7_TIMEOUT` (no es un fallo del juego).
- Los clics del guion de pruebas (`PCF7_SCRIPT`) no los recoge la pantalla «Jugar el capítulo 1»; con el ratón sí.
- App de escritorio: falta FFmpeg estático para macOS y Windows y un instalador que junte los tres CD y deje
  `RESOURCE.000` y `RUNAWAY.INI` como aquí.
