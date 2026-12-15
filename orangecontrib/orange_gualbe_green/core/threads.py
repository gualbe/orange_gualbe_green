# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Un solo hilo para las cuentas pequeñas.

Con matrices de unos miles de filas, OpenBLAS pone a girar todos los núcleos para ganar
nada: diez veces más CPU (y energía) y, con el ordenador ocupado, más lento.
"""
from functools import lru_cache


@lru_cache(maxsize=1)
def _controller():
    import sklearn.tree  # noqa: F401  pylint: disable=unused-import
    from threadpoolctl import ThreadpoolController
    return ThreadpoolController()


def one_thread():
    """Contexto que limita BLAS y OpenMP a un hilo."""
    return _controller().limit(limits=1)
