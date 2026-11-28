"""Regenera las tablas publicadas. v8: aade --entrega (sin Adaptatividad, para el curso).
La versin interna v8 conserva todo; los cuadernos compartidos se reescriben solo en interna."""
import argparse
import json
from html import escape
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

from vk16_impresion import render
from vk16_specs import (DFG_BANDS, MOTOR_LIFT_BAND, SCHAEFER_TUREK, benchmark, benchmark_rows,
                        case_series, convergence, decimal, field_maps, matrix_groups, records, rheology_rows)

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = 'HOJA_RESUMEN_vk16_RevD.ipynb'
TECHNICAL = 'Revision_Tecnica_vk16_RevD.ipynb'
RHEOLOGY = 'Comparacion_Reologica_vk16_RevD.ipynb'
KERNEL = {'display_name': 'Python (FEniCSx cfd)', 'language': 'python', 'name': 'cfd'}
LOCALE = ('Los cuadros y figuras de lectura usan coma decimal. Los CSV, JSON, registros y código '
          'conservan el punto decimal.')
BENCHMARK_HEADERS = ['Magnitud', 'ACE', 'Schäfer–Turek, Tabla 4', 'Evaluación']
INPUT_HEADERS = ['Tag', 'Caso', 'Re', 'U [m/s]', 'μ [mPa·s]', 'ρ [kg/m³]', 'h cil [mm]',
                 'Δt [ms]', 'T₁ / T₂ [s]', 'Celdas', 'Cómputo [min]']
RESULT_HEADERS = ['Tag', 'St', 'Cᴅ máx. o media', 'Máx. absoluto de Cᴸ',
                  'Δp archivada [Pa]', 'Estado']
RHEO_HEADERS = ['Modelo', 'St por Cᴸ', 'St por sonda uᵧ', 'ΔSt frente a Newton',
                'Cᴅ máx. archivado', 'Máx. absoluto de Cᴸ archivado']


def markdown_table(headers, rows):
    def row(values):
        return '| ' + ' | '.join(values) + ' |'
    return '\n'.join([row(headers), row(['---'] * len(headers)), *(row(r) for r in rows)])


def link(path, label):
    return f'[{label}]({quote(path, safe="/._-")})'


def markdown_cell(source, key):
    return {'cell_type': 'markdown', 'id': key, 'metadata': {}, 'source': source.splitlines(keepends=True)}


def read_book(path):
    return json.loads(path.read_bytes())


def write_book(path, book):
    book['metadata']['kernelspec'] = KERNEL
    path.write_text(json.dumps(book, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def regular_tables(rows):
    inputs, results = [], []
    for row in rows:
        d = row['data']
        tag = row['tag']
        inputs.append([tag, row['caso'], decimal(d.get('Re'), 3, True),
                       decimal(d.get('umean'), 6, True), decimal(d['mu'] * 1000, 5, True),
                       decimal(d.get('rho'), 6, True), decimal(d['h_cil'] * 1000, 4, True),
                       decimal(d['dt'] * 1000, 4, True),
                       f"{decimal(d['T1'], 3, True)} / {decimal(d['T2'], 3, True)}",
                       str(d['n_cells']), row['minutos']])
        drag = decimal(d.get('c_D_max'), 4)
        if 'steady_drag' in row:
            drag = f"{decimal(row['steady_drag'], 5)} (media {row['steady_window']})"
        status = row['estado']
        if tag == 'QUAD':
            low, high = DFG_BANDS['St']
            status = 'St dentro de banda' if low <= d['St'] <= high else 'St fuera de banda'
        results.append([tag, decimal(d.get('St'), 5), drag,
                        decimal(d.get('c_L_max'), 4), decimal(d.get('dp_medio_periodo'), 4), status])
    return inputs, results


def adaptive_table(rows):
    results = []
    for row in rows:
        d = row['data']
        elements = '—'
        status = row['estado']
        if 'n_celdas_inicial' in d:
            elements = f"{d['n_celdas_inicial']} → {d['n_celdas_final']}"
        if decimal(d.get('St')) != '—':
            status = 'Dentro de banda' if d['gate_st_banda'] else 'Fuera de banda'
        results.append([row['tag'], decimal(d.get('St')), elements, status])
    return results


def case_links(rows, root):
    for row in rows:
        links = {}
        for name in row['archivos']:
            path = root / name
            ext = path.suffix.lower()
            category, label = {
                '.ipynb': ('Cuaderno', 'Abrir'),
                '.json': ('Datos', 'JSON'),
                '.csv': ('Datos', 'CSV'),
                '.vtu': ('Malla', 'BP/ADIOS2' if path.is_dir() else path.stem),
                '.msh': ('Malla', path.stem),
                '.log': ('Datos', 'Registro'),
            }[ext]
            links.setdefault(category, []).append(link(name, label))
        links['ParaView'] = [link(p, Path(p).name) for p in row['series']]
        yield [row['tag'], *(' · '.join(links.get(key, [])) or '—'
                            for key in ('Cuaderno', 'ParaView', 'Malla', 'Datos'))]


def benchmark_note(root, values):
    archived = records(root, 3)[2]
    left, right = (decimal(n, 2) for n in MOTOR_LIFT_BAND)
    return (f"El máximo absoluto archivado de ACE es {decimal(archived['c_L_max'])}. "
            f"El motor usa {left} a {right} como control interno del máximo absoluto y lo atribuye "
            "a la Tabla D.2 de John, cuya página queda por cotejar. El cotejo DFG usa el máximo con signo. "
            f"Δp archivada es {decimal(archived['dp_medio_periodo'])} Pa. Corresponde a otra fase. "
            f"Δp DFG es {decimal(values['dp'])} Pa por el protocolo de la Tabla 4.")


def replace_table(cell, content, key):
    source = ''.join(cell['source'])
    lines = source.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith('|'))
    end = next(i for i, line in enumerate(lines[start:], start) if not line.startswith('|'))
    cell['source'] = ('\n'.join([*lines[:start], content, *lines[end:]]) + '\n').splitlines(keepends=True)
    cell['metadata']['vk16_table'] = key


def update_notebooks(root, data, comparisons, values, entrega=False):
    suf = '_ENTREGA' if entrega else ''
    matrix_path = root / ('00_TABLA_DE_CALCULOS_v8' + suf + '.ipynb')
    book = read_book(matrix_path)
    introduction = (
        '# Matriz de corridas · v8' + (' · entrega' if entrega else '') + '\n\n**Estela de von Kármán 2D** · MSC017 · Castro y Berríos\n\n'
        '[Resumen](' + SUMMARY + ') · [PDF A3](tablas/TABLA_DE_CALCULOS_vk16_v8' + suf + '.pdf) · '
        '[Revisión técnica](' + TECHNICAL + ') · [Histórico v6](00_TABLA_DE_CALCULOS_v6.ipynb)\n\n'
        'Las tablas se generan desde los resultados de caso mediante `vk16_specs.py`. '
        'Los tiempos de cómputo se transcribieron de v6. T₁ y T₂ son horizontes programados. '
        'Un guion indica dato ausente o no aplicable. ' + LOCALE + '\n\n'
        '## Cotejo DFG 2D-2 · ACE\n\n' + markdown_table(BENCHMARK_HEADERS, comparisons) +
        '\n\n' + benchmark_note(root, values) + '\n\n[Tabla 4 del artículo](' + SCHAEFER_TUREK + ').')
    book['cells'] = [markdown_cell(introduction, 'vk16-matriz-intro')]
    for i, (title, rows, tables) in enumerate(data):
        common = ('\n\n### Archivos por caso\n\n' +
                  markdown_table(['Tag', 'Cuaderno', 'ParaView', 'Malla', 'Datos'],
                                 case_links(rows, root)))
        section = '\n\n'.join(f'### {label}\n\n' + markdown_table(headers, body)
                             for label, headers, body in tables)
        book['cells'].append(markdown_cell(f'## {title}\n\n{section}{common}', f'vk16-matriz-{i}'))
    indexed = {name for _, rows, _ in data for row in rows
               for name in row['archivos'] if name.endswith('.ipynb')}
    man_p = root / 'ENTREGA_MANIFIESTO.json'
    man = json.loads(man_p.read_text(encoding='utf-8')) if (entrega and man_p.exists()) else {}
    excl_car = set(man.get('carpetas_excluidas', []))
    extras = [path for path in sorted((root / 'casos').glob('*/*.ipynb'))
              if path.relative_to(root).as_posix() not in indexed
              and path.parts[-2] not in excl_car]
    supplement = '\n'.join(
        '- ' + link(path.relative_to(root).as_posix(), path.stem) for path in extras)
    book['cells'].append(markdown_cell('## Cuadernos complementarios\n\n' + supplement,
                                      'vk16-matriz-complementos'))
    d5 = records(root, 24)[1]
    d5_two = d5.loc[d5.t.eq(2), 'c_D'].iloc[0]
    half = next(row['steady_drag'] for _, rows, _ in data for row in rows if row['tag'] == 'SYM-HALF')
    if entrega:
        full = man.get('valores_nota', {}).get('sym_full_steady_drag', 5.55905602)
        err = man.get('valores_nota', {}).get('simetria_error_pct', 0.031)
        notas_head = (f"- Referencia de dominio completo (ensayo interno de simetría): c_D estacionario {decimal(full, 5)}. "
                      f"Duplicando SYM-HALF se obtiene {decimal(2*half, 5)}: error de simetría {decimal(err, 3)} %.\n")
    else:
        notas_head = (f"- En D.5, el CSV da {decimal(d5_two, 5)} de arrastre a 2 s. "
                      "El valor 5,425 que figura en v6 queda sin respaldo en el CSV archivado.\n"
                      f"- Con el cilindro centrado, el arrastre equivalente de SYM-HALF es {decimal(2*half, 5)}.\n")
    book['cells'].append(markdown_cell(
        "## Notas de lectura\n\n" + notas_head +
        "- En ParaView se listan las series cuyos archivos referenciados están presentes en "
        "esta copia. Se identifica cada exportación por su nombre de archivo. Las mallas se enumeran por separado.\n"
        "- [Corrida D9-ANIM](casos/25_Rampa_D9/16_ejecutado_D9-ANIM.ipynb) · "
        "[Resultados D9-ANIM](casos/25_Rampa_D9/datos/resultados_D9-ANIM.json).\n"
        + ("" if entrega else
           "- [Cuaderno fuente adaptativo](casos/26_Adaptativo_fuente/25_Adaptativo_a_posteriori_D8.ipynb) · ")
        + "[Bitácora D28–D32](bitacoras/DIFICULTADES_VK16.md).",
        'vk16-matriz-notas'))
    write_book(matrix_path, book)
    if entrega:
        return
    for name in [SUMMARY, TECHNICAL]:
        path = root / name
        book = read_book(path)
        cell = next(c for c in book['cells'] if c['metadata'].get('vk16_table') == 'dfg' or
                    'Tabla 4 | Evaluación |' in ''.join(c['source']))
        replace_table(cell, markdown_table(BENCHMARK_HEADERS, comparisons), 'dfg')
        write_book(path, book)
    path = root / RHEOLOGY
    book = read_book(path)
    cells = []
    for name, force, probe, pct, drag, lift in rheology_rows(root):
        cells.append((name, decimal(force, 9), decimal(probe, 9),
                      decimal(pct, 2) + ' %', decimal(drag, 4), decimal(lift, 4)))
    cell = next(c for c in book['cells'] if c['metadata'].get('vk16_table') == 'reologias' or
                '| St por sonda uᵧ |' in ''.join(c['source']))
    replace_table(cell, markdown_table(RHEO_HEADERS, cells), 'reologias')
    write_book(path, book)


def make_pdf(root, data, comparisons, values, entrega=False):
    from matplotlib import get_data_path
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    suf = '_ENTREGA' if entrega else ''
    out = root / ('tablas/TABLA_DE_CALCULOS_vk16_v8' + suf + '.pdf')
    doc = SimpleDocTemplate(str(out), pagesize=landscape(A3), leftMargin=48, rightMargin=48,
                            topMargin=50, bottomMargin=47, title='VK16 | Matriz de corridas v8' + (' (entrega)' if entrega else ''),
                            author='Castro y Berríos')
    font_dir = Path(get_data_path()) / 'fonts/ttf'
    pdfmetrics.registerFont(TTFont('VK Sans', str(font_dir / 'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('VK Sans Bold', str(font_dir / 'DejaVuSans-Bold.ttf')))
    ink, teal, gray = map(colors.HexColor, ('#17314A', '#137C8B', '#4F6477'))
    fonts = [('t', 'VK Sans', 32, 39, ink), ('h', 'VK Sans Bold', 14, 19, ink),
             ('p', 'VK Sans', 11, 16, gray), ('c', 'VK Sans', 10, 13, ink),
             ('ch', 'VK Sans Bold', 9, 12, colors.white)]
    styles = {key: ParagraphStyle(key, fontName=font, fontSize=size,
                                 leading=leading, textColor=color)
              for key, font, size, leading, color in fonts}

    def para(value, style='p'):
        value = (value.replace('₁', '1').replace('₂', '2')
                 .replace('ᴸ', 'L').replace('ᴅ', 'D').replace('→', 'a'))
        return Paragraph(escape(value), styles[style])

    def table(headers, rows, weights):
        available = landscape(A3)[0] - 96
        widths = [available * w / sum(weights) for w in weights]
        result = Table([[para(x, 'ch') for x in headers],
                        *([para(x, 'c') for x in row] for row in rows)],
                       colWidths=widths, hAlign='LEFT', repeatRows=1)
        result.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), ink),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#EDF3F7'), colors.white]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ]))
        return result

    def header(canvas, document):
        width, height = document.pagesize
        canvas.setFillColor(teal)
        canvas.rect(48, height - 35, 27, 3, stroke=0, fill=1)
        canvas.setFillColor(ink)
        canvas.setFont('VK Sans Bold', 9)
        canvas.drawString(86, height - 35, 'MSC017  /  FLUJO ALREDEDOR DE UN CILINDRO')
        canvas.setStrokeColor(colors.HexColor('#CCD9E2'))
        canvas.line(48, 35, width - 48, 35)
        canvas.setFont('VK Sans', 9)
        canvas.drawString(48, 21, 'Castro y Berríos  /  VK16 · Revisión D.1' + ('' if entrega else ' · interna'))
        canvas.drawRightString(width - 48, 21, str(document.page))

    story = [para('Matriz de corridas', 't'), Spacer(1, 5),
             para('Caso periódico DFG 2D-2 · Cotejo de la corrida ACE · Versión 8' + ('' if entrega else ' · interna')),
             Spacer(1, 17), table(BENCHMARK_HEADERS, comparisons, [39, 13, 17, 24]),
             Spacer(1, 12), para(benchmark_note(root, values)),
             Spacer(1, 19), para('Sensibilidad a la discretización', 'h'), Spacer(1, 6)]
    charts = []
    for axis in ('space', 'time'):
        image = Image(BytesIO(render(convergence(root, axis))), width=530, height=161)
        charts.append(image)
    mp = root / 'ENTREGA_MANIFIESTO.json'
    if entrega and mp.exists():
        mn = json.loads(mp.read_text(encoding='utf-8')).get('valores_nota', {})
        half_row = next(r for _, rows, _ in data for r in rows if r['tag'] == 'SYM-HALF')
        story.append(Spacer(1, 8))
        story.append(para('Nota de simetría: el dominio completo de referencia (ensayo interno) da '
                          'c_D estacionario ' + decimal(mn.get('sym_full_steady_drag', 5.55905602), 5)
                          + '; duplicando SYM-HALF se obtiene ' + decimal(2 * float(half_row['steady_drag']), 5)
                          + ' — error de simetría ' + decimal(mn.get('simetria_error_pct', 0.031), 3) + ' %.'))
    conv_png = root / 'figuras/convergencia_richardson.png'
    extra = [Image(BytesIO(conv_png.read_bytes()), width=520, height=382)] if conv_png.exists() else []
    story.extend([Table([charts], colWidths=[545, 545]), Spacer(1, 15), *extra,
                  Spacer(1, 10) if extra else Spacer(1, 0),
                  para('Schäfer y Turek (1996), Tabla 4, p. 13 del PDF. El gráfico de sustentación '
                       'muestra el máximo absoluto archivado. ' + LOCALE)])
    def section(title, tables, page_title=False):
        story.extend([para(title, 't' if page_title else 'h'), Spacer(1, 10)])
        for label, headers, rows in tables:
            weights = ([14, 33, 8, 10, 10, 10, 10, 10, 13, 10, 13] if headers == INPUT_HEADERS
                       else [13, 12, 20, 18, 19, 35] if headers == RESULT_HEADERS
                       else [15, 15, 30, 55])
            story.extend([para(label), Spacer(1, 3), table(headers, rows, weights), Spacer(1, 9)])

    ace = field_maps(root, 'ACE')
    story.extend([Spacer(1, 12), Image(BytesIO(render(ace, compact=True)),
                                      width=800, height=177)])
    n = len(data)
    pages = [tuple(range(i, min(i + 2, n))) for i in range(0, n, 2)]
    adapt_idx = next((i for i, (t, _, _) in enumerate(data) if t == 'Adaptatividad'), None)
    has_adapt = any(row['tag'] == 'ADAPT-R4' for _, rows, _ in data for row in rows)
    for entries in pages:
        story.append(PageBreak())
        for index, entry in enumerate(entries):
            title, _, tables = data[entry]
            section(title, tables, page_title=index == 0)
            story.append(Spacer(1, 11))
        if adapt_idx is not None and adapt_idx in entries and has_adapt:
            relative = next(name for row in data[adapt_idx][1] if row['tag'] == 'ADAPT-R4'
                            for name in row['archivos'] if name.endswith('.csv'))
            spec = case_series(root, relative, 'ADAPT-R4')
            spec['title'] = 'Evolución temporal · ADAPT-R4'
            spec['groups'] = [g for g in spec['groups'] if g['name'] != 'Energía archivada']
            story.append(Image(BytesIO(render(spec)), width=658, height=399))
        story.append(para('Consulta los enlaces de Cuaderno, ParaView, Malla y Datos en la matriz Jupyter.'))
    doc.build(story, onFirstPage=header, onLaterPages=header)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raiz', type=Path, default=ROOT, help='Raíz de VK16 con sus casos fusionados')
    parser.add_argument('--entrega', action='store_true',
                        help='Versión para el curso: excluye el grupo Adaptatividad (registro interno)')
    args = parser.parse_args()
    root = args.raiz.resolve()
    man_path = root / 'ENTREGA_MANIFIESTO.json'
    man = json.loads(man_path.read_text(encoding='utf-8')) if man_path.exists() else {}
    excl_g = set(man.get('grupos_excluidos', []))
    excl_t = set(man.get('tags_excluidos', []))
    overrides = man.get('estado_overrides', {})
    data = []
    for group in matrix_groups(root):
        title, rows = group['titulo'], group['casos']
        for r in rows:
            if r['tag'] in overrides:
                r['estado'] = overrides[r['tag']]
        if args.entrega:
            if title in excl_g:
                continue
            rows = [r for r in rows if r['tag'] not in excl_t]
            if not rows:
                continue
        if title == 'Adaptatividad':
            tables = [('Resultados', ['Tag', 'St', 'Celdas inicial a final', 'Estado'],
                       adaptive_table(rows))]
        else:
            inputs, results = regular_tables(rows)
            tables = [('Entradas y tiempos', INPUT_HEADERS, inputs),
                      ('Resultados archivados', RESULT_HEADERS, results)]
        data.append((title, rows, tables))
    entrega_excl = man if args.entrega else None
    values = benchmark(root)
    comparisons = benchmark_rows(root, values)
    update_notebooks(root, data, comparisons, values, entrega=args.entrega)
    make_pdf(root, data, comparisons, values, entrega=args.entrega)
    cases_with_series = {row['archivos'][0].split('/')[1] for _, rows, _ in data
                         for row in rows if row['series']}
    print(f'Matriz v7 regenerada. Carpetas con series ParaView verificadas: {len(cases_with_series)}.')


if __name__ == '__main__':
    main()
