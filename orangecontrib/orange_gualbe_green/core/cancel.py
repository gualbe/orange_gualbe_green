# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Cancelación de las operaciones largas del motor.

Todas aceptan ``should_stop``, una función sin argumentos que devuelve si hay que parar.
"""


class Cancelled(Exception):
    """Alguien ha pedido parar. Lo ya guardado sigue siendo válido."""


def check(should_stop):
    if should_stop is not None and should_stop():
        raise Cancelled()
