# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Dataset Catalog: buscar y descargar conjuntos de datos de fuentes conocidas."""
import os
from dataclasses import replace

import numpy as np
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QScrollArea, QSpinBox, QSplitter, QWidget)

from Orange.data import Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Output

from .. import api
from ..core.sources import SUITES
from ..i18n import LocalizedError, msg_text, tr
from ._base import GreenWidget, progress_of
from ._common import (GREEN, ORANGE, RED, TASK_COLORS, TASK_LABELS, Column, LogAxis, Note,
                      RowsTable, boolean, count, dots, esc, num, number, one_of, percent, plot,
                      sanitize_settings, size, text)
from ._shared import store

SOURCES = (("curated", "Recommended (reviewed one by one)"), ("openml", "OpenML"),
           ("pmlb", "PMLB"), ("uci", "UCI"), ("folder", "A folder of this computer"))
LICENCE_COLORS = {"open": GREEN, "restricted": RED, "unknown": ORANGE}
MAX_MB = 1000


def _list(source, online, refresh, state):
    """Las fichas de una fuente; sin ``online``, solo lo que ya se sabe sin usar la red."""
    state.set_status(tr("Reading the list…"))
    stop = state.is_interruption_requested
    if online or not source.online or source.key == "curated":
        batches = {"partial": lambda found, total: state.set_partial_result(
            (*_ready(source, found), total))} if source.by_batches else {}
        entries = source.entries(refresh=refresh, progress=progress_of(state), should_stop=stop,
                                 **batches)
    else:
        entries = source.cached_entries(should_stop=stop)
        if entries is None:
            return "list", None, set(), 0, online
    return "list", *_ready(source, entries), getattr(entries, "missing", 0), online


def _ready(source, entries):
    """Las fichas con su familia y las claves de las que ya están descargadas."""
    families = api.group_families([(e.name, e.rows, e.columns, e.classes) for e in entries])
    entries = [e if e.family else replace(e, family=f) for e, f in zip(entries, families)]
    return entries, {e.key for e in entries if source.is_downloaded(e)}


def _fetch(source, entries, max_mb, first, state):
    """Descarga las que falten y lee la primera. Un fallo no impide seguir con las demás."""
    stop, problems, got, table = state.is_interruption_requested, [], {}, None
    for i, e in enumerate(entries):
        state.set_status(tr("Downloading {} ({} of {})").format(e.name, i + 1, len(entries)))
        low, high = 100 * i / len(entries), 100 * (i + 1) / len(entries)
        state.set_progress_value(low)
        try:
            full = source.download(e, max_mb, progress_of(state, low, high), stop)
            # al descargar se conocen la licencia y la descripción
            got[e.key] = replace(e, licence=full.licence or e.licence, page=full.page or e.page,
                                 extra={**e.extra, **full.extra})
        except LocalizedError as error:
            problems.append((e.name, error))
    if first is not None and first.key in got:
        try:
            table = _named(source.load(first, max_mb, should_stop=stop), first)
        except LocalizedError as error:
            problems.append((first.name, error))
    return "fetch", got, table, first, problems


def _open(source, entry, state):
    state.set_status(tr("Opening {}…").format(entry.name))
    return "open", _named(source.load(entry, should_stop=state.is_interruption_requested),
                          entry), entry


def _named(table, entry):
    table.name = entry.name
    return table


class OWDatasetCatalog(GreenWidget):
    name = "Dataset Catalog"
    description = "Search datasets in OpenML, PMLB, UCI or a folder, with their size, task and " \
                  "licence, and download them to use them or to build a knowledge base."
    icon = "icons/datasetcatalog.svg"
    priority = 10
    keywords = ["openml", "pmlb", "uci", "download", "datasets", "catálogo", "repository"]

    class Outputs:
        data = Output("Data", Table)
        chosen = Output("Datasets", api.DatasetSelection)

    source_key = Setting("curated")
    folder_path = Setting("")
    search_text = Setting("")
    task_filter = Setting("")
    min_rows = Setting(0)
    max_rows = Setting(0)                 # 0 = sin límite
    max_columns = Setting(0)
    suite = Setting("")
    only_open = Setting(False)
    one_per_family = Setting(False)
    max_mb = Setting(200)
    chosen_by_source = Setting({})
    splitter_state = Setting(b"")

    def __init__(self):
        super().__init__()
        whole = number(0, 10 ** 9, int)
        sanitize_settings(self, {
            "source_key": one_of([k for k, _ in SOURCES]), "folder_path": text,
            "search_text": text, "task_filter": one_of(("", *TASK_LABELS)), "min_rows": whole,
            "max_rows": whole, "max_columns": whole, "suite": one_of(("", *SUITES)),
            "only_open": boolean, "one_per_family": boolean, "max_mb": number(1, MAX_MB, int),
            "chosen_by_source": _chosen_setting})
        self.entries, self.downloaded, self.source = [], set(), None
        self.listed, self.kind, self.table_data = False, "", None
        self.missing = 0              # fichas que la fuente no ha llegado a dar
        self.reading = None           # (leídas, total) mientras llega un listado
        self._online = None

        box = self.tbox(self.controlArea, "Source")
        self.source_combo = QComboBox()
        for key, _ in SOURCES:
            self.source_combo.addItem("", key)
        self.titems(self.source_combo, [t for _, t in SOURCES])
        self.source_combo.setCurrentIndex([k for k, _ in SOURCES].index(self.source_key))
        self.source_combo.activated.connect(self._source_chosen)
        box.layout().addWidget(self.source_combo)
        self.list_button = self.tbutton(box, "Get the list", self.get_list, autoDefault=False)
        self.folder_button = self.tbutton(box, "Choose folder…", self._choose_folder,
                                          autoDefault=False)
        self.source_note = Note()
        box.layout().addWidget(self.source_note)

        box = self.tbox(self.controlArea, "Filter")
        self.search_edit = QLineEdit(self.search_text)
        self.search_edit.setClearButtonEnabled(True)
        self.bind(self.search_edit.setPlaceholderText, "Words in the name")
        self.search_edit.textChanged.connect(lambda t: self._filter_set("search_text", t))
        box.layout().addWidget(self.search_edit)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        box.layout().addLayout(form)
        self.task_combo = QComboBox()
        for key in ("", *TASK_LABELS):
            self.task_combo.addItem("", key)
        self.titems(self.task_combo, ["Any", *TASK_LABELS.values()])
        self.task_combo.setCurrentIndex(self.task_combo.findData(self.task_filter))
        self.task_combo.activated.connect(
            lambda i: self._filter_set("task_filter", self.task_combo.itemData(i)))
        self._field(form, "Task:", self.task_combo)
        for attr, label, special in (("min_rows", "Rows, at least:", "Any"),
                                     ("max_rows", "Rows, at most:", "Any"),
                                     ("max_columns", "Features, at most:", "Any")):
            spin = QSpinBox()
            spin.setRange(0, 10 ** 9)
            spin.setValue(getattr(self, attr))
            spin.setSingleStep(10 if attr == "max_columns" else 100)
            spin.setKeyboardTracking(False)
            self.bind(spin.setSpecialValueText, special)
            spin.valueChanged.connect(lambda v, attr=attr: self._filter_set(attr, v))
            self._field(form, label, spin)
        self.suite_combo = QComboBox()
        self.suite_combo.addItem("", "")
        for key, (_, _, name) in SUITES.items():
            self.suite_combo.addItem(name, key)
        self.bind(lambda t: self.suite_combo.setItemText(0, t), "Any")
        self.suite_combo.setCurrentIndex(self.suite_combo.findData(self.suite))
        self.suite_combo.activated.connect(
            lambda i: self._filter_set("suite", self.suite_combo.itemData(i)))
        self.suite_label = self._field(form, "Collection:", self.suite_combo)
        self.open_check = self._check(box, "only_open", "Only with an open licence")
        self.family_check = self._check(box, "one_per_family", "Only one of each family")
        self.bind(self.family_check.setToolTip,
                  "Versions and samples of the same data teach a model the same thing.")

        box = self.tbox(self.controlArea, "Chosen")
        self.chosen_note = Note()
        box.layout().addWidget(self.chosen_note)
        row = QFormLayout()
        spin = QSpinBox()
        spin.setRange(1, MAX_MB)
        spin.setSuffix(" MB")
        spin.setValue(self.max_mb)
        spin.valueChanged.connect(lambda v: setattr(self, "max_mb", v))
        self._field(row, "Largest download:", spin)
        box.layout().addLayout(row)
        self.get_button = self.tbutton(box, "Download", self.download, autoDefault=False)
        self.stop_button = self.tbutton(box, "Stop", self._stop_pressed, autoDefault=False)
        self.none_button = self.tbutton(box, "Choose none", self._choose_none, autoDefault=False)
        gui.rubber(self.controlArea)

        self.count_label = QLabel()
        top = QWidget()
        lay = QHBoxLayout(top)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.count_label, 1)
        self.all_button = QPushButton()
        self.all_button.setAutoDefault(False)
        self.bind(self.all_button.setText, "Choose all shown")
        self.all_button.clicked.connect(lambda: self.table.selectAll())
        lay.addWidget(self.all_button)
        self.mainArea.layout().addWidget(top)
        self.table = RowsTable([
            Column("Name", lambda e: e.name, width=230),
            Column("Task", lambda e: e.task, lambda e: tr(TASK_LABELS[e.task]) if e.task else "?",
                   color=lambda e: TASK_COLORS.get(e.task)),
            Column("Rows", lambda e: e.rows, lambda e: num(e.rows, 0)),
            Column("Features", lambda e: e.columns, lambda e: num(e.columns, 0)),
            Column("Classes", lambda e: e.classes, lambda e: num(e.classes, 0) if e.classes else ""),
            Column("Missing", lambda e: e.missing, lambda e: percent(e.missing, 1) if e.missing
                   else "" if e.missing == 0 else "?"),
            Column("Licence", lambda e: e.licence, lambda e: e.licence or "?", width=130,
                   color=lambda e: LICENCE_COLORS[api.licence_status(e.licence)],
                   about="Green: open. Orange: read its page. Red: it has restrictions."),
            Column("Here", lambda e: e.key in self.downloaded,
                   lambda e: "✓" if e.key in self.downloaded else "", right=False,
                   about="Already downloaded."),
            Column("Family", lambda e: e.family),
        ], key=lambda e: e.key)
        self.table.changed.connect(self._selection_changed)
        self.map = plot(left=LogAxis("left", count),
                        bottom=LogAxis("bottom", count))
        self.map.setMinimumHeight(180)
        self.details = Note()
        self.details.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.details.setContentsMargins(6, 4, 6, 4)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.details)
        side = QSplitter(Qt.Orientation.Vertical)
        side.addWidget(self.map)
        side.addWidget(scroll)
        side.setSizes([320, 300])
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.table)
        self.splitter.addWidget(side)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([780, 330])
        self.mainArea.layout().addWidget(self.splitter, 1)
        if self.splitter_state:
            self.splitter.restoreState(self.splitter_state)
        self.splitter.splitterMoved.connect(
            lambda *_: setattr(self, "splitter_state", bytes(self.splitter.saveState())))
        self.i18n_init("datasetcatalog")
        self.busy(False)
        self._source_changed()

    def sizeHint(self):
        return QSize(1380, 760)

    def _field(self, form, key, control):
        label = QLabel()
        self.bind(label.setText, key)
        form.addRow(label, control)
        return label

    def _check(self, box, attr, key):
        c = QCheckBox()
        c.setChecked(getattr(self, attr))
        self.bind(c.setText, key)
        c.toggled.connect(lambda on: self._filter_set(attr, on))
        box.layout().addWidget(c)
        return c

    # - fuente -
    def _make_source(self):
        if self.source_key == "folder":
            return api.Folder(self.folder_path) if self.folder_path else None
        if self._online is None:
            self._online = api.online_sources(store().root)
        if self.source_key == "curated":
            return api.Curated(self._online)
        return self._online[self.source_key]

    def _source_chosen(self, i):
        key = self.source_combo.itemData(i)
        if key != self.source_key:
            self.source_key = key
            self._source_changed()

    def _source_changed(self):
        """Enseña lo que se sabe de la fuente sin usar la red."""
        self.halt()
        self.clear_notes()
        self.entries, self.downloaded, self.listed, self.table_data = [], set(), False, None
        self.missing, self.reading = 0, None
        self.source = self._make_source()
        folder = self.source_key == "folder"
        self.folder_button.setVisible(folder)
        self.list_button.setVisible(self.source_key not in ("folder", "curated"))
        for w in (self.suite_combo, self.suite_label):
            w.setVisible(self.source_key == "openml")
        # el listado de OpenML no dice las licencias: solo la ficha de cada conjunto
        self.open_check.setEnabled(self.source_key not in ("openml", "folder"))
        self.show_all()
        self.send_chosen()
        self.Outputs.data.send(None)
        if self.source is not None:
            self.kind = "list"
            self.launch(_list, self.source, False, False)

    def _choose_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, tr("Choose folder…").rstrip("…"), self.folder_path or os.path.expanduser("~"))
        if path:
            self.folder_path = path
            self._source_changed()

    def get_list(self):
        """Pide el listado a la fuente: la única ocasión en que se consulta."""
        self.clear_notes()
        self.kind, self.reading = "list", (0, None)
        # si faltan fichas se piden solo esas; si no, se vuelve a preguntar todo
        self.launch(_list, self.source, True, self.listed and not self.missing)
        self._show_count()

    def on_partial_result(self, result):
        """Un lote del listado: se ve sin esperar al resto."""
        entries, downloaded, total = result
        self.reading = len(entries), total
        # al actualizar, lo que ya se veía sigue hasta que llega lo nuevo
        merged = {e.key: e for e in self.entries}
        merged.update((e.key, e) for e in entries)
        self.entries = list(merged.values())
        self.downloaded |= downloaded
        self.show_table()

    def _stop_pressed(self):
        reading, self.reading = self.reading, None
        self.halt()
        if reading is not None and self.entries and not self.listed:
            self.missing = max((reading[1] or 0) - reading[0], 0)
            self.send_chosen()
        self._show_count()

    # - filtro -
    def _filter_set(self, attr, value):
        if getattr(self, attr) != value:
            setattr(self, attr, value)
            self.show_table()

    def shown(self):
        openml = self.source_key == "openml"
        found = api.search(self.entries, api.Filter(
            text=self.search_text, task=self.task_filter or None, min_rows=self.min_rows,
            max_rows=self.max_rows or None, max_columns=self.max_columns or None,
            suite=(self.suite or None) if openml else None,
            one_per_family=self.one_per_family))
        if self.only_open and self.open_check.isEnabled():
            found = [e for e in found if api.licence_status(e.licence) == "open"]
        return found

    # - elección -
    @property
    def chosen(self):
        return self.chosen_by_source.get(self.source_key, [])

    def _set_chosen(self, keys):
        self.chosen_by_source = {**self.chosen_by_source, self.source_key: list(keys)}

    def _selection_changed(self):
        """Lo elegido que el filtro esconde sigue elegido."""
        shown = {e.key for e in self.table.rows_model.rows}
        picked = self.table.selected_keys()
        self._set_chosen([k for k in self.chosen if k not in shown] + picked)
        self._after_choice()

    def _choose_none(self):
        self._set_chosen([])
        self.table.clearSelection()
        self._after_choice()

    def _after_choice(self):
        self._show_chosen()
        self._draw_map()
        self._show_details()
        self.send_chosen()
        self._open_first()

    def chosen_entries(self):
        keys = set(self.chosen)
        return [e for e in self.entries if e.key in keys]

    def _current(self):
        rows = self.table.selected()
        return rows[0] if rows else None

    def _open_first(self):
        """La tabla del primero elegido sale sola si ya está descargado."""
        if self.task is not None and self.kind != "open":
            return
        entry = self._current()
        if entry is None or entry.key not in self.downloaded:
            self.halt()
            self.table_data = None
            self.Outputs.data.send(None)
        elif self.table_data != entry.key:
            self.kind = "open"
            self.launch(_open, self.source, entry)

    def download(self):
        entries = self.chosen_entries()
        if entries:
            self.clear_notes()
            self.kind = "fetch"
            self.launch(_fetch, self.source, entries, self.max_mb, self._current())

    def send_chosen(self):
        entries = self.chosen_entries()
        self.Outputs.chosen.send(api.DatasetSelection(self.source, entries) if entries else None)

    # - tareas -
    def busy(self, value):
        working = value and self.kind != "open"
        self.stop_button.setEnabled(value)
        self.list_button.setEnabled(not working)
        self.get_button.setEnabled(not working and any(
            k not in self.downloaded for k in self.chosen))

    def completed(self, result):
        kind = result[0]
        if kind == "list":
            _, entries, self.downloaded, self.missing, online = result
            self.reading = None
            self.listed = entries is not None
            self.entries = entries or []
            if online and self.missing:
                self.say(self.Warning.note, "{} stopped answering: {} datasets are missing. Press "
                         "“Get the rest” later to ask only for those.", self.source.name,
                         self.missing)
            self.show_all()
            self.send_chosen()
            # diferido: no se puede lanzar una tarea al acabar otra (trampa 25)
            self._later(self._open_first)
        elif kind == "fetch":
            _, got, table, first, problems = result
            self.downloaded |= set(got)
            self.entries = [got.get(e.key, e) for e in self.entries]
            self._send_table(table, first)
            if problems:
                self.say(self.Warning.note, "Not downloaded: {}", "; ".join(
                    "%s (%s)" % (n, msg_text(e).rstrip(".")) for n, e in problems[:5])
                    + (" …" if len(problems) > 5 else ""))
            self.show_all()
            self.send_chosen()
        else:
            self._send_table(result[1], result[2])
        self.busy(False)

    def failed(self):
        self.reading = None
        self._show_count()
        if self.kind != "list":
            self.table_data = None
            self.Outputs.data.send(None)

    def _send_table(self, table, entry):
        self.table_data = entry.key if table is not None else None
        self.Outputs.data.send(table)

    # - vistas -
    def retranslate_dynamic(self):
        self.table.retranslate()
        self.show_all()

    def show_all(self):
        notes = {
            "curated": "The datasets of the built-in knowledge base, reviewed one by one. Seeing "
                       "this list does not use the network.",
            "openml": "Thousands of datasets of all kinds: look at each one before using it.",
            "pmlb": "Datasets prepared to compare algorithms.",
            "uci": "The classic repository. Only those served as a single table.",
            "folder": "CSV, TSV, TAB, ARFF and XLSX. If the file does not say which column is "
                      "the target, it is the last one."}
        note = tr(notes[self.source_key])
        if self.source_key == "folder" and self.folder_path:
            note += "<br><b>%s</b>" % esc(self.folder_path)
        self.source_note.setText(note)
        self.bind_list_button()
        self.show_table()

    def bind_list_button(self):
        self.list_button.setText(tr("Get the rest") if self.missing else
                                 tr("Update the list") if self.listed else tr("Get the list"))

    def show_table(self):
        found = self.shown()
        self.table.set_rows(found, keep=self.chosen, still=self.reading is not None)
        self._show_count()
        self.all_button.setEnabled(bool(found))
        self._show_chosen()
        self._draw_map()
        self._show_details()

    def _show_count(self):
        self.bind_list_button()
        shown = tr("{} of {} datasets").format(
            num(len(self.table.rows_model.rows), 0), num(len(self.entries), 0))
        if self.reading is not None and self.reading[1]:
            shown += " · " + tr("reading the list: {} of {}…").format(*self.reading)
        elif self.reading is not None:
            shown = tr("Waiting for {} to answer. If it is busy, it can take a minute.").format(
                self.source.name)
        elif self.missing:
            shown += " · " + tr("{} missing").format(num(self.missing, 0))
        elif not self.entries and not self.listed and self.source_key not in ("curated", "folder"):
            shown = tr("Press “Get the list” to ask the source for its datasets.")
        self.count_label.setText(shown)

    def _show_chosen(self):
        n, here = len(self.chosen), sum(k in self.downloaded for k in self.chosen)
        lines = [tr("Chosen: {}. Already here: {}.").format(n, here) if n else
                 tr("Choose datasets in the table (Ctrl or Shift for several).")]
        hidden = len(set(self.chosen) - {e.key for e in self.table.rows_model.rows})
        if hidden and self.entries:
            lines.append(tr("Chosen but hidden by the filter: {}.").format(hidden))
        self.chosen_note.setText("<br>".join(lines))
        self.none_button.setEnabled(bool(n))
        self.busy(self.task is not None)

    def _draw_map(self):
        self.map.clear()
        rows = [e for e in self.table.rows_model.rows if e.rows and e.columns]
        chosen = set(self.chosen)
        groups = [(t, c, [e for e in rows if e.task == t]) for t, c in TASK_COLORS.items()]
        for _, color, es in groups:
            for mark in (False, True):
                part = [e for e in es if (e.key in chosen) == mark]
                if part:
                    self.map.addItem(dots(
                        np.log10([e.rows for e in part]), np.log10([e.columns for e in part]),
                        color, 11 if mark else 6, 255 if mark else 70,
                        data=[e.name for e in part], tip=str, outline="k" if mark else None))
        self.map.setLabel("bottom", tr("Rows"))
        self.map.setLabel("left", tr("Features"))
        self.map.autoRange()

    def _show_details(self):
        e = self._current()
        if e is None:
            self.details.setText(tr("Choose a dataset to see its details."))
            return
        lines = ["<b>%s</b>" % esc(e.name)]
        if e.task:
            lines.append(tr(TASK_LABELS[e.task]))
        if e.rows and e.columns:
            lines.append(tr("{} rows and {} features").format(num(e.rows, 0), num(e.columns, 0)))
        if e.size:
            lines.append(size(e.size))
        status = {"open": "Open licence", "restricted": "Licence with restrictions",
                  "unknown": "Licence not clear: read its page"}[api.licence_status(e.licence)]
        if self.source_key != "folder":
            lines.append("<span style='color:%s'>%s</span>%s" % (
                LICENCE_COLORS[api.licence_status(e.licence)], tr(status),
                ": " + esc(e.licence) if e.licence else ""))
        if e.page.startswith("https://"):
            lines.append("<a href='%s'>%s</a>" % (esc(e.page), tr("Open its page")))
        about = str(e.extra.get("about") or "")
        if about:
            lines.append("<br>" + esc(about[:1500]))
        elif "about" in e.extra:                # ya se ha pedido la ficha, y no la trae
            lines.append("<br><i>%s</i>" % tr("The source gives no description."))
        self.details.setText("<br>".join(lines))

    def send_report(self):
        self.report_items(((tr("Source"), self.source_combo.currentText()),
                           (tr("Chosen"), ", ".join(e.name for e in self.chosen_entries()))))


def _chosen_setting(v):
    if not isinstance(v, dict):
        raise ValueError(v)
    known = {k for k, _ in SOURCES}
    return {k: [x for x in keys if isinstance(x, str)] for k, keys in v.items()
            if k in known and isinstance(keys, (list, tuple))}


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWDatasetCatalog).run()
