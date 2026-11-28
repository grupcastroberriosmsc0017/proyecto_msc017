"""Vistas estáticas a partir de las mismas especificaciones que usa Jupyter."""
import base64
import io
import json
import math
import re

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.ticker import FuncFormatter
import numpy as np

COLORS = ('#187E92', '#D65F3F', '#4B65A8', '#875889')
INK = '#17314A'
PALE = '#EDF3F7'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'axes.labelcolor': INK,
                     'text.color': INK, 'xtick.color': INK, 'ytick.color': INK,
                     'axes.spines.top': False, 'axes.spines.right': False})


def saved_specs(cell):
    for output in cell.get('outputs', []):
        html = ''.join(output.get('data', {}).get('text/html', ''))
        match = re.search(r'\("vk-[0-9a-f]+",(?=\{"type":)', html)
        if match:
            yield json.JSONDecoder().raw_decode(html, match.end())[0]


def tick(value, _):
    return f'{value:.5g}'.replace('.', ',').replace('-', '−')


def clean(text):
    return text.replace('Cᴸ', r'$C_L$').replace('Cᴅ', r'$C_D$').replace('uₓ', r'$u_x$')


def line_view(spec, compact):
    groups = spec['groups'][:1] if compact else spec['groups']
    columns = min(3, len(groups))
    count = math.ceil(len(groups) / columns)
    fig, axes = plt.subplots(count, columns, figsize=(9.4, 2.85 * count), squeeze=False,
                             layout='constrained')
    for ax, group in zip(axes.flat, groups):
        ax.set_facecolor('#F7FAFC')
        for i, trace in enumerate(group['traces']):
            x, y = np.asarray(trace['x']), np.asarray(trace['y'])
            if 'detail' in spec:
                start, stop = spec['detail']
                ax.set_xlim(start, stop)
                keep = (x >= start) & (x <= stop)
                if keep.any():
                    x, y = x[keep], y[keep]
            markers = 'o' if len(x) <= 20 else None
            ax.plot(x, y, color=COLORS[i % len(COLORS)], lw=1.45,
                    marker=markers, ms=4, label=trace['name'])
        if group.get('band'):
            ax.axhspan(*group['band'], color='#5CAC8B', alpha=.14, label='Banda DFG')
        ax.set_title(clean(group['name']), fontsize=10, loc='left', weight='bold')
        ax.set_xlabel(spec['xlabel'], fontsize=9)
        ax.grid(color='#CCD9E2', lw=.55, alpha=.8)
        ax.tick_params(labelsize=8)
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_formatter(FuncFormatter(tick))
        if len(group['traces']) > 1 or group.get('band'):
            ax.legend(frameon=False, fontsize=7, loc='best')
    for ax in list(axes.flat)[len(groups):]:
        ax.set_axis_off()
    return fig


def mesh_view(spec, compact):
    meshes = spec['meshes']
    if len(meshes) > 4:
        names = ('Base', 'ACE', 'R4 inicial', 'R4 final')
        meshes = [m for m in meshes if m['name'] in names]
    cols = min(2, len(meshes))
    fig, axes = plt.subplots(math.ceil(len(meshes) / cols), cols,
                             figsize=(9.4, 2.3 * math.ceil(len(meshes) / cols)),
                             squeeze=False, layout='constrained')
    for ax, m in zip(axes.flat, meshes):
        pts, edges = np.asarray(m['xy']), np.asarray(m['e'])
        ax.add_collection(LineCollection(pts[edges], linewidths=.25, colors='#285E7A'))
        bounds = m['bounds']
        ax.set(xlim=bounds[:2], ylim=bounds[2:], aspect='equal', xlabel='x [m]', ylabel='y [m]')
        ax.set_title(f"{m['name']} · {m['cells']} celdas", fontsize=9, loc='left', weight='bold')
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_formatter(FuncFormatter(tick))
        ax.tick_params(labelsize=7)
    for ax in list(axes.flat)[len(meshes):]:
        ax.set_axis_off()
    return fig


def field_view(spec, compact):
    cases = spec['cases']
    single_ace = len(spec['phases']) == 1
    variables = spec['variables'][:1] if compact or not single_ace else spec['variables']
    phases = [0] if single_ace or compact else [0, 1, 2, 3]
    rows = [(case, var) for case in cases for var in variables]
    fig, axes = plt.subplots(len(rows), len(phases),
                             figsize=(9.4, 1.38 * len(rows) + .7),
                             squeeze=False, layout='constrained')
    for r, ((case, var), axs) in enumerate(zip(rows, axes)):
        for ax, phase in zip(axs, phases):
            frame = case['frames'][phase]
            raw = base64.b64decode(frame['maps'][var['key']])
            values = np.frombuffer(raw, dtype='<i2').reshape(spec['ny'], spec['nx'])
            data = np.ma.masked_equal(values, -32768) * var['step']
            cmap = plt.get_cmap('RdBu_r' if var['kind'] == 'divergent' else 'viridis').copy()
            cmap.set_bad(INK)
            im = ax.imshow(data, extent=(*spec['xr'], *spec['yr']), cmap=cmap,
                           vmin=var['range'][0], vmax=var['range'][1], interpolation='nearest')
            stamp = f"{frame['time']:.3f}".replace('.', ',')
            label = clean(var['name']) if single_ace else case['name']
            if len(phases) > 1:
                label += f" · {phase * 25} %"
            ax.set_title(f'{label} · {stamp} s', fontsize=8, loc='left', weight='bold')
            ax.set_yticks([])
            ax.set_xticks([])
        if single_ace or r == len(rows) - 1:
            cbar = fig.colorbar(im, ax=axs, fraction=.025, pad=.025, format=FuncFormatter(tick))
            cbar.ax.tick_params(labelsize=7)
            if not single_ace:
                cbar.set_label(clean(var['name']), fontsize=8)
    return fig


def render(spec, compact=False):
    builders = {'lines': line_view, 'mesh': mesh_view, 'fields': field_view}
    fig = builders[spec['type']](spec, compact)
    fig.suptitle(clean(spec['title']), x=.02, ha='left', fontsize=12, weight='bold')
    buffer = io.BytesIO()
    try:
        fig.savefig(buffer, format='png', dpi=123, facecolor='white',
                    metadata={'Software': 'VK16'})
    finally:
        plt.close(fig)
    return buffer.getvalue()
