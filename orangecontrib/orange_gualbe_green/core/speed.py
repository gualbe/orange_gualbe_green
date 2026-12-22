# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Velocidad del ordenador, con un trabajo corto y siempre igual.

Los tiempos se guardan en segundos de un ordenador de referencia (velocidad 1), así se
pueden juntar medidas de ordenadores distintos y predecir los del usuario. Cada experimento
se mide además justo antes y después, porque la velocidad real depende de la carga y del
núcleo que le toque.
"""
import time

import numpy as np

# Segundos de cada parte en el ordenador de referencia: Apple M4 Max, un núcleo de
# rendimiento, Orange 3.40 (Python 3.11, scikit-learn 1.8). Medido el 2026-12-22 con el
# ordenador en reposo: mediana de 16 procesos, que entre ellos difieren un 0,5 %.
REFERENCE = {"tree": 0.00706, "sort": 0.00814, "matrix": 0.00126, "python": 0.00355}
REFERENCE_NAME = "Apple M4 Max"


def _parts():
    from sklearn.tree import DecisionTreeRegressor
    rs = np.random.RandomState(0)
    x = rs.rand(2500, 8).astype(np.float32)
    y = x[:, 0] + x[:, 1] * x[:, 2] + .1 * rs.rand(2500)
    column = rs.rand(150_000)
    a = rs.rand(600, 600)

    def tree():
        DecisionTreeRegressor(min_samples_leaf=2, random_state=0).fit(x, y)

    def sort():
        order = np.argsort(column)
        np.cumsum(column[order])

    def matrix():
        # sin BLAS: en algunos ordenadores usa un coprocesador que los algoritmos no usan
        np.einsum("ij,ij->j", a, a[::-1])
        np.exp(-np.abs(a)).sum(0)
        (a * a + a).max(1)

    def python():
        total = 0
        for i in range(200_000):
            total += i & 7
        return total

    return {"tree": tree, "sort": sort, "matrix": matrix, "python": python}


def raw(rounds=6):
    """Segundos de CPU de cada parte (el menor de ``rounds`` intentos)."""
    out = {}
    for name, run in _parts().items():
        best = np.inf
        for _ in range(rounds):
            t = time.process_time()
            run()
            best = min(best, time.process_time() - t)
        out[name] = best
    return out


def measure(rounds=6):
    """Velocidad respecto a la referencia: 2 = el doble de rápido."""
    logs = [np.log(REFERENCE[k] / max(v, 1e-6)) for k, v in raw(rounds).items()]
    return float(np.exp(np.mean(logs)))
