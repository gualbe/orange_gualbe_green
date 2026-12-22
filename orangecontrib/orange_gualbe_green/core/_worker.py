# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Subproceso que mide un algoritmo en un conjunto y termina.

Lo lanza ``experiments``. Se comunica con ficheros JSON en su carpeta, no por la salida
estándar: en Windows, Orange se ejecuta con ``pythonw``, que no tiene.
"""
import json
import os
import sys
import threading
import time
import warnings


def write_json(path, value):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(value, f)
    os.replace(path + ".tmp", path)


def peak_mb():
    """Pico de memoria del proceso desde que empezó."""
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return peak / (2 ** 20 if sys.platform == "darwin" else 2 ** 10)
    except ImportError:
        try:
            import psutil
            return psutil.Process().memory_info().peak_wset / 2 ** 20
        except Exception:  # pylint: disable=broad-except
            return float("nan")


def current_mb():
    try:
        import psutil
        return psutil.Process().memory_info().rss / 2 ** 20
    except Exception:  # pylint: disable=broad-except
        return peak_mb()


def _leave_with_parent(parent):
    """Si Orange se cierra a medias, este proceso no se queda trabajando."""
    def watch():
        while True:
            time.sleep(2)
            if os.name != "nt" and os.getppid() != parent:
                os._exit(3)
    threading.Thread(target=watch, daemon=True).start()


def load_table(folder):
    import numpy as np
    import scipy.sparse as sp
    from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table
    with open(os.path.join(folder, "domain.json"), encoding="utf-8") as f:
        spec = json.load(f)
    make = lambda v: (DiscreteVariable(v["name"], values=tuple(v["values"]))
                      if "values" in v else ContinuousVariable(v["name"]))
    domain = Domain([make(v) for v in spec["attributes"]], make(spec["target"]))
    dense = os.path.join(folder, "X.npy")
    x = (np.load(dense, mmap_mode="r", allow_pickle=False) if os.path.exists(dense)
         else sp.load_npz(os.path.join(folder, "X.npz")))
    y = np.load(os.path.join(folder, "Y.npy"), allow_pickle=False)
    return Table.from_numpy(domain, x, y)


def save_table(table, folder):
    """Deja la tabla en ``folder`` como la lee ``load_table`` (sin pickle)."""
    import numpy as np
    import scipy.sparse as sp
    spec = lambda v: ({"name": v.name, "values": list(v.values)} if v.is_discrete
                      else {"name": v.name})
    d = table.domain
    write_json(os.path.join(folder, "domain.json"),
               {"attributes": [spec(a) for a in d.attributes], "target": spec(d.class_var)})
    if sp.issparse(table.X):
        sp.save_npz(os.path.join(folder, "X.npz"), table.X.tocsr())
    else:
        np.save(os.path.join(folder, "X.npy"), np.asarray(table.X, dtype=float),
                allow_pickle=False)
    np.save(os.path.join(folder, "Y.npy"), np.asarray(table.Y, dtype=float).reshape(-1),
            allow_pickle=False)


MIN_REPEATS, MAX_REPEATS = 3, 10
ENOUGH, PLENTY = 1.0, 10.0       # segundos de CPU: con tres repeticiones o con cualquiera


def _clock():
    return time.process_time(), time.perf_counter()


def _setup(job):
    import numpy as np
    from .algorithms import get
    table = load_table(job["data"])
    folds = np.load(os.path.join(job["data"], "folds.npy"), allow_pickle=False)
    algorithm = get(job["task"], job["algorithm"])
    # las bibliotecas se cargan antes de poner el reloj y de mirar la memoria
    if algorithm.requires:
        __import__(algorithm.requires)
    learner = algorithm.learner(random_state=job["seed"], n_jobs=1)
    return table, folds, learner, np.asarray(table.Y, dtype=float).reshape(-1)


def _predict(model, data, classes):
    return model(data, model.ValueProbs) if classes else (model(data),)


def _checked(said, classes):
    import numpy as np
    values = np.asarray(said[0], dtype=float).reshape(-1)
    if not np.isfinite(values).all() or (classes and not np.isfinite(said[1]).all()):
        raise ArithmeticError("The model returned non-finite predictions.")
    return values


def _started(job):
    write_json(os.path.join(job["folder"], "started.json"), {"time": time.time()})


def measure_time(job):
    """CPU, reloj y memoria de un entrenamiento y su predicción, con el primer pliegue.

    Los cortos se repiten y cuenta la menor: lo que estorba a un cálculo solo puede
    alargarlo. ``budget`` son los segundos de CPU que caben por pliegue en el límite.
    """
    import numpy as np
    from . import speed
    table, folds, learner, _ = _setup(job)
    classes, test = job["task"] == "classification", folds[0] == 0
    before = speed.measure()
    base_mb = current_mb()
    _started(job)
    clock, total = [], 0.0
    while True:
        train, new = table[~test], table[test]
        a = _clock()
        model = learner(train)
        b = _clock()
        said = _predict(model, new, classes)
        c = _clock()
        _checked(said, classes)
        del model, said
        clock.append((b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]))
        last = c[0] - a[0]
        total += last
        n = len(clock)
        if n >= MAX_REPEATS or total >= PLENTY or total + last > job["budget"] \
                or (n >= MIN_REPEATS and total >= ENOUGH):
            break
    memory = max(peak_mb() - base_mb, 0)
    after = speed.measure()
    clock = np.array(clock)
    each = clock[:, 0] + clock[:, 2]
    late = each.min() > job["budget"]
    out = dict(zip(("fit_cpu", "fit_wall", "predict_cpu", "predict_wall"),
                   clock.min(0).tolist()))
    return dict(out, status="timeout" if late else "ok", cause="projected" if late else "",
                repeats=len(clock), spread=float(np.median(each) / max(each.min(), 1e-9) - 1),
                speed=float(np.sqrt(before * after)), memory_mb=memory)


def measure_quality(job):
    """Validación cruzada. No mide tiempos: se hace con el ordenador lleno a propósito."""
    import numpy as np
    from . import metrics
    table, folds, learner, y = _setup(job)
    classes = job["task"] == "classification"
    _started(job)
    per_fold, pooled = [], []
    for fold in folds:
        guess = np.full(len(y), np.nan)
        for k in range(int(fold.max()) + 1):
            test = fold == k
            model = learner(table[~test])
            said = _predict(model, table[test], classes)
            values = guess[test] = _checked(said, classes)
            per_fold.append(metrics.classification(y[test], values, said[1]) if classes
                            else metrics.regression(y[test], values))
            del model
        pooled.append(metrics.classification(y, guess) if classes
                      else metrics.regression(y, guess))
    names = sorted(per_fold[0])
    mean = lambda rows, m: float(np.nanmean([r[m] for r in rows])) \
        if any(np.isfinite(r[m]) for r in rows) else None
    # con pliegues pequeños, la media de R² o MCC por pliegue es muy ruidosa: se calcula
    # con todas las predicciones juntas; la AUC no se puede juntar entre modelos distintos
    quality = {m: mean(pooled if m in pooled[0] else per_fold, m) for m in names}
    return dict(status="ok", cause="", folds_done=len(per_fold), quality=quality,
                fold_quality={m: [r[m] for r in per_fold] for m in names})


def main(path):
    with open(path, encoding="utf-8") as f:
        job = json.load(f)
    os.chdir(job["folder"])          # aquí y no al lanzarlo: véase ``process``
    _leave_with_parent(job["parent"])
    warnings.filterwarnings("ignore")
    try:
        out = (measure_time if job["mode"] == "time" else measure_quality)(job)
    except MemoryError:
        out = {"status": "memory", "cause": "MemoryError"}
    except BaseException as e:  # pylint: disable=broad-except
        text = " ".join(str(e).split())
        out = {"status": "error", "cause": type(e).__name__, "message": text[:500]}
    write_json(os.path.join(job["folder"], "result.json"), out)
