// PCF7 — CTVDSK.DRV, el controlador de Creative que reproduce ficheros VOC desde el disco con la Sound Blaster.
//
// Igor (Péndulo, 1994) lo lleva dentro de su EXE: lo copia a memoria convencional y lo llama en modo real (DPMI
// 0301h) con el número de función en BX, como manda Creative. Es código de modo real que programa la tarjeta, el DMA
// y la IRQ y lee el fichero por su cuenta; aquí lo que se imita es el controlador entero, por su interfaz:
//   0 versión · 1 puerto base (AX) · 2 IRQ (AX) · 3 iniciar (AX = 0: bien) · 4 altavoz (AX) · 5 dirección de la palabra
//   de estado (DX:AX) · 6 reproducir el VOC del fichero abierto AX, desde su posición (AX = 0: bien) · 8 parar ·
//   9 cerrar · 10 pausa · 11 seguir · 14 último error · 15 búfer de disco (DX:AX, CX)
// La palabra de estado vale FFFFh mientras suena (o el número del último marcador del VOC) y 0 al acabar: el juego
// la mira para saber cuándo ha terminado la frase.
#ifdef PCF_DOS16P
#include "plat.h"

#include <SDL3/SDL.h>

#include <unistd.h>

#include <cstring>
#include <vector>

u32 ticks_ms();
int dos_fd(u32 handle);   // dos.cpp: el descriptor del anfitrión de un fichero abierto por int 21h

namespace {

SDL_AudioStream *g_stream = nullptr;
u32 g_estado = 0;          // dirección lineal de la palabra de estado
bool g_suena = false, g_pausa = false, g_altavoz = true;
u32 g_fin_ms = 0, g_resta_ms = 0;
struct Marca { u32 ms; u16 valor; };
std::vector<Marca> g_marcas;
size_t g_marca_i = 0;
u32 g_t0 = 0;

void parar() {
    if (g_stream) SDL_ClearAudioStream(g_stream);
    g_suena = g_pausa = false;
    g_marcas.clear();
    if (g_estado) wr16(g_estado, 0);
}

bool leer(int fd, void *p, size_t n) { return ::read(fd, p, n) == (ssize_t)n; }

// Lee el VOC desde la posición del fichero y lo pone a sonar. false: no es un VOC.
bool reproducir(int fd) {
    u8 cab[26];
    if (!leer(fd, cab, 26) || std::memcmp(cab, "Creative Voice File\x1a", 20)) return false;
    u32 hdr = cab[20] | (cab[21] << 8);
    if (hdr > 26) ::lseek(fd, hdr - 26, SEEK_CUR);
    parar();
    std::vector<u8> pcm;       // todo a la frecuencia del primer bloque
    u32 hz = 0;
    double ms = 0;
    for (;;) {
        u8 b[4];
        if (!leer(fd, b, 1) || b[0] == 0) break;
        if (!leer(fd, b + 1, 3)) break;
        u32 n = b[1] | (b[2] << 8) | (b[3] << 16);
        std::vector<u8> d(n);
        if (n && !leer(fd, d.data(), n)) break;
        auto mete = [&](const u8 *p, size_t k, u32 f) {
            if (!hz) hz = f;
            if (f == hz) pcm.insert(pcm.end(), p, p + k);
            else for (size_t i = 0, m = (size_t)((u64)k * hz / f); i < m; i++) pcm.push_back(p[(size_t)((u64)i * f / hz)]);
            ms += k * 1000.0 / f;
        };
        static u32 f_ult = 11025;
        if (b[0] == 1 && n >= 2) {
            if (d[1] != 0) { plog_once("voc_cod", "CTVDSK: VOC con compresión %u: sin hacer", d[1]); continue; }
            f_ult = 1000000u / (256u - d[0]);
            mete(d.data() + 2, n - 2, f_ult);
        } else if (b[0] == 2) mete(d.data(), n, f_ult);
        else if (b[0] == 3 && n >= 3) {
            u32 k = (d[0] | (d[1] << 8)) + 1u, f = 1000000u / (256u - d[2]);
            std::vector<u8> s(k, 0x80);
            mete(s.data(), k, f);
        } else if (b[0] == 4 && n >= 2) g_marcas.push_back({(u32)ms, (u16)(d[0] | (d[1] << 8))});
        else if (b[0] == 9 && n >= 12) {
            u32 f = d[0] | (d[1] << 8) | (d[2] << 16) | (d[3] << 24);
            if (d[4] != 8 || d[5] != 1 || d[6] || d[7]) { plog_once("voc_fmt", "CTVDSK: VOC de %u bits x%u, formato %u: sin hacer", d[4], d[5], d[6] | (d[7] << 8)); continue; }
            f_ult = f;
            mete(d.data() + 12, n - 12, f);
        }
    }
    if (pcm.empty() || !hz) { if (g_estado) wr16(g_estado, 0); return true; }
    if (!SDL_WasInit(SDL_INIT_AUDIO) && !SDL_InitSubSystem(SDL_INIT_AUDIO)) plog_once("voc_au", "CTVDSK: audio: %s", SDL_GetError());
    SDL_AudioSpec spec{SDL_AUDIO_U8, 1, (int)hz};
    if (!g_stream) {
        g_stream = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, nullptr, nullptr);
        if (g_stream) { SDL_ResumeAudioStreamDevice(g_stream); plog("CTVDSK: voces por %s", SDL_GetCurrentAudioDriver()); }
        else plog_once("voc_au2", "CTVDSK: audio: %s", SDL_GetError());
    } else SDL_SetAudioStreamFormat(g_stream, &spec, nullptr);
    if (g_stream) {
        SDL_SetAudioStreamGain(g_stream, g_altavoz ? 1.f : 0.f);
        SDL_PutAudioStreamData(g_stream, pcm.data(), (int)pcm.size());
        SDL_FlushAudioStream(g_stream);
    }
    static const bool tz = std::getenv("PCF7_TRACE_SB") != nullptr;
    if (tz) plog("CTVDSK: VOC de %zu muestras a %u Hz (%.1f s), %zu marcadores", pcm.size(), hz, ms / 1000, g_marcas.size());
    g_t0 = ticks_ms();
    g_fin_ms = g_t0 + (u32)ms;
    g_marca_i = 0;
    g_suena = true;
    if (g_estado) wr16(g_estado, 0xFFFF);
    return true;
}

}  // namespace

bool ctvdsk_es(u32 lin) { return !std::memcmp(MEM + lin + 3, "CTVDSK", 6); }

// Entre dos instrucciones del juego (dos.cpp): la palabra de estado sigue a lo que suena
void ctvdsk_poll() {
    if (!g_suena || g_pausa) return;
    u32 t = ticks_ms();
    while (g_marca_i < g_marcas.size() && t - g_t0 >= g_marcas[g_marca_i].ms) { if (g_estado) wr16(g_estado, g_marcas[g_marca_i].valor); g_marca_i++; }
    if ((i32)(t - g_fin_ms) >= 0) { g_suena = false; if (g_estado) wr16(g_estado, 0); }
}

// Llamada al controlador: función en bx; devuelve ax (y dx)
void ctvdsk_llamada(u32 bx, u32 &ax, u32 &dx, u32 cx) {
    (void)cx;
    static const bool tz = std::getenv("PCF7_TRACE_SB") != nullptr;
    if (tz) plog("CTVDSK: función %u (ax=%04x dx=%04x cx=%04x)", bx, ax, dx, cx);
    switch (bx) {
    case 0: ax = 0x0207; return;
    case 1: case 2: case 13: case 15: return;
    case 3: ax = 0; return;
    case 4: g_altavoz = ax != 0; if (g_stream) SDL_SetAudioStreamGain(g_stream, g_altavoz ? 1.f : 0.f); return;
    case 5: g_estado = (dx << 4) + ax; return;
    case 6: {
        int fd = dos_fd(ax);
        if (fd < 0 || !reproducir(fd)) { plog_once("voc_no", "CTVDSK: lo que hay en el fichero %u no es un VOC", ax); ax = 1; return; }
        ax = 0;
        return;
    }
    case 8: case 9: parar(); ax = 0; return;
    case 10:
        if (g_suena && !g_pausa) { g_pausa = true; g_resta_ms = g_fin_ms - ticks_ms(); if (g_stream) SDL_PauseAudioStreamDevice(g_stream); }
        ax = 0; return;
    case 11:
        if (g_pausa) { g_pausa = false; g_fin_ms = ticks_ms() + g_resta_ms; if (g_stream) SDL_ResumeAudioStreamDevice(g_stream); }
        ax = 0; return;
    case 14: ax = 0; return;
    }
    plog_once("voc_fn" + std::to_string(bx), "CTVDSK: función %u sin hacer", bx);
}
#endif
