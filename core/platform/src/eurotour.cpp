// EuroTour Cycling — APIs del sistema que el juego importa y la plataforma no tenía (ver juegos/eurotour).
#include "win.h"

// ---------------------------------------------------------------- USER32

// DialogBoxParamA(hInst, plantilla, hPadre, proc, lParam): el juego abre al arrancar su diálogo de configuración
// gráfica (tarjeta de vídeo, dispositivo 3D, ratón por hardware). La estructura que le pasa ya trae los valores por
// defecto (el primer adaptador y su primer dispositivo): se acepta sin mostrarlo, como quien pulsa «Aceptar».
// Con «dialogo_ejecuta» en juego.json (PC Atletismo 2000) el procedimiento del diálogo sí se ejecuta, sin ventana:
// WM_INITDIALOG (ahí el juego enumera los modos de vídeo y elige 640×480) y WM_COMMAND con IDOK.
STUB(ext_user32_dll_DialogBoxParamA) {
#ifdef PCF_DIALOGO_EJECUTA
    u32 proc = arg(3), lparam = arg(4), plantilla = arg(1);
    plog("DialogBoxParamA(plantilla %u): se ejecuta su procedimiento 0x%x sin ventana y se acepta", plantilla, proc);
    guest_call(proc, {0, 0x110, 0, lparam});   // WM_INITDIALOG
    guest_call(proc, {0, 0x111, 1, 0});        // WM_COMMAND, IDOK
    RET(1, 5);
#else
    plog("DialogBoxParamA(plantilla %u): aceptado con los valores por defecto", arg(1));
    RET(1, 5);   // IDOK
#endif
}

// ---------------------------------------------------------------- WINMM

// mmio con búfer (el lector de WAV del SDK de DirectX: mmioGetInfo, mmioAdvance cuando pchNext llega a pchEndRead,
// y mmioSetInfo al acabar). mmioGetInfo (pcf2000.cpp) deja el MMIOINFO a cero, así que la primera lectura ya pide
// mmioAdvance: aquí se lee el siguiente trozo del fichero a un búfer propio de ese fichero y se apuntan pchBuffer,
// pchNext y pchEndRead; mmioSetInfo devuelve al fichero lo que quedó sin consumir.
#include "handles.h"
#include <map>
#include <unistd.h>

namespace {
constexpr u32 MMIO_BUF = 8192, MI_BUFFER = 24, MI_NEXT = 28, MI_ENDREAD = 32;
std::map<u32, u32> g_mmio_buf;   // HMMIO → búfer en la memoria del juego
}

STUB(ext_winmm_dll_mmioAdvance) {   // (h, MMIOINFO*, flags)
    auto f = handles().get<KFile>(arg(0));
    u32 info = arg(1);
    if (!f || !info) RET(256 + 5, 3);   // MMIOERR_CANNOTREAD
    u32 &buf = g_mmio_buf[arg(0)];
    if (!buf) buf = heap_alloc(MMIO_BUF, true);
    ssize_t r = ::read(f->fd, MEM + buf, MMIO_BUF);
    if (r < 0) r = 0;
    wr32(info + MI_BUFFER, buf);
    wr32(info + MI_NEXT, buf);
    wr32(info + MI_ENDREAD, buf + (u32)r);
    RET(0, 3);
}
STUB(ext_winmm_dll_mmioSetInfo) {   // (h, MMIOINFO*, flags)
    auto f = handles().get<KFile>(arg(0));
    u32 info = arg(1);
    if (!f || !info) RET(256 + 5, 3);
    u32 sobra = rd32(info + MI_ENDREAD) - rd32(info + MI_NEXT);
    if (sobra && sobra <= MMIO_BUF) ::lseek(f->fd, -(off_t)sobra, SEEK_CUR);
    RET(0, 3);
}
// el juego solo la llama para quitar un procedimiento de E/S propio («NWOF») que nunca instala
STUB(ext_winmm_dll_mmioInstallIOProcA) { RET(0, 3); }

// MCI: solo «stop cdaudio» y «close cdaudio» al cerrar el sonido; no hay pistas de audio en el CD
STUB(ext_winmm_dll_mciSendStringA) {
    plog_once("mci" + gstr(arg(0)), "mciSendStringA(\"%s\"): sin dispositivo", gstr(arg(0)).c_str());
    if (arg(1) && arg(2)) wr8(arg(1), 0);
    RET(0, 4);
}
