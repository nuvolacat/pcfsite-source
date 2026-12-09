# Igor: Objetivo Uikokahonia (Péndulo Studios, 1994)

La primera aventura gráfica de Péndulo Studios. Se traduce el programa de MS-DOS del CD que Dinamic Multimedia
reeditó en 1998 (el número 9 de «La Colección de Videojuegos para PC»): `IGOR.EXE`, 320×200 a 256 colores, con voces
en castellano y la música en las pistas de audio del disco. Grupo Catálogo, en la web (`/igor`) y en la app.

## El programa

`IGOR.EXE` es de **16 bits en modo protegido**: un ejecutable segmentado (formato NE) de Borland Pascal 7 con el
extensor de DOS de Borland (`RTM.EXE` y `DPMI16BI.OVL`, que aquí no se ejecutan). Es el primero de ese tipo:
`"dos16p": true` en `juego.json`, además de `dos` y `dos16`.

- 232 segmentos: 230 de código (muchos son gráficos metidos en el programa), el de datos y la pila.
  `recomp/build16.py` los carga, les da un selector a cada uno (`0x1007 + 16·(n-1)`; el selector +8 es el mismo
  segmento visto como datos, que es lo que el arranque de Borland usa para escribir en el código) y aplica las
  reubicaciones. Las llamadas a KERNEL y RTM (reservar memoria, selectores) las atiende `ne16_import_n` en
  `platform/src/dos.cpp`.
- `platform/include/rt16.h`: con `PCF_DOS16P` la base de un segmento sale de la tabla de descriptores y no de
  multiplicar por 16.
- `funciones16.txt`: funciones que solo se alcanzan por puntero (`segmento:desplazamiento`, el segmento en decimal).
- `tools/ne.py` y `tools/desens.py` de la carpeta de trabajo desensamblan un segmento con sus reubicaciones.

## La carpeta de trabajo (`~/igor-work`)

- El CD es una imagen MDF/MDS con una pista de datos y quince de audio. `cd.iso` es la de datos.
- `game/IGOR/`: lo que instala el CD, más `IGOR.CFG` con el texto `IRQ = 5` (lo escribía `IRQ.EXE`, el configurador
  de la reedición; con `IRQ = 0` el juego arranca sin sonido). Sin ese fichero el juego no arranca.
- `iso/IGOR/IGOR.DAT` (62 MB): las voces. `iso/CDAUDIO/`: las pistas de audio, que saca
  `tools/cd_pistas.py <imagen o zip> ~/igor-work/iso` (`TRACK02.MP3` a `TRACK16.MP3` y `TOC.TXT`; necesita ffmpeg).

## Lo que hay que saber del juego

- **El CD**: da por bueno el disco en el que se abre `\IGOR\IGOR.DAT` y no se puede crear `\IGOR\IGOR.SAV`. Por eso
  en `D:` crear ficheros falla, como en un CD de verdad.
- **Voces**: lleva dentro, cifrado, el controlador `CTVDSK.DRV` de Creative, que reproduce ficheros VOC desde el disco.
  Lo descifra al arrancar y lo llama en modo real (DPMI 0301h) con la función en BX. La plataforma no ejecuta el
  controlador: hace de él (`platform/src/ctvoice.cpp`), leyendo los bloques VOC del fichero que el juego le pasa
  abierto y llevando la palabra de estado que el juego consulta para saber cuándo acaba una frase.
- **Música**: pistas de audio del CD, pedidas a MSCDEX (int 2Fh AX=1510h, por DPMI 0300h). `platform/src/cdaudio.cpp`
  reproduce `D:\CDAUDIO\TRACKnn.MP3` según `TOC.TXT` y `dos.cpp` atiende las peticiones (tocar, parar, posición,
  estado). Vale para cualquier juego de MS-DOS con música de CD.
- **Ratón**: la rutina de avisos toma su segmento de datos del vector 5 de modo real, donde el juego lo deja escrito
  (DPMI 0200h y 0201h leen y escriben la tabla de verdad). En cada fotograma recoloca el puntero donde ya lo tiene
  (int 33h AX=4): eso no cuenta como movimiento.
- **Menú**: se abre con la barra espaciadora. No tiene puntero: encierra el ratón en una zona pequeña (AX=7 y 8) y la
  opción es la posición dividida entre el ancho de cada una, así que el ratón tiene que comportarse como uno de
  verdad, relativo. El puntero del juego va desplazado respecto al del sistema lo que haga falta
  (`g_rat_ox`, `g_rat_oy` en `dos.cpp`).
- **Teclado**: su propia rutina de la interrupción 9; una pulsación instantánea no le llega (en las pruebas con guion
  hay que mantener la tecla unas décimas).
- **Reloj**: encadena la interrupción 8 original con `int 60h`.
- **Partidas**: `JUEGOSAL.001` a `JUEGOSAL.040` en `C:\IGOR`. Al abrir el menú intenta abrir las cuarenta.
- La presentación dura algo más de minuto y medio. Con voces, no muestra los textos.

## Web

- `juego.json`: `web.cd = ["IGOR", "CDAUDIO"]` y `web.excluir` con los programas que no hacen falta.
- `precarga-caliente.txt`: el índice del CD y las pistas de los logotipos y de la presentación.

## La app

- **Instalación** (`app/tools/versiones.py`): el guion `IGOR.NFO` del CD (el instalador de Dinamic) y el `IGOR.CFG`
  con `IRQ = 5`.
- **Música**: no se sacan las pistas. Cuando el lanzador lee la imagen del CD (`.mdf` con su `.mds`, o `.bin` con su
  `.cue`; `iso::pistas_audio` en `app/lanzador/iso.cpp`) escribe `CDAUDIO\TOC.TXT` con la ruta de la imagen y dónde
  empieza cada pista, y `cdaudio.cpp` lee de ahí el sonido crudo (16 bits, estéreo, 44.100 Hz). Con una ISO, que solo
  lleva la pista de datos, el juego funciona sin música (probado).

## Probado y sin probar

- Probado (en el Mac y en el navegador): logotipos, presentación con voces y música, principio del juego (andar,
  verbos, inventario), menú, salvar y cargar una partida; en el navegador la partida sigue tras recargar la página.
- Sin probar: el resto de la aventura.
- `int 33h AX=0028h` (modo de vídeo del puntero) queda sin atender; el juego dibuja su propio puntero.
