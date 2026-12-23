# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Utilidades comunes de los tests (scripts sin pytest)."""
import atexit
import json
import os
import shutil
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def carpeta():
    """Carpeta temporal que se borra al terminar el test."""
    path = tempfile.mkdtemp(prefix="ogg-test-")
    atexit.register(shutil.rmtree, path, True)
    return path


def _aislar():
    """Ajustes de los widgets e idioma en carpetas temporales (trampa 38 del hub)."""
    try:
        from orangewidget.settings import set_widget_settings_dir_components
        set_widget_settings_dir_components(carpeta(), "tests")
    except ImportError:
        pass
    base = carpeta()
    os.environ["XDG_CONFIG_HOME"] = base
    os.makedirs(os.path.join(base, "orange_gualbe_green"))
    with open(os.path.join(base, "orange_gualbe_green", "settings.json"), "w",
              encoding="utf-8") as f:
        json.dump({"language": "en"}, f)
    from orangecontrib.orange_gualbe_green import i18n
    i18n.write_help_pref = lambda lang: None
    # el almacén del usuario no se toca ni se lee
    from orangecontrib.orange_gualbe_green.core import store
    raiz = carpeta()
    store.carpeta_real, store.default_root = store.default_root, lambda: raiz


_aislar()
_state = {"fallos": 0, "ok": 0}


def check(ok, msg):
    print(("OK   " if ok else "FAIL ") + msg)
    _state["ok" if ok else "fallos"] += 1


def lanza(error, hacer, msg, texto=None):
    """Comprueba que ``hacer()`` lanza ``error`` (y que su mensaje contiene ``texto``)."""
    try:
        hacer()
    except error as e:
        check(texto is None or texto in str(e), msg + " [%s]" % str(e)[:90])
    except Exception as e:  # pylint: disable=broad-except
        check(False, "%s: lanzó %s: %s" % (msg, type(e).__name__, e))
    else:
        check(False, msg + ": no lanzó nada")


def fin():
    print("%d comprobaciones, %d fallos" % (_state["ok"] + _state["fallos"], _state["fallos"]))
    sys.exit(1 if _state["fallos"] else 0)


def tabla(n=600, tarea="c", semilla=0, clases=3, ausentes=.05, escala=1.0, hueco=False):
    """Conjunto mixto: cuatro numéricas, una categórica de 5 valores y una binaria."""
    import numpy as np
    from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table
    rng = np.random.RandomState(semilla)
    x = rng.normal(size=(n, 6))
    x[:, 4], x[:, 5] = rng.randint(0, 5, n), rng.randint(0, 2, n)
    s = x[:, 0] + x[:, 1] ** 2 + (x[:, 4] == 2)
    x[rng.uniform(size=x.shape) < ausentes] = np.nan
    at = [ContinuousVariable("x%d" % i) for i in range(4)] + [
        DiscreteVariable("c", values=tuple("abcde")), DiscreteVariable("b", values=("n", "y"))]
    if tarea == "r":
        out = Table.from_numpy(Domain(at, ContinuousVariable("y")), x, s * escala)
    else:
        y = np.digitize(s, np.quantile(s, np.arange(1, clases) / clases)).astype(float)
        values = [str(i) for i in range(clases)]
        if hueco:                 # una clase declarada que no aparece
            y, values = np.where(y >= 1, y + 1, y), values + ["z"]
        out = Table.from_numpy(Domain(at, DiscreteVariable("y", values=tuple(values))), x, y)
    out.name = "datos-%s-%d" % (tarea, semilla)
    return out
