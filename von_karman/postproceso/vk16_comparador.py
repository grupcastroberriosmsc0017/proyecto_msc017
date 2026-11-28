"""vk16_comparador.py — comparador interactivo de series VK16 (1 a 5 series).

Genera una vista HTML autocontenida (sin dependencias web ni kernel) para comparar
series temporales de cualquier subconjunto de casos del paquete:
    - checkboxes de series (min 1, max 5 activas)
    - selector de variable: c_D, c_L, dp  (y "c_D & c_L" en dos paneles)
    - slider de rango temporal [t_min, t_max] sobre la ventana comun mas ancha
    - links a la animacion XDMF/PVD de cada caso (ParaView)

Uso desde un notebook (kernel cfd):
    import sys; sys.path.insert(0, "postproceso")
    from IPython.display import display
    from vk16_comparador import view
    display(view(cases=["REO-newt", "REO-carreau", "REO-cross"]))
o view() sin argumento para el catalogo completo.
"""
import csv
import json
import math
import os
import re
import uuid
from pathlib import Path

MAX_SERIES = 5
MAX_POINTS = 800
VARS = ("c_D", "c_L", "dp")


def _root(start=None):
    directory = Path(start or Path(__file__).resolve()).resolve()
    return next(q for q in (directory, *directory.parents) if (q / "casos").is_dir())


def _downsample(t, y):
    """Stride uniforme conservando global max/min y el primer/ultimo punto."""
    n = len(t)
    if n <= MAX_POINTS:
        return t, y
    step = n / MAX_POINTS
    idx = sorted(set([0, n - 1,
                      int(min(range(n), key=lambda i: -y[i])),
                      int(min(range(n), key=lambda i: y[i]))] +
                     [int(i * step) for i in range(MAX_POINTS)]))
    return [t[i] for i in idx], [y[i] for i in idx]


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def scan(root=None):
    root = Path(root) if root else _root()
    out, seen = [], {}
    for d in sorted((root / "casos").glob("*")):
        if not d.is_dir() or d.name.startswith(".ipynb_checkpoints"):
            continue
        for csvf in sorted(d.glob("datos/serie_*.csv")):
            with open(csvf, newline="", encoding="utf-8") as fh:
                rd = csv.reader(fh)
                head = next(rd)
                rows = [r for r in rd if r]
            cols = {k: [_num(r[head.index(k)]) for r in rows] for k in set(VARS) & set(head) if k != "t"}
            t = [_num(r[head.index("t")]) for r in rows if "t" in head]
            if not cols or not t:
                continue
            anim = None
            cands = sorted(d.glob("animacion/*.xdmf")) + sorted(d.glob("*.pvd"))
            for cand in cands:
                if cand.suffix in (".xdmf", ".pvd") and cand.is_file():
                    anim = str(cand.relative_to(root)).replace(os.sep, "/")
                    break
            tag = csvf.stem.replace("serie_", "")
            name = d.name.split("_", 1)[1] if "_" in d.name else d.name
            key = f"{name}·{tag}"
            if key in seen:
                continue
            seen[key] = 1
            out.append({
                "nombre": key,
                "serie": csvf.name,
                "t": [round(x, 4) for x in t],
                **{k: [round(x, 6) for x in v] for k, v in cols.items()},
                "anim": anim,
            })
    return out


def compact(cases):
    slim = []
    for c in cases:
        t = c["t"]
        entry = {"nombre": c["nombre"], "anim": c["anim"]}
        for k in VARS:
            if k in c:
                ts, ys = _downsample(list(t), list(c[k]))
                ys = [None if (x != x or x in (float("inf"), float("-inf"))) else x for x in ys]
                entry[k] = {"t": ts, "y": ys}
        slim.append(entry)
    return slim


JS = r"""
(function (id, data) {
  const root = document.getElementById(id);
  if (!root || root.dataset.cmpReady) return;
  root.dataset.cmpReady = "true";
  const COL = ["#236a98", "#008170", "#b34a3b", "#77519c", "#a67210"];
  const fmt = (x, d = 4) => Number(x).toLocaleString("es-CL", { maximumFractionDigits: d });
  let sel = [], var_ = "c_D", tmin = 0, tmax = 0, dual = false;
  let gmax = -1e9, gmin = 1e9;
  for (const c of data) for (const v of ["c_D", "c_L", "dp"]) {
    const s = c[v]; if (!s) continue;
    gmax = Math.max(gmax, s.t[s.t.length - 1]);
  }
  tmin = 0; tmax = gmax;
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };
  const wrap = el("div", "cmp-wrap");
  const head = el("div", "cmp-head"); head.append(el("b", null, "Comparador de series · VK16"), el("span", "cmp-sub", "hasta 5 series simultaneas · datos embebidos reducidos; cifras exactas en el CSV del caso"));
  wrap.append(head);
  const lists = el("div", "cmp-lists");
  const right = el("div", "cmp-right");
  // checkboxes de series
  const box = el("div", "cmp-cases"); box.append(el("div", "cmp-lab", "Series (1 a 5)"));
  const checks = [];
  for (const c of data) {
    const l = el("label", "cmp-case"), i = el("input");
    i.type = "checkbox"; i.value = c.nombre;
    i.onchange = () => {
      const on = checks.filter(x => x.checked);
      if (on.length > 5) { i.checked = false; sel = on.slice(0, 5).map(x => x.value); status.textContent = "Maximo 5 series activas"; return; }
      sel = on.map(x => x.value); draw();
    };
    l.append(i, document.createTextNode(c.nombre));
    checks.push(i); box.append(l);
  }
  lists.append(box);
  // controles
  const ctl = el("div", "cmp-ctl");
  const vsel = el("select");
  for (const v of ["c_D", "c_L", "dp", "c_D+c_L"]) { const o = el("option"); o.value = o.textContent = v; vsel.append(o); }
  vsel.onchange = () => { dual = vsel.value === "c_D+c_L"; var_ = dual ? "c_D" : vsel.value; draw(); };
  const tl = el("input"); tl.type = "range"; tl.min = 0; tl.max = Math.round(gmax * 100); tl.value = 0; tl.step = 5;
  const th = el("input"); th.type = "range"; th.min = 0; th.max = Math.round(gmax * 100); th.value = Math.round(gmax * 100); th.step = 5;
  const rng = () => {
    tmin = Math.min(+tl.value, +th.value) / 100; tmax = Math.max(+tl.value, +th.value) / 100;
    rlab.textContent = `ventana: ${fmt(tmin, 2)} – ${fmt(tmax, 2)} s`; draw();
  };
  tl.oninput = th.oninput = rng;
  const rlab = el("span", "cmp-sub", "");
  ctl.append(el("label", "cmp-lab", "variable "), vsel, el("br"), el("label", "cmp-lab", "t inicial "), tl, el("label", "cmp-lab", "t final "), th, el("div"), rlab);
  lists.append(ctl);
  const status = el("div", "cmp-sub", "");
  lists.append(status);
  const svgbox = el("div", "cmp-svg");
  right.append(svgbox);
  const links = el("div", "cmp-links");
  right.append(links);
  wrap.append(el("div", "cmp-cols", "") && (() => { const c = el("div", "cmp-cols"); c.append(lists, right); return c; })());
  root.append(wrap);

  function seriesOf(name, v) { const c = data.find(x => x.nombre === name); return c ? c[v] : null; }
  function panel(svg, x0, y0, w, h, v, hi, lo) {
    const ns = "http://www.w3.org/2000/svg";
    const mk = (tag, at) => { const e = document.createElementNS(ns, tag); for (const k in at) e.setAttribute(k, at[k]); svg.append(e); return e; };
    mk("rect", { x: x0, y: y0, width: w, height: h, fill: "#fbfdfe", stroke: "#d9e5ed" });
    let ymin = 1e9, ymax = -1e9, n = 0, en_ventana = 0;
    for (const s of sel) { const d = seriesOf(s, v); if (!d) continue; n++;
      for (let i = 0; i < d.t.length; i++) { if (d.t[i] < tmin || d.t[i] > tmax) continue; en_ventana++; ymin = Math.min(ymin, d.y[i]); ymax = Math.max(ymax, d.y[i]); } }
    if (!n) return "novar";
    if (!en_ventana) return "nowin";
    if (ymin === ymax) { ymin -= 1; ymax += 1; }
    ymin += (ymin - ymax) * 0.05; ymax += (ymax - ymin) * -0.05;
    const X = t => x0 + (t - tmin) / (tmax - tmin || 1) * w;
    const Y = y => y0 + (ymax - y) / (ymax - ymin) * h;
    for (let g = 0; g <= 4; g++) { const yy = y0 + h * g / 4; mk("line", { x1: x0, x2: x0 + w, y1: yy, y2: yy, stroke: "#e8f0f6" }); mk("text", { x: x0 - 5, y: yy + 3, "text-anchor": "end", class: "cmp-ax" }).textContent = fmt(ymax - (ymax - ymin) * g / 4, 3); }
    for (let g = 0; g <= 5; g++) { const xx = x0 + w * g / 5; mk("text", { x: xx, y: y0 + h + 13, "text-anchor": "middle", class: "cmp-ax" }).textContent = fmt(tmin + (tmax - tmin) * g / 5, 1); }
    sel.forEach((s, k) => {
      const d = seriesOf(s, v); if (!d) return;
      let path = "", pen = false;
      for (let i = 0; i < d.t.length; i++) {
        if (d.t[i] < tmin || d.t[i] > tmax || d.y[i] === null || d.y[i] !== d.y[i]) { pen = false; continue; }
        path += (pen ? "L" : "M") + X(d.t[i]).toFixed(1) + "," + Y(d.y[i]).toFixed(1);
        pen = true;
      }
      if (path) mk("path", { d: path, fill: "none", stroke: COL[k % 5], "stroke-width": 1.6 });
    });
    mk("text", { x: x0 + 6, y: y0 + 14, class: "cmp-title" }).textContent = hi ? v + (lo ? "" : "") : v;
    return null;
  }
  function draw() {
    svgbox.textContent = "";
    if (!sel.length) { svgbox.append(el("div", "cmp-sub", "Activa de 1 a 5 series para comparar")); links.textContent = ""; return; }
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    const W = 860, H = dual ? 430 : 250;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", "100%");
    svgbox.append(svg);
    const err1 = panel(svg, 62, 24, W - 90, (dual ? H - 70 : H - 46) / (dual ? 2 : 1) - 10, dual ? "c_D" : var_, true);
    if (err1) { svg.remove();
      svgbox.append(el("div", "cmp-sub", err1 === "nowin" ? "sin datos en la ventana temporal seleccionada" : err1 + " no disponible en las series elegidas"));
      links.textContent = ""; return; }
    if (!err1 && dual) panel(svg, 62, 24 + (H - 70) / 2 + 26, W - 90, (H - 70) / 2 - 10, "c_L", false);
    links.textContent = "";
    const lab = location.href.indexOf("/lab/") >= 0 || location.protocol.startsWith("http");
    sel.forEach((s, k) => {
      const c = data.find(x => x.nombre === s);
      const l = el("span", "cmp-chip");
      l.append(el("i", "cmp-dot", ""), document.createTextNode(" " + s));
      l.style.setProperty("--c", COL[k % 5]);
      if (c && c.anim) {
        if (lab) { const a = el("a"); a.href = "#"; a.onclick = (ev) => { ev.preventDefault(); navigator.clipboard && navigator.clipboard.writeText(c.anim); status.textContent = "ruta copiada: " + c.anim + " (abra en ParaView)"; }; a.textContent = "copiar ruta anim"; l.append(a); }
        else { const a = el("a"); a.href = c.anim; a.textContent = "animacion"; a.target = "_blank"; l.append(a); }
      } else { l.append(el("span", "cmp-noanim", " · sin animacion")); }
      links.append(l);
    });
  }
  // por defecto: primeras hasta 3
  for (const i of checks.slice(0, 3)) i.checked = true;
  sel = checks.filter(x => x.checked).map(x => x.value);
  rng();
})
"""

CSS = r"""
.cmp-wrap{font-family:system-ui,sans-serif;color:#192d43;background:#fff;border:1px solid #d8e5ed;border-radius:12px;padding:14px 16px;margin:12px 0}
.cmp-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
.cmp-sub{color:#53687a;font-size:.82rem}
.cmp-cols{display:flex;gap:18px;flex-wrap:wrap;margin-top:8px}
.cmp-lists{min-width:230px;max-width:300px;display:flex;flex-direction:column;gap:10px}
.cmp-cases{max-height:250px;overflow:auto;border:1px solid #e8f0f6;border-radius:8px;padding:8px 10px}
.cmp-case{display:block;font-size:.85rem;padding:1px 0}
.cmp-lab{font-size:.82rem;color:#53687a;font-weight:600}
.cmp-ctl{display:flex;flex-direction:column;gap:5px;font-size:.85rem}
.cmp-ctl input[type=range]{width:130px}
.cmp-svg{flex:1;min-width:420px}
.cmp-ax{font-size:10px;fill:#53687a}
.cmp-title{font-size:11px;font-weight:700;fill:#192d43}
.cmp-links{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}
.cmp-chip{font-size:.8rem;border:1px solid #d9e5ed;border-radius:14px;padding:2px 9px}
.cmp-chip .cmp-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c,#236a98);margin-right:2px}
.cmp-chip a{margin-left:7px;color:#236a98;cursor:pointer}
.cmp-noanim{color:#93a5b5;font-size:.76rem}
"""


def view(cases=None, root=None, titles=None):
    """Devuelve IPython.display.HTML con el comparador.

    cases: lista de nombres (prefijo de carpeta de caso o 'Nombre·serie'); None = todas.
    titles: opcional, renombrar series en el orden de `cases`.
    """
    data = scan(root)
    if cases:
        def ok(c):
            n = c["nombre"]
            return any(n == k or n.startswith(k) or k in n for k in cases)
        data = [d for d in data if ok(d)]
    if titles:
        for d, t in zip(data, titles):
            d["nombre"] = t
    if not data:
        raise ValueError("el filtro no dejo series comparables")
    spec = compact(data)
    content = json.dumps(spec, ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    if len(content) > 2_500_000:
        import warnings
        warnings.warn(f"spec embebido = {len(content)/1e6:.1f} MB: considerar view(cases=[...]) acotado", stacklevel=2)
    uid = "vkcmp-%s" % uuid.uuid4().hex[:8]
    html = (f"<style>{CSS}</style><section id=\"{uid}\" class=\"cmp-root\">"
            "Comparador interactivo: requiere JavaScript habilitado en la salida del cuaderno.</section><script>"
            + JS + f"(\"{uid}\",{content})</script>")
    from IPython.display import HTML
    return HTML(html)
