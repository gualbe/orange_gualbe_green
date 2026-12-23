# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Widget de los tests que envía siempre los mismos datos. File no sirve: depende de los archivos
recientes de cada ordenador."""
from Orange.data import Table
from Orange.widgets.widget import Output, OWWidget

__package__ = "orangecontrib.orange_gualbe_green.widgets"     # de aquí saca Orange el icono


class OWFuente(OWWidget):
    name = "Fuente"
    icon = "icons/category.svg"

    class Outputs:
        data = Output("Data", Table)

    want_main_area = False

    def __init__(self):
        super().__init__()
        self.Outputs.data.send(Table("heart_disease"))
