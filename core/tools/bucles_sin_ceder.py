#!/usr/bin/env python3
"""Bucles que esperan a un temporizador sin llamar a Windows (para «ceder» de juegos/<id>/juego.json).

Uso: python3 tools/bucles_sin_ceder.py <EXE> <carpeta del descompilado de Ghidra: functions.tsv y decomp_*.c>

Los hilos del invitado son cooperativos (platform/src/threads.cpp): un temporizador de timeSetEvent solo corre cuando
el hilo que tiene el testigo lo suelta en una espera (Sleep, WaitFor*, PeekMessage/GetMessage sin mensajes, una sección
crítica ocupada). Un bucle que espera a que el temporizador cambie una variable y no llama a nada de eso no termina
nunca; en Windows sí, porque el temporizador lo interrumpe. Busca los temporizadores cuya rutina empieza por
`mov byte ptr [variable], n`, y los saltos hacia atrás cuyo cuerpo lee esa variable sin llamar (ni directa ni
indirectamente, por llamadas directas) a una de esas esperas. Las llamadas indirectas (DirectX, COM) no cuentan como
espera: en la plataforma no ceden. Lo que sale es la cabecera del bucle (la dirección que va en «ceder»)."""
import collections
import glob
import os
import re
import sys

import capstone
import pefile
from capstone import x86

CEDEN = {b"Sleep", b"SleepEx", b"WaitForSingleObject", b"WaitForMultipleObjects", b"PeekMessageA", b"GetMessageA",
         b"WaitMessage", b"MsgWaitForMultipleObjects", b"EnterCriticalSection"}


def main():
    exe, dec = sys.argv[1], sys.argv[2]
    pe = pefile.PE(exe)
    base = pe.OPTIONAL_HEADER.ImageBase

    def rd(a, n):
        for s in pe.sections:
            lo = base + s.VirtualAddress
            if lo <= a < lo + s.Misc_VirtualSize:
                return s.get_data()[a - lo:a - lo + n]
        return b""

    iat_cede = {i.address for e in pe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name in CEDEN}
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    funcs = []
    for linea in open(os.path.join(dec, "functions.tsv")):
        p = linea.split("\t")
        if p[0] != "entry":
            funcs.append((int(p[0], 16), int(p[1])))
    texto = "".join(open(f, errors="ignore").read() for f in sorted(glob.glob(os.path.join(dec, "decomp_*.c"))))
    rutinas = {int(x, 16) for x in re.findall(r"timeSetEvent\([^;]*?&?(?:LAB|FUN)_([0-9a-f]{8})", texto)}
    banderas = {}
    for r in rutinas:
        ins = next(md.disasm(rd(r, 16), r), None)
        if ins and ins.mnemonic == "mov" and ins.operands[0].type == x86.X86_OP_MEM and not ins.operands[0].mem.base \
                and not ins.operands[0].mem.index:
            banderas[ins.operands[0].mem.disp] = r
    print(f"temporizadores: {len(rutinas)}; con variable: {len(banderas)}")

    def es_espera(op):
        return op.type == x86.X86_OP_MEM and not op.mem.base and not op.mem.index and op.mem.disp in iat_cede

    dis = {a: list(md.disasm(rd(a, n), a)) for a, n in funcs}
    llama = collections.defaultdict(set)
    cede = set()
    for a, lst in dis.items():
        for i in lst:
            if i.mnemonic in ("call", "jmp") and i.operands:
                op = i.operands[0]
                if i.mnemonic == "call" and op.type == x86.X86_OP_IMM:
                    llama[a].add(op.imm)
                elif es_espera(op):
                    cede.add(a)
    cambia = True
    while cambia:
        cambia = False
        for a, cs in llama.items():
            if a not in cede and cs & cede:
                cede.add(a)
                cambia = True
    vistos = set()
    for a, lst in sorted(dis.items()):
        idx = {i.address: k for k, i in enumerate(lst)}
        for k, i in enumerate(lst):
            if not (i.group(capstone.CS_GRP_JUMP) and i.operands and i.operands[0].type == x86.X86_OP_IMM):
                continue
            t = i.operands[0].imm
            if t >= i.address or t not in idx or t in vistos:
                continue
            cuerpo = lst[idx[t]:k + 1]
            leidas = {o.mem.disp for b in cuerpo for o in b.operands
                      if o.type == x86.X86_OP_MEM and not o.mem.base and not o.mem.index and o.mem.disp in banderas}
            espera = any(b.mnemonic == "call" and ((b.operands[0].type == x86.X86_OP_IMM and b.operands[0].imm in cede)
                                                    or es_espera(b.operands[0])) for b in cuerpo)
            if leidas and not espera:
                vistos.add(t)
                print("0x%x  (función 0x%x, bucle hasta 0x%x)  espera a %s" % (
                    t, a, i.address, ", ".join("0x%x (temporizador 0x%x)" % (f, banderas[f]) for f in sorted(leidas))))


main()
