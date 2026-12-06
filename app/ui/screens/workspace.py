"""Workspace, Data, Train, Models - all on the real database."""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QFrame, QGridLayout, QLabel, QLineEdit,
                               QListWidget, QPlainTextEdit, QProgressBar, QSizePolicy, QStackedWidget, QWidget)

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from ...core.ml import MODULES
from ...core.status import STATUS_COLOR, STATUS_ICON
from .. import widgets as W
from ..tasks import run_async
from .base import MARKET_LABEL, STYLE_ICON, STYLE_LABEL, Screen, local_time, status_of

ROLES = ["feature", "time", "label", "ignore"]


def _row_frame(selected: bool = False) -> QFrame:
    f = QFrame()
    f.setObjectName("RowSel" if selected else "Row")
    return f


def signal_row(s, on_click=None) -> QFrame:
    st = status_of(s["status"])
    f = _row_frame()
    f.setFixedHeight(T.SIGNAL_ROW_H)
    lay = W.hbox(spacing=8, margins=(8, 2, 8, 2))
    lay.addWidget(W.icon_label(STATUS_ICON[st], STATUS_COLOR[st]))
    txt = W.vbox(spacing=0)
    txt.addWidget(W.label(f"{ltr(s['symbol'])} {tr(s['side'].upper())}", bold=True))
    txt.addWidget(W.label(f"{tr(STYLE_LABEL.get(s['style']))} / {ltr(s['timeframe'] or '-')} / {tr(W.STATUS_TEXT[st])}",
                          "Small"))
    lay.addLayout(txt, 1)
    lay.addWidget(W.ScoreChip(s["score"]))
    lay.addWidget(W.label(local_time(s["published_at"])[:5], "Small"))
    f.setLayout(lay)
    if on_click:
        f.mousePressEvent = lambda _e: on_click(s)
        f.setCursor(Qt.PointingHandCursor)
    return f


class WorkspaceScreen(Screen):
    topics = ("signals", "log", "strategies", "datasets", "models")

    def build(self):
        g = W.Grid([2, 2, 3, 3])
        self.root.addWidget(g, 1)
        mod = W.Card(tr("Modules"), "cpu")
        self.module_list = QListWidget()
        self.module_list.addItems([tr(m) for m in MODULES])
        self.module_list.setCurrentRow(0)
        self.module_list.setFixedHeight(7 * 22 + 6)
        self.module_list.setStyleSheet(
            f"QListWidget{{border:none;}} QListWidget::item{{height:22px; border-radius:4px; padding:0 4px;}}"
            f"QListWidget::item:selected{{background:{W.pal().selected}; color:{W.pal().text};}}")
        mod.add(self.module_list)
        mod.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.strat = W.Card(tr("Strategies"), "layers")
        self.strat_body = W.vbox(spacing=4)
        self.strat.add(self.strat_body, "stretch",
                       W.button(tr("New strategy"), "plus", "Primary", lambda: self.win.go("strategy_wizard", edit_id=None)))
        g.add(0, mod, self.strat)

        self.td = W.Card(tr("Train data"), "database")
        self.td_body = W.vbox(spacing=4)
        self.sel_ds = None
        self.td.add(self.td_body, "stretch",
                    W.hbox(W.button(tr("Upload file"), "upload", on_click=lambda: self.win.go("data", upload=True)),
                           W.button(tr("Delete file"), "trash-2", on_click=self._delete_ds)),
                    W.button(tr("TRAIN SELECTED MODULE"), "cpu", "Primary", self._train))
        g.add(1, self.td)

        self.sig_card = W.Card(tr("Signals"), "radio", W.label(tr("live - all published"), "Muted"))
        self.sig_holder = W.vbox(spacing=4)
        self.sig_card.add(self.sig_holder, "stretch")
        g.add(2, W.scroll(self.sig_card))

        right = W.Card()
        self.tabs = W.ChipBar(["Equity", "Score bands", "Log"], "Equity")
        self.tabs.changed.connect(self._tab)
        self.filter = W.ChipBar(["All signals", "Score 60+ only"], "All signals")
        self.filter.changed.connect(lambda _v: self.refresh("signals"))
        right.add(self.tabs, self.filter)
        self.pages = QStackedWidget()
        p0 = QWidget()
        l0 = W.vbox()
        self.eq_holder = W.vbox()
        l0.addLayout(self.eq_holder)
        self.kpi_grid = QGridLayout()
        self.kpi_grid.setSpacing(T.GAP)
        l0.addLayout(self.kpi_grid)
        l0.addWidget(W.label(tr("Win rate by score band"), "Title"))
        self.bands_holder = W.vbox()
        l0.addLayout(self.bands_holder)
        l0.addStretch(1)
        p0.setLayout(l0)
        p1 = QWidget()
        self.p1l = W.vbox()
        p1.setLayout(self.p1l)
        self.log = QPlainTextEdit()
        self.log.setObjectName("Mono")
        self.log.setReadOnly(True)
        self.log.setLayoutDirection(Qt.LeftToRight)
        for p in (p0, p1, self.log):
            self.pages.addWidget(p)
        right.add(self.pages)
        g.add(3, right)

    def _tab(self, t):
        self.pages.setCurrentIndex(["Equity", "Score bands", "Log"].index(t))
        self.filter.setVisible(t == "Equity")

    def refresh(self, topic):
        e = self.e
        W.clear(self.strat_body)
        rows = e.strategies()
        if not rows:
            self.strat_body.addWidget(W.empty(tr("No strategies yet. Create one to start receiving signals.")))
        for s in rows:
            f = _row_frame()
            rl = W.hbox(spacing=6, margins=(6, 3, 6, 3))
            rl.addWidget(W.icon_label(STYLE_ICON.get(s["style"]), W.pal().accent))
            col = W.vbox(spacing=0)
            col.addWidget(W.label(ltr(s["name"]), bold=True))
            col.addWidget(W.label(f"{tr(STYLE_LABEL.get(s['style']))} / {tr(MARKET_LABEL.get(s['market'], ''))} / "
                                  f"{ltr(s['model'] or tr('no model'))}", "Small"))
            rl.addLayout(col, 1)
            rl.addWidget(W.Badge(s["status"].upper()))
            f.setLayout(rl)
            f.setCursor(Qt.PointingHandCursor)
            f.mousePressEvent = lambda _e, sid=s["id"]: self.win.go("strategy_wizard", edit_id=sid)
            self.strat_body.addWidget(f)
        W.clear(self.td_body)
        ds = e.datasets()
        self.td.findChild(QLabel, "Title").setText(f"{tr('Train data')}  {num(len(ds))}")
        if not ds:
            self.td_body.addWidget(W.empty(tr("No training files yet. Upload an Excel or CSV file.")))
        if ds and self.sel_ds not in [d["id"] for d in ds]:
            self.sel_ds = ds[0]["id"]
        for d in ds:
            f = _row_frame(d["id"] == self.sel_ds)
            rl = W.hbox(spacing=6, margins=(6, 3, 6, 3))
            rl.addWidget(W.icon_label("file-text"))
            col = W.vbox(spacing=0)
            col.addWidget(W.label(ltr(d["file_name"])))
            col.addWidget(W.label(tr("{n} rows - labeled", n=f"{d['rows']:,}"), "Small"))
            rl.addLayout(col, 1)
            f.setLayout(rl)
            f.setCursor(Qt.PointingHandCursor)
            f.mousePressEvent = lambda _e, i=d["id"]: (setattr(self, "sel_ds", i), self.refresh("datasets"))
            self.td_body.addWidget(f)
        W.clear(self.sig_holder)
        sigs = e.signals(limit=14)
        if not sigs:
            self.sig_holder.addWidget(W.empty(tr("No signals yet. Signals appear here when TradingView (or the "
                                                 "simulator in the strategy editor) sends an alert.")))
        for s in sigs:
            self.sig_holder.addWidget(signal_row(s, lambda s: self.win.go("signals", select=s["id"])))
        W.clear(self.eq_holder)
        only60 = self.filter.selected() == ["Score 60+ only"]
        self.eq_holder.addWidget(W.EquityChart([e.equity(60)] if only60 else [e.equity(1), e.equity(60)],
                                               [T.SUCCESS] if only60 else [W.pal().muted, T.SUCCESS]))
        W.clear(self.kpi_grid)
        k = e.kpis()
        pct = lambda v: f"{num(v)}%" if v is not None else "-"
        tiles = [("Win rate, score 80+", pct(k["wr80"]), tr("vs {p} all", p=pct(k["wr_all"]))),
                 ("Win rate, score 1-39", pct(k["wr_low"]), tr("risky band")),
                 ("Signals today", num(k["signals"]), tr("{n} open", n=k["open"])),
                 ("Average score", num(k["avg"]) if k["avg"] else "-", tr("today"))]
        for i, (key, v, sub) in enumerate(tiles):
            f = _row_frame()
            f.setLayout(W.vbox(W.label(tr(key), "Small"), W.label(ltr(v), "Big"), W.label(sub, "Small"),
                               spacing=0, margins=(8, 6, 8, 6)))
            self.kpi_grid.addWidget(f, i // 2, i % 2)
        W.clear(self.bands_holder)
        self.bands_holder.addWidget(W.BandBars(e.band_stats(), show_n=True))
        W.clear(self.p1l)
        self.p1l.addWidget(W.label(tr("Closed signals per band (TP hit / all closed)"), "Title"))
        self.p1l.addWidget(W.BandBars(e.band_stats(), show_n=True))
        self.p1l.addWidget(W.muted(tr("Bands only mean something after enough closed signals. A higher score should "
                                      "show a higher win rate.")))
        self.p1l.addStretch(1)
        self.log.setPlainText("\n".join(e.live_log[:80]) or tr("Waiting for events..."))

    def _delete_ds(self):
        if self.sel_ds and W.confirm(self, tr("Delete file"), tr("Delete the selected training file?")):
            self.e.delete_dataset(self.sel_ds)

    def _train(self):
        if not self.sel_ds:
            self.toast(tr("Upload a training file first."), error=True)
            return
        self.win.go("train", dataset_id=self.sel_ds, module=MODULES[max(0, self.module_list.currentRow())])


class DataScreen(Screen):
    """Upload Excel / CSV, map column roles, save to the dataset list."""
    topics = ("datasets",)

    def build(self):
        self.df, self.path, self.dataset_id, self.role_boxes, self._ids = None, None, None, {}, []
        g = W.Grid([1, 4])
        self.root.addWidget(g, 1)
        lst = W.Card(tr("Datasets"), "database")
        self.ds_list = QListWidget()
        self.ds_list.setStyleSheet("QListWidget{border:none;}")
        self.ds_list.currentRowChanged.connect(self._pick)
        lst.add(self.ds_list, W.button(tr("Upload file"), "upload", "Primary", self.open_file),
                W.button(tr("Sample dataset (synthetic)"), "sparkles", on_click=self.sample),
                W.button(tr("Delete file"), "trash-2", "Danger", self._delete))
        g.add(0, lst)
        self.card = W.Card(tr("Dataset preview"), "file-text")
        self.card.add(W.muted(tr("Excel or CSV with features and a TRUE/FALSE result column. Splits are time-ordered; "
                                 "leakage is flagged. Set each column's role below, then save.")))
        self.roles_row = QGridLayout()
        self.roles_row.setSpacing(4)
        self.card.add(self.roles_row)
        self.table = W.table([""], [])
        self.card.add(self.table)
        self.stats = W.label("", "Muted")
        self.card.add(self.stats, W.hbox("stretch", W.button(tr("Save column roles"), "download", on_click=self.save),
                                         W.button(tr("Continue to Train"), "chevron-right", "Primary", self._continue)))
        g.add(1, self.card)

    def refresh(self, topic):
        cur = self.dataset_id
        self.ds_list.blockSignals(True)
        self.ds_list.clear()
        self._ids = []
        for d in self.e.datasets():
            self.ds_list.addItem(f"{d['file_name']}  ({d['rows']:,})")
            self._ids.append(d["id"])
        if cur in self._ids:
            self.ds_list.setCurrentRow(self._ids.index(cur))
        self.ds_list.blockSignals(False)
        if topic in ("show", "context") and self.win.ctx.pop("upload", False):
            self.open_file()

    def _pick(self, row):
        if 0 <= row < len(self._ids):
            d = self.e.one("SELECT * FROM datasets WHERE id = ?", (self._ids[row],))
            self.load(Path(d["file_path"]), roles=json.loads(d["column_roles"]), dataset_id=d["id"])

    def sample(self):
        from ...core.ml import make_sample_dataset
        self.load(make_sample_dataset(self.e.dir / "datasets" / "sample_xauusd_m15.csv"))
        self.save()

    def open_file(self):
        fn, _ = QFileDialog.getOpenFileName(self, tr("Upload file"), "", "Data (*.xlsx *.xls *.csv)")
        if fn:
            self.load(Path(fn))
            self.save()

    def load(self, path: Path, roles: dict | None = None, dataset_id: int | None = None):
        from ...core.ml import guess_roles, load_table
        try:
            df = load_table(path)
        except Exception as ex:  # noqa: BLE001
            self.toast(tr("Could not read file: {e}", e=str(ex)[:80]), error=True)
            return
        self.df, self.path, self.dataset_id = df, path, dataset_id
        roles = roles or guess_roles(df)
        W.clear(self.roles_row)
        self.role_boxes = {}
        for i, c in enumerate(df.columns):
            box = QComboBox()
            for r in ROLES:
                box.addItem(tr(r.upper() if r == "label" else r.capitalize()), r)
            box.setCurrentIndex(ROLES.index(roles.get(c, "feature")))
            box.currentIndexChanged.connect(self._stats)
            self.role_boxes[c] = box
            self.roles_row.addWidget(W.field(str(c), box), i // 8, i % 8)
        self.table.setColumnCount(len(df.columns))
        self.table.setHorizontalHeaderLabels([str(c) for c in df.columns])
        W.fill_table(self.table, df.head(40).astype(str).values.tolist())
        self.card.findChild(QLabel, "Title").setText(f"{tr('Dataset preview')}  {path.name}")
        self._stats()

    def roles(self) -> dict[str, str]:
        return {c: b.currentData() for c, b in self.role_boxes.items()}

    def _rate(self, lab):
        return float(self.df[lab].astype(str).str.upper().isin(["TRUE", "1", "WIN", "YES"]).mean()) if lab else None

    def _stats(self):
        if self.df is None:
            return
        lab = next((c for c, r in self.roles().items() if r == "label"), None)
        rate = (self._rate(lab) or 0) * 100
        warn = "" if lab else "  " + tr("No LABEL column selected")
        self.stats.setText(tr("{rows} rows - {rate}% TRUE - {miss} missing - sorted by time",
                              rows=f"{len(self.df):,}", rate=f"{rate:.1f}", miss=int(self.df.isna().sum().sum())) + warn)

    def save(self) -> bool:
        if self.df is None:
            return False
        roles = self.roles()
        lab = next((c for c, r in roles.items() if r == "label"), None)
        self.dataset_id = self.e.add_dataset(self.path, roles, len(self.df), self._rate(lab))
        self.toast(tr("Dataset saved."))
        return True

    def _delete(self):
        if self.dataset_id and W.confirm(self, tr("Delete file"), tr("Delete the selected training file?")):
            self.e.delete_dataset(self.dataset_id)
            self.dataset_id, self.df = None, None
            self.table.setRowCount(0)
            W.clear(self.roles_row)

    def _continue(self):
        if self.df is not None and self.save():
            self.win.go("train", dataset_id=self.dataset_id)
        else:
            self.toast(tr("Upload a training file first."), error=True)


class TrainScreen(Screen):
    """Module parameters, time-ordered split, calibration; the trained model is registered (SHADOW)."""
    topics = ("datasets", "strategies")

    def build(self):
        self.model_id = None
        g = W.Grid([2, 3])
        self.root.addWidget(g, 1)
        left = W.Card(tr("Module and parameters"), "cpu")
        self.dataset, self.strategy, self.module = QComboBox(), QComboBox(), QComboBox()
        for m in MODULES:
            self.module.addItem(tr(m), m)
        left.add(W.field(tr("Dataset"), self.dataset), W.field(tr("Strategy (the model scores its signals)"), self.strategy),
                 W.field(tr("Module"), self.module))
        self.params = {}
        grid = QGridLayout()
        for i, (k, v) in enumerate((("n_estimators", "300"), ("max_depth", "5"), ("learning_rate", "0.05"),
                                    ("subsample", "0.8"), ("clusters", "4"))):
            e = QLineEdit(v)
            e.setLayoutDirection(Qt.LeftToRight)
            self.params[k] = e
            grid.addWidget(W.field(ltr(k), e), i // 2, i % 2)
        left.add(grid, W.label(tr("Split (time-ordered)"), "Small"), W.label(tr("Train 70% Val 15% Test 15%"), "Value"),
                 W.muted(tr("Scores are calibrated on the validation slice: a score of 70 is about a 70% win rate.")))
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar_lbl = W.label("", "Small")
        self.train_btn = W.button(tr("Train"), "play", "Primary", self.start)
        left.add(self.bar_lbl, self.bar, W.hbox(self.train_btn, W.button(tr("Back to data"),
                                                                       on_click=lambda: self.win.go("data"))), "stretch")
        g.add(0, left)
        self.res = W.Card(tr("Results"), "chart-column")
        self.res_body = W.vbox()
        self.res.add(self.res_body, "stretch")
        g.add(1, W.scroll(self.res))
        self.res_body.addWidget(W.empty(tr("Train a model to see AUC, precision, recall, the confusion matrix and the "
                                           "win rate per score band.")))

    def refresh(self, topic):
        ctx = self.win.ctx
        want_ds = ctx.pop("dataset_id", None) or self.dataset.currentData()
        want_mod = ctx.pop("module", None)
        self.dataset.clear()
        for d in self.e.datasets():
            self.dataset.addItem(f"{d['file_name']} ({d['rows']:,})", d["id"])
        if want_ds is not None and self.dataset.findData(want_ds) >= 0:
            self.dataset.setCurrentIndex(self.dataset.findData(want_ds))
        cur = self.strategy.currentData()
        self.strategy.clear()
        for s in self.e.strategies():
            self.strategy.addItem(s["name"], s["id"])
        if cur and self.strategy.findData(cur) >= 0:
            self.strategy.setCurrentIndex(self.strategy.findData(cur))
        if want_mod:
            self.module.setCurrentIndex(max(0, self.module.findData(want_mod)))

    def start(self):
        did, sid = self.dataset.currentData(), self.strategy.currentData()
        if did is None:
            self.toast(tr("Upload a training file first."), error=True)
            return
        if sid is None:
            self.toast(tr("Create a strategy first: models belong to a strategy."), error=True)
            return
        from ...core.ml import load_table, train
        d = self.e.one("SELECT * FROM datasets WHERE id = ?", (did,))
        roles = json.loads(d["column_roles"])
        module = self.module.currentData()
        params = {k: e.text() for k, e in self.params.items()}
        self.train_btn.setEnabled(False)
        self.bar.setRange(0, 0)
        self.bar_lbl.setText(tr("Training..."))

        def done(res, err):
            self.train_btn.setEnabled(True)
            self.bar.setRange(0, 100)
            self.bar.setValue(0 if err else 100)
            if err:
                self.bar_lbl.setText("")
                self.toast(tr("Training failed: {e}", e=str(err)[:120]), error=True)
                return
            model, rep = res
            self.model_id = self.e.register_model(model, rep, did, sid, params)
            self.bar_lbl.setText(tr("Done. Saved as {n} (SHADOW).", n=self.e.model(self.model_id)["name"]))
            self.render(rep)
        run_async(lambda: train(load_table(d["file_path"]), roles, module, params), done)

    def render(self, rep):
        W.clear(self.res_body)
        b = self.res_body
        m = self.e.model(self.model_id)
        b.addWidget(W.wrap(W.hbox(W.label(ltr(m["name"]), "Value"), W.Badge(m["status"].upper()), "stretch")))
        row = W.hbox()
        auc = "-" if rep.auc != rep.auc else f"{rep.auc:.2f}"
        for k, v in (("AUC", auc), ("Precision", f"{rep.precision:.2f}"), ("Recall", f"{rep.recall:.2f}"),
                     ("F1", f"{rep.f1:.2f}")):
            f = _row_frame()
            f.setLayout(W.vbox(W.label(tr(k), "Small"), W.label(num(v), "Big"), spacing=0, margins=(8, 6, 8, 6)))
            row.addWidget(f)
        b.addWidget(W.wrap(row))
        mid = W.hbox()
        cmw = QWidget()
        cg = QGridLayout(cmw)
        cg.setSpacing(2)
        cg.addWidget(W.label(tr("Confusion matrix (test)"), "Small"), 0, 0, 1, 3)
        cm = rep.confusion
        mx = max(1, max(max(r) for r in cm))
        for i in range(2):
            cg.addWidget(W.label("FT"[i], "Small"), i + 1, 0)
            for j in range(2):
                lb = QLabel(num(cm[i][j]))
                lb.setAlignment(Qt.AlignCenter)
                lb.setFixedSize(64, 30)
                lb.setStyleSheet(f"background: rgba(91,124,250,{int(40 + 180 * cm[i][j] / mx)}); border-radius:4px;"
                                 "font-weight:700;")
                cg.addWidget(lb, i + 1, j + 1)
        cg.addWidget(W.label(tr("pred F"), "Small"), 3, 1)
        cg.addWidget(W.label(tr("pred T"), "Small"), 3, 2)
        mid.addWidget(cmw)
        fi = W.vbox(W.label(tr("Feature importance"), "Small"), spacing=3)
        for f, v in rep.importance[:6]:
            fi.addWidget(W.label(f"{ltr(f)}  {'█' * max(1, int(v * 40))}  {v * 100:.0f}%", "Small"))
        if not rep.importance:
            fi.addWidget(W.label(tr("not available for this module"), "Small"))
        mid.addLayout(fi, 1)
        b.addWidget(W.wrap(mid))
        b.addWidget(W.label(tr("Win rate by score band (test period)"), "Title"))
        b.addWidget(W.BandBars(rep.band_stats, show_n=True))
        b.addWidget(W.label(tr("Bands separate win rates: OK") if rep.bands_ok else tr("Bands do not separate win rates yet"),
                            color=T.SUCCESS if rep.bands_ok else T.WARNING))
        b.addWidget(W.label(tr("Reliability error {e}%", e=f"{rep.reliability_error * 100:.1f}") +
                            "  ·  " + tr("Base win rate {p}%", p=f"{rep.base_rate * 100:.0f}"), "Small"))
        for n in rep.notes:
            b.addWidget(W.label(n, color=T.WARNING, wrap_=True))
        b.addLayout(W.hbox(W.button(tr("Set as ACTIVE"), "check", "Primary", self._activate),
                           W.button(tr("Export bundle (.zip)"), "download", on_click=self._export),
                           W.button(tr("Open in Models"), "box", on_click=lambda: self.win.go("models", select=self.model_id)),
                           "stretch"))

    def _activate(self):
        if self.model_id:
            self.e.set_model_status(self.model_id, "active")
            self.toast(tr("Model is ACTIVE: new signals of this strategy use it."))

    def _export(self):
        if not self.model_id:
            return
        m = self.e.model(self.model_id)
        fn, _ = QFileDialog.getSaveFileName(self, tr("Export bundle (.zip)"), f"{m['name']}.zip", "Zip (*.zip)")
        if fn:
            self.guard(self.e.export_model_bundle, self.model_id, Path(fn), ok=tr("Exported."))


class ModelsScreen(Screen):
    """Registry, details, compare, export, local prediction API."""
    topics = ("models",)

    def build(self):
        self.sel, self.rows = None, []
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        self.search = QLineEdit(placeholderText=tr("Search models"))
        self.search.textChanged.connect(lambda _t: self.refresh("models"))
        reg = W.Card(tr("Model registry"), "box", W.hbox(self.search, W.button(tr("Compare selected"), on_click=self._compare)))
        self.tbl = W.table(["Model", "Strategy", "Module", "AUC", "F1", "Lift", "Status", "Trained"], [],
                           on_select=self._select)
        self.tbl.setSelectionMode(QAbstractItemView.ExtendedSelection)
        reg.add(self.tbl, W.muted(tr("Ctrl+click rows to compare. One ACTIVE model per strategy.")))
        api = W.Card(tr("Prediction API (local)"), "terminal")
        self.api_txt = QPlainTextEdit()
        self.api_txt.setObjectName("Mono")
        self.api_txt.setReadOnly(True)
        self.api_txt.setLayoutDirection(Qt.LeftToRight)
        self.api_txt.setFixedHeight(96)
        api.add(self.api_txt, W.hbox(W.button(tr("Copy example"), "copy", on_click=self._copy),
                                     W.button(tr("Test predict"), "play", on_click=self._test_api),
                                     W.button(tr("API settings"), "settings", on_click=lambda: self.win.go("settings")),
                                     "stretch"))
        g.add(0, reg, api)
        self.detail = W.Card(tr("Model details"), "info")
        self.dbody = W.vbox()
        self.detail.add(self.dbody, "stretch")
        g.add(1, W.scroll(self.detail))

    def refresh(self, topic):
        self.rows = self.e.models(self.search.text())
        want = self.win.ctx.pop("select", None) if topic in ("show", "context") else None
        data = [(m["name"], m["strategy"], tr(m["module"]), "-" if m["auc"] is None else f"{m['auc']:.2f}",
                 "-" if m["f1"] is None else f"{m['f1']:.2f}",
                 ("-" if m["lift_pct"] is None else f"{m['lift_pct']:+.0f}%", T.SUCCESS),
                 W.Badge(m["status"].upper()), local_time(m["trained_at"], True)) for m in self.rows]
        self.tbl.blockSignals(True)
        W.fill_table(self.tbl, data)
        self.tbl.blockSignals(False)
        if want:
            self.sel = want
        ids = [m["id"] for m in self.rows]
        if self.sel not in ids:
            self.sel = ids[0] if ids else None
        strat = self.rows[0]["strategy_key"] if self.rows else (self.e.strategies() or [{"key": "your_strategy"}])[0]["key"]
        port = self.e.setting("server.port", "8765")
        self.api_txt.setPlainText(f'POST http://127.0.0.1:{port}/predict\n{{ "strategy": "{strat}",\n'
                                  f'  "features": {{ "rsi": 54.2, "atr": 3.1, "zscore": -2.3 }} }}\n'
                                  f'-> {{ "score": 1..100, "band": "...", "model": "..." }}')
        self._render()

    def _select(self, r):
        if 0 <= r < len(self.rows):
            self.sel = self.rows[r]["id"]
            self._render()

    def _render(self):
        W.clear(self.dbody)
        if not self.sel:
            self.dbody.addWidget(W.empty(tr("No models yet. Train one in Train.")))
            return
        m = self.e.model(self.sel)
        rep = json.loads(m["report"] or "{}")
        self.dbody.addWidget(W.wrap(W.hbox(W.label(ltr(m["name"]), "Value"), W.Badge(m["status"].upper()), "stretch")))
        ds = self.e.one("SELECT file_name, rows FROM datasets WHERE id = ?", (m["dataset_id"],)) if m["dataset_id"] else None
        bands = json.loads(m["band_stats"] or "[]")
        top = [b for b in bands if b[0] in ("80-100", "60-79")]
        n60 = sum(b[2] for b in top)
        w60 = round(sum(b[1] * b[2] for b in top) / n60) if n60 else None
        self.dbody.addWidget(W.kv_grid([
            ("Strategy", m["strategy"]), ("Module", tr(m["module"])), ("Trained", local_time(m["trained_at"], True)),
            ("Dataset", f"{ds['file_name']} ({ds['rows']:,})" if ds else "-"),
            ("Features", ", ".join(json.loads(m["features"] or "[]"))[:80]), ("Score output", tr("1-100, calibrated")),
            ("AUC / F1", f"{m['auc'] or 0:.2f} / {m['f1'] or 0:.2f}"),
            ("Win rate, score 60+", f"{w60}%" if w60 is not None else "-"),
            ("Reliability error", f"{rep.get('reliability_error', 0) * 100:.1f}%"),
            ("SHA-256", (m["artifact_sha256"] or "")[:16] + "...")]))
        self.dbody.addWidget(W.BandBars([tuple(b) for b in bands], show_n=True))
        for text, ic, kind, fn in (("Set as ACTIVE", "check", "Primary", lambda: self._status("active")),
                                   ("Shadow mode", "eye", "", lambda: self._status("shadow")),
                                   ("Archive", "box", "", lambda: self._status("archived")),
                                   ("Export bundle (.zip)", "download", "", self._export),
                                   ("Export ONNX", "download", "", self._onnx),
                                   ("Delete model", "trash-2", "Danger", self._delete)):
            self.dbody.addWidget(W.button(tr(text), ic, kind, fn))
        self.dbody.addWidget(W.muted(tr("SHADOW: the model scores in the background for comparison but does not decide "
                                        "anything. ACTIVE: its score is published with every new signal.")))

    def _status(self, st):
        self.guard(self.e.set_model_status, self.sel, st, ok=tr("Saved."))

    def _export(self):
        m = self.e.model(self.sel)
        fn, _ = QFileDialog.getSaveFileName(self, tr("Export bundle (.zip)"), f"{m['name']}.zip", "Zip (*.zip)")
        if fn:
            self.guard(self.e.export_model_bundle, self.sel, Path(fn), ok=tr("Exported."))

    def _onnx(self):
        m = self.e.model(self.sel)
        fn, _ = QFileDialog.getSaveFileName(self, tr("Export ONNX"), f"{m['name']}.onnx", "ONNX (*.onnx)")
        if fn:
            self.guard(self.e.export_model_onnx, self.sel, Path(fn), ok=tr("Exported."))

    def _delete(self):
        if W.confirm(self, tr("Delete model"), tr("Delete this model and its file?")):
            self.e.delete_model(self.sel)
            self.sel = None
            self.refresh("models")

    def _compare(self):
        rows = sorted({i.row() for i in self.tbl.selectionModel().selectedRows()})
        if len(rows) < 2:
            self.toast(tr("Select two or more models (Ctrl+click)."), error=True)
            return
        d = W.Dialog(self, tr("Compare selected"), 680)
        data = []
        for r in rows:
            m = self.rows[r]
            rep = json.loads(m["report"] or "{}")
            data.append((m["name"], tr(m["module"]), f"{m['auc'] or 0:.3f}", f"{rep.get('precision', 0):.2f}",
                         f"{rep.get('recall', 0):.2f}", f"{m['f1'] or 0:.2f}",
                         f"{rep.get('reliability_error', 0) * 100:.1f}%", m["status"]))
        t = W.table(["Model", "Module", "AUC", "Precision", "Recall", "F1", "Reliability", "Status"], data)
        t.setMinimumHeight(30 * (len(data) + 1) + 10)
        d.add(t)
        d.run(tr("Close"))

    def _copy(self):
        QGuiApplication.clipboard().setText(self.api_txt.toPlainText().split("\n->")[0])
        self.toast(tr("Copied."))

    def _test_api(self):
        from ...services.server import post_local
        strats = self.e.strategies()
        if not strats:
            self.toast(tr("Create a strategy first: models belong to a strategy."), error=True)
            return
        key = self.rows[0]["strategy_key"] if self.rows else strats[0]["key"]
        port = int(self.e.setting("server.port", "8765"))

        def done(r, err):
            ok = r and r.get("code") == 200
            self.toast(tr("API answer: {r}", r=json.dumps(r)) if ok else tr("API not reachable: {r}", r=str(err or r)),
                       error=not ok)
        run_async(lambda: post_local(port, "/predict", {"strategy": key, "features": {"rsi": 54.2, "zscore": -2.3}}), done)
