"""Embebe una copia imprimible de las vistas guardadas en cada cuaderno VK16."""
import argparse
import base64
from pathlib import Path

from generar_matriz_v7 import LOCALE, ROOT, markdown_cell, read_book, write_book
from vk16_impresion import render, saved_specs


def update(path, compact):
    book = read_book(path)
    cells = []
    added = 0
    for index, cell in enumerate(c for c in book['cells']
                                 if not c['metadata'].get('vk16_static')):
        specs = list(saved_specs(cell))
        cells.append(cell)
        for position, spec in enumerate(specs):
            stamp = f'vk16-fig-{index}-{position}'
            label = spec['title']
            name = stamp + '.png'
            contents = base64.b64encode(render(spec, compact)).decode('ascii')
            caption = f"*{spec['subtitle']}*" if not compact else ''
            if spec['type'] == 'fields' and not compact and len(spec['phases']) > 1:
                caption = ('*Vorticidad en cuatro fases de cada ciclo, con la misma escala. '
                           'Las demás variables se pueden seleccionar en el visor.*')
            if compact and spec['type'] == 'fields' and len(spec['phases']) > 1:
                caption = '*Vorticidad en la fase de referencia. Las demás fases están en el visor.*'
            if spec['type'] == 'mesh' and len(spec['meshes']) > 4:
                caption = '*Mallas representativas. El visor conserva la selección completa.*'
            picture = markdown_cell(f'![{label}](attachment:{name})\n\n{caption}', stamp)
            picture['attachments'] = {name: {'image/png': contents}}
            picture['metadata']['vk16_static'] = True
            cells.append(picture)
            added += 1
    if added:
        first = cells[0]
        source = ''.join(first['source'])
        if LOCALE not in source:
            first['source'] = (source.rstrip() + '\n\n' + LOCALE + '\n').splitlines(keepends=True)
        book['cells'] = cells
        write_book(path, book)
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raiz', type=Path, default=ROOT)
    args = parser.parse_args()
    paths = sorted(args.raiz.glob('*_RevD.ipynb')) + sorted((args.raiz / 'casos').glob('*/*.ipynb'))
    counts = [update(path, path.parent != args.raiz) for path in paths]
    print(f'Se incrustaron {sum(counts)} figuras en {sum(bool(n) for n in counts)} cuadernos.')


if __name__ == '__main__':
    main()
