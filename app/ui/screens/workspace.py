"""Screens 1-3: Workspace, Data, Train, Models."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QThread, Qt, Signal as QtSignal
from PySide6.QtWidgets import (QComboBox, QSizePolicy, QFileDialog, QFrame, QGridLayout, QLabel, QLineEdit,
                               QListWidget, QPlainTextEdit, QProgressBar, QWidget)

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from ...core.status import STATUS_COLOR, STATUS_ICON
from ...core.store import MODULES, STYLE_ICON
from .. import widgets as W
from .base import Screen

SAMPLES = Path(__file__).resolve().parents[3] / "data" / "samples"


def signal_row(s, selected: bool = False, on_click=None) -> QFrame:
    """Two-line signal row (38 px): status icon, symbol + side, style / tf / status, score chip, time."""
    f = QFrame()
    f.setObjectName("RowSel" if selected else "Row")
    f.setFixedHeight(T.SIGNAL_ROW_H)
    lay = W.hbox(spacing=8, margins=(8, 2, 8, 2))
    lay.addWidget(W.icon_label(STATUS_ICON[s.status], STATUS_COLOR[s.status]))
    txt = W.vbox(spacing=0)
    txt.addWidget(W.label(f"{ltr(s.symbol)} {tr(s.side)}", bold=True))
    txt.addWidget(W.label(f"{tr(s.style)} / {ltr(s.tf)} / {tr(W.STATUS_TEXT[s.status])}", "Small"))
    lay.addLayout(txt, 1)
    lay.addWidget(W.ScoreChip(s.score))
    lay.addWidget(W.label(num(s.time[:5]), "Small"))
    f.setLayout(lay)
    if on_click:
        f.mousePressEvent = lambda _e: on_click(s)
        f.setCursor(Qt.PointingHandCursor)
    return f


class WorkspaceScreen(Screen):
    topics = ("signals", "log", "prices")

    def build(self):
        g = W.Grid([2, 2, 3, 3])
        self.root.addWidget(g, 1)
        st = self.store

        # Modules
        mod = W.Card(tr("Modules"), "cpu")
        self.module_list = QListWidget()
        self.module_list.addItems([tr(m) for m in MODULES])
        self.module_list.setCurrentRow(0)
        self.module_list.setFixedHeight(7 * 22 + 4)
        self.module_list.setStyleSheet(
            f"QListWidget{{border:none;}} QListWidget::item{{height:22px; border-radius:4px; padding:0 4px;}}"
            f"QListWidget::item:selected{{background:{W.pal().selected}; color:{W.pal().text};}}")
        mod.add(self.module_list, W.muted(tr("Select module")))
        mod.setSizePolicy(mod.sizePolicy().horizontalPolicy(), QSizePolicy.Maximum)
        # Strategies
        strat = W.Card(tr("Strategies"), "layers", W.label(num(len(st.strategies)), "Muted"))
        for s in st.strategies:
            row = QFrame()
            row.setObjectName("Row")
            rl = W.hbox(spacing=6, margins=(6, 3, 6, 3))
            rl.addWidget(W.icon_label(STYLE_ICON[s.style], W.pal().accent))
            col = W.vbox(spacing=0)
            col.addWidget(W.label(ltr(s.name), bold=True))
            col.addWidget(W.label(f"{tr(s.style)} / {tr('FX' if s.market == 'Forex' else 'Crypto')} / {ltr(s.model)}",
                                  "Small"))
            rl.addLayout(col, 1)
            row.setLayout(rl)
            strat.add(row)
        strat.add(W.button(tr("New strategy"), "plus", "Primary", lambda: self.win.go("strategy_wizard")), "stretch")
        g.add(0, mod, strat)

        # Train data
        td = W.Card(tr("Train data"), "database", W.label(tr("{n} files", n=len(st.datasets)), "Muted"))
        for name, rows in st.datasets:
            row = QFrame()
            row.setObjectName("Row")
            rl = W.hbox(spacing=6, margins=(6, 3, 6, 3))
            rl.addWidget(W.icon_label("file-text"))
            col = W.vbox(spacing=0)
            col.addWidget(W.label(ltr(name)))
            col.addWidget(W.label(tr("{n} rows - labeled", n=f"{rows:,}"), "Small"))
            rl.addLayout(col, 1)
            row.setLayout(rl)
            td.add(row)
        td.add(W.hbox(W.button(tr("Upload file"), "upload", on_click=lambda: self.win.go("data")),
                      W.button(tr("Delete file"), "trash-2")), "stretch",
               W.button(tr("TRAIN SELECTED MODULE"), "cpu", "Primary", lambda: self.win.go("train")))
        g.add(1, td)

        # Signals live
        self.sig_card = W.Card(tr("Signals"), "radio", W.label(tr("live - all published"), "Muted"))
        self.sig_holder = W.vbox(spacing=4)
        self.sig_card.add(self.sig_holder, "stretch")
        g.add(2, W.scroll(self.sig_card))

        # Right panel
        right = W.Card()
        tabs = W.ChipBar(["Equity", "Score bands", "Log"], "Equity")
        right.add(tabs)
        right.add(W.ChipBar(["All signals", "Score 60+ only"], "All signals"))
        eq = W.EquityChart([[0, 1, 0.5, 1.8, 1.2, 2.6, 2.0, 3.1, 2.7, 3.9, 3.4, 4.6],
                            [0, 1.2, 1.0, 2.3, 2.1, 3.4, 3.3, 4.6, 4.4, 5.9, 5.7, 7.1]],
                           [W.pal().muted, T.SUCCESS])
        right.add(eq)
        kp = QGridLayout()
        kp.setSpacing(T.GAP)
        tiles = [("Win rate, score 80+", "72%", tr("vs 48% all")), ("Win rate, score 1-39", "31%", tr("risky band")),
                 ("Signals today", num(len(st.signals)), tr("all published")),
                 ("Average score", num(st.kpis()["avg"]), tr("today"))]
        for i, (k, v, sub) in enumerate(tiles):
            f = QFrame()
            f.setObjectName("Row")
            fl = W.vbox(W.label(tr(k), "Small"), W.label(ltr(v), "Big"), W.label(sub, "Small"),
                        spacing=0, margins=(8, 6, 8, 6))
            f.setLayout(fl)
            kp.addWidget(f, i // 2, i % 2)
        right.add(kp, W.label(tr("Win rate by score band"), "Title"), W.BandBars(st.band_stats()))
        right.add(W.label(tr("Live log"), "Title"))
        self.log = QPlainTextEdit()
        self.log.setObjectName("Mono")
        self.log.setReadOnly(True)
        self.log.setLayoutDirection(Qt.LeftToRight)
        right.add(self.log)
        g.add(3, right)
        self.refresh("init")

    def refresh(self, topic):
        if topic in ("init", "show", "signals"):
            while self.sig_holder.count():
                it = self.sig_holder.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()
            for s in self.store.signals[:12]:
                self.sig_holder.addWidget(signal_row(s, on_click=lambda _s: self.win.go("signals")))
        if topic in ("init", "show", "log"):
            self.log.setPlainText("\n".join(self.store.live_log[:40]))


class DataScreen(Screen):
    """Upload Excel / CSV and map column roles (Train wizard step 1-2)."""

    def build(self):
        self.df = None
        self.path = None
        steps = W.ChipBar(["1 Data", "2 Map columns", "3 Module", "4 Train", "5 Evaluate"], "1 Data")
        self.root.addWidget(steps)
        top = W.hbox(W.button(tr("Upload file"), "upload", "Primary", self.open_file),
                     W.button(tr("Generate sample dataset"), "sparkles", on_click=self.sample),
                     "stretch")
        self.root.addLayout(top)
        self.info = W.muted(tr("Excel or CSV with features and a TRUE/FALSE result column. "
                               "Splits are time-ordered; leakage is flagged."))
        self.root.addWidget(self.info)
        self.card = W.Card(tr("Dataset preview"), "database")
        self.root.addWidget(self.card, 1)
        self.table = W.table(["Time", "Feature", "Label"], [])
        self.card.add(self.table)
        self.stats = W.label("", "Muted")
        self.card.add(self.stats)
        self.card.add(W.hbox("stretch", W.button(tr("Continue to Train"), "chevron-right", "Primary",
                                                 lambda: self.win.go("train"))))

    def sample(self):
        from ...core.ml import make_sample_dataset
        p = make_sample_dataset(SAMPLES / "xauusd_m15_sample.csv")
        self.load(p)

    def open_file(self):
        fn, _ = QFileDialog.getOpenFileName(self, tr("Upload file"), "", "Data (*.xlsx *.xls *.csv)")
        if fn:
            self.load(Path(fn))

    def load(self, path: Path):
        from ...core.ml import guess_roles, load_table
        try:
            df = load_table(path)
        except Exception as e:  # noqa: BLE001
            self.win.toast(tr("Could not read file: {e}", e=str(e)[:80]))
            return
        self.df, self.path = df, path
        self.win._dataset = (path, df)
        roles = guess_roles(df)
        self.win._roles = roles
        heads = [f"{c}\n{tr(roles[c].upper() if roles[c] == 'label' else roles[c].capitalize())}" for c in df.columns]
        self.table.setColumnCount(len(df.columns))
        self.table.setHorizontalHeaderLabels(heads)
        self.table.horizontalHeader().setFixedHeight(34)
        W.fill_table(self.table, df.head(30).astype(str).values.tolist())
        lab = next((c for c, r in roles.items() if r == "label"), None)
        rate = (df[lab].astype(str).str.upper().isin(["TRUE", "1"]).mean() * 100) if lab else 0
        self.stats.setText(tr("{rows} rows - {rate}% TRUE - {miss} missing - sorted by time",
                              rows=f"{len(df):,}", rate=f"{rate:.1f}", miss=int(df.isna().sum().sum())))
        self.card.findChild(QLabel, "Title").setText(f"{tr('Dataset preview')}  {path.name}")


class _TrainWorker(QObject):
    progress = QtSignal(int, str)
    done = QtSignal(object, object)
    failed = QtSignal(str)

    def __init__(self, df, roles, module, params):
        super().__init__()
        self.df, self.roles, self.module, self.params = df, roles, module, params

    def run(self):
        from ...core.ml import train
        try:
            model, rep = train(self.df, self.roles, self.module, self.params,
                               progress=lambda p, s: self.progress.emit(p, s))
            self.done.emit(model, rep)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class TrainScreen(Screen):
    """Screen 2: module parameters, time-ordered split, calibration; results with real metrics."""

    def build(self):
        self.root.addWidget(W.ChipBar(["1 Data", "2 Map columns", "3 Module", "4 Train", "5 Evaluate"], "4 Train"))
        g = W.Grid([2, 3])
        self.root.addWidget(g, 1)
        left = W.Card(tr("Module and parameters"), "cpu")
        self.module = QComboBox()
        self.module.addItems(MODULES)
        left.add(W.field(tr("Module"), self.module))
        self.params = {}
        for k, v in (("n_estimators", "300"), ("max_depth", "5"), ("learning_rate", "0.05"), ("subsample", "0.8")):
            e = QLineEdit(v)
            e.setLayoutDirection(Qt.LeftToRight)
            self.params[k] = e
            left.add(W.field(ltr(k), e))
        left.add(W.label(tr("Split (time-ordered)"), "Small"),
                 W.label(tr("Train 70% Val 15% Test 15%"), "Value"),
                 W.checkbox(tr("Calibrate score 1-100"), True), W.checkbox(tr("Class weights"), False))
        self.dataset_lbl = W.muted("")
        left.add(self.dataset_lbl)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar_lbl = W.label("", "Small")
        left.add(self.bar_lbl, self.bar)
        self.train_btn = W.button(tr("Train"), "play", "Primary", self.start)
        left.add(W.hbox(self.train_btn, W.button(tr("Back to data"), on_click=lambda: self.win.go("data"))), "stretch")
        g.add(0, left)

        self.res = W.Card(tr("Results"), "chart-column")
        self.res_body = W.vbox()
        self.res.add(self.res_body, "stretch")
        g.add(1, W.scroll(self.res))
        self._show_demo_results()

    def refresh(self, topic):
        ds = getattr(self.win, "_dataset", None)
        self.dataset_lbl.setText(tr("Dataset: {n}", n=ds[0].name) if ds else
                                 tr("No dataset loaded: a sample dataset will be generated."))

    def start(self):
        ds = getattr(self.win, "_dataset", None)
        if not ds:
            from ...core.ml import guess_roles, load_table, make_sample_dataset
            p = make_sample_dataset(SAMPLES / "xauusd_m15_sample.csv")
            df = load_table(p)
            self.win._dataset, self.win._roles = (p, df), guess_roles(df)
            ds = self.win._dataset
        params = {k: e.text() for k, e in self.params.items()}
        self.thread = QThread(self)
        self.worker = _TrainWorker(ds[1], self.win._roles, self.module.currentText(), params)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(lambda p, s: (self.bar.setValue(p), self.bar_lbl.setText(tr("Training {p}%", p=p))))
        self.worker.done.connect(self._done)
        self.worker.failed.connect(lambda e: (self.win.toast(e), self.thread.quit()))
        self.train_btn.setEnabled(False)
        self.thread.start()

    def _done(self, model, rep):
        self.thread.quit()
        self.train_btn.setEnabled(True)
        self.win._last_model = model
        self._render(rep.module, rep.auc, rep.precision, rep.recall, rep.f1, rep.confusion,
                     rep.importance, rep.band_stats, rep.reliability_error, rep.bands_ok, rep.notes)
        self.store.log("admin", f"train {rep.module} on {rep.rows} rows (AUC {rep.auc:.2f})")

    def _show_demo_results(self):
        self._render("pairs_xgb_v3", 0.71, 0.64, 0.58, 0.61, [[412, 138], [96, 205]],
                     [("zscore", .31), ("rsi", .22), ("atr", .17), ("hour", .12), ("spread", .09)],
                     self.store.band_stats(), 0.032, True, [])

    def _render(self, name, auc, prec, rec, f1, cm, imp, bands, rel, ok, notes):
        while self.res_body.count():
            it = self.res_body.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                W.wrap(it.layout()).deleteLater()
        self.res_body.addWidget(W.label(ltr(name), "Value"))
        row = W.hbox()
        for k, v in (("AUC", auc), ("Precision", prec), ("Recall", rec), ("F1", f1)):
            f = QFrame()
            f.setObjectName("Row")
            f.setLayout(W.vbox(W.label(tr(k), "Small"), W.label(num(f"{v:.2f}"), "Big"), spacing=0, margins=(8, 6, 8, 6)))
            row.addWidget(f)
        self.res_body.addWidget(W.wrap(row))
        mid = W.hbox()
        cmw = QWidget()
        cg = QGridLayout(cmw)
        cg.setSpacing(2)
        cg.addWidget(W.label(tr("Confusion matrix (test)"), "Small"), 0, 0, 1, 3)
        mx = max(1, max(max(r) for r in cm))
        for i in range(2):
            cg.addWidget(W.label("FT"[i], "Small"), i + 1, 0)
            for j in range(2):
                v = cm[i][j]
                lb = QLabel(num(v))
                lb.setAlignment(Qt.AlignCenter)
                lb.setFixedSize(64, 30)
                alpha = int(40 + 180 * v / mx)
                lb.setStyleSheet(f"background: rgba(91,124,250,{alpha}); border-radius:4px; font-weight:700;")
                cg.addWidget(lb, i + 1, j + 1)
        cg.addWidget(W.label(tr("pred F"), "Small"), 3, 1)
        cg.addWidget(W.label(tr("pred T"), "Small"), 3, 2)
        mid.addWidget(cmw)
        fi = W.vbox(W.label(tr("Feature importance"), "Small"), spacing=3)
        for f, v in imp[:6]:
            fi.addWidget(W.label(f"{ltr(f)}  {'█' * max(1, int(v * 40))}", "Small"))
        mid.addLayout(fi, 1)
        self.res_body.addWidget(W.wrap(mid))
        self.res_body.addWidget(W.label(tr("Win rate by score band (test period)"), "Title"))
        self.res_body.addWidget(W.BandBars(bands, show_n=True))
        self.res_body.addWidget(W.muted(tr("Calibrated: a score of 70 is about a 70% historical win rate.")))
        self.res_body.addWidget(W.label(tr("Calibration (reliability)"), "Title"))
        self.res_body.addWidget(W.label(tr("Bands separate win rates: OK") if ok else
                                        tr("Bands do not separate win rates yet"),
                                        color=T.SUCCESS if ok else T.WARNING))
        self.res_body.addWidget(W.label(tr("Reliability error {e}%", e=f"{rel * 100:.1f}"), "Small"))
        for n in notes:
            self.res_body.addWidget(W.label(n, color=T.WARNING, wrap_=True))
        self.res_body.addLayout(W.hbox(W.button(tr("Save model"), "download", "Primary", self._save),
                                       W.button(tr("Export bundle"), "download"), "stretch"))

    def _save(self):
        m = getattr(self.win, "_last_model", None)
        if not m:
            self.win.toast(tr("Train a model first."))
            return
        out = SAMPLES.parent / "models"
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"model_{m.module.lower().replace(' ', '_').replace('.', '')}.joblib"
        m.save(path)
        self.store.log("admin", f"save model {path.name}")
        self.win.toast(tr("Saved {p}", p=str(path.name)))


class ModelsScreen(Screen):
    """Screen 3: registry, details, local prediction API."""

    def build(self):
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        st = self.store
        reg = W.Card(tr("Model registry"), "box",
                     W.hbox(QLineEdit(placeholderText=tr("Search models")), W.button(tr("Compare selected"))))
        rows = [(m.name, m.strategy, tr(m.module), m.auc, (m.lift, T.SUCCESS), W.Badge(m.status)) for m in st.models]
        self.tbl = W.table(["Model", "Strategy", "Module", "AUC", "Lift", "Status"], rows,
                           on_select=self._select)
        reg.add(self.tbl)
        api = W.Card(tr("Prediction API (local)"), "terminal", W.Badge("RUNNING", T.SUCCESS))
        code = QPlainTextEdit('POST http://127.0.0.1:8000/predict\n{ "strategy": "pairs_spread_v2",\n'
                              '  "features": { "rsi": 54.2, "atr": 3.1, "zscore": -2.3 } }\n'
                              '-> { "score": 73, "band": "good", "model": "pairs_xgb_v3" }')
        code.setObjectName("Mono")
        code.setReadOnly(True)
        code.setLayoutDirection(Qt.LeftToRight)
        code.setFixedHeight(90)
        api.add(code, W.hbox(W.button(tr("Copy example"), "copy"), W.button(tr("API settings"), "settings"), "stretch"))
        g.add(0, reg, api)
        self.detail = W.Card(tr("Model details"), "info")
        self.detail_body = W.vbox()
        self.detail.add(self.detail_body, "stretch")
        g.add(1, self.detail)
        self._select(0)

    def _select(self, r):
        m = self.store.models[r]
        while self.detail_body.count():
            it = self.detail_body.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.detail_body.addWidget(W.label(ltr(m.name), "Value"))
        self.detail_body.addWidget(W.kv_grid([
            ("Strategy", m.strategy), ("Module", tr(m.module)), ("Trained", m.trained),
            ("Data range", "2024-01 to 2026-09"), ("Rows", f"{m.rows:,}"), ("Features", m.features),
            ("Score output", tr("1-100, calibrated")), ("AUC / F1", f"{m.auc} / 0.61"),
            ("Win rate, score 60+", "61%"), ("Libraries", "xgboost 2.x")]))
        for text, ic, kind, fn in (("Set as ACTIVE", "check", "Primary", lambda: self._set(m, "ACTIVE")),
                                   ("Export bundle (.zip)", "download", "", None),
                                   ("Export ONNX", "download", "", None),
                                   ("Shadow mode", "eye", "", lambda: self._set(m, "SHADOW")),
                                   ("Delete model", "trash-2", "Danger", None)):
            self.detail_body.addWidget(W.button(tr(text), ic, kind, fn))

    def _set(self, m, status):
        if status == "ACTIVE":  # one ACTIVE per strategy
            for o in self.store.models:
                if o.strategy == m.strategy and o.status == "ACTIVE":
                    o.status = "ARCHIVED"
        m.status = status
        self.store.log("admin", f"model {m.name} -> {status}")
        rows = [(x.name, x.strategy, tr(x.module), x.auc, (x.lift, T.SUCCESS), W.Badge(x.status)) for x in self.store.models]
        W.fill_table(self.tbl, rows)
