# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Clase base de los widgets: idioma, tareas en segundo plano y mensajes comunes."""
from AnyQt.QtCore import QLocale, Qt, QTimer
from AnyQt.QtWidgets import QButtonGroup, QComboBox, QRadioButton, QSpacerItem

from Orange.widgets.widget import Msg, OWWidget

from ..core.cancel import Cancelled
from ..i18n import LocalizedError, get_language, tr
from ._common import NOTE_WIDTH
from ._concurrent import ReleasingConcurrentMixin
from ._i18n_qt import I18nMixin


class GreenWidget(OWWidget, ReleasingConcurrentMixin, I18nMixin, openclass=True):
    """Las subclases definen ``completed(resultado)`` y, si hace falta, ``failed()``."""

    class Error(OWWidget.Error):
        failure = Msg("{}")

    class Warning(OWWidget.Warning):
        note = Msg("{}")

    class Information(OWWidget.Information):
        note = Msg("{}")

    def __init__(self):
        OWWidget.__init__(self)
        ReleasingConcurrentMixin.__init__(self)
        # Orange da al panel el ancho que pide su contenido al abrirse, cuando los textos aún
        # están vacíos: con esto pide siempre lo suficiente (una nota y los márgenes de su
        # recuadro)
        self.controlArea.layout().addItem(QSpacerItem(NOTE_WIDTH + 14, 0))
        self._pending = None
        self._soon = QTimer(self, singleShot=True)      # muere con el widget
        self._soon.timeout.connect(self._call_pending)

    # - mensajes -
    def say(self, message, key, *fmt):
        """Mensaje traducible, que cambia con el idioma. ``key`` es el texto en inglés."""
        self.show_msg(message, key, *fmt)

    def problem(self, error):
        """Enseña un error del motor en su idioma; los demás son fallos de programa."""
        if not isinstance(error, (LocalizedError, OSError)):
            raise error
        self.show_localized(self.Error.failure, error if isinstance(error, LocalizedError)
                            else str(error))

    def clear_notes(self):
        for m in (self.Error.failure, self.Warning.note, self.Information.note):
            self.clear_msg(m)

    # - controles -
    def tbox(self, parent, key, **kwargs):
        box = super().tbox(parent, key, **kwargs)
        # en macOS el recuadro nativo resta unos píxeles que los textos de varias líneas necesitan
        box.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect)
        return box

    def tradios(self, parent, attr, options, callback=None):
        """Botones de opción ligados a un ajuste. ``options``: pares (valor, texto en inglés)."""
        group, buttons = QButtonGroup(self), {}

        def chosen(value):
            if value != getattr(self, attr):
                setattr(self, attr, value)
                if callback is not None:
                    callback()

        for value, key in options:
            b = buttons[value] = QRadioButton()
            self.bind(b.setText, key)
            b.setChecked(getattr(self, attr) == value)
            b.toggled.connect(lambda on, value=value: on and chosen(value))
            group.addButton(b)
            parent.layout().addWidget(b)
        return buttons

    def tchoice(self, attr, options, callback=None):
        """Desplegable que guarda la clave en ``attr``. ``options``: pares (clave, función o
        texto en inglés). La función da el texto en el idioma activo."""
        combo = QComboBox()
        for key, _ in options:
            combo.addItem("", key)
        self.bind_fn(lambda: [combo.setItemText(i, t() if callable(t) else tr(t))
                              for i, (_, t) in enumerate(options)])
        combo.setCurrentIndex(combo.findData(getattr(self, attr)))

        def chosen(i):
            setattr(self, attr, combo.itemData(i))
            if callback is not None:
                callback()
        combo.activated.connect(chosen)
        return combo

    def i18n_init(self, doc_page):
        super().i18n_init(doc_page)
        self.bind_fn(lambda: self.setLocale(QLocale(get_language())))    # coma o punto

    # - tareas -
    def launch(self, task, *args, **kwargs):
        """Lanza una tarea: ``task(*args, state)``."""
        self.clear_msg(self.Error.failure)
        self.start(task, *args, **kwargs)
        self.task.status_changed.connect(self.setStatusMessage)
        self.task.progress_changed.connect(self.progressBarSet)
        self.progressBarInit()
        self.busy(True)

    def _over(self):
        self.setStatusMessage("")
        self.progressBarFinished()
        self.busy(False)

    def halt(self):
        """Para la tarea en marcha, si la hay."""
        if self.task is not None:
            self.cancel()
            self._over()

    def _later(self, call):
        """Tras volver al bucle de eventos, si el widget sigue vivo."""
        self._pending = call
        self._soon.start(0)

    def _call_pending(self):
        call, self._pending = self._pending, None
        if call is not None:
            call()

    def busy(self, value):
        """Para activar y desactivar controles."""

    def on_done(self, result):
        self._over()
        self.completed(result)

    def on_exception(self, ex):
        self._over()
        if not isinstance(ex, Cancelled):
            self.failed()
            self.problem(ex)

    def on_partial_result(self, result):
        pass

    def completed(self, result):
        raise NotImplementedError

    def failed(self):
        pass

    def onDeleteWidget(self):
        self._soon.stop()
        self.shutdown()
        self.i18n_shutdown()
        super().onDeleteWidget()


def progress_of(state, low=0.0, high=100.0):
    """``progress(hecho, total)`` y ``should_stop`` para las funciones del motor."""
    def progress(done, total=None):
        if total:
            state.set_progress_value(low + (high - low) * done / total)
    return progress


__all__ = ["GreenWidget", "progress_of"]
