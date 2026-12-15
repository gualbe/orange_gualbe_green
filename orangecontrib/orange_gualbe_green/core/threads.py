# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Un solo hilo para las cuentas pequeñas.

Con matrices de unos miles de filas, OpenBLAS pone a girar todos los núcleos para ganar
nada: diez veces más CPU (y energía) y, con el ordenador ocupado, más lento.
"""
import threading
from contextlib import contextmanager
from functools import lru_cache

_lock = threading.Lock()
_state = {"users": 0, "limit": None}


@lru_cache(maxsize=1)
def _controller():
    import sklearn.tree  # noqa: F401  pylint: disable=unused-import
    from threadpoolctl import ThreadpoolController
    return ThreadpoolController()


@contextmanager
def one_thread():
    """Limita BLAS y OpenMP a un hilo mientras alguien esté dentro.

    El límite es de todo el proceso. Si dos hilos entran a la vez, solo el primero guarda los
    valores originales y solo el último los repone; si no, Orange se quedaría con un hilo.
    """
    with _lock:
        if not _state["users"]:
            _state["limit"] = _controller().limit(limits=1)
            _state["limit"].__enter__()
        _state["users"] += 1
    try:
        yield
    finally:
        with _lock:
            _state["users"] -= 1
            if not _state["users"]:
                limit, _state["limit"] = _state["limit"], None
                limit.__exit__(None, None, None)
