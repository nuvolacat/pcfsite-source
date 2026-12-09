# Hollywood Monsters (Péndulo Studios, 1997)

Aventura gráfica publicada por Dinamic Multimedia. Se traduce la **segunda edición** del CD: el programa de Windows
`MONSTERS.EXE` (29 de abril de 1999, Visual C++, 640×480 a 8 bits con DirectDraw, DirectSound y temporizadores
multimedia). La primera edición es de MS-DOS y no se toca. Publicado en la web (`/hollywoodmonsters`, grupo Catálogo)
el 9 de diciembre de 2026. En la app de escritorio se instala desde la imagen del CD con los guiones del instalador
(`INST_100.NFO` a `INST_102.NFO`; `app/tools/versiones.py`) y lee las escenas y las voces del CD.

## La carpeta de trabajo (`~/hm-work`)

- El CD sale de `Monsters V2.mdf` (sectores de 2352 bytes, modo 1: los 2048 de datos empiezan en el 16; tiene zonas
  sin sincronismo que se rellenan con ceros). Instalador de Dinamic con guiones `INST_100.NFO` a `INST_103.NFO`:
  `tools/instalar_nfo.py <CD> ~/hm-work/game/MONSTERS INST_10{0,1,2,3}.NFO`.
- `game/MONSTERS/`: el programa, `RESOURCE.000` a `.003`, la música (`RESOURCE.M01`–`M09`, PCM de 16 bits a 11.025 Hz)
  y los efectos (`RESOURCE.S01`–`S09`, 8 bits). `RESOURCE.002` y `.001` son copia de la música y los efectos en uso.
- `iso/MONSTERS/` (el CD, `D:`): las escenas (`RESOURCE.A00` a `RESOURCE.I18`, 103 ficheros) y las voces
  (`RESOURCE.004`, 265 MB, PCM de 8 bits). El juego mira si `C:\MONSTERS\RESOURCE.004` existe; como el instalador
  nunca lo copia, lee siempre las escenas y las voces de `D:\MONSTERS\`. Por eso la copia de las escenas que el
  instalador dejaba en el disco duro no se conserva: sin ellas en `D:` el juego no arranca («accesos fuera de memoria»).

## Lo que hay que saber del juego

- **El tiempo lo cuentan los temporizadores**: no llama a `timeGetTime`; todo (animaciones, diálogos) avanza con una
  veintena de `timeSetEvent` periódicos de 10 a 1000 ms. Si acumulan retraso, la imagen se queda atrás del sonido
  (`platform/src/threads.cpp`: cada llamada tiene su hora, contada desde la prevista).
- **Sonido**: seis hilos que esperan los avisos de `IDirectSoundNotify` y rellenan búferes en bucle (música de 3 s;
  voces de un cuarto de segundo a 22.050 Hz y 8 bits). Con las primeras voces llama a `SetVolume` con un valor sin
  inicializar, distinto en cada arranque: DirectSound lo rechaza por fuera de rango y la plataforma también.
  El búfer de voces es tan corto que la mezcla tiene que avanzar con el reloj y no a tandas del dispositivo
  (`catch_up` en `platform/src/dsound.cpp`): en el navegador, donde la tanda es de casi una décima de segundo, las
  voces sonaban a trompicones.
- **Ratón**: por mensajes de ventana. El selector de acciones del botón derecho recoloca el puntero con
  `SetCursorPos` sobre la acción elegida y pasa a la siguiente cuando el ratón se aparta; las listas de cargar y
  salvar hacen lo mismo en vertical. Necesita que `SetCursorPos` mueva de verdad el puntero que ve el juego
  (`raton_juego` en `platform/src/user32.cpp`).
- **Partidas**: `SAVEGAME.000` a `SAVEGAME.099` en la carpeta del juego. Al arrancar intenta abrir las cien.
- **Un fallo del original**: al empezar baraja 48 números con `rand` (sembrado con la hora) en un bucle que exige que
  ninguno caiga en su propia posición; si el último que queda es el 48, no termina nunca y el juego se queda en negro.
  Pasa muy de vez en cuando y no se corrige (sería parchear el juego): se vuelve a arrancar.
- **Al cerrar** sigue llamando a `Flip` sobre la superficie primaria ya liberada: en el registro queda una «llamada
  indirecta a 0x00000000 (en f_401520)» y el proceso sale con código 70. Es del cierre, no de la partida.

## Web

- `juego.json`: `web.cd = ["MONSTERS"]` (del CD se publica solo esa carpeta) y `web.excluir` con las partidas de prueba.
- `precarga-caliente.txt`: las escenas de la presentación, en el orden en que se leen, y las voces al final.

## Probado y sin probar

Probado: la presentación entera (unos siete minutos, hasta el cartel del título y el secuestro de Sue), el menú de
Esc, el principio del juego en ventana y el arranque en el navegador (presentación y menú). Sin probar: el resto de
la aventura, guardar y cargar en el navegador y el selector de acciones en el navegador.
