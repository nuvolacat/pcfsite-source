cmake_minimum_required(VERSION 3.24)
project(pcf7 C CXX)

# Línea base: el MANAGER.EXE de PC Fútbol 7 traducido a C (build/gen, lo genera recomp/build.py) +
# la capa de plataforma en C++ sobre SDL3 (platform/).

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# El juego (juegos/<id>/juego.json): -DPCF_JUEGO=<id>, por defecto pcf7. Un ejecutable por programa del CD
# traducido: <id> (el programa principal, en build/gen o build/<id>/gen) y <id>-<nombre> para los demás
# (DBASEWIN, INFOSURF, ACTWIN, PLAYVID…, en gen-<nombre>), los que existan.
set(PCF_JUEGO "pcf7" CACHE STRING "juego que se compila (juegos/<id>)")
if(PCF_JUEGO STREQUAL "pcf7")
  set(PCF7_BUILD "${CMAKE_SOURCE_DIR}/build")
else()
  set(PCF7_BUILD "${CMAKE_SOURCE_DIR}/build/${PCF_JUEGO}")
endif()
# juegos de MS-DOS («dos»: true en juego.json): VGA, interrupciones y puertos (platform/src/dos.cpp, vga.cpp)
file(READ "${CMAKE_SOURCE_DIR}/juegos/${PCF_JUEGO}/juego.json" PCF_JUEGO_JSON)
string(JSON PCF_JUEGO_DOS ERROR_VARIABLE _sin_dos GET "${PCF_JUEGO_JSON}" dos)
if(PCF_JUEGO_DOS)
  add_compile_definitions(PCF_DOS=1)
endif()
# MS-DOS en modo real de 16 bits («dos16»: true; recomp/build16.py, platform/include/rt16.h)
string(JSON PCF_JUEGO_DOS16 ERROR_VARIABLE _sin_dos16 GET "${PCF_JUEGO_JSON}" dos16)
if(PCF_JUEGO_DOS16)
  add_compile_definitions(PCF_DOS16=1)
endif()
# …o en modo protegido de 16 bits («dos16p»: true): un NE de Borland Pascal con el extensor RTM
string(JSON PCF_JUEGO_DOS16P ERROR_VARIABLE _sin_dos16p GET "${PCF_JUEGO_JSON}" dos16p)
if(PCF_JUEGO_DOS16P)
  add_compile_definitions(PCF_DOS16P=1)
endif()
# «d3d_rgb_primero»: EnumDevices da antes el dispositivo RGB por software que el acelerado (platform/src/d3d.cpp)
string(JSON PCF_JUEGO_D3D_RGB ERROR_VARIABLE _sin_rgb GET "${PCF_JUEGO_JSON}" d3d_rgb_primero)
if(PCF_JUEGO_D3D_RGB)
  add_compile_definitions(PCF_D3D_RGB_PRIMERO=1)
endif()
# «ddraw_activa»: SetCooperativeLevel en modo exclusivo activa la aplicación (WM_ACTIVATEAPP), como en Windows
string(JSON PCF_JUEGO_DDRAW_ACTIVA ERROR_VARIABLE _sin_dda GET "${PCF_JUEGO_JSON}" ddraw_activa)
if(PCF_JUEGO_DDRAW_ACTIVA)
  add_compile_definitions(PCF_DDRAW_ACTIVA=1)
endif()
# «dinput_raton»: {"x": dir, "y": dir} = dónde lleva el juego su puntero. Con esto el ratón de DirectInput da el
# movimiento y los botones del host (sin esto, quieto y sin pulsar), ajustado para que ese puntero siga al del sistema
string(JSON PCF_JUEGO_DIR_X ERROR_VARIABLE _sin_dir GET "${PCF_JUEGO_JSON}" dinput_raton x)
string(JSON PCF_JUEGO_DIR_Y ERROR_VARIABLE _sin_dir GET "${PCF_JUEGO_JSON}" dinput_raton y)
if(PCF_JUEGO_DIR_X AND PCF_JUEGO_DIR_Y)
  add_compile_definitions(PCF_DINPUT_RATON=1 PCF_DINPUT_RATON_X=${PCF_JUEGO_DIR_X}u PCF_DINPUT_RATON_Y=${PCF_JUEGO_DIR_Y}u)
endif()
# «dialogo_ejecuta»: DialogBoxParamA ejecuta el procedimiento del diálogo (WM_INITDIALOG y Aceptar) sin ventana
string(JSON PCF_JUEGO_DIALOGO ERROR_VARIABLE _sin_dlg GET "${PCF_JUEGO_JSON}" dialogo_ejecuta)
if(PCF_JUEGO_DIALOGO)
  add_compile_definitions(PCF_DIALOGO_EJECUTA=1)
endif()
# «ffmpeg»: el programa reproduce vídeo con AMStream y necesita FFmpeg (Runaway)
string(JSON PCF_JUEGO_FFMPEG ERROR_VARIABLE _sin_ffmpeg GET "${PCF_JUEGO_JSON}" ffmpeg)
if(_sin_ffmpeg OR NOT PCF_JUEGO_FFMPEG)
  set(PCF_JUEGO_FFMPEG OFF)
endif()
# «temporizadores»: timeSetEvent crea temporizadores de verdad (sin esto falla, como sin temporizadores libres)
string(JSON PCF_JUEGO_TEMPORIZADORES ERROR_VARIABLE _sin_tmp GET "${PCF_JUEGO_JSON}" temporizadores)
if(PCF_JUEGO_TEMPORIZADORES)
  add_compile_definitions(PCF_TEMPORIZADORES=1)
endif()
if(NOT EXISTS "${PCF7_BUILD}/gen/funcs.h")
  message(FATAL_ERROR "Falta ${PCF7_BUILD}/gen: ejecuta antes `PCF_JUEGO=${PCF_JUEGO} .venv/bin/python recomp/build.py`")
endif()

file(GLOB PLATFORM_SRC CONFIGURE_DEPENDS platform/src/*.cpp platform/src/*.c)

# Versión para el navegador (emcmake cmake -B build/web): Emscripten + su SDL3, hilos (Web Workers con
# SharedArrayBuffer: la página necesita COOP/COEP), longjmp de WebAssembly y llamadas de cola. Ver web/README.md.
if(EMSCRIPTEN)
  set(PCF7_WEB_FLAGS -pthread -sUSE_SDL=3 -fwasm-exceptions -sSUPPORT_LONGJMP=wasm -mtail-call)
  add_library(pcf7_sdl INTERFACE)
  target_compile_options(pcf7_sdl INTERFACE ${PCF7_WEB_FLAGS})
  target_link_options(pcf7_sdl INTERFACE ${PCF7_WEB_FLAGS}
    -sWASMFS --js-library=${CMAKE_SOURCE_DIR}/web/libwasmfs_fetch.js -sFORCE_FILESYSTEM=1 -sINITIAL_MEMORY=2048MB -sALLOW_MEMORY_GROWTH=0
    -sPTHREAD_POOL_SIZE=8 -sSTACK_SIZE=8MB -sDEFAULT_PTHREAD_STACK_SIZE=4MB
    -sEXPORTED_RUNTIME_METHODS=ccall -sEXPORTED_FUNCTIONS=_main,_pcf7_volcado,_pcf7_mem ${PCF7_WEB_DEBUG} -sENVIRONMENT=web,worker -sEXIT_RUNTIME=0)
  add_library(SDL3::SDL3 ALIAS pcf7_sdl)
else()
  find_package(SDL3 REQUIRED CONFIG)
endif()

function(pcf7_program exe gendir)
  file(GLOB chunks CONFIGURE_DEPENDS "${gendir}/chunk*.c")
  set(gen ${chunks} "${gendir}/ftab.c" "${gendir}/gp.c" "${gendir}/stubs_default.c" "${gendir}/modinfo.c"
          "${gendir}/juego.c")
  # la receta de la imagen de memoria (imagen.cpp la aplica cuando no hay mem.bin: la app); en la web no hace falta
  if(NOT EMSCRIPTEN)
    if(EXISTS "${gendir}/imagen.c")
      list(APPEND gen "${gendir}/imagen.c")
    else()
      message(WARNING "Falta ${gendir}/imagen.c (vuelve a traducir con recomp/build.py): ${exe} no enlazará")
    endif()
  endif()
  # El código traducido: -fno-inline es OBLIGATORIO (cada función x86 es una función de C y su `ret` es
  # un `return`; si clang las fusiona, un retorno calculado volvería de la función equivocada).
  add_library(${exe}_gen OBJECT ${gen})
  target_include_directories(${exe}_gen PRIVATE platform/include "${gendir}")
  target_compile_options(${exe}_gen PRIVATE -O1 -fno-inline -fno-inline-functions -fno-strict-aliasing
                         -fwrapv -w -g0)
  if(CMAKE_C_COMPILER_ID MATCHES "Clang")   # (GCC no tiene ese límite de anidamiento)
    target_compile_options(${exe}_gen PRIVATE -fbracket-depth=4096)
  endif()
  if(EMSCRIPTEN)
    target_compile_options(${exe}_gen PRIVATE ${PCF7_WEB_FLAGS} ${PCF7_WEB_GEN_OPT})
    # sin la comprobación de pila tras los saltos de cola, `f_x(); return;` es una llamada de cola de verdad
    # (return_call): sin ella las cadenas de saltos entre funciones agotarían la pila del navegador
    target_compile_definitions(${exe}_gen PRIVATE PCF7_WEB)
  endif()
  if(PCF7_WATCH_WRITES)   # diagnóstico: vigilancia de escrituras (ver rt.h)
    target_compile_definitions(${exe}_gen PRIVATE PCF7_WATCH_WRITES)
  endif()
  if(WIN32)   # en Windows cada programa es una DLL (programas/<exe>.dll) que carga el lanzador: un solo .exe a la vista
    add_library(${exe} SHARED ${PLATFORM_SRC} $<TARGET_OBJECTS:${exe}_gen>)
    set_target_properties(${exe} PROPERTIES PREFIX "" SUFFIX ".dll")
    target_compile_definitions(${exe} PRIVATE PCF_DLL)
  else()
    add_executable(${exe} ${PLATFORM_SRC} $<TARGET_OBJECTS:${exe}_gen>)
  endif()
  # mem.bin se busca en <carpeta del ejecutable>/../<gendir relativo a build/>
  file(RELATIVE_PATH gname "${CMAKE_SOURCE_DIR}/build" "${gendir}")
  target_compile_definitions(${exe} PRIVATE PCF7_GENDIR="${gname}")
  target_include_directories(${exe} PRIVATE platform/include platform/src "${gendir}")
  target_compile_options(${exe} PRIVATE -Wall -Wno-unused-function)
  target_link_libraries(${exe} PRIVATE SDL3::SDL3)
  # Vídeo de AMStream (Runaway: AVI con MS-MPEG4 v3) con FFmpeg: -DPCF_FFMPEG_DIR=<prefijo> (include/ y lib/). En la
  # web, el mínimo que compila tools/ffmpeg_web.sh en build/ffmpeg-web, si está.
  if(EMSCRIPTEN AND NOT PCF_FFMPEG_DIR AND EXISTS "${CMAKE_SOURCE_DIR}/build/ffmpeg-web/lib/libavcodec.a")
    set(PCF_FFMPEG_DIR "${CMAKE_SOURCE_DIR}/build/ffmpeg-web")
  endif()
  # En la app, el estático de app/tools/ffmpeg.sh (-DPCF_FFMPEG_APP=<prefijo>), solo en los juegos con «ffmpeg»: true
  if(NOT PCF_FFMPEG_DIR AND PCF_FFMPEG_APP AND PCF_JUEGO_FFMPEG AND EXISTS "${PCF_FFMPEG_APP}/lib/libavcodec.a")
    set(PCF_FFMPEG_DIR "${PCF_FFMPEG_APP}")
  endif()
  if(PCF_FFMPEG_DIR)
    if(WIN32)
      target_link_libraries(${exe} PRIVATE bcrypt)
    endif()
    target_compile_definitions(${exe} PRIVATE PCF_FFMPEG=1)
    target_include_directories(${exe} PRIVATE "${PCF_FFMPEG_DIR}/include")
    target_link_directories(${exe} PRIVATE "${PCF_FFMPEG_DIR}/lib")
    target_link_libraries(${exe} PRIVATE avformat avcodec swscale avutil)
  endif()
endfunction()

pcf7_program(${PCF_JUEGO} "${PCF7_BUILD}/gen")
if(EMSCRIPTEN)
  # en la web el programa se llama juego.js / juego.wasm en todos los juegos (la página es la misma)
  set_target_properties(${PCF_JUEGO} PROPERTIES OUTPUT_NAME juego SUFFIX ".js")
endif()
file(GLOB other_gens LIST_DIRECTORIES true "${PCF7_BUILD}/gen-*")
foreach(g ${other_gens})
  if(EXISTS "${g}/funcs.h")
    get_filename_component(n "${g}" NAME)
    string(REPLACE "gen-" "${PCF_JUEGO}-" exe "${n}")
    pcf7_program(${exe} "${g}")
    if(EMSCRIPTEN)   # juego-<programa>.js: la página lo carga cuando el lanzador lo pide (web/inicio.js)
      string(REPLACE "gen-" "juego-" web "${n}")
      set_target_properties(${exe} PROPERTIES OUTPUT_NAME ${web} SUFFIX ".js")
    endif()
  endif()
endforeach()
