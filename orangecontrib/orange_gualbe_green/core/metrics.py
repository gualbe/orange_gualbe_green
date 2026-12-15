# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Métricas de calidad. Todas: mayor es mejor y no dependen de las unidades del objetivo.

* ``r2`` puede ser negativo (peor que la media) y se recorta en -1.
* ``nrmse_score`` = 1 - RMSE / desviación típica del objetivo.
* ``nmae_score`` = 1 - MAE / desviación absoluta media del objetivo.
"""
import numpy as np

LABELS = {
    "mcc": {"en": "MCC", "es": "MCC"},
    "balanced_accuracy": {"en": "Balanced accuracy", "es": "Exactitud equilibrada"},
    "auc": {"en": "AUC", "es": "AUC"},
    "accuracy": {"en": "Accuracy", "es": "Exactitud"},
    "r2": {"en": "R²", "es": "R²"},
    "nrmse_score": {"en": "1 − normalized RMSE", "es": "1 − RMSE normalizado"},
    "nmae_score": {"en": "1 − normalized MAE", "es": "1 − MAE normalizado"},
}


def classification(y, guess, probs=None):
    """MCC, exactitud, exactitud equilibrada y AUC (una clase frente al resto, ponderada)."""
    y, guess = np.asarray(y).astype(int), np.asarray(guess).astype(int)
    k = int(max(y.max(), guess.max())) + 1
    c = np.bincount(y * k + guess, minlength=k * k).reshape(k, k).astype(float)
    true, said, n = c.sum(1), c.sum(0), c.sum()
    hit = np.diag(c)
    present = true > 0
    bottom = np.sqrt((n ** 2 - (said ** 2).sum()) * (n ** 2 - (true ** 2).sum()))
    out = {"mcc": float((hit.sum() * n - true @ said) / bottom) if bottom > 0 else 0.0,
           "accuracy": float(hit.sum() / n),
           "balanced_accuracy": float((hit[present] / true[present]).mean())}
    if probs is not None:
        out["auc"] = auc(y, probs)
    return out


def auc(y, probs):
    from scipy.stats import rankdata
    total = weight = 0.0
    for c in np.unique(y):
        if c >= probs.shape[1]:
            return float("nan")
        mine = y == c
        pos = int(mine.sum())
        neg = len(y) - pos
        if not neg:
            return float("nan")
        ranks = rankdata(probs[:, c])
        total += pos * (ranks[mine].sum() - pos * (pos + 1) / 2) / (pos * neg)
        weight += pos
    return float(total / weight)


def regression(y, guess):
    y, guess = np.asarray(y, dtype=float), np.asarray(guess, dtype=float)
    top = np.abs(y).max() or 1.0
    y, guess = y / top, guess / top
    centered = y - y.mean()
    error = y - guess
    var, dev = (centered ** 2).mean(), np.abs(centered).mean()
    if not var > 0:
        return {m: float("nan") for m in ("r2", "nrmse_score", "nmae_score")}
    mse = (error ** 2).mean()
    return {"r2": float(max(1 - mse / var, -1)),
            "nrmse_score": float(max(1 - np.sqrt(mse / var), -1)),
            "nmae_score": float(max(1 - np.abs(error).mean() / dev, -1))}
