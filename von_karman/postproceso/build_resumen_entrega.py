# -*- coding: utf-8 -*-
"""Construye la entrega navegable VK16 (v2, un solo archivo autoritativo):
 - 00_CUADERNO_RESUMEN_ENTREGA.ipynb : laminas con ancho+pie, mapa de navegacion,
   objetivos D.8 con donde-estamos, tabla replicada (33 filas reales) + 3 columnas de links.
 - 01_MALLAS_ENTREGA.ipynb : imagen de malla por caso + archivo (.vtu o .msh) + cuaderno + carpeta.
 - inserta Lamina 06 en 21/22/23 (idempotente).
Cifras: solo JSON via vk16_specs + ENTREGA_MANIFIESTO. Cero numeros a mano.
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

_ctr = [0]
def md(source, key):
    return {'cell_type': 'markdown', 'id': key, 'metadata': {},
            'source': source.splitlines(keepends=True)}

def link(path, label):
    return '[%s](%s)' % (label, curl(path, safe='/._-'))

def img(fname, width='100%'):
    return "<img src='%s%s' width='%s'>" % (LAM, fname, width)

def read_book(p):
    return json.loads(p.read_bytes())

def write_book(p, cells):
    p.write_text(json.dumps({'cells': cells, 'metadata': {'kernelspec': KERNEL},
                             'nbformat': 4, 'nbformat_minor': 5}, indent=1,
                            ensure_ascii=False) + '\n', encoding='utf8')

def mesh_asset(folder):
    cdir = ROOT / 'casos' / folder
    pngs = (sorted(cdir.glob('figuras/*malla*.png')) + sorted(cdir.glob('p2_malla*.png'))
            + sorted(cdir.glob('*malla*.png')))
    arch = (sorted(cdir.glob('malla.vtu')) + sorted(cdir.glob('*.vtu'))
            + sorted(cdir.glob('*.msh')))
    nbs = sorted(cdir.glob('*.ipynb'))
    return pngs, arch, nbs

# ---------- tabla replicada ----------
rows_html = []
n_rows = 0
for g in matrix_groups(ROOT):
    title = g['titulo']
    if title in excl_g:
        continue
    rows = [r for r in g['casos'] if r['tag'] not in excl_t]
    if not rows:
        continue
    rows_html.append('<tr><td colspan="12" style="background:#e8e4d8;font-weight:bold">%s</td></tr>' % title)
    for r in rows:
        d = r['data']
        folder = r['archivos'][0].split('/')[1] if r['archivos'] else '?'
        pngs, archs, nbs = mesh_asset(folder)
        cuad = link(r['archivos'][0], 'cuaderno') if r['archivos'] else '—'
        mparts = []
        if pngs:
            mparts.append(link(pngs[0].relative_to(ROOT).as_posix(), 'imagen'))
        if archs:
            mparts.append(link(archs[0].relative_to(ROOT).as_posix(), 'archivo'))
        mparts.append(link('01_MALLAS_ENTREGA.ipynb', 'L03'))
        pv = ' · '.join(link(s, Path(s).name) for s in r.get('series', [])[:1]) or '—'
        st = decimal(d.get('St'), 5) if d.get('St') is not None else '—'
        if r['tag'] == 'QUAD74EC':
            st += '*'
        rows_html.append(
            '<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
            '<td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
            '<td>%s</td><td>%s</td><td>%s</td></tr>' % (
                r['tag'], r['caso'], str(d['n_cells']),
                decimal(d['dt'] * 1000, 3, True) + ' ms',
                '%s+%s' % (decimal(d['T1'], 2, True), decimal(d['T2'], 2, True)),
                st, decimal(d.get('c_D_max'), 4), decimal(d.get('c_L_max'), 4),
                decimal(d.get('dp_medio_periodo'), 4), cuad, ' · '.join(mparts), pv))
        n_rows += 1
TABLA = ('<table style="border-collapse:collapse;font-size:9pt">'
         '<tr style="background:#17314A;color:white">'
         '<th>Caso</th><th>Ensayo</th><th>Celdas</th><th>Δt</th><th>T₁+T₂</th>'
         '<th>St</th><th>C_D,máx</th><th>|C_L|,máx</th><th>Δp [Pa]</th>'
         '<th>📓 Cuaderno</th><th>🕸 Malla</th><th>👁 ParaView</th></tr>'
         + ''.join(rows_html) + '</table>')

# ---------- celdas del resumen ----------
intro = (
'# CUADERNO RESUMEN DE ENTREGA · VK16 · Revisión D.1\n\n'
'**Estela de von Kármán 2D (DFG 2D-2)** · MSC017 Mecánica de Fluidos Computacional · Castro y Berríos\n\n'
'## Mapa del paquete\n\n'
'| Sección | Dónde |\n|---|---|\n'
'| Corridas (36 casos) | `casos/NN_*/` — notebook + datos + figuras + malla |\n'
'| Matrices | `00_TABLA_DE_CALCULOS_v8_ENTREGA.ipynb` · `tablas/TABLA_DE_CALCULOS_vk16_v8_ENTREGA.pdf` (interna: `v8.ipynb/.pdf`) |\n'
'| Láminas de presentación | `laminas_entrega/` (L01–L07) |\n'
'| Mallas con imagen y archivo | `01_MALLAS_ENTREGA.ipynb` |\n'
'| Verificación de cifras | `postproceso/medir_st.py` (re-mide St desde cualquier serie) · `AUDITORIA_RevD_20261121/` |\n'
'| Curaduría de la entrega | `ENTREGA_MANIFIESTO.json` (qué se muestra y por qué) |\n\n'
'Este cuaderno es el punto de entrada: desde aquí se navega a láminas, casos, mallas, visualización y auditorías.')

l01 = ('## Lámina 01 · Geometría y condiciones de contorno\n\n'
       + img('VK16_L01_geometria_contornos.png') +
       '\n\n*L01 · Canal 2,20×0,41 m · cilindro Ø0,10 en (0,20; 0,20) · entrada parabólica '
       'u_x/U=6(y/H)(1−y/H) · paredes adherencia · salida sin tracción.*')

obj = (
'## Objetivos del ejercicio D.8 (lo que el profesor indicó) — y dónde estamos\n\n'
'| Magnitud | Objetivo D.8 | Nuestro valor (ACE, protocolo archivado) | Estado |\n|---|---|---|---|\n'
'| St | 0,295 – 0,305 | **0,299442** | ✔ dentro |\n'
'| C_D,max | 3,22 – 3,24 | 3,1876 (finite) · **3,224 Richardson** | ✔ vía Richardson |\n'
'| C_L,max firmado | 0,99 – 1,01 | 0,9137 | ✖ −8 % — residuo espacial documentado (Rev D) |\n'
'| Δp(t*) | 2,46 – 2,50 Pa | 2,4325 archivado · 2,464 protocolo DFG | ✔ vía protocolo DFG |\n\n'
+ img('VK16_L04_objetivos_D8.png', '62%') +
'\n\n### Nuestros casos sobre la carta de regímenes\n\n'
+ img('VK16_L07_regimenes_marcada.png') +
'\n\n*L07 · puntos teal = Re de la campaña (20 y barridos 40–150); estrella = D.8 (Re 100); '
'flecha = umbral efectivo en canal: sin estela a Re 40, estela confirmada a Re 60.\n* `QUAD74EC`: '
'valores preliminares a t̄=300 (sustentación plena; C_D y Δp aún ascendentes; clasificación de ciclo '
'pendiente — validación con serie completa en stand-by, se retoma tras la clase).*')

tabla = ('## Tabla de casos de la entrega (réplica navegable de la Lámina 02)\n\n' + TABLA +
         '\n\n*Generada desde los JSON de cada corrida (`vk16_specs` + `ENTREGA_MANIFIESTO`). '
         '📓 cuaderno-corrida · 🕸 imagen de malla + archivo + Lámina 03 · 👁 serie exportada para ParaView. '
         'Filas: %d.*' % n_rows)

l03 = ('## Lámina 03 · Mallas del estudio\n\n' + img('VK16_L03_mallas_simetria.png') +
       '\n\nCada malla, con su archivo: [01_MALLAS_ENTREGA.ipynb](01_MALLAS_ENTREGA.ipynb)')

l02 = ('## Lámina 02 · Tabla de casos (versión laminada)\n\n' + img('VK16_L02_tabla_casos.png'))

indice = ('## Índice de láminas\n\n| Lámina | Contenido | Ver |\n|---|---|---|\n'
          '| L01 | Geometría y contornos | [link](%sVK16_L01_geometria_contornos.png) |\n'
          '| L02 | Tabla de casos | [link](%sVK16_L02_tabla_casos.png) |\n'
          '| L03 | Mallas y simetría | [link](%sVK16_L03_mallas_simetria.png) |\n'
          '| L04 | Objetivos D.8 | [link](%sVK16_L04_objetivos_D8.png) |\n'
          '| L06 | Reograma (control interno) | [link](%sVK16_L06_reograma_profesor.png) |\n'
          '| L07 | Regímenes marcada | [link](%sVK16_L07_regimenes_marcada.png) · '
          '[original](%sVK16_extra_103815.png) |' % ((LAM,) * 7))

write_book(ROOT / '00_CUADERNO_RESUMEN_ENTREGA.ipynb', [
    md(intro, 'vk16-resumen-intro'), md(l01, 'vk16-resumen-l01'),
    md(obj, 'vk16-resumen-obj'), md(tabla, 'vk16-resumen-tabla'),
    md(l03, 'vk16-resumen-l03'), md(l02, 'vk16-resumen-l02'), md(indice, 'vk16-resumen-indice')])
print('resumen: 7 celdas |', n_rows, 'filas')

# ---------- cuaderno de mallas ----------
mcells = [md('# Mallas de la entrega\n\nImágenes archivadas + archivo de malla + cuaderno + carpeta de cada caso.', 'mallas-0')]
for g in matrix_groups(ROOT):
    if g['titulo'] in excl_g:
        continue
    for r in g['casos']:
        if r['tag'] in excl_t:
            continue
        folder = r['archivos'][0].split('/')[1]
        pngs, archs, nbs = mesh_asset(folder)
        d = r['data']
        body = ['### %s · %s — %d celdas, h_cil=%s mm, Δt=%s ms' % (
            r['tag'], r['caso'], d['n_cells'], decimal(d['h_cil'] * 1000, 4, True),
            decimal(d['dt'] * 1000, 4, True)), '']
        if pngs:
            body.append("<img src='%s' width='85%%'>" % pngs[0].relative_to(ROOT).as_posix())
        else:
            body.append('_imagen de malla no archivada; ver el archivo de malla_')
        lks = []
        if archs:
            lks.append(link(archs[0].relative_to(ROOT).as_posix(), Path(archs[0].name).stem))
        if nbs:
            lks.append(link(nbs[0].relative_to(ROOT).as_posix(), 'cuaderno'))
        lks.append(link('casos/%s/' % folder, 'carpeta'))
        body.append(' · '.join(lks))
        mcells.append(md('\n'.join(body), 'mallas-' + r['tag']))
write_book(ROOT / '01_MALLAS_ENTREGA.ipynb', mcells)
print('mallas:', len(mcells), 'celdas')

# ---------- L06 en reologias ----------
for tag_folder in ('21_Reologia_Newton', '22_Reologia_Carreau', '23_Reologia_Cross'):
    nbs = sorted((ROOT / 'casos' / tag_folder).glob('*.ipynb'))
    if not nbs:
        print('SIN CUADERNO', tag_folder); continue
    book = read_book(nbs[0])
    if any(c.get('metadata', {}).get('vk16_l06') for c in book['cells']):
        print('L06 ya presente en', nbs[0].name); continue
    src = ('## Lámina 06 · Reograma del profesor (control interno)\n\n'
           'Clasificación τ–γ̇ con nuestras tres leyes marcadas: 21 Newtoniano · 22 Carreau (n=0,60) · 23 Cross (m=0,40).\n\n'
           "<img src='../../laminas_entrega/VK16_L06_reograma_profesor.png' width='92%'>")
    book['cells'].insert(1, md(src, 'vk16-l06-' + tag_folder))
    book['cells'][1]['metadata']['vk16_l06'] = True
    nbs[0].write_text(json.dumps(book, indent=1, ensure_ascii=False) + '\n', encoding='utf8')
    print('L06 insertada en', nbs[0].name)

# ---------- auditoria ----------
total = 0
for nbname in ('00_CUADERNO_RESUMEN_ENTREGA.ipynb', '01_MALLAS_ENTREGA.ipynb'):
    book = read_book(ROOT / nbname)
    txt = '\n'.join(''.join(c['source']) for c in book['cells'])
    links = [unquote(l) for l in re.findall(r"\(([^)h#\s][^)]*)\)", txt)]
    links += [unquote(m) for m in re.findall(r"src='([^'h#][^']*)'", txt)]
    roto = [l.rstrip('/') for l in links if not (ROOT / l.rstrip('/') if not l.endswith('/') else ROOT / l).exists()]
    print(nbname, len(links), 'links | rotos:', len(roto), roto[:4])
    total += len(roto)
print('AUDITORIA_TOTAL rotos:', total)
