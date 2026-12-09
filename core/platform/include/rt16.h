/* PCF7 — código de 16 bits en modo real (MS-DOS sin extensor; «dos16»: true en juego.json), traducido por
 * recomp/build16.py. Los registros son los de rt.h (eax… con su mitad baja como ax…); una dirección seg:off es
 * sbase[seg] + off, con sbase = seg << 4. La pila es ss:sp con sp de 16 bits. Las operaciones aritméticas van en
 * funciones que dejan las banderas (CF, ZF, SF, OF, PF y AF16) como la CPU. */
#pragma once
#include "rt.h"

#ifdef __cplusplus
extern "C" {
#endif

extern u32 AF16;
void js_unsup16(u32 lin);              /* instrucción que el traductor no sabe traducir */
void dos16_int(u32 n, u32 ret_lin);    /* int n en modo real (platform/src/dos.cpp) */
extern u32 g_tr16;                     /* PCF7_TRAZA16: registros al entrar en cada función */
void tr16(u32 cs, u32 ip);
/* Salto indirecto a una dirección que no es una función: es la vuelta «a mano» a quien llamó (Borland: setargv
   reserva en la pila y vuelve con jmp). La función termina y la que tiene esa dirección tras su llamada sigue ahí. */
extern u32 g_retj;
#define RETJ(a) do { if (__builtin_expect(g_retj != 0, 0)) { if (g_retj == (a)) g_retj = 0; else return; } } while (0)
u32 dos16_thunk(u32 lin);              /* código que el programa escribe y llama (int86 de Borland): «int n; retf» */
void dos16_bios(u32 n);                /* el manejador original de la interrupción n (F000:n) */

#define G16(r) ((r) & 0xFFFFu)
#define S16(r, v) ((r) = ((r) & 0xFFFF0000u) | ((u32)(v) & 0xFFFFu))
#define G8L(r) ((r) & 0xFFu)
#define G8H(r) (((r) >> 8) & 0xFFu)
#define S8L(r, v) ((r) = ((r) & 0xFFFFFF00u) | ((u32)(v) & 0xFFu))
#define S8H(r, v) ((r) = ((r) & 0xFFFF00FFu) | (((u32)(v) & 0xFFu) << 8))
#ifdef PCF_DOS16P   /* modo protegido: la base la da el descriptor del selector (platform/src/dos.cpp) */
u32 ne16_selbase(u32 sel);
void ne16_import(u32 k);               /* función importada número k (KERNEL, RTM) */
void ne16_import_n(const char *mod, u32 ord);
extern const u32 NE16_SELS[], NE16_NSELS;
#define SEGBASE16(s) ne16_selbase((u32)(s) & 0xFFFFu)
#else
#define SEGBASE16(s) (((u32)(s) & 0xFFFFu) << 4)
#endif
#define SEGLOAD(i, v) do { sreg[i] = (u32)(v) & 0xFFFFu; sbase[i] = SEGBASE16(sreg[i]); } while (0)
#define SX8(v) ((u32)(i32)(i8)(v))
#define SX16(v) ((u32)(i32)(i16)(v))

static inline u32 msk(int n) { return n == 32 ? 0xFFFFFFFFu : ((1u << n) - 1u); }
static inline u32 par8(u32 v) { v &= 0xFF; v ^= v >> 4; v ^= v >> 2; v ^= v >> 1; return (~v) & 1u; }
static inline void szp(u32 r, int n) { ZF = r == 0; SF = (r >> (n - 1)) & 1u; PF = par8(r); }

static inline void push16(u32 v) { esp = (esp & 0xFFFF0000u) | ((esp - 2) & 0xFFFFu); wr16(sbase[2] + (esp & 0xFFFFu), v); }
static inline u32 pop16(void) { u32 v = rd16(sbase[2] + (esp & 0xFFFFu)); esp = (esp & 0xFFFF0000u) | ((esp + 2) & 0xFFFFu); return v; }
static inline void push32(u32 v) { esp = (esp & 0xFFFF0000u) | ((esp - 4) & 0xFFFFu); wr32(sbase[2] + (esp & 0xFFFFu), v); }
static inline u32 pop32(void) { u32 v = rd32(sbase[2] + (esp & 0xFFFFu)); esp = (esp & 0xFFFF0000u) | ((esp + 4) & 0xFFFFu); return v; }
static inline u32 flags16(void) { return CF | 2u | (PF << 2) | (AF16 << 4) | (ZF << 6) | (SF << 7) | (g_if << 9) | (DF << 10) | (OF << 11); }
static inline void setflags16(u32 f) { CF = f & 1; PF = (f >> 2) & 1; AF16 = (f >> 4) & 1; ZF = (f >> 6) & 1; SF = (f >> 7) & 1; g_if = (f >> 9) & 1; DF = (f >> 10) & 1; OF = (f >> 11) & 1; }

static inline u32 x_add(u32 a, u32 b, u32 c, int n) {
    u64 r = (u64)a + b + c; u32 res = (u32)r & msk(n);
    CF = (u32)(r >> n) & 1u; OF = (((~(a ^ b)) & (a ^ res)) >> (n - 1)) & 1u; AF16 = ((a ^ b ^ res) >> 4) & 1u; szp(res, n); return res;
}
static inline u32 x_sub(u32 a, u32 b, u32 c, int n) {
    u64 r = (u64)a - b - c; u32 res = (u32)r & msk(n);
    CF = (u32)(r >> n) & 1u; OF = (((a ^ b) & (a ^ res)) >> (n - 1)) & 1u; AF16 = ((a ^ b ^ res) >> 4) & 1u; szp(res, n); return res;
}
static inline u32 x_inc(u32 a, int n) { u32 c = CF; u32 r = x_add(a, 1, 0, n); CF = c; return r; }
static inline u32 x_dec(u32 a, int n) { u32 c = CF; u32 r = x_sub(a, 1, 0, n); CF = c; return r; }
static inline u32 x_neg(u32 a, int n) { u32 r = x_sub(0, a, 0, n); CF = a != 0; return r; }
static inline u32 x_log(u32 r, int n) { r &= msk(n); CF = 0; OF = 0; AF16 = 0; szp(r, n); return r; }
static inline u32 x_shl(u32 a, u32 c, int n) {
    c &= 31; if (!c) return a;
    u64 r = (u64)a << c; u32 res = (u32)r & msk(n);
    CF = c <= (u32)n ? (u32)(r >> n) & 1u : 0; OF = ((res >> (n - 1)) & 1u) ^ CF; szp(res, n); return res;
}
static inline u32 x_shr(u32 a, u32 c, int n) {
    c &= 31; if (!c) return a;
    u32 res = c >= (u32)n ? 0 : a >> c;
    CF = c <= (u32)n ? (a >> (c - 1)) & 1u : 0; OF = (a >> (n - 1)) & 1u; szp(res, n); return res;
}
static inline u32 x_sar(u32 a, u32 c, int n) {
    c &= 31; if (!c) return a;
    i32 s = n == 8 ? (i32)(i8)a : n == 16 ? (i32)(i16)a : (i32)a;
    u32 res = (u32)(c >= 31 ? (s < 0 ? -1 : 0) : s >> c) & msk(n);
    CF = (u32)((c >= 32 ? (s < 0) : (s >> (c - 1)) & 1)); OF = 0; szp(res, n); return res;
}
static inline u32 x_rol(u32 a, u32 c, int n) {
    c &= 31; if (!c) return a; c %= (u32)n;
    u32 res = c ? ((a << c) | (a >> (n - c))) & msk(n) : a;
    CF = res & 1u; OF = ((res >> (n - 1)) & 1u) ^ CF; return res;
}
static inline u32 x_ror(u32 a, u32 c, int n) {
    c &= 31; if (!c) return a; c %= (u32)n;
    u32 res = c ? ((a >> c) | (a << (n - c))) & msk(n) : a;
    CF = (res >> (n - 1)) & 1u; OF = ((res >> (n - 1)) ^ (res >> (n - 2))) & 1u; return res;
}
static inline u32 x_rcl(u32 a, u32 c, int n) {
    c &= 31; c %= (u32)(n + 1);
    while (c--) { u32 nc = (a >> (n - 1)) & 1u; a = ((a << 1) | CF) & msk(n); CF = nc; }
    OF = ((a >> (n - 1)) & 1u) ^ CF; return a;
}
static inline u32 x_rcr(u32 a, u32 c, int n) {
    c &= 31; c %= (u32)(n + 1);
    while (c--) { u32 nc = a & 1u; a = (a >> 1) | (CF << (n - 1)); CF = nc; }
    OF = ((a >> (n - 1)) ^ (a >> (n - 2))) & 1u; return a;
}
static inline u32 x_shld(u32 a, u32 b, u32 c, int n) {
    c &= 31; if (!c) return a;
    u64 v = ((u64)a << n) | b; v <<= c; u32 res = (u32)(v >> n) & msk(n);
    CF = (a >> (n - c)) & 1u; OF = ((res ^ a) >> (n - 1)) & 1u; szp(res, n); return res;
}
static inline u32 x_shrd(u32 a, u32 b, u32 c, int n) {
    c &= 31; if (!c) return a;
    u64 v = ((u64)b << n) | a; u32 res = (u32)(v >> c) & msk(n);
    CF = (a >> (c - 1)) & 1u; OF = ((res ^ a) >> (n - 1)) & 1u; szp(res, n); return res;
}

/* mul/div sobre ax/dx:ax/edx:eax */
static inline void x_mul8(u32 v) { u32 r = G8L(eax) * (v & 0xFF); S16(eax, r); CF = OF = (r >> 8) != 0; }
static inline void x_mul16(u32 v) { u32 r = G16(eax) * (v & 0xFFFF); S16(eax, r); S16(edx, r >> 16); CF = OF = (r >> 16) != 0; }
static inline void x_mul32(u32 v) { u64 r = (u64)eax * v; eax = (u32)r; edx = (u32)(r >> 32); CF = OF = edx != 0; }
static inline void x_imul8(u32 v) { i32 r = (i32)(i8)eax * (i32)(i8)v; S16(eax, r); CF = OF = r != (i32)(i8)r; }
static inline void x_imul16(u32 v) { i32 r = (i32)(i16)eax * (i32)(i16)v; S16(eax, r); S16(edx, (u32)r >> 16); CF = OF = r != (i32)(i16)r; }
static inline void x_imul32(u32 v) { i64 r = (i64)(i32)eax * (i64)(i32)v; eax = (u32)r; edx = (u32)((u64)r >> 32); CF = OF = r != (i64)(i32)r; }
static inline u32 x_imul2(u32 a, u32 b, int n) {
    if (n == 16) { i32 r = (i32)(i16)a * (i32)(i16)b; CF = OF = r != (i32)(i16)r; return (u32)r & 0xFFFFu; }
    i64 r = (i64)(i32)a * (i64)(i32)b; CF = OF = r != (i64)(i32)r; return (u32)r;
}
static inline void x_div8(u32 v, u32 at) { v &= 0xFF; if (!v) { js_div0(at); return; } u32 n = G16(eax); u32 q = n / v, r = n % v; S8L(eax, q); S8H(eax, r); }
static inline void x_div16(u32 v, u32 at) { v &= 0xFFFF; if (!v) { js_div0(at); return; } u32 n = (G16(edx) << 16) | G16(eax); u32 q = n / v, r = n % v; S16(eax, q); S16(edx, r); }
static inline void x_div32(u32 v, u32 at) { if (!v) { js_div0(at); return; } u64 n = ((u64)edx << 32) | eax; eax = (u32)(n / v); edx = (u32)(n % v); }
static inline void x_idiv8(u32 v, u32 at) { i32 d = (i32)(i8)v; if (!d) { js_div0(at); return; } i32 n = (i32)(i16)eax; i32 q = n / d, r = n % d; S8L(eax, q); S8H(eax, r); }
static inline void x_idiv16(u32 v, u32 at) { i32 d = (i32)(i16)v; if (!d) { js_div0(at); return; } i32 n = (i32)((G16(edx) << 16) | G16(eax)); if (n == (i32)0x80000000 && d == -1) { js_div0(at); return; } i32 q = n / d, r = n % d; S16(eax, q); S16(edx, r); }
static inline void x_idiv32(u32 v, u32 at) { i32 d = (i32)v; if (!d) { js_div0(at); return; } i64 n = (i64)(((u64)edx << 32) | eax); i64 q = n / d, r = n % d; eax = (u32)q; edx = (u32)r; }

/* instrucciones de cadena: origen seg:si (seg = ds o el prefijo), destino es:di; con rep, cuenta en cx.
   rep: 0 sin prefijo, 1 rep/repe, 2 repne */
#define STR_STEP(n) (DF ? (u32)-(n) : (u32)(n))
#define SI_ADV(n) S16(esi, esi + STR_STEP(n))
#define DI_ADV(n) S16(edi, edi + STR_STEP(n))
static inline u32 str_rd(u32 a, int n) { return n == 1 ? rd8(a) : n == 2 ? rd16(a) : rd32(a); }
static inline void str_wr(u32 a, u32 v, int n) { if (n == 1) wr8(a, v); else if (n == 2) wr16(a, v); else wr32(a, v); }
static inline void s_movs(int n, int rep, int seg) {
    if (!rep) { str_wr(sbase[0] + G16(edi), str_rd(sbase[seg] + G16(esi), n), n); SI_ADV(n); DI_ADV(n); return; }
    while (G16(ecx)) { str_wr(sbase[0] + G16(edi), str_rd(sbase[seg] + G16(esi), n), n); SI_ADV(n); DI_ADV(n); S16(ecx, ecx - 1); }
}
static inline void s_stos(int n, int rep) {
    if (!rep) { str_wr(sbase[0] + G16(edi), eax, n); DI_ADV(n); return; }
    while (G16(ecx)) { str_wr(sbase[0] + G16(edi), eax, n); DI_ADV(n); S16(ecx, ecx - 1); }
}
static inline void s_lods_set(u32 v, int n) { if (n == 1) S8L(eax, v); else if (n == 2) S16(eax, v); else eax = v; }
static inline void s_lods(int n, int rep, int seg) {
    if (!rep) { s_lods_set(str_rd(sbase[seg] + G16(esi), n), n); SI_ADV(n); return; }
    while (G16(ecx)) { s_lods_set(str_rd(sbase[seg] + G16(esi), n), n); SI_ADV(n); S16(ecx, ecx - 1); }
}
static inline void s_cmps(int n, int rep, int seg) {
    if (!rep) { x_sub(str_rd(sbase[seg] + G16(esi), n), str_rd(sbase[0] + G16(edi), n), 0, n * 8); SI_ADV(n); DI_ADV(n); return; }
    while (G16(ecx)) {
        x_sub(str_rd(sbase[seg] + G16(esi), n), str_rd(sbase[0] + G16(edi), n), 0, n * 8); SI_ADV(n); DI_ADV(n); S16(ecx, ecx - 1);
        if ((rep == 1 && !ZF) || (rep == 2 && ZF)) break;
    }
}
static inline void s_scas(int n, int rep) {
    if (!rep) { x_sub(eax & msk(n * 8), str_rd(sbase[0] + G16(edi), n), 0, n * 8); DI_ADV(n); return; }
    while (G16(ecx)) {
        x_sub(eax & msk(n * 8), str_rd(sbase[0] + G16(edi), n), 0, n * 8); DI_ADV(n); S16(ecx, ecx - 1);
        if ((rep == 1 && !ZF) || (rep == 2 && ZF)) break;
    }
}
static inline void s_ins(int n, int rep) {
    if (!rep) { str_wr(sbase[0] + G16(edi), port_in(G16(edx), (u32)n), n); DI_ADV(n); return; }
    while (G16(ecx)) { str_wr(sbase[0] + G16(edi), port_in(G16(edx), (u32)n), n); DI_ADV(n); S16(ecx, ecx - 1); }
}
static inline void s_outs(int n, int rep, int seg) {
    if (!rep) { port_out(G16(edx), str_rd(sbase[seg] + G16(esi), n), (u32)n); SI_ADV(n); return; }
    while (G16(ecx)) { port_out(G16(edx), str_rd(sbase[seg] + G16(esi), n), (u32)n); SI_ADV(n); S16(ecx, ecx - 1); }
}

/* ajustes BCD */
static inline void x_daa(void) { u32 al = G8L(eax), oc = CF; if ((al & 0xF) > 9 || AF16) { al += 6; AF16 = 1; } else AF16 = 0; if (G8L(eax) > 0x99 || oc) { al += 0x60; CF = 1; } else CF = 0; S8L(eax, al); szp(al & 0xFF, 8); }
static inline void x_das(void) { u32 al = G8L(eax), oc = CF, o = al; if ((al & 0xF) > 9 || AF16) { al -= 6; AF16 = 1; } else AF16 = 0; if (o > 0x99 || oc) { al -= 0x60; CF = 1; } else CF = 0; S8L(eax, al); szp(al & 0xFF, 8); }
static inline void x_aaa(void) { if ((G8L(eax) & 0xF) > 9 || AF16) { S16(eax, G16(eax) + 0x106); AF16 = CF = 1; } else AF16 = CF = 0; S8L(eax, G8L(eax) & 0xF); }
static inline void x_aas(void) { if ((G8L(eax) & 0xF) > 9 || AF16) { S16(eax, G16(eax) - 6); S8H(eax, G8H(eax) - 1); AF16 = CF = 1; } else AF16 = CF = 0; S8L(eax, G8L(eax) & 0xF); }
static inline void x_aam(u32 b) { u32 al = G8L(eax); if (!b) b = 10; S8H(eax, al / b); S8L(eax, al % b); szp(G8L(eax), 8); }
static inline void x_aad(u32 b) { u32 r = (G8L(eax) + G8H(eax) * b) & 0xFF; S16(eax, r); szp(r, 8); }

#ifdef __cplusplus
}
#endif
