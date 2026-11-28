# -*- coding: utf-8 -*-
"""Figura de convergencia VK16 v2 (entrega MSC017).
Valores EXACTOS de los JSON canonicos (9 decimales, leidos 22-nov-2026):
  espacial (dt=1 ms fijo):  h=0.0150/0.0110/0.0075   (ACE = nivel fino)
  temporal (h=0.0075 fijo): dt=4/2/1 ms
Ajuste f = L + C*D^p (p en [0.2, 3.0]); L = limite D->0 (Richardson).
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"figure.facecolor": "white", "font.size": 9, "axes.linewidth": 0.8})
INK, TEAL, RED, GRAY = "#17314A", "#137C8B", "#BE0000", "#4F6477"

H = np.array([0.0150, 0.0110, 0.0075])
DT = np.array([4e-3, 2e-3, 1e-3])
ST_H = np.array([0.295004251, 0.297592049, 0.299442123])
CD_H = np.array([3.064632403, 3.166198025, 3.187621291])
ST_T = np.array([0.295568240, 0.297981238, 0.299442123])
CD_T = np.array([3.100494081, 3.155197342, 3.187621291])
BANDS = {"St": (0.291, 0.333, 0.3017, "{:,.4f}"),
         "cD": (3.156, 3.311, 3.2238, "{:,.3f}")}

def fit(x, f, pmax=3.0):
    ps = np.linspace(0.2, pmax, 560)
    best = (np.inf, None, None, None)
    for p in ps:
        A = np.vstack([np.ones(3), x ** p]).T
        coef, r, *_ = np.linalg.lstsq(A, f, rcond=None)
        sse = float(np.sum(r ** 2)) if len(r) else float(((A @ coef) - f).__abs__().dot((A @ coef) - f))
        if sse < best[0]:
            best = (sse, p, coef[0], coef[1])
    return best[2], best[3], best[1], best[0]

fig, axes = plt.subplots(2, 2, figsize=(7.6, 5.6))
res = []
for ax, x, f, key, ttl, xl, ticks in [
    (axes[0, 0], H, ST_H, "St", "St · escalera espacial ($\\Delta t$=1 ms fijo)", "h [m]", [0.0075, 0.011, 0.015]),
    (axes[0, 1], DT, ST_T, "St", "St · escalera temporal (h=0,0075 fijo)", "$\\Delta t$ [s]", [1e-3, 2e-3, 4e-3]),
    (axes[1, 0], H, CD_H, "cD", "$c_{D,\\mathrm{max}}$ · escalera espacial", "h [m]", [0.0075, 0.011, 0.015]),
    (axes[1, 1], DT, CD_T, "cD", "$c_{D,\\mathrm{max}}$ · escalera temporal", "$\\Delta t$ [s]", [1e-3, 2e-3, 4e-3])]:
    lo, hi, ref, fmt = BANDS[key]
    ax.axhspan(lo, hi, color=TEAL, alpha=0.09, lw=0)
    ax.axhline(ref, color=TEAL, lw=0.9, ls="--")
    L, C, p, sse = fit(x, f)
    xs = np.linspace(x.min() * 0.55, x.max() * 1.1, 80)
    ax.plot(xs, L + C * xs ** p, color=GRAY, lw=1.0, ls=":")
    ax.plot(x, f, "o", ms=6, color=INK, mec="white", mew=0.8, zorder=5)
    ax.plot([x.min() * 0.60], [L], "*", ms=13, color=RED, zorder=6, mec="white")
    ax.annotate("l\u00edmite " + fmt.format(L).replace(".", ","), (x.min() * 0.60, L),
                textcoords="offset points", xytext=(9, 11), fontsize=7.2, color=RED, zorder=7,
                arrowprops=dict(arrowstyle="-", color=RED, lw=0.5, shrinkA=1, shrinkB=3),
                bbox=dict(fc="white", ec=GRAY, lw=0.4, alpha=0.95, pad=1.4))
    ptxt = ("p = " + f"{p:.2f}".replace(".", ",")) + ("  (cota)" if p >= 2.95 else "")
    ax.text(0.035, 0.06, ptxt, transform=ax.transAxes, fontsize=8, color=INK,
            bbox=dict(fc="white", ec=GRAY, lw=0.6, pad=2.5, alpha=0.95))
    ax.set_title(ttl, fontsize=8.8, loc="left", color=INK)
    ax.set_xlabel(xl, fontsize=8)
    ax.set_xscale("log")
    ax.set_xticks(ticks)
    ax.set_xticklabels([(f"{t:g}").replace(".", ",") for t in ticks], fontsize=7.5)
    ax.ticklabel_format(axis="y", style="plain")
    ax.tick_params(axis="y", labelsize=7.5)
    ax.grid(axis="y", lw=0.4, color="#CCD9E2", zorder=0)
    ax.set_xlim(x.min() * 0.5, x.max() * 1.18)
    res.append((ttl[:30], L, p, sse))

fig.suptitle("Convergencia de la discretización · extrapolación Richardson",
             fontsize=10.5, color=INK, x=0.02, ha="left", y=0.985)
fig.text(0.02, 0.014,
    "Puntos: corridas VK16 (Re=100, T=8+4 s, ventana DFG [8,12] s; nivel fino = ACE). "
    "L\u00ednea punteada: ajuste $f=L+C\\,\\Delta^{p}$; estrella roja: l\u00edmite $\\Delta\\to 0$.\n"
    "Banda azul clara: referencia Sch\u00e4fer\u2013Turek 2D-2 (Tabla 4); discontinua: valor central de referencia.\n"
    "$c_{D,\\mathrm{max}}$ espacial: con 3 niveles el orden queda en la cota del ajuste; "
    "la escalera temporal fina de 4 niveles (Rev D) da p=0,95 y Richardson 3,224.",
    fontsize=6.4, color=GRAY, linespacing=1.55)
fig.tight_layout(rect=(0.005, 0.092, 1, 0.955))
import pathlib
OUTD = pathlib.Path(__file__).resolve().parents[1] / "figuras"
fig.savefig(str(OUTD / "convergencia_richardson.pdf"))
fig.savefig(str(OUTD / "convergencia_richardson.png"), dpi=300)
print("== LIMITES (tabla chat) ==")
for t, L, p, sse in res:
    print(f"{t:32s} L={L:.6f}  p={p:.2f}  sse={sse:.2e}")
