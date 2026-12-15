# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Widget de ejemplo de la plantilla: recibe una tabla y la reenvía.

Sustitúyelo por el primer widget real del add-on (y renombra su icono, su
página de ayuda y su test).
"""
from Orange.data import Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Msg, OWWidget, Output


class OWEjemplo(OWWidget):
    name = "Ejemplo"
    description = "Recibe una tabla de datos y la reenvía sin cambios."
    icon = "icons/owejemplo.svg"
    priority = 10
    keywords = ["ejemplo"]

    class Inputs:
        data = Input("Data", Table)

    class Outputs:
        data = Output("Data", Table)

    class Warning(OWWidget.Warning):
        sin_filas = Msg("La tabla no tiene filas.")

    # Ojo: ningún Setting puede llamarse como un método de QWidget/OWWidget
    # (window, parent, close, update, show, size, summary...).
    auto_apply = Setting(True)

    want_main_area = False

    def __init__(self):
        super().__init__()
        self.data = None
        box = gui.widgetBox(self.controlArea, "Información")
        self.info_label = gui.widgetLabel(box, "Sin datos.")
        gui.auto_apply(self.buttonsArea, self, "auto_apply")

    @Inputs.data
    def set_data(self, data):
        self.data = data
        self.Warning.clear()
        if data is None:
            self.info_label.setText("Sin datos.")
        else:
            self.info_label.setText("%d filas, %d atributos." % (len(data), len(data.domain.attributes)))
            if not len(data):
                self.Warning.sin_filas()
        self.commit.now()

    @gui.deferred
    def commit(self):
        self.Outputs.data.send(self.data)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWEjemplo).run(Table("iris"))
