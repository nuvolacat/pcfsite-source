#!/bin/bash
# FFmpeg mínimo para la web (Runaway: sus vídeos son AVI con MS-MPEG4 v3 y un MPEG-1, y los reproduce AMStream:
# platform/src/amstream.cpp). Solo los dos decodificadores y sus contenedores, LGPL, sin hilos propios ni ensamblador.
# Deja las bibliotecas en build/ffmpeg-web/{include,lib}. Uso: tools/ffmpeg_web.sh (con emcc en el PATH)
set -euo pipefail
V=${FFMPEG_VERSION:-9.0.2}
cd "$(dirname "$0")/.."
D=build/ffmpeg-web
mkdir -p "$D/src"
[ -f "$D/ffmpeg-$V.tar.xz" ] || curl -fsSL -o "$D/ffmpeg-$V.tar.xz" "https://ffmpeg.org/releases/ffmpeg-$V.tar.xz"
[ -d "$D/src/ffmpeg-$V" ] || tar -xJf "$D/ffmpeg-$V.tar.xz" -C "$D/src"
P="$(pwd)/$D"
cd "$D/src/ffmpeg-$V"
emconfigure ./configure --prefix="$P" --target-os=none --arch=wasm32 --enable-cross-compile \
  --cc=emcc --cxx=em++ --ar=emar --ranlib=emranlib --nm=emnm \
  --disable-everything --disable-programs --disable-doc --disable-asm --disable-inline-asm --disable-x86asm \
  --disable-pthreads --disable-w32threads --disable-os2threads --disable-network --disable-autodetect \
  --disable-avdevice --disable-avfilter --disable-swresample --disable-debug --disable-stripping \
  --enable-avformat --enable-avcodec --enable-swscale --enable-avutil \
  --enable-decoder=msmpeg4v3,mpeg1video --enable-demuxer=avi,mpegvideo,mpegps --enable-parser=mpegvideo,mpeg4video \
  --enable-protocol=file --enable-small \
  --extra-cflags="-O2 -pthread -mtail-call" --extra-ldflags="-pthread"
emmake make -j10
emmake make install
