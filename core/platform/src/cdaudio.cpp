// PCF7 — CD de audio para los juegos de MS-DOS (MSCDEX, int 2Fh AH=15h: dos.cpp).
//
// Las pistas de audio del CD están en la carpeta del CD como CDAUDIO\TRACKnn.MP3, con su índice en CDAUDIO\TOC.TXT
// («n inicio sectores [datos]» por pista y «fin sectores»; las saca tools/cd_pistas.py de la imagen del disco). En la
// app no se sacan: el índice (lo escribe el lanzador, app/lanzador/iso.cpp) dice qué imagen es («imagen ruta») y
// dónde empieza cada pista dentro de ella («n inicio sectores @desplazamiento»), y se lee de ahí el sonido crudo. El
// juego pide tocar un tramo del disco por sectores (1/75 s); aquí se decodifica el MP3 de la pista (minimp3) desde
// ese punto y suena por un flujo de SDL. La posición que ve el juego va con el reloj.
#ifdef PCF_DOS
#include "plat.h"

#include <SDL3/SDL.h>

#include "../third_party/minimp3.h"

#include <cstdio>
#include <cstring>
#include <fstream>
#include <mutex>
#include <sstream>
#include <vector>

u32 ticks_ms();
std::string host_path(const std::string &win);

namespace {

struct Pista { int n; u32 inicio, largo; bool datos; long long foff; };   // foff: dónde empieza en la imagen (-1: en un MP3)
std::vector<Pista> g_pistas;
u32 g_fin = 0;
bool g_toc_leido = false;
std::string g_imagen;          // la imagen del CD (sectores de 2352 bytes), si las pistas se leen de ella
FILE *g_cruda = nullptr;       // la pista que suena, leída de la imagen
u64 g_cruda_faltan = 0;        // bytes que le quedan a esa pista

std::mutex g_mx;
SDL_AudioStream *g_stream = nullptr;
std::vector<u8> g_mp3;         // la pista que suena, entera
size_t g_mp3_pos = 0;
mp3dec_t g_dec;
std::vector<float> g_pend;     // muestras decodificadas (estéreo) pendientes de salir
size_t g_pend_pos = 0;
u64 g_faltan = 0;              // tramas (44100 Hz) que quedan del tramo pedido
int g_pista = 0;               // pista que suena
float g_vol = 1.f;

bool g_sonando = false, g_pausa = false;
u32 g_lba0 = 0, g_lba_fin = 0, g_t0 = 0, g_lba_pausa = 0;

void leer_toc() {
    if (g_toc_leido) return;
    g_toc_leido = true;
    std::ifstream f(host_path("D:\\CDAUDIO\\TOC.TXT"));
    std::string l;
    while (std::getline(f, l)) {
        if (l.empty() || l[0] == '#') continue;
        std::istringstream is(l);
        std::string a, d;
        is >> a;
        if (a == "fin") { is >> g_fin; continue; }
        if (a == "imagen") { std::getline(is, g_imagen); while (!g_imagen.empty() && (g_imagen[0] == ' ' || g_imagen[0] == '\t')) g_imagen.erase(0, 1);
                             while (!g_imagen.empty() && (g_imagen.back() == '\r' || g_imagen.back() == ' ')) g_imagen.pop_back(); continue; }
        Pista p{std::atoi(a.c_str()), 0, 0, false, -1};
        is >> p.inicio >> p.largo >> d;
        p.datos = d == "datos";
        if (d.size() > 1 && d[0] == '@') p.foff = std::atoll(d.c_str() + 1);
        if (p.n > 0) g_pistas.push_back(p);
    }
    if (!g_pistas.empty()) plog("CD de audio: %zu pistas, %u:%02u", g_pistas.size(), g_fin / 75 / 60, g_fin / 75 % 60);
}

const Pista *pista_de(u32 lba) {
    for (auto &p : g_pistas) if (lba >= p.inicio && lba < p.inicio + p.largo) return &p;
    return nullptr;
}

// Carga la pista que contiene el sector y deja el decodificador en ese punto (con g_mx tomado)
bool cargar(u32 lba) {
    const Pista *p = pista_de(lba);
    g_mp3.clear(); g_mp3_pos = 0; g_pend.clear(); g_pend_pos = 0; g_pista = 0;
    if (g_cruda) { std::fclose(g_cruda); g_cruda = nullptr; }
    if (!p || p->datos) return false;
    if (p->foff >= 0 && !g_imagen.empty()) {   // PCM de 16 bits estéreo a 44.100 Hz, tal como está en el disco
        g_cruda = std::fopen(g_imagen.c_str(), "rb");
        if (!g_cruda) { plog_once("cdimg", "CD de audio: no se puede abrir %s", g_imagen.c_str()); return false; }
        u64 dentro = (u64)(lba - p->inicio) * 2352;
#ifdef _WIN32
        _fseeki64(g_cruda, p->foff + (long long)dentro, SEEK_SET);
#else
        fseeko(g_cruda, (off_t)(p->foff + (long long)dentro), SEEK_SET);
#endif
        g_cruda_faltan = (u64)p->largo * 2352 - dentro;
        g_pista = p->n;
        return true;
    }
    char nom[40];
    std::snprintf(nom, sizeof nom, "D:\\CDAUDIO\\TRACK%02d.MP3", p->n);
    std::ifstream f(host_path(nom), std::ios::binary);
    if (!f) { plog_once(std::string("cd") + nom, "CD de audio: falta %s", nom); return false; }
    g_mp3.assign(std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>());
    mp3dec_init(&g_dec);
    g_pista = p->n;
    // el punto de entrada dentro de la pista: se saltan tramas (1152 muestras cada una) sin decodificarlas
    u64 saltar = (u64)(lba - p->inicio) * 588;
    short pcm[MINIMP3_MAX_SAMPLES_PER_FRAME];
    while (saltar >= 1152 && g_mp3_pos < g_mp3.size()) {
        mp3dec_frame_info_t info;
        int n = mp3dec_decode_frame(&g_dec, g_mp3.data() + g_mp3_pos, (int)std::min<size_t>(g_mp3.size() - g_mp3_pos, 16384), nullptr, &info);
        if (!info.frame_bytes) break;
        g_mp3_pos += (size_t)info.frame_bytes;
        if (n) saltar -= std::min<u64>(saltar, (u64)n);
    }
    (void)pcm;
    return true;
}

// más muestras decodificadas en g_pend (con g_mx tomado). false: se acabó la pista
bool decodificar() {
    short pcm[MINIMP3_MAX_SAMPLES_PER_FRAME];
    if (g_cruda) {
        u8 b[4 * 1024];
        size_t n = g_cruda_faltan ? std::fread(b, 1, (size_t)std::min<u64>(sizeof b, g_cruda_faltan), g_cruda) : 0;
        n &= ~(size_t)3;
        if (!n) return false;
        g_cruda_faltan -= n;
        g_pend.clear(); g_pend_pos = 0;
        for (size_t i = 0; i < n; i += 2) g_pend.push_back((i16)(b[i] | b[i + 1] << 8) / 32768.f);
        return true;
    }
    while (g_mp3_pos < g_mp3.size()) {
        mp3dec_frame_info_t info;
        int n = mp3dec_decode_frame(&g_dec, g_mp3.data() + g_mp3_pos, (int)std::min<size_t>(g_mp3.size() - g_mp3_pos, 16384), pcm, &info);
        if (!info.frame_bytes) break;
        g_mp3_pos += (size_t)info.frame_bytes;
        if (n <= 0) continue;
        g_pend.clear(); g_pend_pos = 0;
        for (int i = 0; i < n; i++) {
            float l = pcm[i * info.channels] / 32768.f, r = pcm[i * info.channels + (info.channels > 1 ? 1 : 0)] / 32768.f;
            g_pend.push_back(l); g_pend.push_back(r);
        }
        return true;
    }
    return false;
}

void SDLCALL mezcla(void *, SDL_AudioStream *stream, int additional, int) {
    int n = additional / (int)(2 * sizeof(float));
    if (n <= 0) return;
    static std::vector<float> out;
    out.assign((size_t)n * 2, 0.f);
    {
        std::lock_guard<std::mutex> lk(g_mx);
        for (int i = 0; i < n && g_faltan && !g_pausa; i++) {
            if (g_pend_pos >= g_pend.size()) {
                if (!decodificar()) {   // fin de la pista: sigue la siguiente si el tramo continúa
                    const Pista *sig = nullptr;
                    for (auto &p : g_pistas) if (p.n == g_pista + 1) sig = &p;
                    if (!sig || !cargar(sig->inicio) || !decodificar()) { g_faltan = 0; break; }
                }
            }
            out[2 * i] = g_pend[g_pend_pos] * g_vol; out[2 * i + 1] = g_pend[g_pend_pos + 1] * g_vol;
            g_pend_pos += 2;
            g_faltan--;
        }
    }
    SDL_PutAudioStreamData(stream, out.data(), (int)(out.size() * sizeof(float)));
}

void abrir() {
    if (g_stream) return;
    if (!SDL_WasInit(SDL_INIT_AUDIO) && !SDL_InitSubSystem(SDL_INIT_AUDIO)) { plog_once("cd_au", "CD de audio: %s", SDL_GetError()); return; }
    SDL_AudioSpec spec{SDL_AUDIO_F32, 2, 44100};
    g_stream = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, mezcla, nullptr);
    if (!g_stream) { plog_once("cd_au2", "CD de audio: %s", SDL_GetError()); return; }
    SDL_ResumeAudioStreamDevice(g_stream);
}

}  // namespace

u32 cd_npistas() { leer_toc(); return (u32)g_pistas.size(); }
u32 cd_fin() { leer_toc(); return g_fin; }
bool cd_pista(u32 n, u32 &inicio, u32 &largo, bool &datos) {
    leer_toc();
    for (auto &p : g_pistas) if ((u32)p.n == n) { inicio = p.inicio; largo = p.largo; datos = p.datos; return true; }
    return false;
}
u32 cd_pista_de(u32 lba) { leer_toc(); const Pista *p = pista_de(lba); return p ? (u32)p->n : 0; }

bool cd_sonando() {
    if (g_sonando && !g_pausa && ticks_ms() - g_t0 >= (u64)(g_lba_fin - g_lba0) * 1000 / 75) g_sonando = false;
    return g_sonando && !g_pausa;
}
bool cd_en_pausa() { return g_sonando && g_pausa; }
u32 cd_pos() {
    if (!g_sonando) return g_lba_fin;
    if (g_pausa) return g_lba_pausa;
    return std::min<u32>(g_lba_fin, g_lba0 + (u32)((u64)(ticks_ms() - g_t0) * 75 / 1000));
}
void cd_tramo(u32 &ini, u32 &fin) { ini = g_lba0; fin = g_lba_fin; }

void cd_play(u32 lba, u32 n) {
    leer_toc();
    static const bool tz = std::getenv("PCF7_TRACE_SB") != nullptr;
    if (tz) plog("CD de audio: tocar %u sectores desde %u (pista %u)", n, lba, cd_pista_de(lba));
    abrir();
    std::lock_guard<std::mutex> lk(g_mx);
    g_faltan = cargar(lba) ? (u64)n * 588 : 0;
    g_lba0 = lba; g_lba_fin = lba + n; g_t0 = ticks_ms();
    g_sonando = n > 0; g_pausa = false;
}
void cd_stop() {   // la primera vez es una pausa (se puede reanudar); la segunda, parada
    std::lock_guard<std::mutex> lk(g_mx);
    if (g_sonando && !g_pausa && cd_pos() < g_lba_fin) { g_lba_pausa = cd_pos(); g_pausa = true; return; }
    g_sonando = g_pausa = false;
    g_faltan = 0;
}
void cd_resume() {
    u32 desde, hasta;
    { std::lock_guard<std::mutex> lk(g_mx); if (!g_sonando || !g_pausa) return; desde = g_lba_pausa; hasta = g_lba_fin; }
    cd_play(desde, hasta - desde);
}
void cd_volumen(u32 v) { std::lock_guard<std::mutex> lk(g_mx); g_vol = std::min(v, 255u) / 255.f; }
#endif
