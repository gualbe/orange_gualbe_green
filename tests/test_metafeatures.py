# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Meta-características: invariancia, casos límite, reproducibilidad, tiempo y memoria."""
from _util import check, fin, lanza, tabla

import resource
import sys
import time

import numpy as np
import scipy.sparse as sp
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table

from orangecontrib.orange_gualbe_green.core.dataset import (DatasetError, prepare,
                                                            sample_rows, stratified_sample)
from orangecontrib.orange_gualbe_green.core.metafeatures import FEATURES, extract, feature_keys


def iguales(a, b, tol=1e-6):
    malas = [k for k in a.values if not np.isclose(a.values[k], b.values[k], atol=tol, rtol=tol,
                                                   equal_nan=True)]
    return not malas, malas


for tarea, nombre in (("c", "classification"), ("r", "regression")):
    t = tabla(900, tarea)
    m = extract(t)
    check(m.task == nombre and tuple(m.values) == feature_keys(nombre), nombre + ": claves y orden")
    check(all(np.isfinite(v) for v in m.values.values()), nombre + ": sin NaN en datos normales")
    check(iguales(m, extract(t), 0)[0], nombre + ": se repite exactamente")
    x = t.X.copy()
    x[:, :4] = x[:, :4] * [1e6, 1e-7, 3, 1e3] + [5, 0, 1e3, 1e4]
    y = t.Y * 1e5 + 3e6 if tarea == "r" else t.Y
    ok, malas = iguales(m, extract(Table.from_numpy(t.domain, x, y)), 1e-5)
    check(ok, nombre + ": no depende de la escala %s" % malas)
    ok, malas = iguales(m, extract(Table.from_numpy(t.domain, sp.csr_matrix(np.nan_to_num(t.X)), t.Y)))
    denso = extract(Table.from_numpy(t.domain, np.nan_to_num(t.X), t.Y))
    ok, malas = iguales(denso, extract(Table.from_numpy(t.domain, sp.csr_matrix(
        np.nan_to_num(t.X)), t.Y)))
    check(ok, nombre + ": igual con datos dispersos %s" % malas)
    sin = extract(t, landmarks=False)
    check(not any(k.startswith("mark_") for k in sin.values)
          and all(sin.values[k] == m.values[k] for k in sin.values), nombre + ": sin referencias")

check(set(feature_keys("classification")) != set(feature_keys("regression")),
      "cada tarea tiene sus meta-características")
check(all(set(f.label) == {"en", "es"} for f in FEATURES), "etiquetas en los dos idiomas")

# relación con el objetivo: lo que mide tiene que notarse
rng = np.random.RandomState(0)
x = rng.normal(size=(2000, 5))
d = Domain([ContinuousVariable("x%d" % i) for i in range(5)], ContinuousVariable("y"))
lineal = extract(Table.from_numpy(d, x, x[:, 0] * 2 + x[:, 1])).values
curva = extract(Table.from_numpy(d, x, x[:, 0] ** 2)).values
ruido = extract(Table.from_numpy(d, x, rng.normal(size=2000))).values
check(lineal["mark_linear"] > .95 and curva["mark_linear"] < .1, "modelo lineal rápido")
check(curva["nonlinear_gap"] > 5 * lineal["nonlinear_gap"], "parte no lineal")
check(ruido["informative_share"] == 0 and ruido["info_max"] < .02, "el ruido no informa")

# casos límite
d1 = Domain([ContinuousVariable("k")], DiscreteVariable("y", values=("a", "b")))
raro = extract(Table.from_numpy(d1, np.ones((50, 1)), np.arange(50) % 2))
check(raro.values["constant_columns"] == 1, "una sola columna, y constante")
vacia = extract(Table.from_numpy(d1, np.full((50, 1), np.nan), np.arange(50) % 2))
check(vacia.values["missing_share"] == 1, "una columna sin ningún valor")
enorme = extract(Table.from_numpy(d, x * 1e200, x[:, 0] * 1e250))
check(np.isfinite(enorme.values["corr_mean"]) and enorme.values["mark_linear"] > .9,
      "valores enormes sin desbordar")
dinf = x.copy()
dinf[3, 2] = np.inf
check(np.isfinite(extract(Table.from_numpy(d, dinf, x[:, 0])).values["skew_median"]),
      "un infinito cuenta como desconocido")
muchas = np.arange(400) % 100
dc = Domain([ContinuousVariable("x")], DiscreteVariable("y", values=tuple(map(str, range(100)))))
check(extract(Table.from_numpy(dc, rng.normal(size=(400, 1)), muchas)).values["log_classes"] == 2,
      "cien clases")

# preparación
t = tabla(300, "c")
y = t.Y.copy()
y[:7] = np.nan
y[7:9] = 2
t2 = Table.from_numpy(t.domain, t.X, y)
p = prepare(t2, min_class_rows=5)
check(dict(p.notes)["missing_target"] == 7 and len(p) == 293, "quita filas sin objetivo")
y = np.where(np.arange(300) < 3, 2., np.arange(300) % 2)
p = prepare(Table.from_numpy(t.domain, t.X, y), min_class_rows=5)
check(dict(p.notes) == {"rare_classes": 1, "rare_class_rows": 3}, "quita clases diminutas")
p = prepare(tabla(5000, "c"), max_rows=1000)
check(abs(len(p) - 1000) <= 3 and dict(p.notes)["sampled_from"] == 5000, "limita las filas")
lanza(DatasetError, lambda: prepare(Table.from_numpy(t.domain, t.X, np.zeros(300))),
      "rechaza un objetivo constante")
lanza(DatasetError, lambda: prepare(t[:5]), "rechaza menos de 10 filas")
lanza(DatasetError, lambda: prepare(t.transform(Domain(t.domain.attributes))),
      "rechaza una tabla sin objetivo")
y = np.r_[np.zeros(99_000), np.ones(1000)]
s = stratified_sample(y, 1000)
check(abs(y[s].mean() - .01) < .002 and (np.diff(s) > 0).all(), "muestra estratificada")
check(list(sample_rows(10, 3)) == list(sample_rows(10, 3)) and sample_rows(5, 5) is None
      and len(sample_rows(10_000_000, 100)) == 100, "muestra simple")

# el límite de hilos se repone aunque dos hilos entren y salgan cruzados
from threadpoolctl import threadpool_info
from orangecontrib.orange_gualbe_green.core.threads import one_thread
hilos = lambda: sorted((i["filepath"], i["num_threads"]) for i in threadpool_info())
antes = hilos()
uno, dos = one_thread(), one_thread()
uno.__enter__()
dos.__enter__()
dentro = {n for _, n in hilos()}
uno.__exit__(None, None, None)
dos.__exit__(None, None, None)
check(dentro == {1} and hilos() == antes, "el límite de hilos se repone")

# objetivo de la petición: 1 millón de filas × 50 columnas en menos de 2 s
n, p = 1_000_000, 50
x = rng.standard_normal((n, p))
x[:, :10] = rng.randint(0, 12, (n, 10))
at = [DiscreteVariable("d%d" % i, values=tuple(map(str, range(12)))) for i in range(10)] + [
    ContinuousVariable("x%d" % i) for i in range(40)]
for variable, y in ((DiscreteVariable("y", values=tuple("ab")), (x[:, 20] > 0).astype(float)),
                    (ContinuousVariable("y"), x[:, 20] + x[:, 21] ** 2)):
    grande = Table.from_numpy(Domain(at, variable), x, y)
    unidad = 2 ** 20 if sys.platform == "darwin" else 2 ** 10
    antes = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / unidad
    t0 = time.perf_counter()
    extract(grande)
    segundos = time.perf_counter() - t0
    extra = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / unidad - antes
    check(segundos < 2 and extra < 400, "1.000.000 × 50: %.2f s y %.0f MB más" % (segundos, extra))

fin()
