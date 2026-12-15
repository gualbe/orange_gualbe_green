# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lectores de los formatos de las fuentes, hasta una tabla de Orange.

No se usa pickle ni se ejecuta nada del archivo. Los textos libres y las fechas no los usa
ningún algoritmo: se quitan y se apunta cuántos.
"""
import csv
import gzip
import io
import re

import numpy as np
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table

from ...i18n import LocalizedError
from ..dataset import CLASSIFICATION, REGRESSION

MAX_CELLS = 200_000_000
MAX_TEXT_MB = 2048            # texto descomprimido
MAX_LEVELS = 100              # categorías que se aceptan en una columna de texto
MAX_ID_SHARE = .5             # categorías por fila a partir de las que es un identificador


class ReadError(LocalizedError):
    """El archivo no se puede leer (el mensaje dice por qué)."""


def read_bytes(path):
    """Contenido del archivo, descomprimido si es gzip, con límite de tamaño."""
    limit = MAX_TEXT_MB * 2 ** 20
    with open(path, "rb") as f:
        packed = f.read(2) == b"\x1f\x8b"
        f.seek(0)
        stream = gzip.GzipFile(fileobj=f) if packed else f
        try:
            data = stream.read(limit + 1)
        except (OSError, EOFError) as e:
            raise ReadError("The file is damaged.") from e
    if len(data) > limit:
        raise ReadError("The file takes more than {} MB once decompressed.", MAX_TEXT_MB)
    return data


def _decode(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


# -- ARFF -----------------------------------------------------------------------------

_ATTRIBUTE = re.compile(
    r"@attribute\s+(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|(\S+?))(?:\s+|(?=\{))(.+)$",
    re.I | re.S)


def _unescape(text):
    return re.sub(r"\\(.)", r"\1", text)


def parse_header(text):
    """``([(nombre, tipo, categorías)], posición de los datos)`` de un ARFF."""
    attributes, position = [], 0
    for line in io.StringIO(text):
        position += len(line)
        clean = line.strip()
        if not clean or clean.startswith("%"):
            continue
        low = clean.lower()
        if low.startswith("@data"):
            if not attributes:
                break
            return attributes, position
        if low.startswith("@attribute"):
            found = _ATTRIBUTE.match(clean)
            if not found:
                raise ReadError("The ARFF header cannot be read: {}.", clean[:80])
            name = next(g for g in found.groups()[:3] if g is not None)
            kind = found.group(4).strip()
            if kind.startswith("{"):
                inner = kind[1:kind.rfind("}")] if "}" in kind else kind[1:]
                attributes.append((_unescape(name), "nominal", _values(inner)))
            else:
                word = kind.split()[0].lower()
                attributes.append((_unescape(name), {
                    "numeric": "numeric", "real": "numeric", "integer": "numeric",
                    "date": "date", "string": "string"}.get(word, "unknown"), None))
    raise ReadError("This is not an ARFF file.")


def _values(text):
    out = []
    for quoted, double, plain in re.findall(
            r"\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|([^,]+))\s*(?:,|$)", text):
        out.append(_unescape(quoted or double) if quoted or double else plain.strip())
    return list(dict.fromkeys(out))


def read_arff(data, target, task, ignore=(), name=""):
    """Tabla de un ARFF denso o disperso. ``data``: bytes."""
    import pandas as pd
    text = _decode(data)
    attributes, start = parse_header(text)
    body = text[start:]
    del text
    if re.match(r"(\s*(%[^\n]*)?\n)*\s*\{", body):
        frame = _sparse_rows(body, attributes)
    else:
        if body.startswith("%") or "\n%" in body:
            body = "".join(l for l in io.StringIO(body) if not l.startswith("%"))
        lines = body.count("\n") + 1
        if lines * len(attributes) > MAX_CELLS:
            raise ReadError("The data is too large: more than {} cells.", MAX_CELLS)
        sample = body[:200_000]
        quote = "'" if sample.count("'") > sample.count('"') else '"'
        options = dict(header=None, names=range(len(attributes)), index_col=False,
                       skipinitialspace=True, keep_default_na=False, na_values=["?"],
                       quotechar=quote, escapechar="\\" if "\\" in sample else None,
                       engine="c")
        kinds = {i: (np.float64 if a[1] == "numeric" else str)
                 for i, a in enumerate(attributes)}
        try:
            try:
                frame = pd.read_csv(io.StringIO(body), dtype=kinds, **options)
            except ValueError:           # un texto en una columna numérica
                frame = pd.read_csv(io.StringIO(body), dtype=str, **options)
        except (ValueError, csv.Error) as e:
            raise ReadError("The file cannot be read: {}.", str(e)[:200]) from e
    frame.columns = _unique([a[0] for a in attributes])
    kinds = {c: (a[1], a[2]) for c, a in zip(frame.columns, attributes)}
    return to_table(frame, target, task, kinds, ignore, name)


def _unique(names):
    seen, out = {}, []
    for n in names:
        seen[n] = seen.get(n, 0) + 1
        out.append(n if seen[n] == 1 else "%s (%d)" % (n, seen[n]))
    return out


def _sparse_rows(body, attributes):
    """ARFF disperso. Lo que no aparece vale 0, o la primera categoría."""
    import pandas as pd
    rows = [r for r in (l.strip() for l in io.StringIO(body)) if r and not r.startswith("%")]
    n, p = len(rows), len(attributes)
    if n * p > MAX_CELLS:
        raise ReadError("The data is too large: more than {} cells.", MAX_CELLS)
    columns = [np.zeros(n) if a[1] == "numeric" else
               np.full(n, a[2][0] if a[2] else None, dtype=object) for a in attributes]
    pair = re.compile(r"\s*(\d+)\s+(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|([^,}]+))")
    for i, row in enumerate(rows):
        for at, single, double, plain in pair.findall(row):
            j = int(at)
            if j >= p:
                raise ReadError("The file is damaged.")
            value = _unescape(single or double) if single or double else plain.strip()
            if value == "?":
                columns[j][i] = np.nan if attributes[j][1] == "numeric" else None
            elif attributes[j][1] == "numeric":
                try:
                    columns[j][i] = float(value)
                except ValueError:
                    columns[j][i] = np.nan
            else:
                columns[j][i] = value
    return pd.DataFrame(dict(enumerate(columns)))


# -- texto delimitado -----------------------------------------------------------------

def read_delimited(data, target, task, separator=",", kinds=None, ignore=(), name=""):
    """Tabla de un CSV o TSV con cabecera. ``kinds``: columna -> ``nominal``/``numeric``."""
    import pandas as pd
    header = data[:data.find(b"\n") + 1 or len(data)].count(separator.encode()) + 1
    if (data.count(b"\n") + 1) * header > MAX_CELLS:
        raise ReadError("The data is too large: more than {} cells.", MAX_CELLS)
    try:
        frame = pd.read_csv(io.StringIO(_decode(data)), sep=separator, low_memory=False,
                            na_values=["?", ""], skipinitialspace=True)
    except (ValueError, csv.Error) as e:
        raise ReadError("The file cannot be read: {}.", str(e)[:200]) from e
    frame.columns = _unique([str(c).strip() for c in frame.columns])
    full = {}
    for c in frame.columns:
        kind = (kinds or {}).get(c)
        if kind is None:
            kind = "numeric" if frame[c].dtype.kind in "biuf" else "string"
        full[c] = (kind, None)
    return to_table(frame, target, task, full, ignore, name)


# -- tabla ----------------------------------------------------------------------------

def to_table(frame, target, task, kinds, ignore=(), name=""):
    """DataFrame con los tipos de cada columna -> tabla de Orange con un objetivo."""
    import pandas as pd
    if target not in frame.columns:
        raise ReadError("The target column {} is not in the file.", str(target)[:80])
    n = len(frame)
    attributes, columns, dropped = [], [], 0
    for c in frame.columns:
        if c == target or c in ignore:
            continue
        kind, values = kinds.get(c, ("string", None))
        series = frame[c]
        if kind == "numeric":
            attributes.append(ContinuousVariable(str(c)))
            columns.append(pd.to_numeric(series, errors="coerce").to_numpy(dtype=float))
            continue
        if kind in ("date", "unknown"):
            dropped += 1
            continue
        if kind == "string":
            levels = series.nunique()
            if levels > min(MAX_LEVELS, max(n ** .7, 2)):
                dropped += 1
                continue
        codes, found = _codes(series, values)
        # casi un valor por fila es un identificador, lo declare como lo declare la fuente
        if not len(found) or len(found) > max(MAX_LEVELS, n * MAX_ID_SHARE):
            dropped += 1
            continue
        attributes.append(DiscreteVariable(str(c), values=tuple(found)))
        columns.append(codes)
    if not attributes:
        raise ReadError("The file has no features that can be used.")
    goal = frame[target]
    if task == REGRESSION:
        y = pd.to_numeric(goal, errors="coerce").to_numpy(dtype=float)
        variable = ContinuousVariable(str(target))
    elif task == CLASSIFICATION:
        y, found = _codes(goal, None)
        if len(found) > max(1000, n // 5):
            raise ReadError("The target has too many different values to be a class.")
        variable = DiscreteVariable(str(target), values=tuple(found))
    else:
        raise ReadError("The task of the dataset is unknown.")
    table = Table.from_numpy(Domain(attributes, variable), np.column_stack(columns), y)
    table.name = name
    table.attributes["dropped_columns"] = dropped
    return table


def _codes(series, values):
    """Códigos y categorías que aparecen de verdad, en el orden declarado si lo hay."""
    import pandas as pd
    if series.dtype.kind == "f" and (series.dropna() % 1 == 0).all():
        series = series.astype("Int64")          # 1.0 -> «1»
    text = series.astype("string").str.strip()
    codes, found = pd.factorize(text, sort=True)
    found = [str(v) for v in found]
    if values:
        place = {v: i for i, v in enumerate(values)}
        order = sorted(range(len(found)), key=lambda i: place.get(found[i], len(place) + i))
        rank = np.empty(len(found), dtype=int)
        rank[order] = np.arange(len(found))
        codes = np.where(codes < 0, -1, rank[codes]) if len(found) else codes
        found = [found[i] for i in order]
    else:
        try:
            order = sorted(range(len(found)), key=lambda i: float(found[i]))
            rank = np.empty(len(found), dtype=int)
            rank[order] = np.arange(len(found))
            codes = np.where(codes < 0, -1, rank[codes]) if len(found) else codes
            found = [found[i] for i in order]
        except ValueError:
            pass
    codes = np.asarray(codes, dtype=float)
    codes[codes < 0] = np.nan
    return codes, found
