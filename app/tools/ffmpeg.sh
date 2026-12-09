#!/bin/bash
# FFmpeg mínimo y estático para los programas de la app que reproducen vídeo (Runaway: AVI con MS-MPEG4 v3 y un
# MPEG-1, por AMStream: core/platform/src/amstream.cpp). Solo esos dos decodificadores y sus contenedores, LGPL, sin
# ensamblador ni hilos propios (el mismo recorte que core/tools/ffmpeg_web.sh). Deja include/ y lib/ en:
#
#   ~/pcfsite-mac/ffmpeg-arm64, ~/pcfsite-mac/ffmpeg-x86_64      macOS 12 o posterior
#   ~/pcfsite-win/ffmpeg-x86_64, ~/pcfsite-win/ffmpeg-aarch64    Windows (llvm-mingw de app/win/preparar.sh)
#
#   app/tools/ffmpeg.sh [mac-arm64 mac-x86_64 win-x86_64 win-aarch64]     (sin argumentos: los cuatro)
#
# empaquetar.sh los pasa a CMake (-DPCF_FFMPEG_APP) y solo los enlazan los juegos con «ffmpeg»: true en juego.json.
set -euo pipefail
V=${FFMPEG_VERSION:-9.0.2}
MINIMO=12.0
M="${PCF_MAC:-$HOME/pcfsite-mac}"; W="$HOME/pcfsite-win"
mkdir -p "$M/descargas"
F="$M/descargas/ffmpeg-$V.tar.xz"
[ -f "$F" ] || curl -fsSL -o "$F" "https://ffmpeg.org/releases/ffmpeg-$V.tar.xz"
COMUN=(--disable-everything --disable-programs --disable-doc --disable-asm --disable-inline-asm --disable-x86asm
  --disable-pthreads --disable-w32threads --disable-os2threads --disable-network --disable-autodetect
  --disable-avdevice --disable-avfilter --disable-swresample --disable-debug --disable-shared --enable-static
  --enable-avformat --enable-avcodec --enable-swscale --enable-avutil --enable-pic
  --enable-decoder=msmpeg4v3,mpeg1video --enable-demuxer=avi,mpegvideo,mpegps --enable-parser=mpegvideo,mpeg4video
  --enable-protocol=file --enable-small)
for t in ${@:-mac-arm64 mac-x86_64 win-x86_64 win-aarch64}; do
  so=${t%%-*}; a=${t#*-}
  if [ "$so" = mac ]; then P="$M/ffmpeg-$a"; else P="$W/ffmpeg-$a"; fi
  [ -f "$P/lib/libavcodec.a" ] && { echo "== $t: ya está ($P)"; continue; }
  echo "== $t"
  T="$M/build-ffmpeg-$t"; rm -rf "$T"; mkdir -p "$T"
  tar -xJf "$F" -C "$T" --strip-components 1
  cd "$T"
  if [ "$so" = mac ]; then
    ./configure --prefix="$P" "${COMUN[@]}" --enable-cross-compile --target-os=darwin --arch="$a" --cc="clang -arch $a" \
      --extra-cflags="-O2 -mmacosx-version-min=$MINIMO" --extra-ldflags="-mmacosx-version-min=$MINIMO" >/dev/null
  else
    ./configure --prefix="$P" "${COMUN[@]}" --enable-cross-compile --target-os=mingw32 --arch="$a" \
      --cross-prefix="$W/llvm-mingw/bin/$a-w64-mingw32-" --cc="$W/llvm-mingw/bin/$a-w64-mingw32-clang" --extra-cflags="-O2" >/dev/null
  fi
  make -j"$(sysctl -n hw.ncpu 2>/dev/null || nproc)" >/dev/null
  make install >/dev/null
  cd - >/dev/null
  rm -rf "$T"
  ls -la "$P/lib"/*.a | awk '{print "   " $5, $9}'
done
