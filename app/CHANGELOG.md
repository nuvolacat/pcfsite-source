# Changelog de la app de escritorio

Versión = `1.AA.MMDD.HHMM` con la hora real del empaquetado (`app/mac/empaquetar.sh`, el mismo esquema que pcfsite.com).
Cada entrada lleva la versión que **de verdad se distribuyó**; dos empaquetados en el mismo minuto van en una sola entrada.

## 1.27.0101.0854 — 1-ene-2027

- **Runaway ya no se queda congelado cuando Brian deja la cabeza con la peluca rubia en la cama del hospital** (foro
  t/526, edotunpas). Ese vídeo se paraba en su última imagen y el juego no seguía. Era un detalle del juego original:
  espera a que el vídeo llegue a una imagen más de las que tiene, y en Windows no se notaba porque allí el vídeo
  termina de otra forma. Ahora el vídeo acaba y la partida sigue. Los demás vídeos del juego no cambian.
- Cambia el programa de Runaway (se baja solo la próxima vez que se juegue) y la app. En la web ya está arreglado
  desde la 1.27.0101.0836.

## 1.26.1230.1054 — 30-dic-2026

- **PCF 7 Plus: las ligas inglesas ya pasan de la «Semana 1» y llegan las ofertas de TV** (foro t/724, Jmmas). En
  Euro PCFútbol, la Premier y las demás divisiones inglesas marcaban «Semana 1» toda la temporada, y a los clubes
  ingleses no les llegaba ninguna oferta por los derechos de televisión. Era un fallo del propio juego, no de los mods:
  al preparar las semanas de la temporada inglesa el juego las contaba bien, pero empezaba la lista desde el final de
  la temporada en vez de desde el principio. Ahora la semana avanza (con el Arsenal: Semana 16 el 20 de noviembre,
  Semana 24 a mediados de enero) y las ofertas de TV llegan desde las primeras jornadas. Es el mismo arreglo que el
  «Arreglo del calendario inglés» de Houdini.
- Cambia el programa del PCF 7 Plus (se baja solo la próxima vez que se juegue) y la app. El PCF 7 normal no tenía
  este fallo.

## 1.26.1229.2337 — 29-dic-2026

- **PCF 2001 Remastered 26/27, el mod de FranThebigboss84, ya se juega entero en la app** (foro t/746, Palulu). La app
  lo reconocía al importarlo, pero al jugar arrancaba el programa del PCF 2001 normal: se veían sus gráficos y sus
  plantillas, pero no sus cambios en el juego (la temporada empezaba en el año 2000). Ahora arranca su propia
  traducción, con todos sus cambios. Con la Actualización 26/27 de Fernandiyol ya funcionaba y sigue igual.
- **El paquete del autor se importa tal cual.** El .rar de la Remastered lleva dentro el mod en un .zip
  (PCF2001_Mod.zip), junto a un instalador para Windows y un parche de pantalla. Antes la app se quedaba solo con el
  parche de pantalla; ahora importa el .zip del mod y lo dice al terminar. También vale importar directamente
  PCF2001_Mod.zip.
- Solo cambia la app: los programas de los juegos son los mismos (el de la Remastered se baja la primera vez que se
  juega con el mod).

## 1.26.1229.1925 — 29-dic-2026

- **Los mods muy grandes ya se importan enteros** (foro t/753, Lobogris278). Un mod con más de 65.535 ficheros (el de
  PCF 2000 de la temporada 26/27 trae más de 85.000, casi todos fotos) se importaba a medias y sin avisar: Source
  solo leía los primeros 65.535 y se perdía el resto. En ese mod lo que se quedaba fuera era justo el ejecutable de
  la Extensión con las divisiones, y el juego salía con las de fábrica. Ahora se lee el formato de los .zip grandes
  (zip64) y entra todo.
- Solo cambia la app: los programas de los juegos son los mismos y no hay que bajar nada más.

## 1.26.1229.1411 — 29-dic-2026

- **Hollywood Monsters ya no se queda congelado al dar el cambiazo de la varita zahorí al minero** (foro t/744, post
  4566). Era el mismo fallo que el de la palanca: una espera del juego que en la app no cedía el turno a nadie y no
  terminaba nunca. Esta vez no se arregla espera por espera: todos los bucles del programa ceden el turno como mucho
  una vez por milisegundo, igual que en Windows, así que las demás esperas de este tipo quedan cubiertas también.
  También está arreglado en la web.
- Solo cambia el programa de Hollywood Monsters: la app baja su paquete nuevo la próxima vez que se juegue.

## 1.26.1228.1631 — 28-dic-2026

- **PCF 2001: ofertas de televisión con cifras absurdas en 2ª B** (foro, post 4471). Con un equipo de poca media (casi
  toda la 2ª B) el juego original no fijaba el importe «por todos los derechos», y la oferta salía con lo que hubiera
  en la memoria: miles de millones que luego entraban en la caja. Ahora esos equipos reciben ofertas de 350, 250 o
  150 millones según su media, y los de más categoría, las mismas de siempre. También en la Actualización 26/27 y en
  la web.
- Solo cambian los programas de PCF 2001 y de su Actualización 26/27: la app baja sus paquetes nuevos la próxima vez
  que se juegue a cualquiera de ellos.

## 1.26.1227.2112 — 27-dic-2026

- **Hollywood Monsters ya no se queda congelado al mover una palanca de las agujas de la mina** (foro t/744). Al
  animar la palanca, el juego espera en un bucle a que pase un instante sin ceder el turno a nadie, y en la app esa
  espera no terminaba nunca: imagen congelada y sin sonido. Ahora el juego cede el turno en esa espera y en otras
  cuatro del mismo tipo que hay en el programa. También está arreglado en la web.
- Solo cambia el programa de Hollywood Monsters: la app baja su paquete nuevo la próxima vez que se juegue.

## 1.26.1227.1525 — 27-dic-2026

- **PCF 2001 Remastered 26/27, el mod de FranThebigboss84.** Su MANAGER.EXE cambia código, no solo datos, así que
  tiene su propia traducción, como la Actualización 26/27 de Fernandiyol. Se importa como cualquier mod en PCF 2001
  (el ZIP del autor), y la app lo reconoce y lo juega con su programa, con todos sus cambios. En la web está en el
  apartado nuevo de mods, source.pcfsite.com/mods.
- Al importar un mod de estos, la app ya no dice a la vez que se juega con su propia traducción y que su MANAGER.EXE
  «no se aplicará».
- **Mundial '98 y Era Camacho: con PREVIO ya no se queda la pantalla en negro tras el vídeo del estadio.** Al acabar
  un vídeo, la posición que daba la app se quedaba unas décimas antes del final y el juego esperaba para siempre.
- Solo cambian los programas de esos tres juegos: la app baja sus paquetes nuevos la próxima vez que se juegue a
  cualquiera de ellos.

## 1.26.1215.1750 — 15-dic-2026

- **Dorsales completos en los partidos en 3D** de PCF 2000, PCF 2001 (y su Actualización 26/27), PC Fútbol Selección
  Española Europa 2000, PC Calcio 2000 / 2000 Plus / 2000 Europei / 2001 y Euro League Football (ELF y ELF 2000). Los
  números de la espalda salían aplastados arriba, con una franja negra debajo. La tarjeta 3D simulada decía que solo
  admitía texturas cuadradas, y el juego metía la del dorsal (128×64) en una de 128×128 con la mitad de abajo negra.
  Ahora se declara como casi todas las tarjetas de la época, y el dorsal sale entero. Lo encontró tuchi en el foro.
- Solo cambian los programas de esos diez juegos: la app baja sus paquetes nuevos la próxima vez que se juegue a
  cualquiera de ellos.

## 1.26.1209.1337 — 9-dic-2026

- **Tres aventuras gráficas de Péndulo Studios, las mismas que ya se pueden jugar en la web:**
  - **Igor: Objetivo Uikokahonia** (1994; el programa de MS-DOS de la reedición de Dinamic Multimedia de 1998). La
    música del juego son las pistas de audio del CD: la app las lee de la propia imagen del disco, sin copiarlas, así
    que hace falta una imagen completa (`.mdf` con su `.mds` al lado, o `.bin` con su `.cue`). Con una ISO, que solo
    lleva los datos, el juego funciona sin música.
  - **Hollywood Monsters** (1997; la segunda edición, el programa de Windows).
  - **Runaway: A Road Adventure** (2001). Hacen falta los tres CD (valen sus ISO): la app hace la instalación completa,
    unos 2 GB, y después ya no los necesita.
- El selector de imágenes de CD admite también `.mdf`. Las imágenes que el sistema no monta (las `.mdf` y `.bin`) las
  lee la app directamente, como hasta ahora.
- Por dentro: operaciones nuevas para después de instalar (`despues` en `versiones.json`: cambiar bytes de un fichero,
  escribir en `C:\WINDOWS`, dejar en la carpeta del CD un fichero de la instalación sin duplicarlo), firmas elegidas a
  mano para discos sin nada reconocible en la raíz, y un FFmpeg estático y recortado para los vídeos de Runaway
  (`tools/ffmpeg.sh`), que solo enlaza ese juego.

## 1.26.1208.1359 — 8-dic-2026

- **Los paquetes de programas van en una release aparte de la de la app.** La release de cada versión vuelve a llevar
  solo los cuatro ficheros de la app; los `programas-…zip` se publican en releases propias (`programas-AAMMDD`), que no
  salen como «última versión». Para quien usa la app no cambia nada: los baja ella igual. Los paquetes son los mismos,
  byte a byte, que los de la 1.26.1208.1316.

## 1.26.1208.1316 — 8-dic-2026

- **La app pesa 40 MB en vez de 1,5 GB: los programas de los juegos se bajan aparte, uno por juego.** Con 56 versiones
  el paquete único pasaba de los 2 GB que admite un fichero de una release de GitHub. Ahora cada juego tiene su paquete
  (un `.zip` con sus programas traducidos, firmados) en la release, y la app lo baja la primera vez que se añade o se
  juega, comprobando su tamaño y su SHA-256 contra la lista que lleva dentro (`programas.json`). Una actualización
  solo vuelve a bajar los juegos cuyo programa haya cambiado. En Windows, quien actualiza desde una versión anterior
  conserva las DLL que ya tenía y no baja nada de esos juegos. Hace falta conexión la primera vez que se usa cada
  juego. (`lanzador/programas.cpp`, `tools/paquetes.py`, `mac/paquetes.sh`, `win/paquetes.sh`.)
- **28 juegos y ediciones nuevos, los mismos que ya se pueden jugar en la web:**
  - **PC Calcio 4.0, 5.0 y 6.0** (en castellano), **PC Argentina 5.0** (viene en el CD del PC Calcio 6.0),
    **PC Premier 5.0 y 6.0**, **PC France** y **PC River**.
  - Las ediciones de fuera: **PC Fútbol 4.0 Apertura 96** (Argentina) y los italianos **PC Calcio 4.0, 5.0, 6.0,
    6.0 Plus, 7, 7 Plus, 2000, 2000 Plus, 2000 Europei y 2001**.
  - **Euro League Football** (Inglaterra) y **Euro League Football 2000** (Alemania).
  - **Premier Manager 97, 98 y 99**.
  - **Los Justicieros**, **EuroTour Cycling** y **PC Atletismo 2000**, también con su **Extended Edition**.
  Como los demás, se instalan desde tu CD original (la ISO o la carpeta). Los que necesitan dos CD (los Plus, la
  Extended Edition) lo dicen al añadirlos. Probados: la instalación, idéntica a la de referencia, y el arranque hasta
  el menú; no una partida entera en cada uno.
- **Una ISO que el sistema no consigue montar ya no impide añadir el juego.** Si Windows (o macOS) no monta la imagen
  —ISO dispersa o comprimida, disco que no es NTFS, imagen «cruda» de 2352 bytes por sector—, la app la lee ella
  misma (`lanzador/iso.cpp`: ISO 9660 y Joliet) y copia su contenido a su carpeta. Y si tampoco puede, el aviso dice
  lo que contestó el sistema.
- **Reinstalar un juego desde la misma ISO que tenía montada como su CD** ya no falla a la primera.
- Los Justicieros: la receta de la imagen de memoria para la app (`recomp/build16.py`), que estaba vacía.
- No entra todavía **PC Fútbol 2000 sin la Extensión**: en esa edición «Historia» y «Base de datos» cierran el juego.

## 1.26.1207.0006 — 7-dic-2026

- **Los juegos de clubes, los mismos que ya se pueden jugar en la web:**
  - **PC Barça** (1997) y **PC Barça '99**, en castellano y en catalán.
  - **PC Barça Basket '99**, en castellano y en catalán.
  - **PC Real Madrid '99** y **PC Real Madrid Basket '99**.
  - **PC Real Madrid 2000** y **PC Atlético de Madrid 2000**.
  Como los demás, se instalan desde tu CD original (la ISO o la carpeta). En los que tienen dos idiomas el mismo CD
  vale para los dos: la app pregunta cuál instalar.
- **«Historia» del PC Real Madrid 2000 y del PC Atlético de Madrid 2000: por ahora, en el navegador del sistema.** Sus
  páginas (HTML con marcos e imágenes, guardadas en `historia.pkf`) se sacan a la carpeta del juego la primera vez y
  se abren en el navegador del sistema (`webbrowser.cpp`). **Pendiente:** la ventana del visor dentro del juego se
  queda con la cabecera y el resto en negro; en la web sí se ven dentro del juego.
- **PC Real Madrid 2000 y PC Atlético de Madrid 2000: el partido en 3D se ve bien.** El juego se quedaba con el último
  dispositivo de Direct3D de la lista y pintaba las texturas como ruido; ahora se le ofrecen en el orden que espera
  (`d3d_rgb_primero` en `juego.json`).

## 1.26.1206.1550 — 6-dic-2026

- **Siete juegos nuevos, los mismos que ya se pueden jugar en la web:**
  - **PC Basket 4.5** (MS-DOS), **PC Basket 6.0** y **PC Basket 6.5**.
  - **PC Selección Española de Fútbol Eurocopa '96** (MS-DOS), **PC Fútbol Selección Española Mundial '98** —también
    con la **Actualización Era Camacho**— y **PC Fútbol Selección Española Europa 2000**.
  Como los demás, se instalan desde tu CD original (la ISO o la carpeta).
- **Actualización Era Camacho.** Hacen falta el CD del Mundial '98 y el de la actualización (o sus ISO): la app instala
  el juego y aplica el parche oficial (RTPatch, siete ficheros de la base de datos) con el parcheador original de ese
  CD traducido (`pcfpatch98`), como hace con las actualizaciones del PC Fútbol 2001. Las actualizaciones pueden venir
  sueltas (el `.RTP` y el parcheador tal cual) y no solo empaquetadas (`instalar.cpp`, `versiones.py`: `programa` y
  `parcheador`).
- **PC Basket 6.5: el lanzador y el reproductor de vídeo del CD no se copian** (`PCB6.EXE` y `PLAYVID.EXE`: la app no
  los usa; `omitir` en `versiones.json`).
- **Eurocopa '96: sin las preguntas del manual al arrancar**, como en el PC Fútbol 4.0.
- Arreglos de la plataforma que pedían estos juegos: buscar por su nombre la propia carpeta del juego (InfoSurf del
  Mundial '98 no encontraba sus páginas), rutas relativas a la unidad (`C:.`), el temporizador encadenado de los
  programas de MS-DOS (Seguimiento e Infofútbol de la Eurocopa '96 se quedaban en negro) y el puntero que sale de la
  ventana (un botón se quedaba resaltado).
- La tarjeta de un juego sin carátula lleva sus siglas (PCB, SEL) en vez de «PCF».

## 1.26.1204.1540 — 4-dic-2026

- **PC Fútbol 2000 y 2001: con «Transiciones» activadas la pantalla ya no se queda a medio pintar.** Con las
  transiciones en ON (Opciones), al cerrar una ventana o volver al menú quedaba a la vista una imagen antigua (la
  pantalla de presentación, con el logotipo de la LFP) y el menú solo se repintaba en el rectángulo de la ventana
  cerrada. El motor crea la pantalla y su búfer trasero en memoria de sistema (`DDSCAPS_SYSTEMMEMORY`); ahí
  DirectDraw no puede intercambiar los dos búferes y `Flip` copia el trasero a la pantalla, que es con lo que cuenta
  el juego: compone siempre en el trasero, solo las zonas que cambian, y cada paso de una transición hace `Flip`. La
  plataforma intercambiaba los búferes, así que tras un número impar de pasos se veía el búfer viejo. Ahora `Flip`
  copia en las cadenas en memoria de sistema y sigue intercambiando en las demás (`ddraw.cpp`).

## 1.26.1202.1249 — 2-dic-2026

- **PC Fútbol 5.0: ya no se queda sin memoria al cabo de unos partidos** (foro t/526, julifos: tras un rato, al
  empezar un partido salía «montículo agotado» y el juego se cerraba; saliendo y volviendo a entrar aguantaba). Eran
  dos fugas de la plataforma, medidas jugando partidos sin ventana con `PCF7_HEAPSTAT=1` (nuevo: al cambiar de modo de
  vídeo anota cuánto montículo está vivo y en qué bloques):
  - **La pila de cada hilo no se liberaba al terminar.** El 5.0 crea un hilo por cada comentario del partido (casi
    100 por partido) y cada uno se llevaba 1 MB del montículo para siempre. Ahora `thread_exit` libera la pila y las
    copias de TLS estático del hilo (`threads.cpp`).
  - **Los objetos COM de las superficies de DirectDraw no se reutilizaban nunca** (para que un puntero colgante del
    juego no apuntase a otra superficie). La pantalla del descanso crea y suelta una superficie en cada vuelta de su
    bucle: cientos de miles por minuto, y bastaba con quedarse en el descanso para agotar los 448 MB. Ahora pasan una
    cuarentena de 4.096 superficies antes de liberarse (`ddraw.cpp`).
  Con los dos arreglos, el montículo se queda en ~35 MB durante el partido y el descanso (antes, ~250 MB tras un
  partido y creciendo).
- **PC Fútbol 5.0: las flechas en «Redefinir teclas»** (foro t/526). El juego toma como código de tecla los bits
  16-24 del lParam y busca su nombre en una tabla sin teclas extendidas: las flechas (y Inicio, Fin, RePág, AvPág,
  Insert, Supr) llegaban con el bit de extendida y la casilla se quedaba en blanco. Para el 5.0 (y su Oro y su
  edición argentina) ese bloque de teclas llega ahora como el del teclado numérico, con el mismo código que las
  teclas por defecto del juego.

## 1.26.1124.1529 — 24-nov-2026

- **PC Fútbol 2000: una partida con jugadores que ya no existen en la plantilla se carga sin huecos** (foro t/626,
  PiiTuU7: la partida se estropeaba al cambiar de temporada). Al cargar una partida (0x4b4b70) el juego lee la
  plantilla de cada equipo como números de jugador y los busca en la tabla de jugadores (0x4a5640); si alguno ya no
  existe, deja el hueco vacío en la lista y luego la recorre sin comprobarlo (0x48bac0 y otros): en Windows el juego
  se cerraría ahí; aquí leía el bloque del hilo de la dirección 0 y seguía con datos sin sentido. En la partida de
  PiiTuU7 hay una plantilla de 20 con dos huecos: más de 400 accesos a un puntero nulo nada más cargarla. Ahora un
  parche (0x4b51a9 → código nuevo en el relleno de `.text`, 0x895320/0x895350) quita los huecos de la plantilla y de
  la segunda lista de jugadores al cargar, y el juego sigue con los que existen. Con su partida: hasta la jornada 34
  sin un solo acceso nulo.

## 1.26.1123.2006 — 23-nov-2026

- **PC Fútbol 7 Plus: dos comprobaciones que le faltaban al juego original tras cada partido** (foro t/667). En el
  «Análisis en proceso» el juego busca el club de cada jugador y usa el resultado sin comprobarlo: (1) al repasar las
  plantillas, si un jugador figura como de un club con un código que ya no existe (0x4d79c5), y (2) al ver a quién se
  puede convocar, que recorre TODOS los jugadores de la base (0x4afce7). En Windows el original se cierra ahí («Por
  alguna razón el manager no ha podido continuar»); en la app leía lo que hubiera en la dirección 0 (el bloque del
  hilo) y seguía con datos sin sentido. Los dos van como parches en `core/juegos/pcf7plus/juego.json`, con código
  nuevo en el relleno de `.text` (`texto_relleno`), los mismos que lleva el MANAGER.EXE de los mods del editor.
  Comprobado con la partida de mario666 (jornada 23 → 24).
- **Herramientas para encontrar estos fallos** (desactivadas salvo que se pidan): una división por cero ya no se
  salta en silencio, se anota dónde (`js_div0`, en Windows sería una excepción); y traduciendo con `PCF7_BAJO=10000`
  el bloque del hilo deja de estar en la dirección 0, y con `PCF7_NULLTRAP=1` cada acceso a un puntero nulo se anota
  con su pila (solo macOS/Linux).
- **Con un mod de muchos ficheros sueltos, el juego ya no se queda en negro al arrancar** (foro t/588: 2-3 minutos con
  el mod «Actualización 26/27» del 2001 en Windows). Para montar la memoria inicial, la app busca cada EXE y DLL del
  juego por todas las carpetas de la instalación y de los mods, y lo hacía una vez por módulo y por capa: con los
  46.938 ficheros de ese mod, más de un millón de consultas de fichero antes de pintar nada (21 s en un PC rápido con
  SSD, medido). Ahora cada carpeta se recorre una sola vez, y en Windows sin consultar cada fichero. De momento en el
  PC Fútbol 2001; el resto de juegos lo llevarán cuando se vuelvan a compilar.
- **PC Fútbol 2001: la traducción propia del mod «Actualización 26/27» pasa a la versión que se descarga hoy.** El
  mod cambió su `manager.exe` después del 1 de noviembre y la app dejó de reconocerlo: arrancaba el 2001 3.6 con los
  valores del mod encima, y cada llamada al código nuevo del mod se quedaba «sin traducir» (16 en los dos primeros
  minutos de una partida; candidato al «código 70» al pasar de los amistosos de pretemporada, foro t/526). El
  ejecutable nuevo lleva los mismos desvíos (0x4c552a, 0x8155da y el código del relleno de `.text`), así que se
  traduce con la misma configuración; con él no queda ninguna llamada sin traducir. Quien tenga el `manager.exe`
  anterior del mod sigue pudiendo jugar, pero con el 2001 3.6 y los valores del mod, como antes del 1 de noviembre.

## 1.26.1113.1104 — 13-nov-2026

- **PC Fútbol 2000: el sorteo de las copas ya no se puede quedar colgado si la lista trae un equipo repetido.** El 2000
  sortea las copas con la misma función de Dinamic que colgaba el 7 Plus: saca equipos al azar hasta llenar los cruces y
  descarta los que ya han salido, así que con un equipo repetido busca para siempre un hueco que no existe. Ahora, si no
  queda ningún equipo libre, el hueco lo ocupa uno que ya jugaba otro cruce y la partida sigue. Con una lista normal el
  sorteo es exactamente el mismo de antes. También en la web. (El aviso del foro t/626, la pantalla que se queda en
  «Calculando fechas» al cambiar de temporada, es otro fallo y sigue en estudio.)
- **PC Fútbol 7 Plus: con algunos mods, después de un partido el juego leía datos de un equipo que no existe.** Tras
  cada partido recorre las plantillas y, si un jugador figura como de otro equipo, busca ese equipo y lo usa sin
  comprobar que exista. Con un jugador de «equipo 0» (en mods ampliados, fichado o cedido de un club que no juega
  ninguna competición), en Windows el juego se cierra con «Por alguna razón el manager no ha podido continuar», y aquí
  leía basura. Ahora ese jugador cuenta como de la plantilla en la que está (foro t/667). El editor de pcfsite ya mete
  este mismo arreglo en el MANAGER.EXE de los mods.
- **Web (source.pcfsite.com): «Cargar partidas» acepta también un .zip con la carpeta de partidas de un juego
  instalado** (la carpeta del juego, la de SAVE o una sola ranura como 022-0), para seguir en el navegador una partida
  empezada en Windows o en la app. Se lee en el propio navegador; lo que no es una partida se ignora (foro t/461).

## 1.26.1111.0336 — 11-nov-2026

Arreglo del aviso del foro t/526:

- **PC Fútbol 7 Plus: la partida se quedaba colgada con el logo de Dinamic al pasar de fecha** (Euro PCFútbol, a
  finales de agosto, con el sorteo de una copa inglesa). El sorteo saca equipos al azar hasta llenar todos los cruces y
  descarta los que ya están puestos; si la lista de la copa trae un equipo repetido, falta uno para el último hueco y
  el juego lo buscaba para siempre (en el original pasa igual). Ahora, si no queda ningún equipo libre, el hueco lo
  ocupa uno que ya jugaba otro cruce (nunca contra sí mismo) y la partida sigue. Con una lista normal el sorteo es
  exactamente el mismo de antes. Las partidas guardadas que se colgaban vuelven a funcionar. También en la web.

## 1.26.1110.1450 — 10-nov-2026

Arreglo del aviso del foro t/526:

- **PC Fútbol 2001: el juego se cerraba (código 70) al pinchar en los partidos ganados, empatados o perdidos de un
  equipo en «Clasificación».** Esa ventana usa unos objetos que el juego prepara con una función a la que solo llega
  por un puntero, y la traducción no la incluía: los objetos se quedaban a medio hacer y el juego acababa saltando a
  una dirección vacía. Ahora la función está traducida y la ventana sale con los partidos. También en la
  «Actualización 26/27» (mod), que tiene la misma función.

## 1.26.1109.2002 — 9-nov-2026

Arreglo del aviso del foro t/628:

- **PC Fútbol 2000: la partida se cerraba al cabo de unas temporadas (código 70).** Tras cada partido el juego suma las
  estadísticas de cada jugador, y si uno no estaba en la tabla de jugadores las sumaba igualmente sobre un puntero nulo.
  En la app eso estropeaba un dato interno del motor gráfico, y a partir de ahí el juego iba leyendo memoria fuera de
  sitio hasta cerrarse, normalmente al empezar una temporada. Ahora, si el jugador no está, no se suma nada y la partida
  sigue. Las partidas guardadas que ya fallaban vuelven a funcionar.

## 1.26.1107.1643 — 7-nov-2026

Arreglos de los avisos del foro (t/625 y t/613):

- **PC Fútbol 6.0 y Edición de Oro: la partida se colgaba al pasar de fecha.** Un sorteo intentaba colocar un equipo más
  de los que caben y se quedaba buscando plaza para siempre; en el juego original pasa igual. Ahora, si no queda plaza,
  el equipo que sobra se queda fuera de la competición y la partida sigue.
- **PC Fútbol 5.0, Edición de Oro y Apertura 97: «Salir» cerraba el juego con error (código 70).** Ahora vuelve al menú
  principal, como en el original.

## 1.26.1101.1245 — 1-nov-2026

- **Compatible con el mod «Actualización 26/27» del PC Fútbol 2001** (temporada 2026/27, de Fernandiyol, descarga libre
  en el foro). Ese mod cambia el código del `manager.exe`, no solo sus textos y valores, así que la app lleva ahora su
  propia traducción: se importa como cualquier mod en la ficha del 2001 (el .rar tal cual) y, con él activado, la app
  arranca esa traducción en vez de la del 2001 3.6, con todos sus cambios (equipos, calendarios y fechas de 2026). La
  app no trae ningún fichero del mod. Con cualquier otro mod del 2001 todo sigue como antes.
- **Imagen más nítida.** En los Mac con pantalla Retina el juego se dibujaba a la mitad de resolución y macOS lo
  ampliaba con suavizado (se veía borroso): ahora usa la resolución real de la pantalla. Y en todas partes, cuando la
  ventana no es un múltiplo exacto del juego (el 2000 y el 2001, de 800×600, en una ventana de 1280×960), la imagen se
  amplía primero a un múltiplo entero sin suavizar y luego se ajusta a la ventana: letras y bordes nítidos y del mismo
  grosor.
- **La música suena 3 dB más fuerte**: con el banco libre GeneralUser GS sonaba más baja que antes.

## 1.26.1030.1024 — 30-oct-2026

Arreglos de los avisos del foro (t/526 y otros hilos):

- **Windows: «El juego ha terminado con un error (código 2)»** al pasar de un programa a otro: la base de datos del 7 y
  el 7 Plus, el «PC Fútbol Plus 98-99» del 6.0 Edición de Oro, la Liga Manager y la Pro Manager del 4.0, InfoSurf…
  La app se volvía a lanzar a sí misma sin poner entre comillas su ruta («…\PCFSite - Source.exe», con espacios).
- **PC Fútbol 2001: se cerraba con «código 70»** al terminar un partido en chapas o visionado (y por eso, con algunos
  mods, «solo funcionaba el modo resultado»). La memoria propia de cada hilo del MANAGER.EXE y la de los gráficos se
  pisaban.
- **PC Fútbol 6.0 Edición de Oro: tirones en el partido interactivo.** El juego abre dos veces el fichero de los
  comentarios (100 MB); la segunda no cabía y lo leía a trocitos decenas de miles de veces. Ahora las dos comparten la
  misma memoria.
- **El 7 pedía el CD original** si antes, en la misma sesión, se había jugado a otro juego con su ISO.
- **PC Fútbol 2000 desde sus CD.** Se prepara con las ISO del CD del juego y del de la Extensión (o con la carpeta de
  una instalación y el CD del juego); antes pedía siempre la carpeta `C:\PCF2000`, y con ella faltaban las DLL de
  sistema (MFC42.DLL…).
- **Música MIDI del 2000** con una soundfont General MIDI libre (GeneralUser GS de S. Christian Collins).
- **Actualizaciones oficiales del 2001:** se encuentran también en subcarpetas (la recopilación del foro trae el
  parche 3.6 aparte).
- **Mando:** los juegos leen los mandos (Xbox y cualquiera que reconozca el sistema, hasta dos). En el Panel de Control
  del partido, elige «JOYSTICK 1» en vez de «TECLADO».
- **Pantalla completa:** F11 o Alt+Intro durante la partida, y la casilla «Jugar a pantalla completa» en
  Configuración. La ventana del juego cabe ya en pantallas pequeñas o con la escala de Windows alta.
- **«Un momento…»** mientras la app abre y comprueba una ISO o importa un mod (antes la ventana se quedaba congelada,
  a veces minutos), y si falta algo para preparar un juego lo dice («Para poder preparar falta…»).
- **Mods en Windows:** si algún fichero no se puede copiar (antivirus, «Acceso controlado a carpetas», OneDrive) la
  importación falla entera y dice cuál, en vez de quedar a medias; se usa siempre el `tar.exe` de Windows.

## 1.26.1029.2228 — 29-oct-2026

- **Mods con EXE modificado, ahora en todos los juegos.** En la 1.26.1024.2027 solo se retradujeron con «inmediatos
  vivos» el 2001, el 4.0 y los programas secundarios; el programa principal del 5.0, 5.0 Oro, 6.0, 6.0 Oro, 7, 7 Plus
  y 2000 seguía con los valores del código fijos, y de un `MANAGER.EXE` modificado solo entraban los datos. Ahora los
  siete están retraducidos. Caso real (foro, t/528): el mod de Houdini para el 7 Plus cambia las listas de equipos de
  Inglaterra, Italia, Alemania y Francia del modo Manager; antes salían las de fábrica y ahora las del mod.
- **Mods de otra edición.** La app sabe para qué edición es un mod (por su `pcfsite-mod.json`, que el editor Houdini
  ya mete en sus zip, o por el tamaño de sus EXE y DLL) y no deja importarlo, activarlo ni jugar con él en otra: un
  mod del 7 Plus en el 7 cogía los datos del mod con el EXE de fábrica. Si el EXE no es de ninguna edición, avisa de
  que no se aplicará.
- **Ediciones argentinas.** PC Fútbol 5.0 Apertura 97 y PC Fútbol 6.0 Apertura 98.
- **Linux** (issue #1): el lanzador ya no se cuelga al montar la ISO con `fuseiso`, reutiliza un montaje solo si es de
  la misma ISO y desmonta los que quedaron de otra vez; el 4.0 deja de relanzarse en bucle si un programa termina sin
  dejar `COMFILE.DAT`.
- El registro del juego ya no repite «8253: temporizador» si el valor no cambia.
- **Se actualiza sola.** Al abrirse mira si hay una versión nueva en GitHub y propone actualizar: la baja, comprueba que
  es la oficial y está firmada, se cierra y se vuelve a abrir ya actualizada (los juegos, partidas y mods no se tocan).
  En «Acerca de», el botón «Buscar actualizaciones» y la casilla para no mirarlo al abrir. Esta es la última versión
  que hay que bajar a mano.
- **Firmadas.** macOS: con Developer ID y notarizada por Apple (se abre sin «Abrir de todas formas»). Windows: el
  ejecutable y las DLL con certificado de firma de código (Authenticode).

## 1.26.1025.1529 — 25-oct-2026

- **macOS Intel.** Además de la de Apple Silicon hay una app para los Mac con procesador Intel (x86_64), con su propio
  `.dmg` (`…-macos-intel.dmg`; el de Apple Silicon pasa a `…-macos-apple-silicon.dmg`).
- **macOS 12 o posterior.** Las versiones anteriores pedían macOS 27 sin querer (se compilaban con el SDK y la SDL3 de
  Homebrew del Mac que las construía) y no abrían en macOS 26 («no es compatible»). Ahora todo, SDL3 incluida, se
  compila para macOS 12 (`app/mac/preparar.sh`) y el empaquetado comprueba la arquitectura y el mínimo de cada binario.
- Windows: los mismos juegos, con el lanzador recompilado con la versión nueva.

## 1.26.1025.0103 — 25-oct-2026

- **Linux.** El lanzador monta las ISO sin privilegios (`fuseiso`, o `udisksctl` de udisks2) y las desmonta al cerrar el
  juego; Documentos por XDG; los mods .rar/.7z con `bsdtar`, `7z` o `unrar`. Scripts `app/linux/preparar.sh` (SDL3
  estática) y `app/linux/empaquetar.sh` (carpeta y tar.gz con icono, `.desktop` e `instalar.sh`), y una compilación del
  lanzador en GitHub Actions (Ubuntu x86_64 y arm64) en cada cambio. No se publica paquete de Linux: se compila en Linux
  desde el fuente (README).
- macOS: el `.dmg` en formato UDZO (el `hdiutil` de macOS 27 ya no crea ULZO, y el script fallaba al hacerlo).
- Los paquetes de macOS y Windows de esta versión son los de la 1.26.1024.2027 con el lanzador recompilado (los juegos
  no cambian).

## 1.26.1024.2027 — 24-oct-2026

- **Mods con EXE modificado, de verdad.** Los mods de PC Fútbol cambian dentro del EXE valores del juego (fechas,
  tamaños de competición, identificadores: `mov [tabla], valor`, `push valor`…), no solo textos. Ahora el programa
  traducido lee esos valores de la imagen en memoria («inmediatos vivos»), así que el EXE de un mod los cambia igual que
  los textos. Probado con «Actualización 26-27» del 2001: 1.003 bytes de datos y 7.202 de código aplicados.
- Mods en .rar y .7z (con el tar del sistema) además de zip y carpeta.
- macOS: mientras corre el juego la app se retira del Dock, así no hay dos iconos (el del juego es el mismo).

## 1.26.1024.2011 — 24-oct-2026

- **Mods.** En la ficha de cada juego: importar un mod (zip o carpeta con ficheros del juego modificados: plantillas,
  escudos, sonidos, textos…), activarlo con su casilla y ordenarlos (el primero manda). Al jugar, los ficheros se leen
  primero de los mods activos y, si no están, de la instalación; lo que el juego escribe (partidas, ajustes) va a un
  perfil propio de esa combinación de mods, así que las partidas con y sin mods van aparte y la instalación no se toca.
  Los EXE y DLL modificados de los mods (los textos) también se aplican: sus diferencias en los datos se ponen sobre el
  programa reconstruido en memoria; las de código se ignoran. En la terminal, `--mod` y `--mods`.

## 1.26.1024.1920 — 24-oct-2026

- **Windows: un solo ejecutable.** Los programas traducidos ya no son 36 .exe sueltos: cada uno es una DLL en
  `programas/` y «PCFSite - Source.exe» es el único ejecutable (carga la DLL del programa en un proceso hijo suyo,
  `--programa <nombre>`). Sustituye a la 1.26.1024.1825.

## 1.26.1024.1825 — 24-oct-2026

- **Windows** (x64 y ARM64): la misma app, compilada desde el Mac con llvm-mingw (`app/win/empaquetar.sh`), como
  carpeta con zip. Las ISO las monta Windows (`Mount-DiskImage`); las que estén en carpetas de red se copian antes a
  `AppData\Local\PCFSite - Source\isos`. Juegos en `Documentos\PCFSite - Source`. Hace falta Windows 10 1903 o
  posterior. Sin firma de código todavía (SmartScreen avisa).
- Para los tres sistemas: `compat.h` (lo que Windows no tiene de POSIX) y los hilos de pila grande con la pila solo
  reservada.

## 1.26.1024.1741 — 24-oct-2026

- Los 13 paquetes de actualización del 2001 se reconocen por tamaño y SHA-256 con el nombre que tengan (en las ISO que
  circulan van como «01 - PCFACT01.exe», «05 - PCFPATCH.EXE»…); antes solo valían con el nombre original.

## 1.26.1024.1737 — 24-oct-2026

- **PC Fútbol 2001 desde el CD y las 13 actualizaciones oficiales**: ya no hace falta la carpeta instalada. La app pide
  la ISO del CD y la carpeta `ACTUALIZ` (o su ISO) con `PCFACT01…12.exe` y `PCFPATCH.EXE`, reproduce la instalación de
  InstallShield 6 (lector propio, con el MD5 de cada fichero), extrae de cada actualización su `.RTP` y lo aplica con el
  parcheador original (`patchw32.dll`, RTPatch) traducido con el mismo traductor que los juegos. El resultado es
  idéntico, fichero a fichero, a una instalación real con las 13 aplicadas (versión 3.6).
- Diálogo de fuentes: las rutas largas se parten en las barras en vez de salirse del cuadro.
- Las carpetas vacías que creaba el instalador (`Goles`, `Notas`, `Save`) se crean también.
- Traductor y plataforma (afecta a todos los juegos, arranque comprobado en los nueve): `push`/`pop` de 16 bits,
  epílogo de `__chkstk`, `bt`/`bts`/`btr`/`btc` con el bit fuera del operando; vistas de fichero de escritura
  (`MapViewOfFile`) que se vuelcan al disco, `SetFileTime`, `MoveFileEx`.

## 1.26.1024.1619 — 24-oct-2026

Primera versión de «PCFSite - Source» para macOS.

- **Sin ficheros originales**: la app pide la imagen ISO del CD (o la carpeta con su contenido, o la del juego ya
  instalado), reconoce la versión por las firmas de `versiones.json` y prepara la carpeta del juego reproduciendo el
  instalador original (guiones `.NFO`/`.NFC`, contenedores `.CPR`). Los EXE y DLL se reconstruyen en memoria con la receta
  `imagen.c` a partir de esos mismos ficheros. La ISO se queda donde está: se monta como el CD al jugar.
- **Nueve versiones aceptadas**: PC Fútbol 4.0, 5.0, 5.0 Edición de Oro, 6.0, 6.0 Edición de Oro, 7, 7 Plus, 2000 y 2001
  (2000 y 2001 necesitan además la carpeta instalada).
- **Diseño «Industry»** (Source PCFSite): biblioteca en rejilla con las carátulas de pcfsite.com/historia (etiqueta
  «Edición de Oro»/«Plus»), vista de lista, ficha de cada juego (de dónde salió, fecha, tamaño, carpeta de las partidas,
  Jugar y Quitar), «Añadir juego», Configuración (carpeta de instalación, espacio libre) y «Acerca de» (comunidad
  www.pcfsite.com, creada por @jordirubo).
- Los juegos se preparan por defecto en `Documentos/PCFSite - Source`; los ajustes van en
  `~/Library/Application Support/PCFSite - Source`.
- El juego corre como proceso hijo: el lanzador se oculta y vuelve a la biblioteca al cerrarse. Todas las ventanas
  (lanzador y juegos) se abren centradas y en primer plano.
- Ventana 1000×780 redimensionable (los nueve juegos sin desplazamiento); versión `1.AA.MMDD.HHMM` en `VERSION`,
  `Info.plist` y «Acerca de».
