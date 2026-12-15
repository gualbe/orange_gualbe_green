# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Los algoritmos del registro con datos corrientes que hacen fallar a otros."""
from _util import check, fin, tabla

import pickle

import numpy as np
import scipy.sparse as sp
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table

from orangecontrib.orange_gualbe_green.core.algorithms import FAMILIES, Profile, algorithms, get
from orangecontrib.orange_gualbe_green.core.metrics import classification, regression

for tarea in ("classification", "regression"):
    claves = [a.key for a in algorithms(tarea)]
    check(len(set(claves)) == len(claves) >= 12, "%s: %d algoritmos" % (tarea, len(claves)))
    check(all(a.family in FAMILIES for a in algorithms(tarea)), tarea + ": familias conocidas")
    check(sum(a.baseline for a in algorithms(tarea)) == 1, tarea + ": una referencia")

casos = {"mixto con ausentes": tabla(600, "c"), "binario": tabla(600, "c", 1, 2),
         "clase ausente": tabla(600, "c", 2, hueco=True)}
t = tabla(600, "c", 3, ausentes=0)
casos["disperso"] = Table.from_numpy(t.domain, sp.csr_matrix(t.X), t.Y)
rng = np.random.RandomState(0)
at = list(t.domain.attributes[:4]) + [
    DiscreteVariable("muchas", values=tuple("v%d" % i for i in range(400))),
    ContinuousVariable("fija")]
x = np.column_stack([t.X[:, :4], rng.randint(0, 400, 600), np.ones(600)])
casos["400 categorías y columna fija"] = Table.from_numpy(
    Domain(at, t.domain.class_var), x, t.Y)
for nombre, datos in casos.items():
    k = len(datos.domain.class_var.values)
    for a in algorithms("classification"):
        try:
            m = a.learner()(datos[:450])
            v, p = m(datos[450:], m.ValueProbs)
            m2 = pickle.loads(pickle.dumps(m))
            bien = p.shape == (150, k) and np.allclose(p.sum(1), 1, atol=1e-4) \
                and set(v) <= set(np.unique(datos.Y)) \
                and np.array_equal(m2(datos[450:]), v)
            check(bien, "%s: %s" % (nombre, a.name))
        except Exception as e:  # pylint: disable=broad-except
            check(False, "%s: %s: %s" % (nombre, a.name, e))

base, grande = tabla(600, "r"), tabla(600, "r")
grande = Table.from_numpy(grande.domain, grande.X, grande.Y * 1e6 + 1e9)
for a in algorithms("regression"):
    r = []
    for datos in (base, grande):
        m = a.learner()(datos[:450])
        r.append(regression(datos.Y[450:], m(datos[450:]))["r2"])
    check(abs(r[0] - r[1]) < .08, "%s: no depende de las unidades del objetivo (%.2f, %.2f)"
          % (a.name, *r))
check(min(r) > -1, "R² recortado")

# límites
p = Profile(50_000, 10, 10, 2)
check(get("classification", "svm_rbf").refusal(p) is not None, "SVM rechaza 50.000 filas")
check(get("classification", "hist_gb").refusal(p) is None, "Histogram GB las admite")
p = Profile(1000, 5, 9000, 2)
check(get("classification", "logistic").refusal(p) is not None
      and get("classification", "catboost").refusal(p) is None,
      "límite de columnas codificadas solo a quien codifica")

# métricas frente a scikit-learn
from sklearn import metrics as sk
y, g = rng.randint(0, 4, 500), rng.randint(0, 4, 500)
g = np.where(rng.uniform(size=500) < .5, y, g)
q = rng.dirichlet(np.ones(4), 500)
c = classification(y, g, q)
check(np.isclose(c["mcc"], sk.matthews_corrcoef(y, g)) and np.isclose(
    c["balanced_accuracy"], sk.balanced_accuracy_score(y, g)) and np.isclose(
        c["auc"], sk.roc_auc_score(y, q, multi_class="ovr", average="weighted")),
      "métricas de clasificación")
y = rng.normal(size=300) * 1e8
g = y + rng.normal(size=300) * 3e7
check(np.isclose(regression(y, g)["r2"], sk.r2_score(y, g)), "R²")
fin()
