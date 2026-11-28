"""Shim pandas-minimo para vk16_specs (el env cfd no trae pandas y nada se instala).

Implementa EXACTAMENTE la superficie que usa el post-proceso Rev D:
    pd.read_csv, pd.concat
    Frame: ['col'], .col, mask-indexing, .loc[mask, 'col'], .columns, .round(n), __len__
    Col (ndarray subclass): .to_numpy .mean .std .min .max .sum .abs .round(n)
                            .between(a,b) .where(cond, other)  & | ~ (mascaras)
No es un pandas general; es una capa columnar numpy. Si el env llegara a tener
pandas real, este modulo solo se usa si se importa desde postproceso con sys.path
prioritario (comportamiento actual de los cuadernos).
"""
import csv as _csv
import numbers
import numpy as _np


class _RowIdx:
    def __init__(self, arr): self._a = arr
    def __getitem__(self, key):
        if isinstance(key, numbers.Integral):
            return float(self._a[int(key)])
        return self._a[key]


class Col(_np.ndarray):
    @property
    def iloc(self): return _RowIdx(_np.asarray(self))
    def __getattr__(self, name):
        if name == "to_numpy":
            return lambda: _np.asarray(self)
        if name in ("mean", "std", "min", "max", "sum"):
            return lambda *a, **k: getattr(_np, name)(_np.asarray(self)[~_np.isnan(_np.asarray(self))], *a, **k)
        if name == "abs":
            return lambda: _np.abs(_np.asarray(self)).view(Col)
        if name == "round":
            return lambda n=0: _np.round(_np.asarray(self), n).view(Col)
        if name == "between":
            return lambda a, b: (_np.asarray(self) >= a) & (_np.asarray(self) <= b)
        if name in ("eq", "ne", "lt", "gt", "le", "ge"):
            op = {"eq": _np.equal, "ne": _np.not_equal, "lt": _np.less,
                  "gt": _np.greater, "le": _np.less_equal, "ge": _np.greater_equal}[name]
            return lambda other: op(_np.asarray(self), other)
        if name == "where":
            return lambda cond, other=_np.nan: _np.where(_np.asarray(cond), _np.asarray(self), other).view(Col)
        raise AttributeError(name)
    def __and__(self, o):  return _np.asarray(self) & _np.asarray(o)
    def __rand__(self, o): return _np.asarray(o) & _np.asarray(self)
    def __or__(self, o):   return _np.asarray(self) | _np.asarray(o)
    def __ror__(self, o):  return _np.asarray(o) | _np.asarray(self)


class _Loc:
    def __init__(self, frame): self._f = frame
    def __getitem__(self, key):
        if isinstance(key, tuple) and len(key) == 2:
            mask, colname = key
            if isinstance(mask, _np.ndarray) and mask.dtype == bool and isinstance(colname, str):
                return _np.asarray(self._f._cols[colname])[mask].view(Col)
            if isinstance(mask, slice) and isinstance(colname, str):
                return self._f._cols[colname][mask]
        if isinstance(key, str):
            return self._f._cols[key]
        raise TypeError("Loc no soportado para esa clave en el shim")


def _col(vals):
    try:
        return _np.asarray(vals, dtype=_np.float64).view(Col)
    except (ValueError, TypeError):
        return _np.asarray(vals)


class _ILoc:
    def __init__(self, frame): self._f = frame
    def __getitem__(self, key):
        if isinstance(key, tuple) and len(key) == 2:
            pos, colname = key
            return _np.asarray(self._f._cols[colname])[pos]
        if isinstance(key, numbers.Integral):
            cols = list(self._f._cols)
            if len(cols) == 1:
                return _np.asarray(self._f._cols[cols[0]])[int(key)]
            return {c: _np.asarray(self._f._cols[c])[int(key)] for c in cols}
        raise TypeError("iloc no soportado para esa clave en el shim")


class Frame:
    def __init__(self, cols):
        self._cols = {k: _col(v) for k, v in cols.items()}
        n = {len(v) for v in self._cols.values()}
        self._n = (list(n) or [0])[0]
    @property
    def loc(self): return _Loc(self)
    @property
    def iloc(self): return _ILoc(self)
    def __getattr__(self, k):
        try:
            return self._cols[k]
        except KeyError:
            raise AttributeError(k)
    def __setitem__(self, k, v):
        self._cols[k] = _col(v)
        self._n = len(self._cols[k])
    def copy(self):
        return Frame({k: _np.asarray(v).copy() for k, v in self._cols.items()})
    def __getitem__(self, k):
        if isinstance(k, str):
            return self._cols[k]
        if isinstance(k, _np.ndarray) and k.dtype == bool:
            return Frame({c: v[k] for c, v in self._cols.items()})
        raise TypeError(f"Frame[[{type(k).__name__}]] no soportado por el shim")
    def __contains__(self, k):
        return k in self._cols
    def __iter__(self):
        return iter(self._cols)
    def __len__(self): return self._n
    @property
    def columns(self): return list(self._cols)
    def round(self, n=0):
        return Frame({k: _np.round(_np.asarray(v), n) if v.dtype == _np.float64 else v
                      for k, v in self._cols.items()})


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        rd = _csv.reader(fh)
        head = next(rd)
        rows = [r for r in rd if r]
    cols = {k: [] for k in head}
    for r in rows:
        for k, v in zip(head, r):
            cols[k].append(v)
    out = {}
    for k, v in cols.items():
        try:
            out[k] = [float(x) if x not in ("", "nan") else float("nan") for x in v]
        except ValueError:
            out[k] = v
    return Frame(out)


def concat(frames, ignore_index=False):
    cols, order = {}, []
    for f in frames:
        for k in f.columns:
            if k not in cols:
                order.append(k)
                cols[k] = []
    for f in frames:
        lens = {len(_np.asarray(f._cols[v])) for v in f.columns}
        ln = max(lens)
        for k in order:
            if k in f._cols:
                cols[k].append(_np.asarray(f._cols[k]))
            else:
                cols[k].append(_np.full(ln, _np.nan))
    return Frame({k: _np.concatenate(v) for k, v in cols.items()})
