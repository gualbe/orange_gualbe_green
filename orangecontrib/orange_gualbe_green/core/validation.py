# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Validación de los modelos de recomendación.

Toda cifra sale de conjuntos cuya familia entera ha quedado fuera del entrenamiento, y va
junto a lo que se lograría sin modelo: usar siempre el mismo algoritmo, siempre los mismos
tres o uno al azar. Esas referencias también se eligen solo con los conjuntos de
entrenamiento de cada pliegue.
"""
from dataclasses import asdict, dataclass, fields

import numpy as np

from .recommender import PRIMARY, ModelError, TaskModel, _codes, family_weights, losses


@dataclass
class Validation:
    metric: str
    datasets: int
    families: int
    folds: int
    # pérdida media respecto al mejor algoritmo de cada conjunto
    top1: float
    top3: float
    fixed1: float             # siempre el mismo
    fixed3: float             # siempre los mismos tres
    random1: float            # uno al azar
    fixed_name: str
    # mejora sobre la referencia e intervalo del 95 % (remuestreo de familias)
    gain1: float
    gain1_low: float
    gain1_high: float
    gain3: float
    gain3_low: float
    gain3_high: float
    near_best1: float         # conjuntos en los que se pierde 0,01 o menos
    near_best3: float
    coverage: float           # pérdidas reales dentro del intervalo del 80 %
    time_error: float         # factor típico entre el tiempo previsto y el real
    failure_auc: float        # acierto al ordenar por riesgo de fallo (0,5 = azar)
    time_saved1: float        # tiempo ahorrado frente a probarlos todos
    time_saved3: float
    # lo mismo, frente a usar siempre el mismo o los mismos tres (negativo: se tarda más)
    time_saved_fixed1: float
    time_saved_fixed3: float
    repeats: int = 1          # particiones distintas promediadas

    def as_dict(self):
        return asdict(self)

    @property
    def first_is_clear(self):
        """Si la mejora del primero solo está clara, y no es únicamente probable.

        El intervalo no recoge lo que cambia al repartir los conjuntos de otra forma, y en el
        primero solo es bastante: por eso se le pide que ni el extremo inferior baje de la
        mitad de la mejora media.
        """
        return self.gain1_low > 0 and self.gain1_low >= self.gain1 / 2

    @property
    def verdict(self):
        """``better``, ``unclear`` o ``worse`` que las referencias sin modelo."""
        if (self.first_is_clear and self.gain3 >= 0) or (self.gain3_low > 0 and self.gain1 >= 0):
            return "better"
        if max(self.gain1, self.gain3) <= 0 and self.gain1 + self.gain3 < -1e-4:
            return "worse"
        return "unclear"


def family_folds(families, k, seed=0):
    """Pliegue de cada conjunto: una familia nunca se reparte entre dos."""
    codes = _codes(families)
    counts = np.bincount(codes)
    k = min(k, len(counts))
    order = np.random.RandomState(seed).permutation(len(counts))
    order = order[np.argsort(-counts[order], kind="stable")]
    size, where = np.zeros(k), np.empty(len(counts), dtype=int)
    for f in order:
        where[f] = size.argmin()
        size[where[f]] += counts[f]
    return where[codes]


PRIORS = (2.0, 8.0, 32.0, 1e6)       # 1e6 equivale a recomendar siempre lo mismo


def fit(data, prior=None, seed=0, **params):
    """``TaskModel`` cuyo encogimiento hacia «siempre lo mismo» se elige solo.

    Con pocos conjuntos, o si las meta-características no dicen nada, fiarse de los vecinos
    empeora la recomendación. Se prueban varias fuerzas con una validación interna por
    familias y, a igualdad (2 %), gana la más prudente. El bosque no depende de ella, así
    que se reutiliza.
    """
    if prior is None:
        prior = _choose_prior(data, seed, params)
    return TaskModel(data, prior=prior, seed=seed, **params)


def _choose_prior(data, seed, params, folds=5):
    metric = PRIMARY[data.task]
    fold = family_folds(data.families, folds, seed + 1)
    real = losses(data.quality[metric])
    worst = np.nanmax(np.where(np.isnan(real), -np.inf, real), 1)
    ran = ~np.isnan(real) | data.failed
    paid = np.where(np.isnan(real), worst[:, None], real)
    weight = family_weights(data.families) * np.isfinite(worst)
    params = {**params, "n_trees": min(params.get("n_trees", 300), 100)}
    score = np.zeros(len(PRIORS))
    for f in range(fold.max() + 1):
        train, test = np.flatnonzero(fold != f), np.flatnonzero(fold == f)
        try:
            m = TaskModel(data.subset(train), seed=seed, **params)
        except ModelError:
            return PRIORS[-1]               # ni para validar hay conjuntos: lo prudente
        for i, prior in enumerate(PRIORS):
            m.params["prior"] = prior
            chosen = _portfolio(m, data.features[test], metric, ran[test])
            rows = np.arange(len(test))
            first = paid[test][rows, chosen[:, 0]]
            three = paid[test][rows[:, None], chosen].min(1)
            score[i] += (weight[test] * (np.nan_to_num(first, posinf=0, neginf=0)
                                         + np.nan_to_num(three, posinf=0, neginf=0))).sum()
    good = np.flatnonzero(score <= score.min() * 1.02 + 1e-12)
    return PRIORS[good[-1]]


def _portfolio(model, x, metric, ran):
    """Los tres elegidos para cada fila, solo entre lo que se probó en ese conjunto."""
    size = min(3, ran.shape[1])
    out = np.zeros((len(x), size), dtype=int)
    for allowed in np.unique(ran, axis=0):
        same = (ran == allowed).all(1)
        out[same] = model.portfolio(x[same], metric, size, allowed)
    return np.where(out < 0, out[:, :1], out)


def validate(data, metric=None, folds=10, seed=0, model=fit, progress=None,
             should_stop=None, repeats=1, **params):
    """Validación cruzada por familias. Devuelve ``(Validation, detalle por conjunto)``.

    Con ``repeats`` se promedian varias particiones y semillas: si la diferencia con las
    referencias es pequeña, una sola puede cambiar el veredicto. El intervalo sigue saliendo
    de remuestrear familias, así que repetir no lo estrecha más de la cuenta.
    """
    if repeats <= 1:
        return _validate(data, metric, folds, seed, model, progress, should_stop, params)
    done = []
    for i in range(repeats):
        step = (lambda v, i=i: progress((i + v) / repeats)) if progress else None
        done.append(_validate(data, metric, folds, seed + i, model, step, should_stop, params))
    reports, details = [d[0] for d in done], [d[1] for d in done]
    rows = details[0]["rows"]
    detail = {"rows": rows, **{k: np.mean([d[k] for d in details], 0)
                               for k in ("top1", "top3", "fixed1", "fixed3", "random1")}}
    out = {}
    for f in fields(Validation):
        values = [getattr(r, f.name) for r in reports]
        if isinstance(values[0], float):
            known = [v for v in values if not np.isnan(v)]
            out[f.name] = float(np.mean(known)) if known else float("nan")
        else:
            out[f.name] = max(values, key=values.count)
    for n in ("1", "3"):
        out["gain%s_low" % n], out["gain%s_high" % n] = _interval(
            detail["fixed" + n] - detail["top" + n], data.families, rows, seed)
    out["repeats"] = repeats
    return Validation(**out), detail


def _validate(data, metric, folds, seed, model, progress, should_stop, params):
    metric = metric or PRIMARY[data.task]
    fold = family_folds(data.families, folds, seed)
    k = fold.max() + 1
    real = losses(data.quality[metric])
    n, a = real.shape
    worst = np.nanmax(np.where(np.isnan(real), -np.inf, real), 1)
    seen = ~np.isnan(real)
    # elegir un algoritmo que falla cuesta lo mismo que elegir el peor
    paid = np.where(seen, real, worst[:, None])
    ran = seen | data.failed
    cost = np.full((n, a), np.nan)
    inside, low, high = np.zeros((n, a), bool), np.empty((n, a)), np.empty((n, a))
    seconds, risk = np.full((n, a), np.nan), np.full((n, a), np.nan)
    fixed1, fixed3 = np.empty(n, dtype=int), np.empty((n, min(3, a)), dtype=int)
    size = min(3, a)
    chosen = np.zeros((n, size), dtype=int)
    for f in range(k):
        if should_stop is not None and should_stop():
            from .cancel import Cancelled
            raise Cancelled()
        train, test = np.flatnonzero(fold != f), np.flatnonzero(fold == f)
        m = model(data.subset(train), seed=seed, **params)
        e = m.estimate(data.features[test], metric)
        cost[test], seconds[test], risk[test] = e["cost"], e["seconds"], e["risk"]
        low[test], high[test] = e["low"], e["high"]
        # lo que no se probó en un conjunto no se puede puntuar en él: no se ofrece
        chosen[test] = _portfolio(m, data.features[test], metric, ran[test])
        # la referencia juega con la misma regla: si su algoritmo no se probó en un conjunto
        # (lo rechazaron los límites), usa el siguiente fijo, no paga la peor pérdida
        known = np.where(ran[train], paid[train], np.nan)
        for allowed in np.unique(ran[test], axis=0):
            same = test[(ran[test] == allowed).all(1)]
            trio = fixed_portfolio(known, data.families, train, size, allowed)
            fixed1[same], fixed3[same] = trio[0], trio
        if progress is not None:
            progress((f + 1) / k)
    with np.errstate(invalid="ignore"):
        inside = (real >= low - 1e-9) & (real <= high + 1e-9)
    # solo cuentan los conjuntos en los que la elección importa
    matters = (worst > 1e-9) & (seen.sum(1) >= 2)
    rows = np.flatnonzero(matters)
    order = np.argsort(np.where(np.isnan(cost) | ~ran, np.inf, cost), 1, kind="stable")
    r = np.arange(n)
    top1, top3 = paid[r, chosen[:, 0]], paid[r[:, None], chosen].min(1)
    f1, f3 = paid[r, fixed1], paid[r[:, None], fixed3].min(1)
    with np.errstate(all="ignore"):
        rnd = np.nanmean(np.where(ran, paid, np.nan), 1)
    spent = np.where(np.isnan(data.seconds), 0, data.seconds)
    total = spent[rows].sum() or 1
    ours1 = spent[rows, chosen[rows, 0]].sum()
    ours3 = np.take_along_axis(spent, chosen, 1)[rows].sum()
    weight = family_weights(data.families)
    mean = lambda v: float(np.average(v[rows], weights=weight[rows]))
    g1, g3 = _interval(f1 - top1, data.families, rows, seed), \
        _interval(f3 - top3, data.families, rows, seed)
    ratio = np.abs(np.log10(seconds) - np.log10(np.where(data.seconds > 0, data.seconds, np.nan)))
    report = Validation(
        metric, len(rows), len({data.families[i] for i in rows}), int(k),
        mean(top1), mean(top3), mean(f1), mean(f3), mean(rnd),
        data.algorithms[np.bincount(fixed1).argmax()],
        mean(f1 - top1), *g1, mean(f3 - top3), *g3,
        mean((top1 <= .01).astype(float)), mean((top3 <= .01).astype(float)),
        float(inside[seen].mean()), float(10 ** np.nanmedian(ratio)),
        _auc(data.failed[ran], risk[ran]),
        float(1 - ours1 / total), float(1 - ours3 / total),
        float(1 - ours1 / (spent[rows, fixed1[rows]].sum() or 1)),
        float(1 - ours3 / (np.take_along_axis(spent, fixed3, 1)[rows].sum() or 1)))
    detail = {"rows": rows, "top1": top1, "top3": top3, "fixed1": f1, "fixed3": f3,
              "random1": rnd, "order": order, "chosen": chosen, "fold": fold}
    return report, detail


def fixed_portfolio(paid, families=None, rows=None, size=3, allowed=None):
    """Los tres algoritmos que, juntos, menos pierden de media (elección voraz).

    ``allowed`` limita la elección. Si no hay bastantes, se repite el primero.
    """
    weight = family_weights([families[i] for i in rows]) if families is not None \
        else np.ones(len(paid))
    # lo no probado cuenta como la pérdida media de ese algoritmo
    with np.errstate(all="ignore"):
        mean = np.nanmean(paid, 0)
    mean = np.where(np.isnan(mean), np.inf, mean)
    table = np.where(np.isnan(paid), mean, paid)
    chosen, current = [], np.full(len(paid), np.inf)
    for _ in range(size):
        value = (np.minimum(current[:, None], table) * weight[:, None]).sum(0)
        value[chosen] = np.inf
        if allowed is not None:
            value[~allowed] = np.inf
        best = int(value.argmin())
        if chosen and not np.isfinite(value[best]):
            best = chosen[0]
        chosen.append(best)
        current = np.minimum(current, table[:, chosen[-1]])
    return np.array(chosen)


def _interval(gain, families, rows, seed, rounds=2000):
    """Intervalo del 95 % de la mejora media, remuestreando familias enteras."""
    codes = _codes([families[i] for i in rows])
    by_family = np.bincount(codes, gain[rows]) / np.bincount(codes)
    rs = np.random.RandomState(seed)
    pick = rs.randint(0, len(by_family), (rounds, len(by_family)))
    lo, hi = np.quantile(by_family[pick].mean(1), [.025, .975])
    return float(lo), float(hi)


def _auc(truth, score):
    ok = ~np.isnan(score)
    truth, score = truth[ok], score[ok]
    pos, neg = truth.sum(), (~truth).sum()
    if min(pos, neg) < 5:            # con uno o dos fallos no significa nada
        return float("nan")
    from scipy.stats import rankdata
    return float((rankdata(score)[truth].sum() - pos * (pos + 1) / 2) / (pos * neg))
