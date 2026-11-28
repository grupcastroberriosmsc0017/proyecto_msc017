#!/usr/bin/env python3
"""validar_xdmf.py — guardia de integridad de colecciones VTK en VK16_POR_CASO.

Regla (aprendida 20-11, crash ParaView ucrtbase!abort 0xc0000409/7): renombrar un
.xdmf exige reescribir sus DataItem FileName; el nombre en disco y el DataItem son
UNA sola verdad. Este script detecta (y opcionalmente repara) referencias rotas.

Uso:
    python3 postproceso/validar_xdmf.py            # solo diagnostica (exit 1 si hay rotos)
    python3 postproceso/validar_xdmf.py --fix     # repara al UNICO .h5 homocarpeta
Corre con stdlib puro (sin h5py). Valida tambien .pvd -> .vtu.
"""
import glob
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = "--fix" in sys.argv
rotos = reparados = sanos = 0

for x in sorted(glob.glob(os.path.join(RAIZ, "casos", "**", "*.xdmf"), recursive=True)):
    d = os.path.dirname(x)
    txt = open(x, encoding="utf-8", errors="ignore").read()
    refs = set(re.findall(r'FileName="([^":]+)', txt))
    faltan = [r for r in refs if not os.path.exists(os.path.join(d, r))]
    if not faltan:
        sanos += 1
        continue
    h5 = glob.glob(os.path.join(d, "*.h5"))
    if FIX and len(h5) == 1 and len(faltan) == 1 and len(refs) == 1:
        real = os.path.basename(h5[0])
        nuevo = txt.replace(faltan[0], real)
        open(x, "w", encoding="utf-8", newline="").write(nuevo)
        reparados += 1
        print(f"REPARADO {os.path.relpath(x, RAIZ)}: {faltan[0]} -> {real}")
    else:
        rotos += 1
        print(f"ROTO     {os.path.relpath(x, RAIZ)}: pide {faltan} (h5 en carpeta: {[os.path.basename(h) for h in h5]})")

for p in sorted(glob.glob(os.path.join(RAIZ, "casos", "**", "*.pvd"), recursive=True)):
    d = os.path.dirname(p)
    txt = open(p, encoding="utf-8", errors="ignore").read()
    refs = set(re.findall(r'file="([^"]+)"', txt))
    faltan = [r for r in refs if not os.path.exists(os.path.join(d, r))]
    if faltan:
        rotos += 1
        print(f"ROTO     {os.path.relpath(p, RAIZ)} (pvd): faltan {len(faltan)}/{len(refs)} ej {faltan[:2]}")
    else:
        sanos += 1

print(f"RESUMEN: sanos={sanos} rotos={rotos} reparados={reparados}")
sys.exit(1 if rotos else 0)
