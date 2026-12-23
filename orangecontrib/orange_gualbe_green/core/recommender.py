# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Modelos de recomendación.

Un bosque de árboles muy aleatorios (ExtraTrees) aprende qué conjuntos de la base se
comportan igual: los que caen en las mismas hojas que el conjunto nuevo reciben un peso, y
con esos pesos se calcula todo lo demás. De ahí salen, sin más modelos:

* la pérdida esperada de cada algoritmo respecto al mejor, en cualquier métrica guardada, y
  su intervalo;
* el riesgo de fallo (un fallo es un dato aparte, no una nota de 0);
* el tiempo, corrigiendo con esos vecinos una ley de potencias en filas y columnas;
* los conjuntos parecidos que justifican la recomendación.

El bosque se guarda como vectores de numpy (sin pickle) y se recorre aquí, así que un modelo
guardado no depende de la versión de scikit-learn.
"""
from dataclasses import dataclass, field

import numpy as np

from ..i18n import LocalizedError
from .dataset import CLASSIFICATION, REGRESSION
from .threads import one_thread

# Métrica principal de cada tarea y las demás que se pueden elegir. Todas: mayor es mejor.
METRICS = {
    CLASSIFICATION: ("mcc", "balanced_accuracy", "auc", "accuracy"),
    REGRESSION: ("r2", "nrmse_score", "nmae_score"),
}
PRIMARY = {t: m[0] for t, m in METRICS.items()}

# Las referencias baratas (landmarkers) no compensan con la base de fábrica: la pérdida del
# primero pasa de 0,0302 a 0,0307 en clasificación y de 0,0232 a 0,0257 en regresión, y la
# del trío, de 0,0109 a 0,0107 y de 0,0083 a 0,0073. Se guardan en la base y se pueden pedir.
DEFAULT_LANDMARKS = {CLASSIFICATION: False, REGRESSION: False}

MIN_DATASETS = 20
MIN_FAMILIES = 5
MIN_OBSERVED = 8       # conjuntos con resultado para poder recomendar un algoritmo
INTERVAL = (.1, .9)


class ModelError(LocalizedError):
    """No se puede entrenar o usar el modelo (el mensaje dice por qué)."""


@dataclass
class TrainingData:
    """Lo que un modelo aprende de una o varias bases, para una tarea.

    ``quality[m]`` es conjuntos × algoritmos con NaN donde no hay resultado. ``failed`` marca
    los fallos comprobados (tiempo, memoria, error); lo que no se probó no es un fallo.
    """
    task: str
    feature_keys: tuple
    features: np.ndarray
    algorithms: tuple
    quality: dict
    seconds: np.ndarray            # CPU de un entrenamiento, en el ordenador de referencia
    failed: np.ndarray
    names: list
    families: list

    def __len__(self):
        return len(self.names)

    def subset(self, rows):
        rows = np.asarray(rows)
        return TrainingData(
            self.task, self.feature_keys, self.features[rows], self.algorithms,
            {m: q[rows] for m, q in self.quality.items()}, self.seconds[rows],
            self.failed[rows], [self.names[i] for i in rows], [self.families[i] for i in rows])


def losses(quality):
    """Pérdida de cada algoritmo respecto al mejor de su conjunto (NaN = sin resultado)."""
    with np.errstate(all="ignore"):
        best = np.where(np.isnan(quality), -np.inf, quality).max(1, keepdims=True)
        return np.where(np.isfinite(best), best - quality, np.nan)


# -- bosque ---------------------------------------------------------------------------

@dataclass
class Forest:
    """Árboles seguidos en los mismos vectores. ``feature`` es -1 en las hojas."""
    roots: np.ndarray
    feature: np.ndarray
    threshold: np.ndarray
    left: np.ndarray
    right: np.ndarray

    @classmethod
    def from_sklearn(cls, ensemble):
        roots, parts, offset = [], [], 0
        for est in ensemble.estimators_:
            t = est.tree_
            leaf = t.children_left < 0
            parts.append((np.where(leaf, -1, t.feature), np.where(leaf, 0, t.threshold),
                          np.where(leaf, -1, t.children_left + offset),
                          np.where(leaf, -1, t.children_right + offset)))
            roots.append(offset)
            offset += t.node_count
        f, th, le, r = (np.concatenate(c) for c in zip(*parts))
        return cls(np.array(roots, np.int32), f.astype(np.int16), th.astype(np.float64),
                   le.astype(np.int32), r.astype(np.int32))

    def leaves(self, x):
        """Hoja de cada fila de ``x`` en cada árbol: filas × árboles."""
        x = np.asarray(x, dtype=np.float32)      # como scikit-learn al entrenar
        node = np.broadcast_to(self.roots, (len(x), len(self.roots))).copy()
        row = np.arange(len(x))[:, None]
        while True:
            f = self.feature[node]
            inner = f >= 0
            if not inner.any():
                return node
            go_left = x[row, np.maximum(f, 0)] <= self.threshold[node]
            node = np.where(inner, np.where(go_left, self.left[node], self.right[node]), node)

    def check(self, n_features):
        """Un bosque importado no puede salirse de sus vectores ni dar vueltas sin fin."""
        n = len(self.feature)
        same = all(len(a) == n for a in (self.threshold, self.left, self.right))
        if not n or not same or not len(self.roots):
            raise ModelError("The model file is damaged.")
        inner = self.feature >= 0
        here = np.arange(n)
        ok = (self.feature < n_features).all() and (self.feature >= -1).all()
        ok &= np.isfinite(self.threshold).all()
        # los hijos van siempre después del padre: el recorrido acaba
        for child in (self.left, self.right):
            ok &= ((child[inner] > here[inner]) & (child[inner] < n)).all()
        ok &= ((self.roots >= 0) & (self.roots < n)).all()
        if not ok:
            raise ModelError("The model file is damaged.")


# -- predicción -----------------------------------------------------------------------

@dataclass
class Candidate:
    """Lo que se espera de un algoritmo en un conjunto nuevo."""
    algorithm: str
    loss: float             # pérdida esperada si no falla
    loss_low: float
    loss_high: float
    failure_risk: float
    seconds: float          # CPU de un entrenamiento, en el ordenador de referencia
    cost: float             # pérdida contando el riesgo de fallo: por esto se ordena
    support: float          # conjuntos equivalentes que respaldan la estimación
    score: float = 0.0      # 0 = el mejor compromiso con el peso elegido
    pareto: bool = False


@dataclass
class Recommendation:
    task: str
    metric: str
    time_weight: float
    candidates: list                 # de mejor a peor
    portfolio: list                  # claves de los tres que mejor se complementan
    similar: list                    # (nombre, familia, peso)
    novelty: float                   # percentil de la distancia a la base (0-1)
    unusual: bool                    # no se parece a nada de la base
    outside: list = field(default_factory=list)    # meta-características fuera de rango

    def top(self, k=3):
        return self.candidates[:k]


class TaskModel:
    """Modelo de recomendación de una tarea."""

    def __init__(self, data, n_trees=300, min_leaf=3, max_features=.4, prior=2.0, seed=0):
        _check(data)
        self.params = {"n_trees": int(n_trees), "min_leaf": int(min_leaf),
                       "max_features": float(max_features), "prior": float(prior),
                       "seed": int(seed)}
        self.data = data
        self._prepare_features()
        self._fit_forest()
        self._finish()

    @classmethod
    def restore(cls, data, forest, params):
        """Modelo guardado: el bosque ya está hecho y lo demás se deriva de los datos."""
        _check(data)
        out = cls.__new__(cls)
        out.params, out.data, out.forest = dict(params), data, forest
        out._prepare_features()
        out._finish()
        return out

    # - ajuste -
    def _prepare_features(self):
        data = self.data
        x = data.features
        with np.errstate(all="ignore"):
            self.fill = np.array([np.median(c[~np.isnan(c)]) if (~np.isnan(c)).any() else 0.
                                  for c in x.T])
        self.x = np.where(np.isnan(x), self.fill, x)
        self.low, self.high = self.x.min(0), self.x.max(0)
        center, spread = np.median(self.x, 0), self.x.std(0)
        self.center, self.spread = center, np.where(spread > 1e-9, spread, np.inf)
        # cada familia pesa lo mismo, tenga un conjunto o cien
        self.share = family_weights(data.families)

    def _fit_forest(self):
        from sklearn.ensemble import ExtraTreesRegressor
        goal = np.hstack([_goal(q, self.data.failed) for q in self.data.quality.values()])
        p = self.params
        forest = ExtraTreesRegressor(p["n_trees"], min_samples_leaf=p["min_leaf"],
                                     max_features=p["max_features"],
                                     random_state=p["seed"], n_jobs=1)
        with one_thread():
            forest.fit(self.x, goal, sample_weight=self.share)
        self.forest = Forest.from_sklearn(forest)

    def _finish(self):
        """Lo que se deriva del bosque y de los datos (no hace falta guardarlo)."""
        self.leaf = self.forest.leaves(self.x)
        self.loss = {m: losses(q) for m, q in self.data.quality.items()}
        self.penalty = {m: _penalty(v) for m, v in self.loss.items()}
        tried = self.data.failed | ~np.isnan(self.data.quality[PRIMARY[self.data.task]])
        self.tried = tried
        count = tried.sum(0)
        self.usable = (tried & ~self.data.failed).sum(0) >= min(
            MIN_OBSERVED, max(3, len(self.data) // 4))
        self.base_risk = (self.data.failed.sum(0) + .5) / (count + 1)
        self._fit_time()
        self._fit_distance()

    def _fit_time(self):
        """Ley de potencias por algoritmo; los vecinos corrigen después lo que no explica."""
        base = _time_basis(self.x, self.data.feature_keys)
        seconds = self.data.seconds
        with np.errstate(all="ignore"):
            logs = np.where(seconds > 0, np.log10(seconds), np.nan)
        a = logs.shape[1]
        self.time_coef = np.full((base.shape[1], a), np.nan)
        self.time_rest = np.full(logs.shape, np.nan)
        for j in range(a):
            ok = ~np.isnan(logs[:, j])
            if ok.sum() < 5:
                continue
            b, goal = base[ok], logs[ok, j]
            shrink = np.eye(b.shape[1]) * .5
            shrink[0, 0] = 1e-6
            coef = np.linalg.solve(b.T @ b + shrink, b.T @ goal)
            self.time_coef[:, j] = coef
            self.time_rest[ok, j] = goal - b @ coef

    def _fit_distance(self):
        """Distancia normal entre un conjunto y el más cercano de otra familia."""
        z = (self.x - self.center) / self.spread
        d = np.sqrt(np.maximum(((z[:, None] - z[None]) ** 2).mean(2), 0))
        fam = _codes(self.data.families)
        d[fam[:, None] == fam[None]] = np.inf
        near = np.sort(d, 1)[:, :3]
        near = np.where(np.isfinite(near), near, np.nan)
        with np.errstate(all="ignore"):
            self.usual = np.sort(np.nanmean(near, 1))
        self.z = z

    # - uso -
    def weights(self, x):
        """Peso de cada conjunto de la base para cada fila de ``x`` (suman 1)."""
        leaf = self.forest.leaves(x)
        out = np.zeros((len(x), len(self.leaf)))
        for i, row in enumerate(leaf):
            same = (self.leaf == row) * self.share[:, None]
            out[i] = (same / np.maximum(same.sum(0), 1e-12)).mean(1)
        total = out.sum(1, keepdims=True)
        return out / np.where(total > 0, total, 1)

    def fill_missing(self, x):
        x = np.atleast_2d(np.asarray(x, dtype=float))
        return np.where(np.isfinite(x), x, self.fill)

    def estimate(self, x, metric=None):
        """Estimaciones para varias filas: dict de matrices filas × algoritmos."""
        metric = metric or PRIMARY[self.data.task]
        if metric not in self.loss:
            raise ModelError("The model has no results for the metric {}.", metric)
        with one_thread():
            return self._estimate(self.fill_missing(x), metric)

    def _estimate(self, x, metric):
        w = self.weights(x)
        table = self.loss[metric]
        seen = ~np.isnan(table)
        filled = np.where(seen, table, 0)
        mass = w @ seen
        average = (self.share @ filled) / np.maximum(self.share @ seen, 1e-12)
        # encogimiento hacia la media del algoritmo cuando hay pocos vecinos con resultado
        support = mass ** 2 / np.maximum((w ** 2) @ seen, 1e-12)
        mean = (w @ filled) / np.maximum(mass, 1e-12)
        prior = self.params["prior"]
        trust = np.where(mass > 0, support / (support + prior), 0)
        loss = trust * mean + (1 - trust) * average
        low, high = _quantiles(table, seen, w, INTERVAL)
        tried = w @ self.tried
        size = tried ** 2 / np.maximum((w ** 2) @ self.tried, 1e-12)
        rate = (w @ self.data.failed) / np.maximum(tried, 1e-12)
        risk = (rate * size + self.base_risk * prior) / (size + prior)
        cost = (1 - risk) * loss + risk * np.maximum(self.penalty[metric], loss)
        base = _time_basis(x, self.data.feature_keys)
        known = ~np.isnan(self.time_rest)
        rest = (w @ np.where(known, self.time_rest, 0)) / np.maximum(w @ known, 1e-12)
        seconds = 10 ** np.clip(base @ self.time_coef + rest, -6, 9)
        for m in (loss, low, high, cost, seconds):
            m[:, ~self.usable] = np.nan
        return {"loss": loss, "low": np.minimum(low, loss), "high": np.maximum(high, loss),
                "risk": risk, "seconds": seconds, "cost": cost, "support": support,
                "weights": w}

    def portfolio(self, x, metric=None, size=3, allowed=None, time_weight=0.0):
        """Los ``size`` algoritmos que, probados juntos, menos pierden: filas × ``size``.

        No son los tres primeros del ranking: esos suelen parecerse mucho entre sí y
        acertar o fallar a la vez. Se añade cada vez el que más rebaja la pérdida esperada
        del mejor de los elegidos, contando los fallos como una pérdida alta. Con
        ``time_weight`` cuenta también lo que tarda cada uno, igual que en ``rank``.
        """
        metric = metric or PRIMARY[self.data.task]
        e = self.estimate(x, metric)
        w, table = e["weights"], self.loss[metric]
        typical = np.nan_to_num((self.share @ np.nan_to_num(table)) / np.maximum(
            self.share @ ~np.isnan(table), 1e-12))
        paid = np.where(np.isnan(table), np.where(
            self.data.failed, np.maximum(self.penalty[metric], typical), typical), table)
        n_eff = 1 / np.maximum((w ** 2).sum(1, keepdims=True), 1e-12)
        mix = (w * n_eff + self.share / self.share.sum() * self.params["prior"]) / (
            n_eff + self.params["prior"])
        blocked = ~self.usable | np.isnan(e["cost"])
        if allowed is not None:
            blocked = blocked | ~np.asarray(allowed, dtype=bool)
        out = np.full((len(mix), size), -1)
        slow = np.log10(np.where(np.isfinite(e["seconds"]), np.maximum(e["seconds"], 1e-6), 1e9))
        share = min(max(float(time_weight), 0), 1)
        for i, weight in enumerate(mix):
            current = np.full(len(paid), np.inf)
            for step in range(min(size, int((~blocked[i]).sum()))):
                value = e["cost"][i].copy() if step == 0 \
                    else weight @ np.minimum(current[:, None], paid)
                free = ~blocked[i]
                free[out[i, :step]] = False
                if share > 0:
                    value[free] = (1 - share) * _unit(value[free]) + share * _unit(slow[i][free])
                value[blocked[i]] = np.inf
                value[out[i, :step]] = np.inf
                out[i, step] = value.argmin()
                current = np.minimum(current, paid[:, out[i, step]])
        return out

    def novelty(self, x):
        """Percentil de la distancia a la base y meta-características fuera de rango."""
        x = self.fill_missing(x)
        z = (x - self.center) / self.spread
        d = np.sqrt(((z[:, None] - self.z[None]) ** 2).mean(2))
        near = np.sort(d, 1)[:, :3].mean(1)
        known = self.usual[~np.isnan(self.usual)]
        pct = np.searchsorted(known, near) / len(known) if len(known) else np.ones(len(x))
        limit = (np.quantile(known, .99) if len(known) else 0) * 1.05
        margin = .05 * (self.high - self.low) + 1e-9
        outside = [[self.data.feature_keys[j] for j in np.flatnonzero(
            (row < self.low - margin) | (row > self.high + margin))] for row in x]
        return pct, near > limit, outside

    def recommend(self, features, metric=None, time_weight=0.0, exclude=(), only=None):
        """Ordena los algoritmos para un conjunto.

        ``features``: ``MetaFeatures`` o vector en el orden de ``feature_keys``.
        ``time_weight``: 0 = solo cuenta el acierto; 1 = solo el tiempo.
        ``exclude``: algoritmos que no se pueden usar con estos datos.
        """
        metric = metric or PRIMARY[self.data.task]
        x = features.vector(self.data.feature_keys) if hasattr(features, "vector") \
            else np.asarray(features, dtype=float)
        e = self.estimate(x[None], metric)
        candidates = []
        for j, key in enumerate(self.data.algorithms):
            if key in exclude or (only is not None and key not in only) \
                    or np.isnan(e["cost"][0, j]):
                continue
            candidates.append(Candidate(
                key, *(float(e[k][0, j]) for k in
                       ("loss", "low", "high", "risk", "seconds", "cost", "support"))))
        rank(candidates, time_weight)
        pct, far, outside = self.novelty(x[None])
        w = e["weights"][0]
        near = [(self.data.names[i], self.data.families[i], float(w[i]))
                for i in np.argsort(-w, kind="stable")[:8] if w[i] > 0]
        allowed = np.isin(self.data.algorithms, [c.algorithm for c in candidates])
        trio = [self.data.algorithms[j]
                for j in self.portfolio(x[None], metric, allowed=allowed,
                                        time_weight=time_weight)[0] if j >= 0]
        return Recommendation(self.data.task, metric, float(time_weight), candidates, trio, near,
                              float(pct[0]), bool(far[0]), outside[0])


def rank(candidates, time_weight=0.0):
    """Ordena en el sitio según el peso del tiempo y marca la frontera de Pareto."""
    if not candidates:
        return candidates
    w = min(max(float(time_weight), 0), 1)
    cost = np.array([c.cost for c in candidates])
    logs = np.log10(np.array([max(c.seconds, 1e-6) if np.isfinite(c.seconds) else 1e9
                              for c in candidates]))
    score = (1 - w) * _unit(cost) + w * _unit(logs)
    for c, s, a, t in zip(candidates, score, cost, logs):
        c.score = float(s)
        c.pareto = not bool(((cost <= a) & (logs <= t) & ((cost < a) | (logs < t))).any())
    order = np.lexsort((logs, score))
    candidates[:] = [candidates[i] for i in order]
    return candidates


def _unit(v):
    width = v.max() - v.min()
    return (v - v.min()) / width if width > 0 else np.zeros(len(v))


def _quantiles(table, seen, w, levels):
    """Cuantiles ponderados por columna de ``table`` para cada fila de pesos."""
    out = [np.full((len(w), table.shape[1]), np.nan) for _ in levels]
    for j in range(table.shape[1]):
        rows = np.flatnonzero(seen[:, j])
        if not len(rows):
            continue
        order = rows[np.argsort(table[rows, j], kind="stable")]
        values, total = table[order, j], np.cumsum(w[:, order], 1)
        for q, o in zip(levels, out):
            goal = q * total[:, -1:]
            at = np.minimum((total < goal - 1e-12).sum(1), len(values) - 1)
            o[:, j] = np.where(total[:, -1] > 0, values[at], np.quantile(values, q))
    return out


def _time_basis(x, keys):
    """1, log filas, log columnas codificadas, log clases."""
    at = {k: i for i, k in enumerate(keys)}
    cols = [np.ones(len(x))]
    for k in ("log_rows", "log_encoded", "log_classes"):
        if k in at:
            cols.append(x[:, at[k]])
    return np.stack(cols, 1)


def _penalty(loss):
    """Lo que cuesta un fallo: una pérdida alta, pero de las que se ven de verdad."""
    seen = loss[~np.isnan(loss)]
    return float(np.quantile(seen, .9)) if len(seen) else 1.0


def _goal(quality, failed):
    """Objetivo del bosque: pérdidas en raíz (para que unas pocas enormes no manden).

    Un hueco se rellena con la media del algoritmo, que no separa nada; un fallo, con el
    percentil 90, porque sí debe agrupar los conjuntos en los que algo falla.
    """
    loss = np.sqrt(np.clip(losses(quality), 0, None))
    count = (~np.isnan(loss)).sum(0)
    mean = np.where(np.isnan(loss), 0, loss).sum(0) / np.maximum(count, 1)
    seen = loss[~np.isnan(loss)]
    high = np.quantile(seen, .9) if len(seen) else 1.0
    return np.where(np.isnan(loss), np.where(failed, np.maximum(high, mean), mean), loss)


def family_weights(families):
    """Pesos que suman lo mismo en cada familia."""
    codes = _codes(families)
    return 1.0 / np.bincount(codes)[codes]


def _codes(labels):
    return np.unique(np.asarray(labels, dtype=str), return_inverse=True)[1]


def _check(data):
    if len(data) < MIN_DATASETS:
        raise ModelError("At least {} datasets with results are needed; there are {}.",
                         MIN_DATASETS, len(data))
    families = len(set(data.families))
    if families < MIN_FAMILIES:
        raise ModelError("At least {} different families are needed; there are {}.",
                         MIN_FAMILIES, families)
    if len(data.algorithms) < 2:
        raise ModelError("At least two algorithms are needed.")
