#!/usr/bin/env python3
"""Traductor de programas MZ de 16 bits en modo real (MS-DOS sin extensor) a C: «dos16»: true en juego.json.

  PCF_JUEGO=<id> python3 recomp/build16.py

El EXE (bin/<principal> de la carpeta de trabajo) se carga como lo haría DOS en el segmento CARGA, con sus
reubicaciones aplicadas, y se traduce función a función (platform/include/rt16.h). Deja en build/<id>/gen lo mismo
que recomp/build.py: chunk_*.c, funcs.h, ftab.c, gp.c, stubs*, modinfo.c, juego.c, layout.h, imagen.c y mem.bin.

- Una función es lo alcanzable por saltos desde su entrada; `call` da funciones nuevas. Su nombre es f_<lineal>
  (segmento*16 + desplazamiento) y su CS es fijo (el segmento con que se la llama).
- Entradas: el punto de entrada, las llamadas, las funciones de Ghidra (<trabajo>/decomp/<exe>/functions.tsv, si
  está), los punteros lejanos a segmentos de código que hay en los datos y juegos/<id>/funciones16.txt
  («seg:off» por línea, relativos a la imagen: lo que solo se ve llamar en ejecución).
"""
from __future__ import annotations

import csv
import hashlib
import os
import struct
import sys

from capstone import Cs, CS_ARCH_X86, CS_MODE_16
from capstone.x86 import *

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import juego as J  # noqa: E402

CARGA = 0x1000          # segmento donde se carga la imagen (el mismo que usa Ghidra)
PSP_SEG = 0x0800        # platform/src/dos.cpp
W = J.TRABAJO
EXE = os.path.join(W, "bin", J.PRINCIPAL)
GEN = J.gen_dir(J.PRINCIPAL.rsplit(".", 1)[0])

# ---------------------------------------------------------------- imagen
d = open(EXE, "rb").read()
NE = bool(J.CFG.get("dos16p"))   # NE de 16 bits en modo protegido (Borland Pascal 7 con RTM/DPMI)
if not NE:
    (_sig, _last, _pages, NREL, _hdr, _minal, _maxal, SS0, SP0, _ck, IP0, CS0, _relo, _ovl) = struct.unpack_from("<2s13H", d, 0)
    HDR = _hdr * 16
    TAM = _pages * 512 - ((512 - _last) if _last else 0) - HDR
    BASE = CARGA * 16
    M = bytearray(0x110000)
    M[BASE:BASE + TAM] = d[HDR:HDR + TAM]
    RELOCS = []
    for i in range(NREL):
        off, seg = struct.unpack_from("<HH", d, _relo + 4 * i)
        lin = BASE + seg * 16 + off
        v = (struct.unpack_from("<H", M, lin)[0] + CARGA) & 0xFFFF
        struct.pack_into("<H", M, lin, v)
        RELOCS.append(lin)
    RELSET = set(RELOCS)
    FIN = BASE + TAM

    def SEGB(seg):
        return seg * 16
else:
    # Cada segmento del NE tiene su selector (seguidos, en el orden del fichero: el arranque de Borland llega al de
    # datos sumando __AHINCR al de código) y su sitio en la memoria lineal, a partir de BASE. Las reubicaciones se
    # aplican aquí: las internas con el selector y el desplazamiento del destino; las importadas (KERNEL y RTM, que
    # atiende la plataforma: platform/src/dos16p.cpp) con constantes o con una dirección del segmento de importaciones.
    NE_OFF = struct.unpack_from("<I", d, 0x3C)[0]
    if d[NE_OFF:NE_OFF + 2] != b"NE":
        raise SystemExit("%s no es un NE" % EXE)
    _H = lambda o: struct.unpack_from("<H", d, NE_OFF + o)[0]
    NSEG, NMOD, _sh = _H(0x1C), _H(0x1E), _H(0x32)
    IP0, CS0, SP0, SS0, AUTODATA = _H(0x14), _H(0x16), _H(0x18), _H(0x1A), _H(0x0E)
    SEL0 = 0x1007                       # selector del segmento 1; el n: SEL0 + 16*(n-1). El siguiente (+8, __AHINCR)
                                        # es su alias de datos: el arranque de Borland escribe con él en el código
    SEL_IMP = 0x0FF7                    # «segmento» de las importaciones: 4 bytes por función
    BASE = 0x10000                      # la imagen: desde los segmentos de memoria convencional hasta el último
    IMP_LIN = 0x10F000
    SEGS = []                           # (fichero, longitud, flags, tamaño en memoria, lineal)
    # Los segmentos marcados con 0004h van a la memoria convencional (por debajo de 1 MB, en un párrafo): el programa
    # saca su segmento de modo real de la base del selector (Igor: su controlador de sonido y los búferes de MSCDEX)
    lin, bajo = 0x110000, BASE
    for i in range(NSEG):
        off, ln, fl, mn = struct.unpack_from("<4H", d, NE_OFF + _H(0x22) + 8 * i)
        ln = (ln or 0x10000) if off else 0
        mem = max(ln, mn or 0x10000)
        if fl & 4:
            SEGS.append((off << _sh, ln, fl, mem, bajo))
            bajo += (mem + 15) & ~15
            if bajo > 0x20000:
                raise SystemExit("los segmentos de memoria convencional no caben")
        else:
            SEGS.append((off << _sh, ln, fl, mem, lin))
            lin += (mem + 15) & ~15
    FIN = TAM = lin
    TAM -= BASE
    M = bytearray(FIN)
    SELBASE = {SEL0 + 16 * i: sg[4] for i, sg in enumerate(SEGS)}
    SELBASE[SEL_IMP] = IMP_LIN
    SELLEN = {SEL0 + 16 * i: sg[3] for i, sg in enumerate(SEGS)}
    SELCOD = {SEL0 + 16 * i for i, sg in enumerate(SEGS) if not sg[2] & 1}
    for (off, ln, fl, mem, lin) in SEGS:
        M[lin:lin + ln] = d[off:off + ln]
    MODS = []
    for i in range(NMOD):
        o = struct.unpack_from("<H", d, NE_OFF + _H(0x28) + 2 * i)[0]
        n = d[NE_OFF + _H(0x2A) + o]
        MODS.append(d[NE_OFF + _H(0x2A) + o + 1:NE_OFF + _H(0x2A) + o + 1 + n].decode())
    # constantes de KERNEL: __AHINCR y los selectores fijos de la memoria baja (su base, para la plataforma)
    SEL_FIJOS = {193: (0x0F87, 0x400), 174: (0x0F8F, 0xA0000), 181: (0x0F97, 0xB0000), 182: (0x0F9F, 0xB8000),
                 183: (0x0FA7, 0), 173: (0x0FAF, 0xF0000), 194: (0x0FAF, 0xF0000), 195: (0x0FB7, 0xC0000),
                 179: (0x0FBF, 0xD0000), 190: (0x0FC7, 0xE0000)}
    IMPORTS = []                        # (módulo, ordinal) de las funciones importadas, en orden de aparición
    RELOCS, DIFS = [], []               # palabras con un selector; todas las palabras cambiadas (para imagen.c)
    PUNT_FAR = []                       # (lineal del puntero, selector, desplazamiento) de los punteros lejanos internos

    def _imp(mod, ordn):
        k = (mod, ordn)
        if k not in IMPORTS:
            IMPORTS.append(k)
        return IMPORTS.index(k) * 4

    def _pon(lin, v):
        struct.pack_into("<H", M, lin, v & 0xFFFF)
        DIFS.append(lin)

    for i, (off, ln, fl, mem, lin0) in enumerate(SEGS):
        if not (fl & 0x100) or not off:
            continue
        p = off + ln
        nr = struct.unpack_from("<H", d, p)[0]
        p += 2
        for k in range(nr):
            st, rt, so, a, b = struct.unpack_from("<BBHHH", d, p + 8 * k)
            if rt & 4:
                raise SystemExit("reubicación aditiva en el segmento %d: sin hacer" % (i + 1))
            tipo = rt & 3
            if tipo == 0:
                if a == 0xFF:
                    raise SystemExit("reubicación a una entrada movible (segmento %d): sin hacer" % (i + 1))
                val_sel, val_off, cte = SEL0 + 16 * (a - 1), b, None
            elif tipo == 1:
                mod = MODS[a - 1]
                if mod == "KERNEL" and b == 114:
                    val_sel, val_off, cte = 0, 8, 8
                elif mod == "KERNEL" and b in SEL_FIJOS:
                    val_sel, val_off, cte = SEL_FIJOS[b][0], SEL_FIJOS[b][0], SEL_FIJOS[b][0]
                else:
                    val_sel, val_off, cte = SEL_IMP, _imp(mod, b), None
            else:
                raise SystemExit("reubicación de tipo %d (segmento %d): sin hacer" % (tipo, i + 1))
            visto = set()
            while so != 0xFFFF and so not in visto:   # cadena: cada sitio guarda el desplazamiento del siguiente
                visto.add(so)
                sig = struct.unpack_from("<H", d, off + so)[0]
                lin = lin0 + so
                if st == 3:      # puntero lejano 16:16
                    _pon(lin, val_off)
                    _pon(lin + 2, val_sel)
                    RELOCS.append(lin + 2)
                    if tipo == 0:
                        PUNT_FAR.append((lin, val_sel, val_off))
                elif st == 2:    # selector
                    _pon(lin, cte if cte is not None else val_sel)
                    RELOCS.append(lin)
                elif st == 5:    # desplazamiento (de una importación: la constante)
                    _pon(lin, val_off)
                elif st == 0:    # byte bajo
                    M[lin] = val_off & 0xFF
                    DIFS.append(lin)
                else:
                    raise SystemExit("reubicación con origen %d (segmento %d): sin hacer" % (st, i + 1))
                so = sig
    RELSET = set(RELOCS)
    CS0, SS0 = SEL0 + 16 * (CS0 - 1), SEL0 + 16 * (SS0 - 1)
    CARGA = 0
    _minal = 0
    print("NE: %d segmentos (%d de código), %d importaciones %s, %d reubicaciones; imagen 0x%x-0x%x"
          % (NSEG, sum(1 for sg in SEGS if not sg[2] & 1), len(IMPORTS), IMPORTS, len(DIFS), BASE, FIN))

    def SEGB(seg):
        return SELBASE.get(seg, -0x40000000)   # un selector que no es del programa: fuera de la imagen


def u16(lin):
    return struct.unpack_from("<H", M, lin)[0]


# ---------------------------------------------------------------- registros y operandos
R32 = {X86_REG_EAX: "eax", X86_REG_ECX: "ecx", X86_REG_EDX: "edx", X86_REG_EBX: "ebx",
       X86_REG_ESP: "esp", X86_REG_EBP: "ebp", X86_REG_ESI: "esi", X86_REG_EDI: "edi"}
R16 = {X86_REG_AX: "eax", X86_REG_CX: "ecx", X86_REG_DX: "edx", X86_REG_BX: "ebx",
       X86_REG_SP: "esp", X86_REG_BP: "ebp", X86_REG_SI: "esi", X86_REG_DI: "edi"}
R8 = {X86_REG_AL: ("eax", 0), X86_REG_CL: ("ecx", 0), X86_REG_DL: ("edx", 0), X86_REG_BL: ("ebx", 0),
      X86_REG_AH: ("eax", 1), X86_REG_CH: ("ecx", 1), X86_REG_DH: ("edx", 1), X86_REG_BH: ("ebx", 1)}
SREG = {X86_REG_ES: 0, X86_REG_CS: 1, X86_REG_SS: 2, X86_REG_DS: 3, X86_REG_FS: 4, X86_REG_GS: 5}
SEGPFX = {0x26: 0, 0x2E: 1, 0x36: 2, 0x3E: 3, 0x64: 4, 0x65: 5}
CC = {"e": "ZF", "z": "ZF", "ne": "!ZF", "nz": "!ZF",
      "b": "CF", "c": "CF", "nae": "CF", "ae": "!CF", "nb": "!CF", "nc": "!CF",
      "be": "(CF||ZF)", "na": "(CF||ZF)", "a": "(!CF&&!ZF)", "nbe": "(!CF&&!ZF)",
      "s": "SF", "ns": "!SF", "o": "OF", "no": "!OF", "p": "PF", "pe": "PF", "np": "!PF", "po": "!PF",
      "l": "(SF!=OF)", "nge": "(SF!=OF)", "ge": "(SF==OF)", "nl": "(SF==OF)",
      "le": "(ZF||SF!=OF)", "ng": "(ZF||SF!=OF)", "g": "(!ZF&&SF==OF)", "nle": "(!ZF&&SF==OF)"}


class Unsupported(Exception):
    pass


def mask(n):
    return (1 << n) - 1


class Ctx:
    """Una instrucción dentro de su función: cs y dirección."""

    def __init__(self, cs, ins):
        self.cs, self.ins = cs, ins
        self.csbase = SEGB(cs)
        self.lin = self.csbase + ins.address
        self.next = (ins.address + ins.size) & 0xFFFF

    def sbase(self, i):
        return "0x%xu" % self.csbase if i == 1 else "sbase[%d]" % i

    def sval(self, i):
        return "0x%xu" % self.cs if i == 1 else "sreg[%d]" % i

    # registros
    def rget(self, reg):
        if reg in R32:
            return R32[reg]
        if reg in R16:
            return "G16(%s)" % R16[reg]
        if reg in R8:
            r, h = R8[reg]
            return ("G8H(%s)" if h else "G8L(%s)") % r
        if reg in SREG:
            return self.sval(SREG[reg])
        raise Unsupported("registro %s" % self.ins.reg_name(reg))

    def rset(self, reg, e):
        if reg in R32:
            return "%s = %s;" % (R32[reg], e)
        if reg in R16:
            return "S16(%s, %s);" % (R16[reg], e)
        if reg in R8:
            r, h = R8[reg]
            return ("S8H(%s, %s);" if h else "S8L(%s, %s);") % (r, e)
        if reg in SREG:
            if SREG[reg] == 1:
                raise Unsupported("escritura en cs")
            return "SEGLOAD(%d, %s);" % (SREG[reg], e)
        raise Unsupported("registro %s" % self.ins.reg_name(reg))

    # memoria
    def off(self, op):
        m, parts = op.mem, []
        for r, sc in ((m.base, 1), (m.index, m.scale)):
            if not r:
                continue
            if r in R16:
                e = R16[r]
            elif r in R32:
                e = R32[r]
            else:
                raise Unsupported("base %s" % self.ins.reg_name(r))
            parts.append(e if sc == 1 else "%s*%d" % (e, sc))
        if m.disp or not parts:
            parts.append("0x%xu" % (m.disp & 0xFFFFFFFF))
        e = " + ".join(parts)
        return "((%s) & 0xFFFFu)" % e if self.ins.addr_size == 2 else "(%s)" % e

    def seg_of(self, op):
        m = op.mem
        if m.segment in SREG:
            return SREG[m.segment]
        return 2 if m.base in (X86_REG_BP, X86_REG_EBP, X86_REG_ESP, X86_REG_SP) else 3

    def addr(self, op):
        return "(%s + %s)" % (self.sbase(self.seg_of(op)), self.off(op))

    def rop(self, op, n=None):
        """Expresión con el valor del operando, en n bits (por defecto, su tamaño)."""
        n = n or op.size * 8
        if op.type == X86_OP_REG:
            return self.rget(op.reg)
        if op.type == X86_OP_IMM:
            return "0x%xu" % (op.imm & mask(n))
        if op.type == X86_OP_MEM:
            return "rd%d%s" % (n, self.addr(op))
        raise Unsupported("operando")

    def wop(self, op, e):
        if op.type == X86_OP_REG:
            return self.rset(op.reg, e)
        if op.type == X86_OP_MEM:
            return "wr%d(%s, %s);" % (op.size * 8, self.addr(op), e)
        raise Unsupported("destino")


def cond(mn, pre):
    c = mn[len(pre):]
    if c not in CC:
        raise Unsupported(mn)
    return CC[c]


BIN = {"add": "x_add(%s, %s, 0, %d)", "adc": "x_add(%s, %s, CF, %d)", "sub": "x_sub(%s, %s, 0, %d)",
       "sbb": "x_sub(%s, %s, CF, %d)", "and": "x_log(%s & %s, %d)", "or": "x_log(%s | %s, %d)",
       "xor": "x_log(%s ^ %s, %d)"}
SHIFT = {"shl": "x_shl", "sal": "x_shl", "shr": "x_shr", "sar": "x_sar", "rol": "x_rol", "ror": "x_ror",
         "rcl": "x_rcl", "rcr": "x_rcr"}
STR = {"movs": 2, "stos": 1, "lods": 1, "cmps": 2, "scas": 1, "ins": 1, "outs": 1}


def lift(c: Ctx, fn):
    """C de una instrucción (lista de sentencias). Los saltos y llamadas los resuelve `fn` (la función)."""
    ins = c.ins
    mn = ins.mnemonic
    ops = ins.operands
    rep = 0
    if mn.startswith(("rep ", "repe ", "repz ")):
        rep, mn = 1, mn.split(" ", 1)[1]
    elif mn.startswith(("repne ", "repnz ")):
        rep, mn = 2, mn.split(" ", 1)[1]
    elif mn.startswith("lock "):
        mn = mn.split(" ", 1)[1]
    n = ops[0].size * 8 if ops else 16

    # cadenas
    for s in STR:
        if mn in (s + "b", s + "w", s + "d"):
            sz = {"b": 1, "w": 2, "d": 4}[mn[-1]]
            if mn == "movsd" and ops and ops[0].type != X86_OP_MEM:
                break
            if ins.addr_size != 2:
                raise Unsupported("cadena con direcciones de 32 bits")
            seg = SEGPFX.get(ins.prefix[1], 3)
            if s in ("movs", "lods", "cmps", "outs"):
                pre = "sreg[1] = 0x%xu; sbase[1] = 0x%xu; " % (c.cs, c.csbase) if seg == 1 else ""   # (cs es fijo en cada función)
                return ["%ss_%s(%d, %d, %d);" % (pre, s, sz, rep, seg)]
            return ["s_%s(%d, %d);" % (s, sz, rep)]
    if mn in BIN:
        a, b = c.rop(ops[0]), c.rop(ops[1], n)
        return [c.wop(ops[0], BIN[mn] % (a, b, n))]
    if mn == "cmp":
        return ["x_sub(%s, %s, 0, %d);" % (c.rop(ops[0]), c.rop(ops[1], n), n)]
    if mn == "test":
        return ["x_log(%s & %s, %d);" % (c.rop(ops[0]), c.rop(ops[1], n), n)]
    if mn == "mov":
        return [c.wop(ops[0], c.rop(ops[1], n))]
    if mn in ("movzx", "movsx"):
        m = ops[1].size * 8
        v = c.rop(ops[1])
        if mn == "movsx":
            v = "(SX%d(%s) & 0x%xu)" % (m, v, mask(n))
        return [c.wop(ops[0], v)]
    if mn == "lea":
        return [c.wop(ops[0], c.off(ops[1]) if n == 16 else "(%s)" % c.off(ops[1]))]
    if mn == "xchg":
        return ["{ u32 _x = %s; %s %s }" % (c.rop(ops[0]), c.wop(ops[0], c.rop(ops[1])), c.wop(ops[1], "_x"))]
    if mn in ("inc", "dec", "neg"):
        return [c.wop(ops[0], "x_%s(%s, %d)" % (mn, c.rop(ops[0]), n))]
    if mn == "not":
        return [c.wop(ops[0], "(~%s) & 0x%xu" % (c.rop(ops[0]), mask(n)))]
    if mn in SHIFT:
        cnt = c.rop(ops[1], 8) if len(ops) > 1 else "1"
        return [c.wop(ops[0], "%s(%s, %s, %d)" % (SHIFT[mn], c.rop(ops[0]), cnt, n))]
    if mn in ("shld", "shrd"):
        return [c.wop(ops[0], "x_%s(%s, %s, %s, %d)" % (mn, c.rop(ops[0]), c.rop(ops[1]), c.rop(ops[2], 8), n))]
    if mn in ("mul", "div", "idiv") or (mn == "imul" and len(ops) == 1):
        if mn in ("div", "idiv"):
            return ["x_%s%d(%s, 0x%xu);" % (mn, n, c.rop(ops[0]), c.lin)]
        return ["x_%s%d(%s);" % (mn, n, c.rop(ops[0]))]
    if mn == "imul":
        a, b = (c.rop(ops[0]), c.rop(ops[1], n)) if len(ops) == 2 else (c.rop(ops[1]), c.rop(ops[2], n))
        return [c.wop(ops[0], "x_imul2(%s, %s, %d)" % (a, b, n))]
    if mn == "push":
        op = ops[0]
        sz = 16 if (op.type == X86_OP_REG and op.reg in SREG) else op.size * 8
        if op.type == X86_OP_IMM:
            sz = 32 if ins.opcode[0] in (0x68, 0x6A) and (0x66 in ins.prefix) else 16
        return ["push%d(%s);" % (sz, c.rop(op, sz))]
    if mn == "pop":
        op = ops[0]
        sz = 16 if (op.type == X86_OP_REG and op.reg in SREG) else op.size * 8
        return ["{ u32 _p = pop%d(); %s }" % (sz, c.wop(op, "_p"))]
    if mn in ("pusha", "pushaw"):
        return ["{ u32 _s = G16(esp); push16(eax); push16(ecx); push16(edx); push16(ebx); push16(_s); push16(ebp); push16(esi); push16(edi); }"]
    if mn in ("popa", "popaw"):
        return ["{ S16(edi, pop16()); S16(esi, pop16()); S16(ebp, pop16()); pop16(); S16(ebx, pop16()); S16(edx, pop16()); S16(ecx, pop16()); S16(eax, pop16()); }"]
    if mn in ("pushal", "pushad"):
        return ["{ u32 _s = esp; push32(eax); push32(ecx); push32(edx); push32(ebx); push32(_s); push32(ebp); push32(esi); push32(edi); }"]
    if mn in ("popal", "popad"):
        return ["{ edi = pop32(); esi = pop32(); ebp = pop32(); pop32(); ebx = pop32(); edx = pop32(); ecx = pop32(); eax = pop32(); }"]
    if mn == "pushf":
        return ["push16(flags16());"]
    if mn == "popf":
        return ["setflags16(pop16());"]
    if mn == "pushfd":
        return ["push32(flags16());"]
    if mn == "popfd":
        return ["setflags16(pop32());"]
    if ins.opcode[0] in (0x98, 0x99) and ins.opcode[1] == 0:   # (capstone, en 16 bits, llama cwde/cdq a cbw/cwd)
        o32 = 0x66 in ins.prefix
        mn = {(0x98, False): "cbw", (0x98, True): "cwde", (0x99, False): "cwd", (0x99, True): "cdq"}[(ins.opcode[0], o32)]
    if mn == "cbw":
        return ["S16(eax, SX8(eax));"]
    if mn == "cwd":
        return ["S16(edx, (eax & 0x8000u) ? 0xFFFFu : 0u);"]
    if mn == "cwde":
        return ["eax = SX16(eax);"]
    if mn == "cdq":
        return ["edx = (eax & 0x80000000u) ? 0xFFFFFFFFu : 0u;"]
    if mn in ("xlatb", "xlat"):
        seg = SEGPFX.get(ins.prefix[1], 3)
        return ["S8L(eax, rd8(%s + ((ebx + G8L(eax)) & 0xFFFFu)));" % c.sbase(seg)]
    if mn == "lahf":
        return ["S8H(eax, flags16());"]
    if mn == "sahf":
        return ["{ u32 _f = G8H(eax); CF = _f & 1; PF = (_f >> 2) & 1; AF16 = (_f >> 4) & 1; ZF = (_f >> 6) & 1; SF = (_f >> 7) & 1; }"]
    if mn in ("les", "lds", "lfs", "lgs", "lss"):
        i = {"les": 0, "lds": 3, "lfs": 4, "lgs": 5, "lss": 2}[mn]
        return ["{ u32 _a = %s; u32 _v = rd%d(_a); u32 _s = rd16(_a + %d); %s SEGLOAD(%d, _s); }"
                % (c.addr(ops[1]), n, n // 8, c.wop(ops[0], "_v"), i)]
    if mn in ("clc", "stc", "cld", "std"):
        return ["%s = %d;" % ("CF" if mn[2] == "c" else "DF", mn[0] == "s")]
    if mn == "cmc":
        return ["CF = !CF;"]
    if mn == "cli":
        return ["g_if = 0;"]
    if mn == "sti":
        return ["g_if = 1; DOS_POLL();"]
    if mn in ("nop", "wait", "fwait", "bound"):
        return [";"]
    if mn == "hlt":
        return ["DOS_POLL();"]
    if mn.startswith("set") and mn[3:] in CC:
        return [c.wop(ops[0], "(%s) ? 1u : 0u" % CC[mn[3:]])]
    if mn == "enter":
        if ops[1].imm & 0x1F:
            raise Unsupported("enter con nivel")
        return ["push16(ebp); S16(ebp, esp); S16(esp, esp - 0x%xu);" % (ops[0].imm & 0xFFFF)]
    if mn == "leave":
        return ["S16(esp, ebp); S16(ebp, pop16());"]
    if mn == "in":
        return [c.wop(ops[0], "port_in(%s, %d)" % (c.rop(ops[1], 16), n // 8))]
    if mn == "out":
        m = ops[1].size
        return ["port_out(%s, %s, %d);" % (c.rop(ops[0], 16), c.rop(ops[1]), m)]
    if mn in ("daa", "das", "aaa", "aas"):
        return ["x_%s();" % mn]
    if mn in ("aam", "aad"):
        return ["x_%s(0x%xu);" % (mn, ops[0].imm & 0xFF if ops else 10)]
    if mn in ("bt", "bts", "btr", "btc"):
        a, b = c.rop(ops[0]), c.rop(ops[1], n)
        if ops[0].type == X86_OP_MEM and ops[1].type != X86_OP_IMM:
            raise Unsupported("bt con memoria y registro")
        r = ["CF = (%s >> (%s & %d)) & 1u;" % (a, b, n - 1)]
        if mn != "bt":
            opx = {"bts": "|", "btr": "& ~", "btc": "^"}[mn]
            r = ["{ u32 _b = 1u << (%s & %d); u32 _v = %s; CF = (_v & _b) != 0; %s }" % (b, n - 1, a, c.wop(ops[0], "_v %s_b" % opx))]
        return r
    if mn == "int":
        return ["dos16_int(0x%xu, 0x%xu);" % (ops[0].imm & 0xFF, c.csbase + c.next)]
    if mn == "int3":
        return ["dos16_int(3, 0x%xu);" % (c.csbase + c.next)]
    if mn == "into":
        return ["if (OF) dos16_int(4, 0x%xu);" % (c.csbase + c.next)]
    if mn == "iret":
        return ["{ pop16(); pop16(); setflags16(pop16()); return; }"]
    if mn in ("ret", "retf"):
        k = ops[0].imm & 0xFFFF if ops else 0
        s = "pop16(); " + ("pop16(); " if mn == "retf" else "")
        if k:
            s += "S16(esp, esp + 0x%xu); " % k
        return ["{ %sreturn; }" % s]
    if mn.startswith("j") and mn not in ("jmp", "jcxz", "jecxz") and ops and ops[0].type == X86_OP_IMM:
        return ["if (%s) %s" % (cond(mn, "j"), fn.goto(c, ops[0].imm & 0xFFFF))]
    if mn == "jcxz":
        return ["if (!G16(ecx)) %s" % fn.goto(c, ops[0].imm & 0xFFFF)]
    if mn == "jecxz":
        return ["if (!ecx) %s" % fn.goto(c, ops[0].imm & 0xFFFF)]
    if mn in ("loop", "loope", "loopne"):
        x = {"loop": "", "loope": " && ZF", "loopne": " && !ZF"}[mn]
        return ["S16(ecx, ecx - 1); if (G16(ecx)%s) %s" % (x, fn.goto(c, ops[0].imm & 0xFFFF))]
    if mn == "jmp":
        if ops[0].type == X86_OP_IMM:
            return [fn.goto(c, ops[0].imm & 0xFFFF)]
        return fn.ijmp(c, ops[0])
    if mn == "ljmp":
        if ins.opcode[0] == 0xEA:
            off, seg = struct.unpack_from("<HH", ins.bytes, len(ins.bytes) - 4)
            return ["%s return;" % far_call(seg, off)]
        return ["{ u32 _a = %s; u32 _t = SEGBASE16(rd16(_a + 2)) + rd16(_a); cur_fn = 0x%xu; if (!icall_try(_t)) g_retj = _t; return; }" % (c.addr(ops[0]), c.lin)]
    if mn == "call":
        ret = "0x%xu" % c.next
        if ops[0].type == X86_OP_IMM:
            t = ops[0].imm & 0xFFFF
            if t == c.next:   # call $+3: deja su dirección en la pila y sigue (pop reg)
                return ["push16(%s);" % ret]
            if c.csbase + t not in FUNCS:
                raise Unsupported("llamada a algo que no es una función")
            return ["push16(%s); %s(); RETJ(0x%xu);" % (ret, fname(c.csbase + t), c.csbase + c.next)]
        return ["{ u32 _t = %s; push16(%s); cur_fn = 0x%xu; icall(0x%xu + _t); } RETJ(0x%xu);" % (c.rop(ops[0], 16), ret, c.lin, c.csbase, c.csbase + c.next)]
    if mn == "lcall":
        ret = "0x%xu" % c.next
        if ins.opcode[0] == 0x9A:
            off, seg = struct.unpack_from("<HH", ins.bytes, len(ins.bytes) - 4)
            return ["push16(0x%xu); push16(%s); %s RETJ(0x%xu);" % (c.cs, ret, far_call(seg, off), c.csbase + c.next)]
        return ["{ u32 _a = %s; u32 _t = SEGBASE16(rd16(_a + 2)) + rd16(_a); push16(0x%xu); push16(%s); cur_fn = 0x%xu; icall(_t); } RETJ(0x%xu);"
                % (c.addr(ops[0]), c.cs, ret, c.lin, c.csbase + c.next)]
    raise Unsupported(mn)


def fname(lin):
    return "f_%x" % lin


def far_call(seg, off):
    """La llamada (sin apilar la vuelta) a seg:off: una función traducida o, en un NE, una importación."""
    if NE and seg == SEL_IMP:
        return "ne16_import(%d);" % (off // 4)
    if NE and SEGB(seg) + off not in FUNCS:
        raise Unsupported("llamada lejana a algo que no es una función")
    return "%s();" % fname(SEGB(seg) + off)


# ---------------------------------------------------------------- funciones
MD = Cs(CS_ARCH_X86, CS_MODE_16)
MD.detail = True
FUNCS = {}      # lineal → cs
PEND = []
NOSUP = {}


def add_func(cs, ip):
    lin = SEGB(cs) + ip
    if lin < BASE or lin >= FIN or (NE and (cs not in SELLEN or ip >= SELLEN[cs] or cs == SEL_IMP)):
        return False
    if lin not in FUNCS:
        FUNCS[lin] = cs
        PEND.append(lin)
    return True


def decode(cs, ip):
    lin = SEGB(cs) + ip
    if lin < BASE or lin >= FIN:
        return None
    for ins in MD.disasm(bytes(M[lin:lin + 16]), ip, 1):
        return ins
    return None


ENDS = ("ret", "retf", "iret", "jmp", "ljmp")


class Func:
    def __init__(self, lin):
        self.lin, self.cs = lin, FUNCS[lin]
        self.ip0 = lin - SEGB(self.cs)
        self.ins = {}
        self.labels = set()
        self.tablas = {}     # ip del jmp → destinos
        self.colas = set()   # destinos de salto que son otra función
        self.explora()

    def tabla(self, ins, ult_cmp, busca=None):
        """Destinos de `jmp word ptr cs:[reg+disp]` (switch de Borland): palabras desde cs:disp."""
        op = ins.operands[0]
        if op.type != X86_OP_MEM or op.size != 2:
            return None
        m = op.mem
        if m.segment != X86_REG_CS or not (m.base or m.index) or (m.base and m.index):
            return None
        t = m.disp & 0xFFFF
        if busca:   # switch disperso: N valores en cs:TAB y sus N destinos detrás (mov cx,N / mov bx,TAB / … / jmp cs:[bx+2N])
            ncx, tab = busca
            if ncx and tab is not None and t in (2 * ncx, 4 * ncx):
                dst = [u16(SEGB(self.cs) + tab + t + 2 * i) for i in range(ncx)]
                return dst if all(decode(self.cs, v) for v in dst) else None
        if t < ins.address:
            return None
        # sin el cmp a la vista (se entra por otro camino): la tabla acaba donde empieza el primer destino que la sigue
        lim = (ult_cmp + 1) if ult_cmp is not None else 512
        dst, lo = [], None
        for i in range(lim):
            a = SEGB(self.cs) + t + 2 * i
            if a + 2 > FIN:
                break
            if ult_cmp is None and lo is not None and t + 2 * i >= lo > t:
                break
            v = u16(a)
            if not decode(self.cs, v) or (ult_cmp is None and abs(v - ins.address) > 0x1800):
                break
            dst.append(v)
            if v > t and (lo is None or v < lo):
                lo = v
        return dst or None

    def disperso(self, ip):
        """(N, TAB) del bucle de búsqueda que precede a un `jmp cs:[bx+2N]`: se miran las instrucciones anteriores."""
        ncx = tab = None
        for a in sorted(k for k in self.ins if ip - 40 <= k < ip and self.ins[k] is not None):
            i = self.ins[a]
            o = i.operands
            if i.mnemonic == "mov" and len(o) == 2 and o[1].type == X86_OP_IMM and o[0].type == X86_OP_REG:
                if o[0].reg == X86_REG_CX:
                    ncx = o[1].imm & 0xFFFF
                elif o[0].reg == X86_REG_BX:
                    tab = o[1].imm & 0xFFFF
        return (ncx, tab)

    def explora(self):
        work = [self.ip0]
        while work:
            ip = work.pop()
            ult_cmp = None
            mcx = mbx = None
            while ip not in self.ins:
                ins = decode(self.cs, ip)
                if ins is None:
                    self.ins[ip] = None
                    break
                self.ins[ip] = ins
                mn = ins.mnemonic
                ops = ins.operands
                nxt = (ip + ins.size) & 0xFFFF
                if mn == "cmp" and len(ops) == 2 and ops[1].type == X86_OP_IMM and ops[0].type == X86_OP_REG:
                    ult_cmp = ops[1].imm & 0xFFFF
                if mn == "mov" and len(ops) == 2 and ops[1].type == X86_OP_IMM and ops[0].type == X86_OP_REG:
                    if ops[0].reg == X86_REG_CX:
                        mcx = ops[1].imm & 0xFFFF
                    elif ops[0].reg == X86_REG_BX:
                        mbx = ops[1].imm & 0xFFFF
                if mn == "call" and ops[0].type == X86_OP_IMM:
                    if (ops[0].imm & 0xFFFF) != nxt:
                        add_func(self.cs, ops[0].imm & 0xFFFF)
                    else:
                        # call $+3; jmp X: una subrutina «a mano» (X acaba en pop cx; add cx,3; jmp cx): vuelve tras el jmp
                        sig = decode(self.cs, nxt)
                        if sig is not None and sig.mnemonic == "jmp":
                            self.labels.add((nxt + sig.size) & 0xFFFF)
                            work.append((nxt + sig.size) & 0xFFFF)
                elif mn in ("lcall", "ljmp") and ins.opcode[0] in (0x9A, 0xEA):
                    off, seg = struct.unpack_from("<HH", ins.bytes, len(ins.bytes) - 4)
                    if SEGB(self.cs) + ip + ins.size - 2 in RELSET:   # el segmento lleva reubicación: es código de verdad
                        add_func(seg, off)
                    else:
                        self.ins[ip] = None
                        break
                elif mn == "jmp" and ops[0].type == X86_OP_IMM:
                    t = ops[0].imm & 0xFFFF
                    if SEGB(self.cs) + t in FUNCS and t != self.ip0:
                        self.colas.add(t)
                    else:
                        self.labels.add(t)
                        work.append(t)
                elif mn == "jmp":
                    dst = self.tabla(ins, ult_cmp, self.disperso(ip))
                    if dst:
                        self.tablas[ip] = dst
                        for t in dst:
                            self.labels.add(t)
                            work.append(t)
                elif (mn.startswith("j") or mn.startswith("loop")) and ops and ops[0].type == X86_OP_IMM:
                    t = ops[0].imm & 0xFFFF
                    self.labels.add(t)
                    work.append(t)
                if mn in ENDS:
                    break
                ip = nxt

    def goto(self, c, t):
        if t in self.colas and SEGB(self.cs) + t not in FUNCS:
            raise Unsupported("salto a algo que no es una función")
        if t in self.colas:
            return "{ %s(); return; }" % fname(SEGB(self.cs) + t)
        if t <= c.ins.address:
            return "{ DOS_POLL(); goto L_%x; }" % t
        return "goto L_%x;" % t

    def ijmp(self, c, op):
        dst = self.tablas.get(c.ins.address)
        casos = sorted(set(dst)) if dst else sorted(self.labels)
        if len(casos) > 600:
            casos = []
        s = "{ u32 _t = %s; DOS_POLL(); switch (_t) { " % c.rop(op, 16)
        s += "".join("case 0x%xu: goto L_%x; " % (t, t) for t in casos if self.ins.get(t))
        s += "default: cur_fn = 0x%xu; if (!icall_try(0x%xu + _t)) g_retj = 0x%xu + _t; return; } }" % (c.lin, c.csbase, c.csbase)
        return [s]

    def emite(self):
        out = ["void %s(void) {" % fname(self.lin), "cur_fn = 0x%xu; if (g_tr16) tr16(0x%xu, 0x%xu);" % (self.lin, self.cs, self.ip0)]
        ips = sorted(self.ins)
        if ips and ips[0] != self.ip0:
            out.append("goto L_%x;" % self.ip0)
            self.labels.add(self.ip0)
        for k, ip in enumerate(ips):
            ins = self.ins[ip]
            if ip in self.labels:
                out.append("L_%x: ;" % ip)
            if ins is None:
                out.append("js_unsup16(0x%xu); return;" % (SEGB(self.cs) + ip))
                continue
            c = Ctx(self.cs, ins)
            try:
                body = lift(c, self)
            except Unsupported as e:
                NOSUP[str(e)] = NOSUP.get(str(e), 0) + 1
                body = ["js_unsup16(0x%xu); return; /* %s %s: %s */" % (c.lin, ins.mnemonic, ins.op_str, e)]
            out.append("/* %04x:%04x %s %s */ %s" % (self.cs, ip, ins.mnemonic, ins.op_str, " ".join(body)))
            if ins.mnemonic not in ENDS:
                nxt = c.next
                if k + 1 >= len(ips) or ips[k + 1] != nxt:
                    if nxt in self.ins:
                        self.labels.add(nxt)   # (ya emitida antes: salto hacia atrás)
                        out.append("goto L_%x;" % nxt)
                    else:
                        out.append("js_unsup16(0x%xu); return;" % (SEGB(self.cs) + nxt))
        out.append("}")
        # etiquetas añadidas tarde (saltos a instrucciones ya emitidas)
        txt = "\n".join(out)
        for ip in self.labels:
            if "L_%x: ;" % ip not in txt and self.ins.get(ip):
                marca = "/* %04x:%04x " % (self.cs, ip)
                txt = txt.replace(marca, "L_%x: ;\n%s" % (ip, marca), 1)
        return txt


def semillas_ne():
    """NE: toda referencia lejana interna lleva reubicación con su destino. Las de las llamadas (9A/EA) son funciones
    seguras; las demás que apuntan a un segmento de código (variables de procedimiento, tablas de métodos) lo son si el
    destino empieza como una función de Borland Pascal."""
    add_func(CS0, IP0)
    n = m = 0
    for (lin, sel, off) in PUNT_FAR:
        if sel not in SELCOD:
            continue
        if M[lin - 1] in (0x9A, 0xEA):
            n += add_func(sel, off)
        else:
            t = SELBASE[sel] + off
            if (M[t] == 0x55 and M[t + 1] == 0x89 and M[t + 2] == 0xE5) or M[t] == 0xC8 or (M[t] == 0x45 and M[t + 1] == 0x55):
                m += add_func(sel, off)
    k = 0
    extra = os.path.join(J.ROOT, "juegos", J.ID, "funciones16.txt")
    if os.path.exists(extra):
        for l in open(extra):
            l = l.split("#")[0].strip()
            if ":" in l:      # «segmento:desplazamiento» (número de segmento del NE, en decimal)
                sg, o = l.split(":")
                k += add_func(SEL0 + 16 * (int(sg) - 1), int(o, 16))
            elif l:           # dirección lineal en ejecución
                lin = int(l, 16)
                for sel in SELCOD:
                    if SELBASE[sel] <= lin < SELBASE[sel] + SELLEN[sel]:
                        k += add_func(sel, lin - SELBASE[sel])
    print("semillas: entrada, %d llamadas lejanas, %d punteros a procedimiento, %d de funciones16.txt" % (n, m, k))


def semillas():
    if NE:
        return semillas_ne()
    add_func(CARGA + CS0, IP0)
    # Ghidra
    tsv = os.path.join(W, "decomp", J.PRINCIPAL, "functions.tsv")
    n = 0
    if os.path.exists(tsv) and not os.environ.get("SIN_GHIDRA"):
        for r in csv.reader(open(tsv, encoding="utf-8", errors="replace"), delimiter="\t"):
            if ":" in r[0]:
                s, o = r[0].split(":")
                n += add_func(int(s, 16), int(o, 16))
    # segmentos de código: los de las llamadas lejanas
    cods = {CARGA + CS0}
    for lin in RELOCS:
        if M[lin - 3] in (0x9A, 0xEA):
            cods.add(u16(lin))
    # punteros lejanos a código en los datos
    m = 0
    for lin in (RELOCS if os.environ.get("CON_PUNTEROS") else []):
        if M[lin - 3] in (0x9A, 0xEA):
            continue
        seg = u16(lin)
        if seg in cods and lin >= BASE + 2:
            off = u16(lin - 2)
            ins = decode(seg, off)
            if ins is not None and ins.mnemonic in ("push", "enter", "mov", "sub", "xor", "cmp", "les", "pusha", "pushf", "cli", "sti", "call", "lcall", "jmp", "test", "or", "and"):
                m += add_func(seg, off)
    # punteros lejanos en los datos (tablas de manejadores: botones, menús…): palabra con reubicación fuera del código,
    # cuyo segmento es de código y cuyo destino empieza como una función (push bp / enter)
    fin_cod = max(cods) * 16 + 0x10000
    from collections import Counter
    otros = Counter(u16(l) for l in RELOCS if u16(l) not in cods)
    dgroup = otros.most_common(1)[0][0] * 16 if otros else 0   # el segmento de datos (DGROUP): el más nombrado
    q = 0
    for lin in RELOCS:
        if dgroup and lin >= dgroup and lin >= BASE + 2:
            seg, off = u16(lin), u16(lin - 2)
            t = seg * 16 + off
            if seg in cods and BASE <= t < FIN and (M[t] == 0xC8 or (M[t] == 0x55 and M[t + 1] == 0x8B and M[t + 2] == 0xEC)
                                                    or (M[t] == 0xB8 and t + 1 in RELSET) or M[t] in (0x1E, 0x06, 0x56, 0x57, 0x53, 0x60)):
                q += add_func(seg, off)
    print("punteros lejanos a funciones en los datos: %d (datos desde 0x%x)" % (q, dgroup))
    # las que solo se ven en ejecución
    extra = os.path.join(J.ROOT, "juegos", J.ID, "funciones16.txt")
    k = 0
    if os.path.exists(extra):
        for l in open(extra):
            l = l.split("#")[0].strip()
            if ":" in l:
                s, o = l.split(":")
                k += add_func(CARGA + int(s, 16), int(o, 16))
            elif l:   # dirección lineal en ejecución (la que da el registro)
                lin = int(l, 16)
                seg = max((sg for sg in cods if sg * 16 <= lin), default=None)
                if seg is not None and lin - seg * 16 < 0x10000:
                    k += add_func(seg, lin - seg * 16)
    print("semillas: entrada, %d de Ghidra, %d punteros lejanos en los datos, %d de funciones16.txt; %d segmentos de código"
          % (n, m, k, len(cods)))


def ne_tablas():
    """Para la plataforma (dos.cpp, modo protegido de 16 bits): los selectores del programa y sus importaciones."""
    if not NE:
        return ""
    sels = []
    for i, sg in enumerate(SEGS):
        sels.append((SEL0 + 16 * i, sg[4], sg[3] - 1))
        sels.append((SEL0 + 16 * i + 8, sg[4], sg[3] - 1))
    for sel, base in sorted(set(SEL_FIJOS.values())):
        sels.append((sel, base, 0xFFFF))
    return ("const u32 NE16_SELS[] = {%s};\nconst u32 NE16_NSELS = %d;\n" % (",".join("0x%xu,0x%xu,0x%xu" % t for t in sels), len(sels))
            + "const struct { const char *mod; u32 ord; } NE16_IMPORTS[] = {%s};\n" % ",".join('{"%s",%d}' % k for k in IMPORTS)
            + "void ne16_import_n(const char *mod, u32 ord);\nvoid ne16_import(u32 k){ ne16_import_n(NE16_IMPORTS[k].mod, NE16_IMPORTS[k].ord); }\n")


ENTRADA = (SEGB(CS0) + IP0) if NE else (CARGA + CS0) * 16 + IP0
HOSTFN = ((FIN + 0xFFFF) & ~0xFFFF) + 0x80000 if NE else 0x580000


def main():
    os.makedirs(GEN, exist_ok=True)
    for f in os.listdir(GEN):
        if f.startswith("chunk_"):
            os.remove(os.path.join(GEN, f))
    semillas()
    hechas = {}
    while PEND:
        lin = PEND.pop()
        hechas[lin] = Func(lin)
    # dos pasadas: las colas dependen de qué funciones se conocen al explorar; se repite con todas conocidas
    for lin in list(hechas):
        hechas[lin] = Func(lin)
    while PEND:
        lin = PEND.pop()
        hechas[lin] = Func(lin)
    # punteros a función que el código carga a mano: `mov reg, SEG` / `push SEG` (con reubicación) o `mov dx, cs` /
    # `push cs` junto a un inmediato de 16 bits cuyo destino empieza como una función (o un manejador de interrupción)
    INICIO = (0x55, 0xC8, 0x1E, 0x50, 0x60, 0x9C, 0xFA, 0x06, 0x53, 0x56, 0x57, 0x52, 0x51)
    if NE:   # la biblioteca de Borland Pascal: mov bx,sp / sti / cld / xor ax,ax / inc bp (marco de llamada lejana)
        INICIO += (0x8B, 0xFB, 0xFC, 0x33, 0x31, 0x45, 0xB8)
    npunt = 0
    while True:
        antes = len(FUNCS)
        for f in list(hechas.values()):
            ips = [ip for ip in sorted(f.ins) if f.ins[ip] is not None]
            for k, ip in enumerate(ips):
                ins = f.ins[ip]
                segs = set()
                for o in range(ins.size - 1):
                    if SEGB(f.cs) + ip + o in RELSET and not (ins.mnemonic in ("lcall", "ljmp") and ins.opcode[0] in (0x9A, 0xEA)):
                        segs.add(struct.unpack_from("<H", ins.bytes, o)[0])
                if ins.mnemonic in ("mov", "push") and ins.operands and ins.operands[-1].type == X86_OP_REG and ins.operands[-1].reg == X86_REG_CS:
                    segs.add(f.cs)
                if not segs:
                    continue
                for v in ips[max(0, k - 2):k + 3]:
                    i2 = f.ins[v]
                    if i2 is ins or i2.mnemonic not in ("mov", "push") or not i2.operands or i2.operands[-1].type != X86_OP_IMM or i2.operands[-1].size != 2:
                        continue
                    if any(SEGB(f.cs) + v + o in RELSET for o in range(i2.size - 1)):
                        continue
                    off = i2.operands[-1].imm & 0xFFFF
                    for sg in segs:
                        lin = SEGB(sg) + off
                        if BASE <= lin < FIN and lin not in FUNCS and M[lin] in INICIO and decode(sg, off) is not None:
                            # dentro de una función ya traducida de ese segmento no (sería un dato cualquiera)
                            if any(g.cs == sg and off in g.ins for g in hechas.values()):
                                continue
                            add_func(sg, off)
                            npunt += 1
        while PEND:
            lin = PEND.pop()
            hechas[lin] = Func(lin)
        if len(FUNCS) == antes:
            break
    print("punteros a función cargados a mano: %d" % npunt)
    orden = sorted(hechas)
    nins = sum(len(f.ins) for f in hechas.values())
    chunks, cur, tam = [], [], 0
    for lin in orden:
        txt = hechas[lin].emite()
        cur.append(txt)
        tam += len(txt)
        if tam > 700_000:
            chunks.append(cur)
            cur, tam = [], 0
    if cur:
        chunks.append(cur)

    def write(name, s):
        with open(os.path.join(GEN, name), "w") as f:
            f.write(s)

    write("funcs.h", '#pragma once\n#include "rt16.h"\n' + "".join("void %s(void);\n" % fname(l) for l in orden))
    for i, ch in enumerate(chunks):
        write("chunk_%04d.c" % i, '#include "rt16.h"\n#include "stubs.h"\n' + "\n".join(ch) + "\n")
    write("stubs.h", '/* Generado por recomp/build16.py. No editar. */\n#pragma once\n#include "funcs.h"\nvoid plat_unimplemented(const char *name, u32 nargs);\n')
    write("stubs_default.c", '#include "funcs.h"\nu32 AF16;\n')
    write("gp.c", '#include "rt.h"\nu32 gp_lookup_sys(const char *dll, u32 namep){ (void)dll; (void)namep; return 0; }\n'
                  'u32 gp_lookup(u32 namep, u32 modbase){ (void)namep; (void)modbase; return 0; }\n')
    write("ftab.c", '#include "funcs.h"\nvoid icall_ret(u32 x);\nvoid dos16_bios(u32 n);\n'
          "typedef struct { u32 a; void (*f)(void); } FENT;\nstatic const FENT FTAB[] = {\n"
          + ",\n".join("{0x%xu,%s}" % (l, fname(l)) for l in orden) + "\n};\n"
          "u32 ftab_count(void){ return (u32)(sizeof(FTAB)/sizeof(FTAB[0])); }\n"
          "void (*HOSTFN[4096])(void);\nu32 g_thunk_base;\n"
          "u32 icall_try(u32 x){\n"
          "  if(x-0xF0000u < 0x400u){ dos16_bios(x-0xF0000u); return 1u; }\n" +
          "  if(x-0x%xu < 0x10000u && !(x&15u)){ void (*h)(void)=HOSTFN[(x-0x%xu)>>4]; if(!h) return 0u; h(); return 1u; }\n" % (HOSTFN, HOSTFN) +
          "  int lo=0, hi=(int)(sizeof(FTAB)/sizeof(FTAB[0]))-1;\n"
          "  while(lo<=hi){ int m=(lo+hi)>>1; if(FTAB[m].a==x){ FTAB[m].f(); return 1u; } if(FTAB[m].a<x) lo=m+1; else hi=m-1; }\n"
          "  return dos16_thunk(x); }\n"
          "void icall(u32 x){ if(!icall_try(x)) js_missing(x); }\n"
          "_Thread_local pcf7_land *g_land;\n_Thread_local u32 g_land_now;\n"
          "void land_to(u32 x){ (void)x; }\nvoid ijmp(u32 x){ icall(x); }\n" + ne_tablas())
    write("modinfo.c", '#include "rt.h"\ntypedef struct { const char *name; u32 base, size, entry, tls_dir; int is_dll, is_static; int deps[16]; } MODINFO;\n'
          'const MODINFO MODS[] = {\n  {"%s", 0x%xu, 0x%xu, 0x%xu, 0x0u, 0, 1, {-1}},\n};\nconst unsigned NMODS = 1;\nconst char TARGET_EXE[] = "%s";\n'
          % (J.PRINCIPAL, BASE, TAM, ENTRADA, J.PRINCIPAL))
    write("juego.c", J.juego_c(J.PRINCIPAL))
    write("layout.h", "/* Generado por recomp/build16.py: mapa de memoria de este programa. */\n#pragma once\n"
          "#define PCF7_TRAMP_BASE 0x%xu\n#define PCF7_HOSTFN_BASE 0x%xu\n#define PCF7_HEAP_LO 0x%xu\n" % (HOSTFN - 0x80000, HOSTFN, HOSTFN + 0x80000) +
          "#define PCF_DOS_PILA 0x%xu\n#define PCF_DOS_ENTRADA 0x%xu\n#define PCF_DOS16_SS 0x%xu\n#define PCF_DOS16_CS 0x%xu\n"
          "#define PCF_DOS16_CARGA 0x%xu\n#define PCF_DOS16_FIN 0x%xu\n#define PCF_DOS16_MINALLOC 0x%xu\n"
          % (SP0, ENTRADA, CARGA + SS0, CARGA + CS0, CARGA, FIN, _minal)
          + ("#define PCF_NE16_SEL_BIOS 0x%xu\n#define PCF_NE16_SEL_DATOS 0x%xu\n" % (SEL_FIJOS[194][0], SEL0 + 16 * (AUTODATA - 1)) if NE else ""))
    # imagen: en desarrollo, mem.bin; para la app, la receta (imagen.c, ver platform/src/imagen.cpp): un módulo, el
    # fichero MZ, con una copia (su módulo de carga al segmento CARGA) y, como diferencias, las palabras relocalizadas
    dif = bytearray()
    if NE:
        copias = []
        for (off, ln, fl, mem, lin) in SEGS:
            if ln:
                copias += [off, lin - BASE, ln]
        for lin in sorted(set(DIFS)):
            t = 2
            dif += struct.pack("<IH", lin - BASE, t) + bytes(M[lin:lin + t])
    else:
        copias = [HDR, 0, TAM]
        for i in range(NREL):
            off, seg = struct.unpack_from("<HH", d, _relo + 4 * i)
            lin = BASE + seg * 16 + off
            dif += struct.pack("<IH", lin - BASE, 2) + bytes(M[lin:lin + 2])
    R = bytearray(FIN)   # comprobación: copia + diferencias = la imagen
    for k in range(0, len(copias), 3):
        R[BASE + copias[k + 1]:BASE + copias[k + 1] + copias[k + 2]] = d[copias[k]:copias[k] + copias[k + 2]]
    o = 0
    while o < len(dif):
        a, t = struct.unpack_from("<IH", dif, o)
        o += 6
        R[BASE + a:BASE + a + t] = dif[o:o + t]
        o += t
    if bytes(R) != bytes(M[:FIN]):
        raise SystemExit("la receta de la imagen (imagen.c) no reproduce mem.bin")
    write("imagen.c", '#include "rt.h"\ntypedef struct { const char *fichero, *sha256; u32 tam, base, size; const u32 *copias; u32 ncopias; const unsigned char *dif; u32 ndif; } ImgModulo;\n'
          "static const u32 copias_0[] = {%s};\nstatic const unsigned char dif_0[] = {%s};\n"
          'const ImgModulo IMAGEN_MODS[] = {{"%s", "%s", %du, 0x%xu, 0x%xu, copias_0, %d, dif_0, %du}};\nconst unsigned IMAGEN_NMODS = 1;\nconst u32 IMAGEN_FIN = 0x%xu;\n'
          'const char IMAGEN_SHA256[] = "%s";\n' % (",".join("0x%xu" % c for c in copias), ",".join(str(b) for b in dif), J.PRINCIPAL, hashlib.sha256(d).hexdigest(), len(d), BASE, TAM,
                                                  len(copias) // 3, len(dif), FIN, hashlib.sha256(bytes(M[:FIN])).hexdigest()))
    with open(os.path.join(GEN, "mem.bin"), "wb") as f:
        f.write(bytes(M[:FIN]))
    print("%s: %d funciones, %d instrucciones, %d ficheros; imagen 0x%x-0x%x, entrada %04x:%04x, pila %04x:%04x"
          % (J.ID, len(orden), nins, len(chunks), BASE, FIN, CARGA + CS0, IP0, CARGA + SS0, SP0))
    if NOSUP:
        print("sin traducir:", ", ".join("%s (%d)" % kv for kv in sorted(NOSUP.items(), key=lambda kv: -kv[1])[:40]))


if __name__ == "__main__":
    main()
