#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""medir_st.py — Re-mide St, c_D,max y c_L,max desde una serie_largo.csv
con las definiciones CONGELADAS del paquete VK16 (motor D.1, notebook 03).

Uso:   python medir_st.py serie_largo.csv [t_min] [t_max]
Salida: T_per, St = D/(U*T_per), c_D_max, c_L_max, n_cruces — todo recalculado.
"""
import sys, csv


def cruces_asc(t_arr, s_arr, t_min=0.0):
    import numpy as np
    m = t_arr >= t_min
    t_arr, s_arr = t_arr[m], s_arr[m]
    sign = np.sign(s_arr)
    idx = np.where((sign[:-1] <= 0) & (sign[1:] > 0))[0]
    out = []
    for i in idx:
        f = -s_arr[i] / (s_arr[i + 1] - s_arr[i]) if s_arr[i + 1] != s_arr[i] else 0.0
        out.append(t_arr[i] + f * (t_arr[i + 1] - t_arr[i]))
    return np.array(out)


def main():
    import numpy as np
    path = sys.argv[1]
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    t = np.array([float(r["t"]) for r in rows])
    cD = np.array([float(r["c_D"]) for r in rows])
    cL = np.array([float(r["c_L"]) for r in rows])
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else float(t.max())
    w = (t >= t0) & (t <= t1)
    cr = cruces_asc(t[w], cL[w], t_min=t[w][0])
    D, U = 0.1, 1.0  # geometria y velocidad del benchmark D.8/DFG 2D-2
    print("ventana: [%.2f, %.2f] s | filas: %d" % (t0, t1, w.sum()))
    print("cruces ascendentes de c_L:", len(cr))
    if len(cr) >= 2:
        Tper = float(np.mean(np.diff(cr)))
        St = D / (U * Tper)
        print("T_per = %.6f s  ->  St = D/(U*T_per) = %.6f" % (Tper, St))
    else:
        print("sin periodicidad: St no definido (necesita >= 2 cruces)")
    print("c_D_max = %.6f | c_L_max = %.6f | c_D media = %.6f" %
          (cD[w].max(), np.abs(cL[w]).max(), cD[w].mean()))
    amp = float(np.abs(cL[w][-20:]).max())
    print("amplitud final |c_L| = %.4f  %s" %
          (amp, "(ringing, NO desprendimiento)" if amp < 2e-2 else "(desprendimiento activo)"))


if __name__ == "__main__":
    main()
