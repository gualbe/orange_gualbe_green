# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Copias, casi copias y familias de conjuntos de datos.

* ``fingerprint``: igual solo si los datos son los mismos, aunque cambien los nombres, el
  orden de las columnas o el de las categorías.
* ``sketch`` y ``likeness``: reconocen otra muestra de los mismos datos (las copias
  «seed_N» de OpenML) comparando la forma de cada columna.
* ``family_key`` y ``group_families``: con los nombres y tamaños, antes de descargar nada.
"""
import hashlib
import re

import numpy as np

from .dataset import sample_rows, target

SKETCH_ROWS = 5000
SKETCH_COLUMNS = 64
_LEVELS = np.linspace(.05, .95, 10)


def fingerprint(table):
    x = table.X.tocsc() if hasattr(table.X, "tocsc") else table.X
    digests = []
    for j, a in enumerate(table.domain.attributes):
        column = x[:, j].toarray().reshape(-1) if hasattr(x, "tocsc") else x[:, j]
        digests.append(_digest(column, a.is_discrete))
    y = _digest(target(table), table.domain.class_var.is_discrete)
    whole = hashlib.sha256(("%d|%d|" % (len(table), len(digests))).encode())
    for d in sorted(digests):
        whole.update(d)
    whole.update(y)
    return whole.hexdigest()


def _digest(column, discrete):
    column = np.array(column, dtype=np.float64)
    column[np.isnan(column)] = np.nan      # una sola representación del desconocido
    column += 0.0                          # -0 y 0 son iguales
    if discrete:
        known = ~np.isnan(column)
        # las categorías se numeran según aparecen: su orden y su nombre no importan
        _, first, inverse = np.unique(column[known], return_index=True, return_inverse=True)
        rank = np.empty(len(first))
        rank[np.argsort(first)] = np.arange(len(first))
        column[known] = rank[inverse.reshape(-1)]
    return hashlib.sha256((b"d" if discrete else b"c") + column.tobytes()).digest()


def sketch(table, seed=0):
    """Resumen de cada columna: cuantiles estandarizados o frecuencias ordenadas."""
    attributes = table.domain.attributes
    columns = sample_rows(len(attributes), SKETCH_COLUMNS, seed)
    columns = np.arange(len(attributes)) if columns is None else columns
    rows = sample_rows(len(table), SKETCH_ROWS, seed)
    x = table.X if rows is None else table.X[rows]
    x = np.asarray((x[:, columns]).toarray() if hasattr(x, "toarray") else x[:, columns],
                   dtype=float)
    out = [_shape(x[:, i], attributes[j].is_discrete) for i, j in enumerate(columns)]
    y = target(table)
    y = y if rows is None else y[rows]
    return {"columns": len(attributes), "shapes": out,
            "target": _shape(y, table.domain.class_var.is_discrete)}


def _shape(column, discrete):
    known = column[np.isfinite(column)]
    missing = 1 - len(known) / max(len(column), 1)
    if not len(known):
        return [2, round(missing, 3)]
    if discrete:
        share = np.sort(np.unique(known, return_counts=True)[1])[::-1] / len(known)
        share = np.concatenate([share[:10], np.zeros(max(10 - len(share), 0))])
        return [1, round(missing, 3), *np.round(share, 3).tolist()]
    q = np.quantile(known, _LEVELS)
    middle, width = np.median(known), q[-1] - q[0]
    if not width > 0:
        return [0, round(missing, 3), *([0.0] * len(q))]
    return [0, round(missing, 3), *np.round((q - middle) / width, 3).tolist()]


def likeness(a, b, tolerance=.04):
    """Parte de las columnas de un conjunto que tienen pareja en el otro (0 a 1).

    Dos muestras de los mismos datos dan más de 0,8. Una columna sin forma propia (casi
    uniforme o constante) se parece a muchas: por eso además debe coincidir el objetivo.
    """
    if a["columns"] != b["columns"] or not _close(a["target"], b["target"], 2 * tolerance):
        return 0.0
    left, hits = list(b["shapes"]), 0
    for s in a["shapes"]:
        for i, o in enumerate(left):
            if _close(s, o, tolerance):
                hits += 1
                del left[i]
                break
    return hits / max(len(a["shapes"]), 1)


def _close(s, o, tolerance):
    if s[0] != o[0] or len(s) != len(o):
        return False
    return max(abs(p - q) for p, q in zip(s[1:], o[1:])) <= tolerance


# -- por nombre -----------------------------------------------------------------------

# Colecciones en las que muchos conjuntos son el mismo fenómeno con otros parámetros.
_COLLECTIONS = (
    (r"^forex", "forex"),
    (r"^(fri|friedman)[_\-]?c?\d", "friedman"),
    (r"^bng[_\-(]", "bng"),
    (r"^(autouniv|au\d+[_\-])", "autouniv"),
    (r"^(rbf|led|waveform|hyperplane|agrawal|sea|stagger|randomrbf)", None),
    (r"^gametes", "gametes"),
    (r"^feynman", "feynman"),
    (r"^strogatz", "strogatz"),
    (r"^(qsar[_\-]tid|chembl|mtp)", "qsar-tid"),
    (r"^(mfeat|multiple[_\-]features)", "mfeat"),
    (r"^(monks?[_\-]?problems?|monk)", "monks"),
    (r"^(kc\d|pc\d|cm1|jm1|mc\d|mw1|ar\d$|nasa)", "nasa-defects"),
    (r"^(bank\d+[a-z]+)", "bank-sim"),
    (r"^(puma\d+[a-z]+)", "puma"),
    (r"^(kin\d+[a-z]+)", "kin"),
    (r"^(cpu[_\-]?act|cpu[_\-]?small|compactiv)", "cpu-act"),
    (r"^(wine[_\-]?quality|winequality)", "wine-quality"),
    (r"^(oil|oes\d+|scm\d+d|rf\d$|atp\d+d)", None),
)
_NOISE = (
    (r"_seed_\d+.*$", ""), (r"[_\-]nrows_\d+.*$", ""), (r"\.(csv|arff|tsv|data)$", ""),
    (r"^\d+_", ""),                              # PMLB antepone el id de OpenML
    (r"[_\-(]*(version|ver|v)[_\-]?\d+\)?$", ""), (r"\(\d+\)$", ""),
    (r"[_\-](binary|binarized|reproduced|cleaned|dataset|data|train|test|small|big|"
     r"reg|regression|classification|clf|seed)$", ""),
)
_ALIASES = {
    "breast-w": "breast-cancer-wisconsin", "wdbc": "breast-cancer-wisconsin-diagnostic",
    "credit-g": "german-credit", "german": "german-credit", "credit-a": "credit-approval",
    "australian": "credit-approval", "crx": "credit-approval", "diabetes": "pima-diabetes",
    "pima": "pima-diabetes", "boston": "boston-housing", "housing": "boston-housing",
    "churn": "telecom-churn", "adult": "census-income", "census": "census-income",
    "covertype": "cover-type", "satimage": "satellite", "sat": "satellite",
    "california": "california-housing", "house-16h": "house-census",
    "house-8l": "house-census", "optdigits": "digits-optical", "pendigits": "digits-pen",
}


def family_key(name):
    """Nombre del fenómeno al que parece pertenecer un conjunto."""
    text = re.sub(r"\s+", "_", str(name).strip().lower())
    for pattern, replacement in _NOISE:
        text = re.sub(pattern, replacement, text)
    for pattern, family in _COLLECTIONS:
        found = re.match(pattern, text)
        if found:
            return family or found.group(1)
    text = re.sub(r"[_\-.\s()]+", "-", text).strip("-")
    short = re.sub(r"-?\d+$", "", text)
    text = short if len(short) >= 3 else text
    return _ALIASES.get(text, text) or str(name).lower()


def group_families(entries):
    """Familia de cada ficha ``(nombre, filas, columnas, clases)``.

    Junta las que comparten nombre de familia y las que, con nombres distintos, tienen
    exactamente el mismo tamaño y no es un tamaño corriente: suele ser el mismo conjunto
    publicado en dos sitios.
    """
    parent = {}

    def find(k):
        while parent.setdefault(k, k) != k:
            k = parent[k]
        return k

    keys = [family_key(e[0]) for e in entries]
    sizes = {}
    for key, (_, rows, columns, classes) in zip(keys, entries):
        find(key)
        if rows and columns and rows % 50 and rows > 100:      # 1000 × 10 no identifica nada
            sizes.setdefault((rows, columns, classes or 0), set()).add(key)
    for same in sizes.values():
        if 1 < len(same) <= 4:
            first, *rest = sorted(same)
            for k in rest:
                a, b = sorted((find(first), find(k)))
                parent[b] = a
    return [find(k) for k in keys]
