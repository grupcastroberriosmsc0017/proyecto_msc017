# -*- coding: utf-8 -*-
"""Resumen de entrega v3 — HILO PEDAGOGICO (opción A) sin tocar carpetas ni catalogos.
Orden: mapa -> L01 geometria -> objetivos D.8 (+L07) -> metodo -> resultados titulares
(+Richardson) -> tabla con links -> mallas (L03) -> laminas internas -> verificacion.
"""
import json
from urllib.parse import quote as curl, unquote
from pathlib import Path
import re
from vk16_specs import matrix_groups, decimal

ROOT = Path('/home/elvis/cfd-practica/VK16_POR_CASO')
KERNEL = {'display_name': 'Python (FEniCSx cfd)', 'language': 'python', 'name': 'cfd'}
LAM = 'laminas_entrega/'
man = json.loads((ROOT / 'ENTREGA_MANIFIESTO.json').read_text(encoding='utf-8'))
excl_g, excl_t = set(man['grupos_excluidos']), set(man['tags_excluidos'])

def md(source, key):
    return {'cell_type': 'markdown', 'id': key, 'metadata': {}, 'source': source.splitlines(keepends=True)}
def link(path, label):
    return '[%s](%s)' % (label, curl(path, safe='/._-'))
def img(fname, width='100%'):
    return "<img src='%s%s' width='%s'>" % (LAM, fname, width)
def mesh_asset(folder):
    cdir = ROOT / 'casos' / folder
    pngs = (sorted(cdir.glob('figuras/*malla*.png')) + sorted(cdir.glob('p2_malla*.png')) + sorted(cdir.glob('*malla*.png')))
    arch = (sorted(cdir.glob('malla.vtu')) + sorted(cdir.glob('*.vtu')) + sorted(cdir.glob('*.msh')))
    return pngs, arch
def write_book(p, cells):
    p.write_text(json.dumps({'cells': cells, 'metadata': {'kernelspec': KERNEL},
                             'nbformat': 4, 'nbformat_minor': 5}, indent=1, ensure_ascii=False) + '\n', encoding='utf8')

# ---------- tabla (igual que v2) ----------
rows_html = []; n_rows = 0
for g in matrix_groups(ROOT):
    title = g['titulo']
    if title in excl_g: continue
    rows = [r for r in g['casos'] if r['tag'] not in excl_t]
    if not rows: continue
    rows_html.append('<tr><td colspan="12" style="background:#e8e4d8;font-weight:bold">%s</td></tr>' % title)
    for r in rows:
        d = r['data']
        folder = r['archivos'][0].split('/')[1] if r['archivos'] else '?'
        pngs, archs = mesh_asset(folder)
        cuad = link(r['archivos'][0], 'cuaderno') if r['archivos'] else '—'
        mparts = []
        if pngs: mparts.append(link(pngs[0].relative_to(ROOT).as_posix(), 'imagen'))
        if archs: mparts.append(link(archs[0].relative_to(ROOT).as_posix(), 'archivo'))
        mparts.append(link('01_MALLAS_ENTREGA.ipynb', 'L03'))
        pv = ' · '.join(link(s, Path(s).name) for s in r.get('series', [])[:1]) or '—'
        st = decimal(d.get('St'), 5) if d.get('St') is not None else '—'
        if r['tag'] == 'QUAD74EC': st += '*'
        rows_html.append('<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            r['tag'], r['caso'], str(d['n_cells']), decimal(d['dt']*1000, 3, True)+' ms',
            '%s+%s' % (decimal(d['T1'],2,True), decimal(d['T2'],2,True)),
            st, decimal(d.get('c_D_max'),4), decimal(d.get('c_L_max'),4), decimal(d.get('dp_medio_periodo'),4),
            cuad, ' · '.join(mparts), pv))
        n_rows += 1
TABLA = ('<table style="border-collapse:collapse;font-size:9pt"><tr style="background:#17314A;color:white">'
         '<th>Caso</th><th>Ensayo</th><th>Celdas</th><th>Δt</th><th>T₁+T₂</th><th>St</th><th>C_D,máx</th>'
         '<th>|C_L|,máx</th><th>Δp [Pa]</th><th>📓 Cuaderno</th><th>🕸 Malla</th><th>👁 ParaView</th></tr>'
         + ''.join(rows_html) + '</table>')

# ---------- celdas del hilo ----------
c_mapa = md(
'# CUADERNO RESUMEN DE ENTREGA · VK16 · Revisión D.1\n\n'
'**Estela de von Kármán 2D (DFG 2D-2)** · MSC017 · Castro y Berríos\n\n'
'Hilo de lectura de este cuaderno (orden de clase):\n\n'
'1. **Problema y geometría** (L01)\n2. **Objetivos D.8 y dónde estamos** (L04 + L07)\n'
'3. **Método: de la EDP al CSV**\n4. **Resultados titulares y confiabilidad** (Richardson)\n'
'5. **Tabla completa de casos** (33 filas, navegable)\n6. **Mallas** (L03 + cuaderno de archivos)\n'
'7. **Láminas de control interno**\n8. **Verificación y evidencia** (lo que respalda todo)\n\n'
'| Sección | Dónde |\n|---|---|\n| Corridas (36 casos) | `casos/NN_*/` |\n'
'| Matrices | `00_TABLA_DE_CALCULOS_v8_ENTREGA.ipynb` · `tablas/…_v8_ENTREGA.pdf` |\n'
'| Láminas | `laminas_entrega/` (L01–L07) |\n| Mallas | `01_MALLAS_ENTREGA.ipynb` |\n'
'| Re-medición | `postproceso/medir_st.py` |\n| Curaduría | `ENTREGA_MANIFIESTO.json` |',
'resumen-0-mapa')

c_l01 = md(
'## 1 · Problema y geometría\n\n'
'Canal 2D 2,20×0,41 m · cilindro Ø0,10 m en (0,20; 0,20) · Re=100 con U_méd=1 m/s, ν=10⁻³ m²/s.\n\n'
+ img('VK16_L01_geometria_contornos.png') +
'\n\n*Entrada parabólica 6(y/H)(1−y/H) · paredes no-deslizamiento · salida sin tracción (σ·n=0) · '
'sondas de presión exactas en (0,15; 0,20) y (0,25; 0,20).*',
'resumen-1-l01')

c_obj = md(
'## 2 · Objetivos del ejercicio D.8 (indicados por el profesor) — y dónde estamos\n\n'
'| Magnitud | Objetivo D.8 | Nuestro valor (ACE) | Estado |\n|---|---|---|---|\n'
'| St | 0,295 – 0,305 | **0,299442** | ✔ dentro |\n'
'| C_D,max | 3,22 – 3,24 | 3,1876 · **3,224 Richardson** | ✔ vía Richardson |\n'
'| C_L,max firmado | 0,99 – 1,01 | 0,9137 | ✖ −8 % (residuo espacial documentado) |\n'
'| Δp(t*) | 2,46 – 2,50 Pa | 2,4325 · 2,464 protocolo DFG | ✔ |\n\n'
+ img('VK16_L04_objetivos_D8.png', '62%') +
'\n\n### La campaña sobre la carta de regímenes\n\n' + img('VK16_L07_regimenes_marcada.png') +
'\n\n*teal = Re corridos · estrella = D.8 · flecha = umbral efectivo en canal (40 < Re* < 60).*',
'resumen-2-obj')

c_met = md(
'## 3 · Método: de la EDP al CSV (una fila por paso de tiempo)\n\n'
'1. **Modelo**: Navier–Stokes incompresibles 2D, condiciones D.8.\n'
'2. **Discretización**: elementos finitos **P2–P1 Taylor-Hood** (Lagrange grado 2 velocidad / grado 1 presión, continuo–continuo; el mismo par de familias sobre triángulos o cuadriláteros vía `basix_cell()` — P2 completo en quad, **no** Q2); '
'forma débil monolítica; **Euler hacia atrás**, newton en cada paso con LU/MUMPS '
'(*dt*=1 ms en el titular; orden temporal medido p≈0,95).\n'
'3. **Medición por paso**: c_D y c_L por integración de la tracción sobre el cilindro; Δp por sondas exactas; '
'energía y ∇·u como control — **todo a `serie_largo.csv`** (una fila por paso).\n'
'4. **St**: cruces por cero ascendentes de c_L con interpolación lineal → T_per medio → St=D/(U·T_per); '
'**guardas**: ≥3 cruces y amplitud ≥2×10⁻² (rechaza ringing del arranque).\n'
'5. **Dirección de la evidencia**: código → CSV → número → figura. Ningún valor del informe sale de un gráfico.\n\n'
'Detalle auditable: [Guía de respaldo (PDF)](tablas/RESPALDO_Resultados_VK16_D1.pdf) · '
'[motor titular](casos/03_Aceptacion_ACE/03_CorridaAceptacion_mallaFina_ACE.ipynb) · '
'[medidor congelado](postproceso/medir_st.py)',
'resumen-3-metodo')

c_res = md(
'## 4 · Resultados titulares y confiabilidad\n\n'
'| | St | C_D,max | \\|C_L\\|max | Δp |\n|---|---|---|---|---|\n'
'| **ACE** (titular) | **0,299442** | 3,1876 | 0,9137 | 2,4325 |\n'
'| QUAD (otra malla, otros elementos) | 0,299486 | 3,1905 | 0,9145 | 2,4416 |\n'
'| EXT (horizonte ×2) | 0,299442 | 3,1876 | 0,9137 | 2,4324 |\n\n'
'ΔSt ACE↔QUAD: **0,015 %** · ACE↔EXT: **4,6×10⁻⁸** · simetría 2×HALF↔FULL: **0,031 %**\n\n'
'<img src=\'figuras/convergencia_richardson.png\' width=\'88%\'>\n\n'
'*Dos caminos de refinamiento independientes extrapolan a St 0,30164 / 0,30167 — '
'el centro mismo de la referencia DFG (0,3017): el valor es del flujo, no de la malla.*',
'resumen-4-resultados')

c_tab = md(
'## 5 · Tabla completa de casos (33 filas, generada de los JSON)\n\n' + TABLA +
'\n\n*📓 cuaderno-corrida · 🕸 imagen+archivo de malla · 👁 serie ParaView · '
'`*` QUAD74EC preliminar a t̄=300: amplitud plena, ciclo en clasificación (validación en stand-by, '
'se retoma tras la clase del 23-nov).*',
'resumen-5-tabla')

c_mal = md(
'## 6 · Mallas del estudio\n\n' + img('VK16_L03_mallas_simetria.png') +
'\n\nCada malla con su imagen, archivo y carpeta: [01_MALLAS_ENTREGA.ipynb](01_MALLAS_ENTREGA.ipynb)',
'resumen-6-mallas')

c_int = md(
'## 7 · Láminas de control interno (contexto del método, no resultado)\n\n'
+ img('VK16_L02_tabla_casos.png') +
'\n\nReograma del profesor con nuestras leyes: insertado en los cuadernos [21](casos/21_Reologia_Newton/)·'
'[22](casos/22_Reologia_Carreau/)·[23](casos/23_Reologia_Cross/) '
'([L06 suelta](%sVK16_L06_reograma_profesor.png)).' % LAM,
'resumen-7-internas')

c_ver = md(
'## 8 · Verificación y evidencia (qué respalda todo lo anterior)\n\n'
'- **Re-medición independiente**: `python postproceso/medir_st.py casos/03_Aceptacion_ACE/datos/serie_largo.csv 4 8` → St 0,299479 (JSON: 0,299442; Δ 3,7×10⁻⁵)\n'
'- **Auditoría externa en 3 rondas** (dictamen APTO): [`AUDITORIA_RevD_20261121/`](AUDITORIA_RevD_20261121/)\n'
'- **Recálculo 48/48 cifras con delta = 0**; determinismo bit-a-bit verificado (≤5×10⁻¹⁴)\n'
'- **Integridad**: `CHECKSUMS_SHA256.txt` (648 archivos) verificado en caja, transfer y laptop\n'
'- **Curaduría**: [`ENTREGA_MANIFIESTO.json`](ENTREGA_MANIFIESTO.json) — qué se muestra y por qué (nada borrado; lo retirado vive en `APRENDIZAJE/`)\n'
'- **Bitácora de dificultad**: [`bitacoras/DIFICULTADES_VK16.md`](bitacoras/DIFICULTADES_VK16.md) (D1–D38)',
'resumen-8-verificacion')

write_book(ROOT / '00_CUADERNO_RESUMEN_ENTREGA.ipynb',
           [c_mapa, c_l01, c_obj, c_met, c_res, c_tab, c_mal, c_int, c_ver])
print('resumen v3:', 9, 'celdas |', n_rows, 'filas de tabla')

# ---------- auditoria de links ----------
book = json.loads((ROOT / '00_CUADERNO_RESUMEN_ENTREGA.ipynb').read_bytes())
txt = '\n'.join(''.join(c['source']) for c in book['cells'])
links = [unquote(l) for l in re.findall(r"\]\(([^)h#][^)]*)\)", txt)]
links += [unquote(m) for m in re.findall(r"src='([^'h#][^']*)'", txt)]
roto = [l for l in links if not (ROOT / l.rstrip('/')).exists()]
print('links:', len(links), 'rotos:', len(roto), roto[:6])
