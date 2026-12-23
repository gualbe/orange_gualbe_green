# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Mecanica Qt del cambio de idioma en caliente: un bus de senyales
compartido y un mixin que registra los textos de cada control para volver a
aplicarlos cuando cambia el idioma."""
from AnyQt.QtCore import Qt, QObject, Signal
from AnyQt.QtWidgets import QComboBox, QWidget, QHBoxLayout

from Orange.widgets import gui
from Orange.widgets.utils.itemmodels import PyListModel

from ..i18n import tr, get_language, set_language, LANGUAGES, LANGUAGE_NAMES, msg_text, all_texts


class LanguageBus(QObject):
    changed = Signal(str)


bus = LanguageBus()


def switch_language(lang):
    if lang != get_language():
        set_language(lang)
        bus.changed.emit(lang)


class ChoiceModel(PyListModel):
    """Opciones de un desplegable: contiene las claves y ensenya su texto en
    el idioma activo. ``labels`` es {clave: texto en ingles}; una clave sin
    texto (p. ej. el nombre de una columna) se ensenya tal cual."""

    def __init__(self, keys, labels):
        super().__init__(keys)
        self.labels = labels

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and 0 <= index.row() < len(self):
            key = self[index.row()]
            return tr(self.labels[key]) if key in self.labels else str(key)
        return super().data(index, role)

    def retranslate(self):
        if len(self):
            self.dataChanged.emit(self.index(0), self.index(len(self) - 1))


class I18nMixin:
    """Uso: ``self.i18n_init(doc_page)`` al final de ``__init__``; crear los
    textos con ``self.bind(...)``, ``self.tbox(...)``, ``self.tlabel(...)``,
    ``self.tcheck(...)``, ``self.tbutton(...)``; mensajes con
    ``self.show_msg(msg, key, *fmt)``."""

    def _i18n_state(self):
        if not hasattr(self, "_tr_calls"):
            self._tr_calls = []
            self._active_msgs = {}
            self._unknown_choices = []
        return self._tr_calls

    # ---- textos -------------------------------------------------------
    def t(self, key, *fmt):
        return tr(key).format(*fmt) if fmt else tr(key)

    def bind(self, apply_fn, key, *fmt):
        """``apply_fn(text)`` se ejecuta ahora y en cada cambio de idioma."""
        self._i18n_state()

        def run():
            apply_fn(tr(key).format(*fmt) if fmt else tr(key))
        self._tr_calls.append(run)
        run()

    def bind_fn(self, fn):
        """Registra una funcion sin argumentos que se re-ejecuta al cambiar."""
        self._i18n_state().append(fn)
        fn()

    def tbox(self, parent, key, **kwargs):
        box = gui.vBox(parent, "x", **kwargs)
        self.bind(box.setTitle, key)
        return box

    def tlabel(self, parent, key, *fmt):
        label = gui.widgetLabel(parent, "")
        self.bind(label.setText, key, *fmt)
        return label

    def trow(self, parent, key):
        """Fila horizontal con etiqueta traducida; el llamador anyade el control."""
        hb = gui.hBox(parent)
        self.tlabel(hb, key)
        return hb

    def tcheck(self, parent, attr, key, callback=None, tooltip=None):
        cb = gui.checkBox(parent, self, attr, "", callback=callback)
        self.bind(cb.setText, key)
        if tooltip:
            self.bind(cb.setToolTip, tooltip)
        return cb

    def tbutton(self, parent, key, callback, tooltip=None, **kwargs):
        btn = gui.button(parent, self, "", callback=callback, **kwargs)
        self.bind(btn.setText, key)
        if tooltip:
            self.bind(btn.setToolTip, tooltip)
        return btn

    def ttooltip(self, widget, key):
        self.bind(widget.setToolTip, key)

    def tcombo(self, parent, attr, labels, title, keys=None, callback=None, open_keys=False, row=True):
        """Desplegable ligado al ajuste ``attr``, que guarda siempre la clave y
        nunca el texto visible. ``labels`` es {clave: texto en ingles} (o sus
        pares); ``title``, su nombre, que se ensenya delante salvo con
        ``row=False``; ``keys``, las claves que se ofrecen ahora si no son todas
        (se cambian con ``set_choices``). Con ``open_keys`` valen tambien claves
        que no estan en ``labels``.

        Hasta la 0.1.1 se guardaba el texto visible, en el idioma de ese
        momento: aqui se recupera su clave. Lo que no se reconoce vuelve al
        valor por defecto y ``i18n_init`` lo avisa."""
        labels = dict(labels)
        self._recover_choice(attr, labels, title, open_keys)
        keys = list(labels if keys is None else keys)
        if getattr(self, attr) not in keys:
            keys.append(getattr(self, attr))
        model = ChoiceModel(keys, labels)
        combo = gui.comboBox(self.trow(parent, title) if row else parent, self, attr, model=model, callback=callback)
        self.bind_fn(model.retranslate)
        return combo

    def set_choices(self, combo, attr, keys, default, keep=False):
        """Cambia las claves que ofrece un ``tcombo``; conserva la elegida si
        sigue entre ellas, o siempre con ``keep``."""
        current = getattr(self, attr)
        keys = list(keys)
        if keep and current not in keys:
            keys.append(current)
        combo.model()[:] = keys
        setattr(self, attr, current if current in keys else default)

    def _recover_choice(self, attr, labels, title, open_keys):
        value = getattr(self, attr)
        if isinstance(value, str):
            if value in labels:
                return
            for key, label in labels.items():
                if value in all_texts(label):
                    setattr(self, attr, key)
                    return
            if open_keys and value:
                return
        default = getattr(type(self), attr).default
        setattr(self, attr, default)
        self._i18n_state()
        self._unknown_choices.append((title, value, labels.get(default, default)))

    def _unknown_choices_text(self):
        return tr("Saved options not recognised, set to their default value: {}").format("; ".join(
            "%s «%s» → %s" % (tr(title).rstrip(":"), value, tr(label))
            for title, value, label in self._unknown_choices))

    def titems(self, combo, keys):
        """Traduce los textos de los elementos de un combo (mismo numero).
        Solo para combos que se leen por indice; si va ligado a un ajuste,
        ``tcombo``."""
        def apply():
            for i, k in enumerate(keys):
                if i < combo.count():
                    combo.setItemText(i, tr(k))
        self.bind_fn(apply)

    def theaders(self, table, keys):
        self.bind_fn(lambda: table.setHorizontalHeaderLabels([tr(k) for k in keys]))

    # ---- mensajes -----------------------------------------------------
    def show_msg(self, msg, key, *fmt):
        self._i18n_state()
        msg(tr(key).format(*fmt) if fmt else tr(key))
        self._active_msgs[id(msg)] = (msg, key, fmt)

    def show_localized(self, msg, localized):
        """Muestra un LocalizedMessage/LocalizedError del nucleo."""
        self._i18n_state()
        msg(msg_text(localized))
        self._active_msgs[id(msg)] = (msg, localized, None)

    def clear_msg(self, msg):
        msg.clear()
        if hasattr(self, "_active_msgs"):
            self._active_msgs.pop(id(msg), None)

    def _retranslate_messages(self):
        for msg, key, fmt in list(getattr(self, "_active_msgs", {}).values()):
            if not msg.is_shown():
                continue
            if callable(key):
                msg(key())
            elif fmt is None:
                msg(msg_text(key))
            else:
                msg(tr(key).format(*fmt) if fmt else tr(key))

    # ---- ciclo de vida ------------------------------------------------
    def i18n_init(self, doc_page):
        self._i18n_state()
        self._doc_page = doc_page
        bar = self.statusBar()
        holder = QWidget()
        lay = QHBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        self._lang_combo = QComboBox()
        for lang in LANGUAGES:
            self._lang_combo.addItem(LANGUAGE_NAMES[lang], lang)
        self._lang_combo.setCurrentIndex(LANGUAGES.index(get_language()))
        self._lang_combo.currentIndexChanged.connect(
            lambda i: switch_language(self._lang_combo.itemData(i)))
        self.bind(self._lang_combo.setToolTip, "Language")
        lay.addWidget(self._lang_combo)
        bar.addPermanentWidget(holder)
        bus.changed.connect(self._on_language_changed)
        self.Warning.add_message("unknown_choices")
        if self._unknown_choices:
            msg = self.Warning.unknown_choices
            msg(self._unknown_choices_text())
            self._active_msgs[id(msg)] = (msg, self._unknown_choices_text, None)

    def _on_language_changed(self, lang):
        combo = getattr(self, "_lang_combo", None)
        if combo is not None and combo.itemData(combo.currentIndex()) != lang:
            combo.blockSignals(True)
            combo.setCurrentIndex(LANGUAGES.index(lang))
            combo.blockSignals(False)
        self.retranslate()

    def retranslate(self):
        for fn in list(getattr(self, "_tr_calls", [])):
            try:
                fn()
            except RuntimeError:   # control destruido
                pass
        self._retranslate_messages()
        hook = getattr(self, "retranslate_dynamic", None)
        if hook is not None:
            hook()

    def i18n_shutdown(self):
        try:
            bus.changed.disconnect(self._on_language_changed)
        except (TypeError, RuntimeError):
            pass
