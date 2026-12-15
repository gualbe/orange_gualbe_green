# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Copias, casi copias y familias; energía y CO₂."""
from _util import check, fin, tabla

import numpy as np
from Orange.data import DiscreteVariable, Domain, Table

from orangecontrib.orange_gualbe_green.core.energy import CARBON, POWER, EnergyModel
from orangecontrib.orange_gualbe_green.core.similarity import (family_key, fingerprint,
                                                               group_families, likeness, sketch)

t = tabla(800, "c")
f = fingerprint(t)
at = t.domain.attributes
check(fingerprint(t.transform(Domain(at[::-1], t.domain.class_var))) == f, "otro orden de columnas")
c = at[4]
c2 = DiscreteVariable("otro", values=tuple(v.upper() for v in c.values[::-1]))
x = t.X.copy()
x[:, 4] = 4 - x[:, 4]
d = Domain([a.renamed("n_" + a.name) if a is not c else c2 for a in at], t.domain.class_var)
check(fingerprint(Table.from_numpy(d, x, t.Y)) == f, "otros nombres y orden de categorías")
x = t.X.copy()
x[0, 0] += 1e-9
check(fingerprint(Table.from_numpy(t.domain, x, t.Y)) != f, "un solo valor distinto")

grande = tabla(8000, "c", 7)
rng = np.random.RandomState(0)
a, b = (grande[np.sort(rng.permutation(8000)[:3000])] for _ in range(2))
otro = tabla(3000, "c", 8, clases=4)
check(likeness(sketch(a), sketch(b)) > .8, "dos muestras de los mismos datos se reconocen")
check(likeness(sketch(a), sketch(otro)) == 0, "otro objetivo, otro conjunto")

iguales = [("credit-g", "German Credit", "credit_g", "dataset_31_credit-g") [:3],
           ("FOREX_audcad-day-High", "FOREX_eurusd-hour-Close"),
           ("guillermo_seed_0_nrows_2000", "guillermo_seed_3_nrows_2000", "guillermo"),
           ("579_fri_c0_250_5", "fri_c4_1000_100"), ("mfeat-factors", "mfeat-pixel"),
           ("wine-quality-white", "wine_quality"), ("kc1", "pc4", "jm1")]
for g in iguales:
    k = {family_key(n) for n in g}
    check(len(k) == 1, "misma familia: %s -> %s" % (", ".join(g), k))
distintos = ["iris", "wine", "adult", "har", "car", "cars", "vowel", "letter", "sonar", "yeast"]
check(len({family_key(n) for n in distintos}) == len(distintos), "familias distintas")
g = group_families([("magic", 19020, 10, 2), ("MagicTelescope", 19020, 10, 2),
                    ("a", 1000, 10, 2), ("b", 1000, 10, 2)])
check(g[0] == g[1] and g[2] != g[3], "mismo tamaño poco corriente, misma familia")

m = EnergyModel(watts_per_core=10, carbon_intensity=200)
check(np.isclose(m.kwh(3600), .01) and np.isclose(m.grams(m.kwh(3600)), 2), "energía y CO₂")
check(np.isclose(m.kwh(3600, 3600, 1024) - m.kwh(3600), .3725 / 1000), "memoria")
check(m.kwh(np.array([0., 3600.])).shape == (2,), "admite vectores")
check(all(p.source and p.watts > 0 and set(p.label) == {"en", "es"} for p in POWER.values())
      and all(v > 0 for v, _ in CARBON.values()), "todo valor lleva su fuente")
e = EnergyModel.preset("desktop", "ES")
check(e.watts_per_core == 8.13 and e.carbon_intensity == 154 and "2025" in e.carbon_source, "perfiles")
fin()
