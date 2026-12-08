// PC Atletismo 2000 — APIs del sistema que el juego importa y la plataforma no tenía (ver juegos/pcatletismo2000).
#include "win.h"
#include <cstring>

u32 ticks_ms();

// Reloj de alta resolución: se da en milésimas (frecuencia 1000) sobre el mismo reloj que GetTickCount, para que
// las dos medidas del juego cuadren entre sí y con el reloj virtual de las pruebas.
STUB(ext_kernel32_dll_QueryPerformanceFrequency) {   // (LARGE_INTEGER*)
    if (arg(0)) { wr32(arg(0), 1000); wr32(arg(0) + 4, 0); }
    RET(1, 1);
}
STUB(ext_kernel32_dll_QueryPerformanceCounter) {     // (LARGE_INTEGER*)
    if (arg(0)) { wr32(arg(0), ticks_ms()); wr32(arg(0) + 4, 0); }
    RET(1, 1);
}

// GetUserNameA(búfer, *tamaño): nombre fijo (el juego lo propone como nombre del jugador).
STUB(ext_advapi32_dll_GetUserNameA) {
    static const char nombre[] = "Jugador";
    u32 buf = arg(0), ptam = arg(1);
    if (!buf || !ptam || rd32(ptam) < sizeof nombre) { if (ptam) wr32(ptam, sizeof nombre); RET(0, 2); }
    std::memcpy(MEM + buf, nombre, sizeof nombre);
    wr32(ptam, sizeof nombre);
    RET(1, 2);
}

// DirectPlay (juego en red): no disponible. DPLAYX.1 = DirectPlayCreate(guid, **dp, unk) y
// DPLAYX.4 = DirectPlayLobbyCreateA(guid, **lobby, unk, datos, tamaño).
STUB(ext_dplayx_dll_ord1) {
    plog("DirectPlayCreate: sin juego en red");
    if (arg(1)) wr32(arg(1), 0);
    RET(0x80004005u, 3);
}
STUB(ext_dplayx_dll_ord4) {
    plog("DirectPlayLobbyCreateA: sin juego en red");
    if (arg(1)) wr32(arg(1), 0);
    RET(0x80004005u, 5);
}
