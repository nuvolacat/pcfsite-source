// PCF7 — AMSTREAM (DirectShow Multimedia Streaming): CLSID_AMMultiMediaStream con IAMMultiMediaStream,
// IDirectDrawMediaStream, IDirectDrawStreamSample y el IMediaSeeking de su grafo.
//
// Runaway reproduce así sus vídeos (AVI con MS-MPEG4 v3, y un MPEG-1): abre el fichero, pide la muestra de
// DirectDraw del flujo de vídeo y en cada vuelta llama a Update, que deja el fotograma siguiente en la superficie
// de la muestra; luego él mismo la copia a pantalla con Blt. Con el formato de tiempo en fotogramas, SetPositions
// elige el fotograma que dará el siguiente Update. Aquí el flujo es un decodificador de FFmpeg en el host.
#include "com.h"
#include "ddraw.h"
#include "display.h"

#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

#include <cerrno>
#include <map>
#include <string>

#ifdef PCF_FFMPEG
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libswscale/swscale.h>
}
#endif

u32 ticks_ms();
void cooperative_sleep(u32 ms);
std::string host_path(const std::string &win);
u32 dd_new_surface(int w, int h, int bpp);   // ddraw.cpp
void parche_aplicar(const std::string &hostpath, u64 pos, u8 *buf, size_t n);   // kfile.cpp: lo que el juego ha escrito encima

namespace {

constexpr u32 S_OK = 0, E_NOTIMPL = 0x80004001u, E_NOINTERFACE = 0x80004002u, E_FAIL = 0x80004005u,
              MS_S_ENDOFSTREAM = 0x00040003u, VFW_E_NOT_FOUND = 0x80040216u;

const ComGuid CLSID_AMMultiMediaStream = {0x49C47CE5, 0x9BA4, 0x11D0, {0x82, 0x12, 0x00, 0xC0, 0x4F, 0xC3, 0x2C, 0x45}};
const ComGuid IID_IDirectDrawMediaStream = {0xF4104FCE, 0x9A70, 0x11D0, {0x8F, 0xDE, 0x00, 0xC0, 0x4F, 0xD9, 0x18, 0x9D}};
const ComGuid IID_IMediaSeeking = {0x36B73880, 0xC2C8, 0x11CF, {0x8B, 0x46, 0x00, 0x80, 0x5F, 0x6C, 0xEF, 0x60}};

struct Player {
    u32 mm = 0, stream = 0, sample = 0, graph = 0, seeking = 0;   // objetos COM
    u32 surface = 0;
    int w = 0, h = 0;
    double fps = 25;
    i64 frames = 0;
    i64 cur = -1;        // último fotograma entregado
    i64 pedido = -1;     // fotograma pedido con SetPositions (lo da el siguiente Update)
    i64 parada = -1;     // fotograma de parada de SetPositions: tras entregarlo, Update da fin de flujo
    bool exactos = false;   // «frames» viene del índice del fichero (no es una estimación)
    u32 base_ms = 0;     // reloj: el fotograma base_idx toca en base_ms
    i64 base_idx = 0;
    bool fin = false;
#ifdef PCF_FFMPEG
    AVFormatContext *fmt = nullptr;
    AVCodecContext *dec = nullptr;
    SwsContext *sws = nullptr;
    AVFrame *fr = nullptr;
    AVPacket *pk = nullptr;
    int vs = -1;
    std::string ruta;    // del host
    int fd = -1;         // el fichero lo lee el propio reproductor (en la web los datos llegan de la red por trozos)
    AVIOContext *io = nullptr;
#endif
};

std::map<u32, Player *> g_of;   // cualquier objeto COM → su reproductor
u32 g_vt_mm = 0, g_vt_stream = 0, g_vt_sample = 0, g_vt_graph = 0, g_vt_seek = 0;

Player *self() { auto it = g_of.find(arg(0)); return it == g_of.end() ? nullptr : it->second; }

std::string wstr(u32 p) {
    std::string s;
    for (; p && rd16(p); p += 2) s += (char)rd16(p);
    return s;
}

#ifdef PCF_FFMPEG
int io_read(void *o, uint8_t *buf, int n) {
    Player *p = (Player *)o;
    for (;;) {
        off_t pos = ::lseek(p->fd, 0, SEEK_CUR);
        ssize_t r = ::read(p->fd, buf, (size_t)n);
        if (r > 0) { if (pos >= 0) parche_aplicar(p->ruta, (u64)pos, buf, (size_t)r); return (int)r; }
        if (r == 0) return AVERROR_EOF;
        if (errno != EINTR) return AVERROR(EIO);
    }
}
int64_t io_seek(void *o, int64_t off, int whence) {
    Player *p = (Player *)o;
    if (whence & AVSEEK_SIZE) { struct stat st; return ::fstat(p->fd, &st) == 0 ? (int64_t)st.st_size : -1; }
    return (int64_t)::lseek(p->fd, (off_t)off, whence & 3);
}
#endif

void close_file(Player &p) {
#ifdef PCF_FFMPEG
    if (p.sws) { sws_freeContext(p.sws); p.sws = nullptr; }
    if (p.fr) av_frame_free(&p.fr);
    if (p.pk) av_packet_free(&p.pk);
    if (p.dec) avcodec_free_context(&p.dec);
    if (p.fmt) avformat_close_input(&p.fmt);
    if (p.io) { av_freep(&p.io->buffer); avio_context_free(&p.io); }
    if (p.fd >= 0) { ::close(p.fd); p.fd = -1; }
#endif
}

bool open_file(Player &p, const std::string &win) {
#ifdef PCF_FFMPEG
    std::string path = host_path(win);
    close_file(p);
    p.ruta = path;
    p.fd = ::open(path.c_str(), O_RDONLY);
    if (p.fd >= 0) {
        p.io = avio_alloc_context((unsigned char *)av_malloc(64 * 1024), 64 * 1024, 0, &p, io_read, nullptr, io_seek);
        p.fmt = avformat_alloc_context();
        p.fmt->pb = p.io;
    }
    int e1 = p.fd < 0 ? -errno : avformat_open_input(&p.fmt, nullptr, nullptr, nullptr);
    int e2 = e1 < 0 ? 0 : avformat_find_stream_info(p.fmt, nullptr);
    if (e1 < 0 || e2 < 0) {
        char m[128] = "";
        av_strerror(e1 < 0 ? e1 : e2, m, sizeof m);
        plog("AMStream: no se puede abrir \"%s\" (%s): %s%s", win.c_str(), path.c_str(), e1 < 0 ? "" : "sin datos de los flujos, ", m);
        close_file(p);
        return false;
    }
    const AVCodec *codec = nullptr;
    p.vs = av_find_best_stream(p.fmt, AVMEDIA_TYPE_VIDEO, -1, -1, &codec, 0);
    if (p.vs < 0 || !codec) { plog("AMStream: \"%s\" no tiene vídeo que se pueda decodificar", win.c_str()); close_file(p); return false; }
    AVStream *st = p.fmt->streams[p.vs];
    p.dec = avcodec_alloc_context3(codec);
    avcodec_parameters_to_context(p.dec, st->codecpar);
    if (avcodec_open2(p.dec, codec, nullptr) < 0) { close_file(p); return false; }
    p.fr = av_frame_alloc();
    p.pk = av_packet_alloc();
    p.w = p.dec->width; p.h = p.dec->height;
    AVRational r = st->avg_frame_rate.num ? st->avg_frame_rate : st->r_frame_rate;
    p.fps = r.num && r.den ? av_q2d(r) : 25;
    p.exactos = st->nb_frames > 0;
    p.parada = -1;
    p.frames = st->nb_frames ? st->nb_frames
                             : (i64)((p.fmt->duration > 0 ? (double)p.fmt->duration / AV_TIME_BASE : 0) * p.fps + 0.5);
    p.cur = -1; p.pedido = -1; p.fin = false; p.base_ms = 0;
    plog("AMStream: \"%s\" %dx%d a %.2f fps, %lld fotogramas (%s)", win.c_str(), p.w, p.h, p.fps, (long long)p.frames, codec->name);
    return true;
#else
    plog("AMStream: sin decodificador de vídeo en esta versión (\"%s\")", win.c_str());
    return false;
#endif
}

#ifdef PCF_FFMPEG
i64 frame_index(Player &p) {
    AVStream *st = p.fmt->streams[p.vs];
    i64 ts = p.fr->best_effort_timestamp;
    if (ts == AV_NOPTS_VALUE) return p.cur + 1;
    if (st->start_time != AV_NOPTS_VALUE) ts -= st->start_time;
    return (i64)(ts * av_q2d(st->time_base) * p.fps + 0.5);
}
// Decodifica el siguiente fotograma a p.fr; false al acabar el fichero
bool next_frame(Player &p) {
    for (;;) {
        int r = avcodec_receive_frame(p.dec, p.fr);
        if (r == 0) return true;
        if (r != AVERROR(EAGAIN)) return false;
        for (;;) {
            r = av_read_frame(p.fmt, p.pk);
            if (r < 0) { avcodec_send_packet(p.dec, nullptr); break; }
            if (p.pk->stream_index == p.vs) { avcodec_send_packet(p.dec, p.pk); av_packet_unref(p.pk); break; }
            av_packet_unref(p.pk);
        }
    }
}
void to_surface(Player &p) {
    Surface *s = dd_surf(p.surface);
    if (!s || !s->mem) return;
    AVPixelFormat out = s->bpp == 16 ? AV_PIX_FMT_RGB565LE : AV_PIX_FMT_BGRA;
    p.sws = sws_getCachedContext(p.sws, p.fr->width, p.fr->height, (AVPixelFormat)p.fr->format, s->w, s->h, out,
                                 SWS_BILINEAR, nullptr, nullptr, nullptr);
    if (!p.sws) return;
    u8 *dst[4] = {MEM + s->mem, nullptr, nullptr, nullptr};
    int ls[4] = {s->pitch, 0, 0, 0};
    sws_scale(p.sws, p.fr->data, p.fr->linesize, 0, p.fr->height, dst, ls);
}
#endif

// Deja en la superficie el fotograma que toca; false al final del vídeo
bool update(Player &p) {
#ifdef PCF_FFMPEG
    if (!p.fmt) return false;
    i64 quiero = p.pedido >= 0 ? p.pedido : p.cur + 1;
    bool salto = p.pedido >= 0;
    p.pedido = -1;
    if (salto && quiero == p.cur && !p.fin) { quiero++; salto = false; }   // «sigue desde donde estás»
    // Al llegar a la parada (o al final del fichero) la posición queda en la parada, como en DirectShow: Runaway
    // repite la llamada hasta que la posición la alcanza.
    auto acabar = [&] { p.fin = true; if (p.parada > p.cur) p.cur = p.parada; return false; };
    if (p.parada >= 0 && quiero > p.parada) return acabar();
    if (p.exactos && quiero >= p.frames) return acabar();
    if (salto && (quiero <= p.cur || quiero > p.cur + 48)) {   // atrás o lejos: al fotograma clave anterior
        AVStream *st = p.fmt->streams[p.vs];
        i64 ts = (i64)(quiero / p.fps / av_q2d(st->time_base)) + (st->start_time != AV_NOPTS_VALUE ? st->start_time : 0);
        av_seek_frame(p.fmt, p.vs, ts, AVSEEK_FLAG_BACKWARD);
        avcodec_flush_buffers(p.dec);
        p.cur = -1;
        p.fin = false;
    }
    i64 idx;
    do {
        if (!next_frame(p)) return acabar();
        idx = salto && p.cur < 0 ? frame_index(p) : p.cur + 1;   // seguido se cuenta; tras un salto manda la marca de tiempo
        p.cur = idx;
    } while (idx < quiero);
    p.cur = idx;
    to_surface(p);
    // ritmo: como el reloj del grafo, cada fotograma a su hora (tras un salto, el primero sale ya)
    u32 now = ticks_ms();
    if (salto || !p.base_ms) { p.base_ms = now; p.base_idx = idx; }
    else {
        u32 toca = p.base_ms + (u32)((idx - p.base_idx) * 1000.0 / p.fps);
        if ((i32)(now - toca) > 500) { p.base_ms = now; p.base_idx = idx; }   // el juego se paró: no se recupera a la carrera
        else while ((i32)(toca - ticks_ms()) > 0) cooperative_sleep(1);
    }
    return true;
#else
    return false;
#endif
}

// ---------------------------------------------------------------- IUnknown

void m_AddRef() { RET(com_addref(arg(0)), 1); }
void m_Release() {
    u32 o = arg(0), n = com_release(o);
    Player *p = self();
    if (p && o == p->mm && n == 0) {   // el flujo multimedia manda: al soltarlo se cierra el fichero
        close_file(*p);
        if (p->surface) { dd_surface_release(p->surface); p->surface = 0; }
        for (u32 x : {p->mm, p->stream, p->sample, p->graph, p->seeking}) g_of.erase(x);
        delete p;
    }
    RET(n, 1);
}
void m_QI() {
    Player *p = self();
    u32 o = arg(0), iid = arg(1), out = arg(2);
    if (p && com_guid_eq(iid, IID_IMediaSeeking)) { com_addref(p->seeking); wr32(out, p->seeking); RET(S_OK, 3); }
    if (p && o == p->stream && com_guid_eq(iid, IID_IDirectDrawMediaStream)) { com_addref(o); wr32(out, o); RET(S_OK, 3); }
    wr32(out, 0);
    RET(E_NOINTERFACE, 3);
}
template <int N> void m_NotImpl() { RET(E_NOTIMPL, N); }
template <int N> void m_Ok() { RET(S_OK, N); }

// ---------------------------------------------------------------- IAMMultiMediaStream

void mm_GetMediaStream() { Player *p = self(); com_addref(p->stream); wr32(arg(2), p->stream); RET(S_OK, 3); }
void mm_GetState() { wr32(arg(1), 1); RET(S_OK, 2); }
void mm_GetDuration() { Player *p = self(); i64 d = (i64)(p->frames / p->fps * 1e7); wr32(arg(1), (u32)d); wr32(arg(1) + 4, (u32)(d >> 32)); RET(S_OK, 2); }
void mm_GetFilterGraph() { Player *p = self(); com_addref(p->graph); wr32(arg(1), p->graph); RET(S_OK, 2); }
void mm_AddMediaStream() { Player *p = self(); if (arg(4)) { com_addref(p->stream); wr32(arg(4), p->stream); } RET(S_OK, 5); }
void mm_OpenFile() { Player *p = self(); RET(open_file(*p, wstr(arg(1))) ? S_OK : VFW_E_NOT_FOUND, 3); }

// ---------------------------------------------------------------- IDirectDrawMediaStream

void st_CreateSample() {   // (superficie o NULL, RECT*, flags, IDirectDrawStreamSample**)
    Player *p = self();
    if (!p->surface) {
        if (arg(1)) { p->surface = arg(1); dd_surface_addref(arg(1)); }
        else p->surface = dd_new_surface(p->w ? p->w : 320, p->h ? p->h : 240, display().screen.bpp == 16 ? 16 : 32);
    }
    com_addref(p->sample);
    wr32(arg(4), p->sample);
    RET(S_OK, 5);
}
void st_GetTimePerFrame() { Player *p = self(); i64 t = (i64)(1e7 / p->fps); wr32(arg(1), (u32)t); wr32(arg(1) + 4, (u32)(t >> 32)); RET(S_OK, 2); }

// ---------------------------------------------------------------- IDirectDrawStreamSample

void sa_Update() { Player *p = self(); RET(update(*p) ? S_OK : MS_S_ENDOFSTREAM, 5); }
void sa_CompletionStatus() { Player *p = self(); RET(p->fin ? MS_S_ENDOFSTREAM : S_OK, 3); }
void sa_GetSurface() {   // (IDirectDrawSurface**, RECT*)
    Player *p = self();
    if (arg(1)) { if (p->surface) dd_surface_addref(p->surface); wr32(arg(1), p->surface); }
    if (arg(2)) { Surface *s = dd_surf(p->surface); wr32(arg(2), 0); wr32(arg(2) + 4, 0); wr32(arg(2) + 8, s ? (u32)s->w : 0); wr32(arg(2) + 12, s ? (u32)s->h : 0); }
    RET(S_OK, 3);
}

// ---------------------------------------------------------------- IMediaSeeking (en fotogramas)

// La posición que ve el juego. Con el último fotograma del fichero en pantalla y la parada más allá, el flujo ya está
// en su final, como en DirectShow: Runaway espera en DATAVB03.001 (76 fotogramas, del 0 al 75; Brian deja la peluca
// en la cama del hospital) a que la posición llegue a su parada, 76. Si se queda en 75, el juego vuelve a pedir el
// fotograma 75 una y otra vez y la imagen se congela (foro t/526, p/4732).
i64 posicion(const Player &p) {
    if (p.cur < 0) return 0;
    if (p.exactos && p.cur >= p.frames - 1 && p.parada > p.cur) return p.parada;
    return p.cur;
}

void wr64(u32 a, i64 v) { if (a) { wr32(a, (u32)v); wr32(a + 4, (u32)((u64)v >> 32)); } }
void sk_GetDuration() { wr64(arg(1), self()->frames); RET(S_OK, 2); }
void sk_GetCurrentPosition() { wr64(arg(1), posicion(*self())); RET(S_OK, 2); }
void sk_SetPositions() {   // (LONGLONG *actual, flags, LONGLONG *fin, flags)
    Player *p = self();
    if (arg(1) && (arg(2) & 3)) {
        i64 v = (i64)(rd32(arg(1)) | ((u64)rd32(arg(1) + 4) << 32));
        if ((arg(2) & 3) == 2) v += p->cur < 0 ? 0 : p->cur;   // AM_SEEKING_RelativePositioning
        p->pedido = v < 0 ? 0 : v;
        p->fin = false;
    }
    if (arg(3) && (arg(4) & 3)) {
        i64 v = (i64)(rd32(arg(3)) | ((u64)rd32(arg(3) + 4) << 32));
        if ((arg(4) & 3) == 2) v += p->cur < 0 ? 0 : p->cur;
        p->parada = v;
    }
    RET(S_OK, 5);
}
void sk_GetPositions() { Player *p = self(); wr64(arg(1), posicion(*p)); wr64(arg(2), p->frames); RET(S_OK, 3); }
void sk_GetAvailable() { wr64(arg(1), 0); wr64(arg(2), self()->frames); RET(S_OK, 3); }

void init_vtables() {
    if (g_vt_mm) return;
    g_vt_mm = com_vtbl({m_QI, m_AddRef, m_Release, m_NotImpl<3>, mm_GetMediaStream, m_NotImpl<3>, mm_GetState, m_Ok<2>,
                        m_NotImpl<2>, mm_GetDuration, m_Ok<3>, m_NotImpl<2>, m_Ok<4>, mm_GetFilterGraph, m_NotImpl<2>,
                        mm_AddMediaStream, mm_OpenFile, m_NotImpl<4>, m_Ok<2>});
    g_vt_stream = com_vtbl({m_QI, m_AddRef, m_Release, m_NotImpl<2>, m_NotImpl<3>, m_Ok<3>, m_NotImpl<3>, m_NotImpl<4>, m_Ok<2>,
                            m_NotImpl<5>, m_Ok<3>, m_NotImpl<2>, m_Ok<2>, st_CreateSample, st_GetTimePerFrame});
    g_vt_sample = com_vtbl({m_QI, m_AddRef, m_Release, m_NotImpl<2>, m_NotImpl<4>, m_Ok<4>, sa_Update, sa_CompletionStatus,
                            sa_GetSurface, m_Ok<2>});
    g_vt_graph = com_vtbl({m_QI, m_AddRef, m_Release});
    g_vt_seek = com_vtbl({m_QI, m_AddRef, m_Release, m_NotImpl<2>, m_NotImpl<2>, m_Ok<2>, m_NotImpl<2>, m_NotImpl<2>, m_Ok<2>,
                          m_Ok<2>, sk_GetDuration, sk_GetDuration, sk_GetCurrentPosition, m_NotImpl<6>, sk_SetPositions,
                          sk_GetPositions, sk_GetAvailable, m_Ok<3>, m_NotImpl<2>, m_NotImpl<2>});
}

}  // namespace

u32 amstream_create(u32 clsid, u32) {
    if (!com_guid_eq(clsid, CLSID_AMMultiMediaStream)) return 0;
    init_vtables();
    Player *p = new Player;
    p->mm = com_object(g_vt_mm); p->stream = com_object(g_vt_stream); p->sample = com_object(g_vt_sample);
    p->graph = com_object(g_vt_graph); p->seeking = com_object(g_vt_seek);
    for (u32 x : {p->mm, p->stream, p->sample, p->graph, p->seeking}) g_of[x] = p;
    return p->mm;
}
