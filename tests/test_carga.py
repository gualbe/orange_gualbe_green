# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Carga de otros programas al medir tiempos: se nota, se espera, se repite y se marca.

Conviene pasarlo sin nada más en marcha.
"""
from _util import carpeta, check, fin, tabla

import os
import subprocess
import sys
import time

import numpy as np

from orangecontrib.orange_gualbe_green.core import experiments as ex
from orangecontrib.orange_gualbe_green.core.knowledge import KnowledgeBase
from orangecontrib.orange_gualbe_green.core.load import LoadMonitor

QUEMAR = "import time; f = time.time() + 60\nwhile time.time() < f: pass"
# nietos huérfanos: para el motor son otro programa cualquiera
LANZAR = ("import subprocess, sys\nfor _ in range(4):\n    print(subprocess.Popen("
          "[sys.executable, '-c', sys.argv[1]], stdout=-3, stderr=-3).pid)")


def medir(trabajo, segundos=4):
    m = LoadMonitor()
    m.sample(force=True)
    trabajo(time.time() + segundos)
    m.sample(force=True)
    return m.cores()


def nada(hasta):
    time.sleep(hasta - time.time())


def ordenar(hasta):
    a = np.random.rand(400, 400)
    while time.time() < hasta:
        np.sort(a, axis=0)


if __name__ == "__main__" and ex.psutil is not None:
    reposo = medir(nada)
    pids = [int(p) for p in subprocess.run(
        [sys.executable, "-c", LANZAR, QUEMAR], text=True, capture_output=True,
        check=True).stdout.split()]
    try:
        time.sleep(1)
        ocupado = medir(nada)
        check(ocupado > reposo + 2.5, "ve la CPU de otros: %.1f núcleos, y antes %.1f" % (
            ocupado, reposo))
        b = KnowledgeBase.create(os.path.join(carpeta(), "carga.greenkb"), "carga")
        vistos, t = [], tabla(300, "c")
        ex.run(b, [ex.Item(t.name, lambda: t)], ex.Config(
            max_load=reposo + 2, idle_wait=1, attempts=2), ("tree",), vistos.append,
            phases=("time",))
        t = b.timings()[0]
        check(any(e.kind == "waiting" for e in vistos), "espera a que se calme")
        check(t["clean"] == 0 and t["attempts"] == 2 and t["load"] > 2,
              "lo contaminado se repite y, si no hay manera, queda marcado")
    finally:
        for p in pids:
            try:
                ex.psutil.Process(p).kill()
            except ex.psutil.Error:
                pass
    time.sleep(1)
    propia = medir(ordenar)
    check(propia < reposo + 1, "no confunde la propia: %.1f" % propia)
if __name__ == "__main__":
    fin()
