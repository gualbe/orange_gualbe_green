# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Algorithm Recommender: qué algoritmos probar con unos datos, antes de entrenar ninguno."""
import math

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QSlider, QSplitter, QTabWidget,
                             QVBoxLayout, QWidget)

from Orange.base import Learner
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, StringVariable, Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from .. import api
from ..core.algorithms import FAMILIES, get
from ..i18n import localized, msg_text, tr
from ._base import GreenWidget
from ._common import (GREEN, GREY, TASK_LABELS, Bar, Column, LogAxis, Note, PointNames, RowsTable,
                      algorithm_name, dots, esc, expectations, metric_name, num, number, one_of,
                      percent, plot, sanitize_settings, seconds, text)
from ._shared import active_model, bus, speed

TRIO, CHOSEN = "trio", "chosen"


def _compute(data, model, state):
    state.set_status(tr("Describing the data…"))
    return api.Advice.of(data, model or active_model(), speed())


class Card(QFrame):
    """Uno de los tres recomendados."""

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setStyleSheet("#card {border: 1px solid %s; border-radius: 7px;}" % GREEN)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(11, 7, 11, 8)
        self.body = QLabel()
        self.body.setTextFormat(Qt.TextFormat.RichText)
        self.body.setWordWrap(True)
        lay.addWidget(self.body)


class OWAlgorithmRecommender(GreenWidget):
    name = "Algorithm Recommender"
    description = "Recommend which learning algorithms to try on a dataset, with their expected " \
                  "accuracy, time and risk, without training any."
    icon = "icons/recommender.svg"
    priority = 50
    keywords = ["meta-learning", "automl", "green", "recomendador", "algorithm selection"]

    class Inputs:
        data = Input("Data", Table)
        model = Input("Model", api.ModelInUse)

    class Outputs:
        first = Output("First Learner", Learner, default=True)
        second = Output("Second Learner", Learner)
        third = Output("Third Learner", Learner)
        advice = Output("Recommendation", api.Advice)
        ranking = Output("Ranking", Table)

    time_weight = Setting(0)              # 0-100
    measure = Setting("")                  # vacía: la principal de la tarea
    send_what = Setting(TRIO)
    splitter_state = Setting(b"")

    def __init__(self):
        super().__init__()
        sanitize_settings(self, {"time_weight": number(0, 100, int), "measure": text,
                                 "send_what": one_of((TRIO, CHOSEN))})
        self.data = self.model = self.advice = self.outcome = None

        box = self.tbox(self.controlArea, "Goal")
        self.tlabel(box, "Measure of accuracy:")
        self.metric_combo = QComboBox()
        box.layout().addWidget(self.metric_combo)
        self.metric_combo.activated.connect(self._metric_chosen)
        gui.separator(box)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setPageStep(10)
        self.slider.setValue(self.time_weight)
        self.slider.valueChanged.connect(self._weight_changed)
        ends = gui.hBox(box)
        self.tlabel(ends, "Accuracy")
        self.weight_label = QLabel()
        self.weight_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ends.layout().addWidget(self.weight_label, 1)
        self.tlabel(ends, "Saving time")
        box.layout().addWidget(self.slider)

        box = self.tbox(self.controlArea, "Learners to send")
        self.tradios(box, "send_what", ((TRIO, "The three recommended"),
                                        (CHOSEN, "Those chosen in the ranking")),
                     self.send_learners)
        self.sent_note = Note()
        box.layout().addWidget(self.sent_note)

        box = self.tbox(self.controlArea, "What to expect")
        self.model_note = Note()
        box.layout().addWidget(self.model_note)
        gui.rubber(self.controlArea)

        self.head = Note()
        self.mainArea.layout().addWidget(self.head)
        strip = QWidget()
        lay = QHBoxLayout(strip)
        lay.setContentsMargins(0, 0, 0, 4)
        self.cards = [Card() for _ in range(3)]
        for c in self.cards:
            lay.addWidget(c, 1)
        self.strip = strip
        self.mainArea.layout().addWidget(strip)

        self.table = RowsTable([
            Column("", lambda r: r["place"], lambda r: str(r["place"]), width=34),
            Column("Algorithm", lambda r: r["name"], lambda r: r["name"] + (" ★" if r["trio"] else ""),
                   color=lambda r: GREEN if r["trio"] else None, about="★: one of the three."),
            Column("Family", lambda r: r["family"]),
            Column("Expected loss", lambda r: r["c"].cost, lambda r: num(r["c"].cost, 3),
                   bar=self._loss_bar, width=215, tip=self._loss_tip,
                   about="How much worse than the best algorithm for this dataset. The band holds "
                         "the loss in 8 out of 10 similar datasets."),
            Column("Time", lambda r: r["c"].seconds, lambda r: seconds(r["c"].seconds),
                   about="CPU time of one training on this computer."),
            Column("Risk of failure", lambda r: r["c"].failure_risk,
                   lambda r: percent(r["c"].failure_risk),
                   about="It takes too long, runs out of memory or gives an error."),
            Column("Evidence", lambda r: r["c"].support, lambda r: num(r["c"].support, 0),
                   about="How many similar datasets support the estimate."),
        ], key=lambda r: r["c"].algorithm)
        self.table.changed.connect(self._chosen_changed)
        self.time_axis = LogAxis("bottom", seconds)
        self.plot = plot(bottom=self.time_axis)
        self.point_names = PointNames(self.plot)
        self.similar = RowsTable([
            Column("Similar dataset", lambda r: r["name"]),
            Column("Weight", lambda r: r["weight"], lambda r: percent(r["weight"], 1),
                   about="How much it counts in this recommendation."),
            Column("Its best algorithm", lambda r: r["best"]),
        ], key=lambda r: r["name"], multiple=False)
        self.tabs = QTabWidget()
        self.tabs.addTab(self.plot.framed(), "")
        self.tabs.addTab(self.similar, "")
        self.bind_fn(lambda: [self.tabs.setTabText(i, tr(k)) for i, k in enumerate(
            ("Accuracy and time", "Similar datasets"))])
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.splitter.addWidget(self.table)
        self.splitter.addWidget(self.tabs)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([330, 330])
        self.splitter.setChildrenCollapsible(False)
        self.mainArea.layout().addWidget(self.splitter, 1)
        if self.splitter_state:
            self.splitter.restoreState(self.splitter_state)
        self.splitter.splitterMoved.connect(self._remember)
        self.i18n_init("algorithmrecommender")
        bus.models.connect(self._model_changed)
        self.show_all()

    def sizeHint(self):
        return QSize(1290, 800)

    def _remember(self, *_):
        self.splitter_state = bytes(self.splitter.saveState())

    # - entradas -
    @Inputs.data
    def set_data(self, data):
        self.data = data

    @Inputs.model
    def set_model(self, model):
        self.model = model

    def handleNewSignals(self):
        self.restart()

    def _model_changed(self):
        if self.model is None and self.data is not None:
            self.restart()

    def restart(self):
        self.halt()
        self.clear_notes()
        self.advice = self.outcome = None
        if self.data is not None:
            self.launch(_compute, self.data, self.model)
        else:
            self.publish()

    def completed(self, advice):
        self.advice = advice
        self._rank()

    def failed(self):
        self.publish()

    # - controles -
    def _metric_chosen(self, i):
        self.measure = self.metric_combo.itemData(i)
        self._rank()

    def _weight_changed(self, value):
        self.time_weight = value
        self._rank()

    def _chosen_changed(self):
        if self.send_what == CHOSEN:
            self.send_learners()

    # - resultado -
    def _rank(self):
        """Ordena de nuevo con la métrica y el peso elegidos: no hay que volver a mirar los datos."""
        if self.advice is not None:
            metric = self.measure if self.measure in self.advice.metrics else None
            self.outcome = self.advice.recommend(metric, self.time_weight / 100)
        self.publish()

    def publish(self):
        self.show_all()
        self.Outputs.advice.send(self.advice)
        self.Outputs.ranking.send(self._ranking_table())
        self.send_learners()

    def _keys_to_send(self):
        if self.outcome is None:
            return []
        if self.send_what == TRIO:
            return list(self.outcome.portfolio)
        return [r["c"].algorithm for r in self.table.selected()][:3]

    def send_learners(self):
        keys = self._keys_to_send()
        learners = [self.advice.learner(k) for k in keys] + [None] * (3 - len(keys))
        for out, learner in zip((self.Outputs.first, self.Outputs.second, self.Outputs.third),
                                learners):
            out.send(learner)
        self._show_sent()

    def _ranking_table(self):
        if self.outcome is None or not self.outcome.candidates:
            return None
        names = ("rank", "expected loss", "loss, low", "loss, high", "risk of failure",
                 "seconds", "evidence")
        domain = Domain([ContinuousVariable(n) for n in names]
                        + [DiscreteVariable("recommended", values=("no", "yes"))],
                        metas=[StringVariable("algorithm")])
        rows = [[i, c.cost, c.loss_low, c.loss_high, c.failure_risk, c.seconds, c.support,
                 c.algorithm in self.outcome.portfolio]
                for i, c in enumerate(self.outcome.candidates, 1)]
        out = Table.from_numpy(domain, np.array(rows, dtype=float), metas=np.array(
            [[get(self.advice.task, c.algorithm).name] for c in self.outcome.candidates],
            dtype=object))
        out.name = "%s: ranking" % self.data.name
        return out

    # - vistas -
    def retranslate_dynamic(self):
        self.table.retranslate()
        self.similar.retranslate()
        self.show_all()
        self._show_sent()

    def _show_sent(self):
        names = [algorithm_name(self.advice.task, k) for k in self._keys_to_send()] \
            if self.advice is not None else []
        message = ", ".join(names) or tr("None.")
        if self.send_what == CHOSEN and len(self.table.selected()) > 3:
            message += "<br>" + tr("Only the first three are sent.")
        self.sent_note.setText(message)

    def show_all(self):
        self.weight_label.setText(percent(self.time_weight / 100) if self.time_weight else "")
        self._show_metrics()
        self.clear_msg(self.Warning.note)
        self.plot.clear()
        self.plot.set_heading("")
        r = self.outcome
        self.strip.setVisible(r is not None and bool(r.portfolio))
        if r is None:
            self.head.setText(tr("Connect some data with a target to get a recommendation."))
            self.model_note.setText("–")
            self.table.set_rows([])
            self.similar.set_rows([])
            return
        task, tm = self.advice.task, self.advice.task_model
        about = self.advice.model.recommender.validation.get(task)
        extra = "<br><i>%s</i>" % tr("Those figures are for the main measure and accuracy only.") \
            if self.time_weight or r.metric != tm_metric(task) else ""
        self.model_note.setText("<b>%s</b><br>%s%s" % (
            esc(self.advice.model.label), expectations(about, task), extra))
        head = tr("<b>Try these three and keep the best.</b> They complement each other: when one "
                  "does badly, another tends to do well.")
        if self.advice.refused:
            head += "<br><span style='color:%s'>%s %s</span>" % (GREY, tr("Left out:"), "; ".join(
                "%s (%s)" % (esc(algorithm_name(task, k)), esc(msg_text(m).rstrip(".")))
                for k, m in self.advice.refused.items()))
        self.head.setText(head)
        by_key = {c.algorithm: c for c in r.candidates}
        for card, key in zip(self.cards, list(r.portfolio) + [None] * 3):
            card.setVisible(key is not None)
            if key is not None:
                card.body.setText(self._card(by_key[key]))
        self.table.set_rows([{
            "c": c, "place": i, "name": algorithm_name(task, c.algorithm),
            "family": localized(FAMILIES[get(task, c.algorithm).family]),
            "trio": c.algorithm in r.portfolio} for i, c in enumerate(r.candidates, 1)])
        quality = tm.data.quality[r.metric]
        rows = []
        for name, _, weight in r.similar:
            q = quality[tm.data.names.index(name)]
            best = "" if np.isnan(q).all() else algorithm_name(
                task, tm.data.algorithms[int(np.nanargmax(q))])
            rows.append({"name": name, "weight": weight, "best": best})
        self.similar.set_rows(rows)
        if r.unusual:
            self.say(self.Warning.note, "This dataset is unlike any the model knows: take the "
                                        "recommendation with caution.")
        self._draw(r)

    def _card(self, c):
        task = self.advice.task
        return "<span style='font-size:large'><b>%s</b></span><br>%s<br>%s" % (
            esc(algorithm_name(task, c.algorithm)),
            tr("Expected loss: {}").format("<b>%s</b>" % num(c.cost, 3)),
            tr("Training: {} · Risk: {}").format(seconds(c.seconds), percent(c.failure_risk)))

    def _show_metrics(self):
        keys = self.advice.metrics if self.advice is not None else ()
        self.metric_combo.clear()
        for k in keys:
            self.metric_combo.addItem(metric_name(k), k)
        self.metric_combo.setEnabled(bool(keys))
        if keys:
            self.metric_combo.setCurrentIndex(
                max(self.metric_combo.findData(self.measure), 0))

    def _scale(self):
        highs = [c.loss_high for c in self.outcome.candidates]
        return max(np.quantile(highs, .8), max(c.cost for c in self.outcome.candidates[:5]), 1e-3)

    def _loss_bar(self, row):
        c, top = row["c"], self._scale()
        return Bar(span=(c.loss_low / top, c.loss_high / top), mark=c.cost / top,
                   color=GREEN if row["trio"] else GREY)

    def _loss_tip(self, row):
        c = row["c"]
        return tr("Expected loss of {}: {}. In 8 out of 10 similar datasets, between {} and {}."
                  ).format(metric_name(self.outcome.metric), num(c.cost, 3), num(c.loss_low, 3),
                           num(c.loss_high, 3))

    def _draw(self, r):
        p, task = self.plot, self.advice.task
        known = [c for c in r.candidates if math.isfinite(c.seconds) and c.seconds > 0]
        if not known:
            return
        x = np.log10([c.seconds for c in known])
        y = np.array([c.cost for c in known])
        front = sorted((lx, c.cost) for lx, c in zip(x, known) if c.pareto)
        if len(front) > 1:
            pen = pg.mkPen(GREEN, width=2, style=Qt.PenStyle.DashLine)
            p.addItem(pg.PlotDataItem([f[0] for f in front], [f[1] for f in front], pen=pen))
        tips = [self._point_tip(c) for c in known]
        trio = np.array([c.algorithm in r.portfolio for c in known])
        for mask, color, wide in ((~trio, GREY, 10), (trio, GREEN, 15)):
            if mask.any():
                p.addItem(dots(x[mask], y[mask], color, wide, 220,
                               data=[t for t, m in zip(tips, mask) if m], tip=str))
        p.setLabel("bottom", tr("CPU time of one training"))
        p.setLabel("left", tr("Expected loss ({})").format(metric_name(r.metric)))
        p.set_heading(tr("Bottom left is better. Dashed line: no other is both faster and more "
                         "accurate"))
        wide, high = max(np.ptp(x), .5), max(np.ptp(y), 1e-3)
        p.setXRange(x.min() - .08 * wide, x.max() + .08 * wide, padding=0)
        p.setYRange(y.min() - .1 * high, y.max() + .12 * high, padding=0)
        self.point_names.set(x, y, [algorithm_name(task, c.algorithm) for c in known])

    def _point_tip(self, c):
        return "%s\n%s\n%s" % (
            algorithm_name(self.advice.task, c.algorithm),
            tr("Expected loss: {}").format(num(c.cost, 3)),
            tr("Training: {} · Risk: {}").format(seconds(c.seconds), percent(c.failure_risk)))

    def send_report(self):
        if self.outcome is None:
            return
        task = self.advice.task
        self.report_items((
            (tr("Dataset"), self.data.name), (tr("Task"), tr(TASK_LABELS[task])),
            (tr("Model"), self.advice.model.label),
            (tr("Measure of accuracy:").rstrip(":"), metric_name(self.outcome.metric)),
            (tr("Weight of time"), percent(self.time_weight / 100)),
            (tr("The three recommended"), ", ".join(
                algorithm_name(task, k) for k in self.outcome.portfolio))))
        self.report_raw(self.model_note.text())
        self.report_table(tr("Ranking"), self.table)
        self.report_plot(tr("Accuracy and time"), self.plot)
        self.report_table(tr("Similar datasets"), self.similar)


def tm_metric(task):
    return api.METRICS[task][0]


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWAlgorithmRecommender).run(Table("heart_disease"))
