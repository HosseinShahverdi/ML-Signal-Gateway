"""Signals feed + detail, Publish (channels, Telegram, template, delivery log), Trades."""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFileDialog, QFrame, QLineEdit, QPlainTextEdit, QSpinBox

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from ...core.scoring import BANDS, score_color
from .. import widgets as W
from ..tasks import run_async
from .base import MARKET_LABEL, STYLE_ICON, STYLE_LABEL, Screen, local_time, status_of, tr_reason

FILTERS = ["All", "Forex", "Crypto", "Arbitrage", "In trade", "Waiting"]


class SignalsScreen(Screen):
    topics = ("signals",)

    def build(self):
        self.filter, self.sel, self.rows = "All", None, []
        bar = W.ChipBar(FILTERS, "All")
        bar.changed.connect(self._set_filter)
        self.min_score = QSpinBox(minimum=1, maximum=100, value=1)
        self.min_score.setPrefix(tr("Min score") + " ")
        self.min_score.valueChanged.connect(lambda _v: self.refresh("signals"))
        self.root.addLayout(W.hbox(bar, self.min_score, "stretch",
                                   W.button(tr("Export CSV"), "download", on_click=self._export)))
        g = W.Grid([5, 2])
        self.root.addWidget(g, 1)
        feed = W.Card(tr("Live signal feed"), "radio", W.label(tr("every signal is published"), "Muted"))
        self.tbl = W.table(["Time", "Symbol", "Side", "Type", "Score", "Status", "Execution", "Note"], [],
                           row_h=30, on_select=self._select)
        feed.add(self.tbl)
        g.add(0, feed)
        self.detail = W.Card()
        self.dbody = W.vbox()
        self.detail.add(self.dbody, "stretch")
        g.add(1, W.scroll(self.detail))
        # real-time-ish: poll the central API off the GUI thread; skip a tick if a fetch is running
        self._since = None
        self._busy = False
        self._by_id = {}
        self._poll = QTimer(self)
        self._poll.timeout.connect(self._tick)
        self._poll.start(8000)

    def _tick(self):
        if self._busy or not self.isVisible():
            return
        self._busy = True
        run_async(lambda: self.e.signals(self.filter, min_score=self.min_score.value(), since=self._since),
                  self._fetch_done)

    def _fetch_done(self, rows, err):
        self._busy = False
        if err or rows is None:
            return
        if not rows:
            return
        if all(self._by_id.get(r["id"]) == r for r in rows):
            return
        for r in rows:
            self._by_id[r["id"]] = r
        self._since = max((r.get("updated_at") or "") for r in rows) or self._since
        merged = sorted(self._by_id.values(),
                        key=lambda r: (bool(r.get("pinned")), r.get("published_at") or ""), reverse=True)
        self.refresh("signals", rows=merged)

    def _set_filter(self, f):
        self.filter = f
        self._by_id = {}
        self._since = None
        self.refresh("signals")

    def refresh(self, topic, rows=None):
        if topic in ("show", "context") and self.win.ctx.get("select"):
            self.sel = self.win.ctx.pop("select")
        if rows is None:
            self._by_id = {}
            self._since = None
            rows = self.e.signals(self.filter, min_score=self.min_score.value())
            for r in rows:
                self._by_id[r["id"]] = r
        f = self.filter
        if f == "Forex": rows = [r for r in rows if r.get("market") == "forex"]
        elif f == "Crypto": rows = [r for r in rows if r.get("market") == "crypto"]
        elif f == "Arbitrage": rows = [r for r in rows if r.get("side") == "arb" or r.get("style") == "arbitrage"]
        elif f == "In trade": rows = [r for r in rows if r.get("status") == "in_trade"]
        elif f == "Waiting": rows = [r for r in rows if r.get("status") == "waiting_entry"]
        rows = [r for r in rows if (r.get("score") or 0) >= self.min_score.value()]
        self.rows = rows
        data = []
        for s in self.rows:
            side_c = T.SUCCESS if s["side"] == "buy" else T.DANGER if s["side"] == "sell" else T.INFO
            data.append((("📌 " if s["pinned"] else "") + local_time(s["published_at"]), ltr(s["symbol"]),
                         (tr(s["side"].upper()), side_c),
                         W.wrap(W.hbox(W.icon_label(STYLE_ICON.get(s["style"])), W.label(tr(STYLE_LABEL.get(s["style"]))),
                                       spacing=4)),
                         W.ScoreChip(s["score"]), W.StatusChip(status_of(s["status"])),
                         tr({"executed": "Executed", "sent_only": "Sent only", "failed": "Failed"}.get(s["execution"], s["execution"])),
                         ltr(s["note"]) if (s["note"] or "").endswith("R") else tr_reason(s["note"])))
        self.tbl.blockSignals(True)
        W.fill_table(self.tbl, data)
        self.tbl.blockSignals(False)
        if self.rows and self.sel not in [r["id"] for r in self.rows]:
            self.sel = self.rows[0]["id"]
        self._render()

    def _select(self, r):
        if 0 <= r < len(self.rows):
            self.sel = self.rows[r]["id"]
            self._render()

    def _render(self):
        W.clear(self.dbody)
        s = self.e.signal(self.sel) if self.sel else None
        d = self.dbody
        if not s:
            d.addWidget(W.empty(tr("No signals yet. Signals appear here when TradingView (or the simulator in the "
                                   "strategy editor) sends an alert.")))
            return
        st = status_of(s["status"])
        d.addWidget(W.wrap(W.hbox(W.label(tr("Signal detail"), "Title"),
                                  W.label(f"{ltr(s['symbol'])} {tr(s['side'].upper())} {ltr(s['timeframe'] or '')}", "Muted"),
                                  "stretch")))
        d.addWidget(W.wrap(W.hbox(W.ScoreRing(s["score"]), W.wrap(W.vbox(
            W.label(f"{num(s['score'])} {W.band_text(s['score'])}", color=score_color(s["score"]), bold=True, size=14),
            W.label(W.risk_text(s["score"]), "Muted"), spacing=0)), "stretch", W.StatusChip(st))))
        if s["score"] < 20:
            d.addWidget(W.label(tr("Very high risk: second tap needed to copy levels."), color=T.DANGER, wrap_=True))
        elif s["score"] < 40:
            d.addWidget(W.label(tr("High risk: the model sees low odds."), color=T.WARNING, wrap_=True))
        d.addWidget(W.label(tr("Score breakdown"), "Title"))
        flags = json.loads(s["flags"] or "{}")
        pairs = [("Model score" if not s["is_baseline"] else "Baseline score (no model)", s["model_score"])]
        pairs += [(k, f"{v:+d}") for k, v in flags.items()] or [("Risk flags", tr("none"))]
        pairs.append(("Final score", s["score"]))
        d.addWidget(W.kv_grid(pairs))
        d.addWidget(W.hairline())
        d.addWidget(W.label(tr("Price and expiry"), "Title"))
        now = s["last_price"] or s["entry"]
        pct = s["expiry_max_pct"] or 0.15
        d.addWidget(W.PriceLadder(s["sl"], s["entry"], s["tp"], now, pct))
        lo, hi = s["entry"] * (1 - pct / 100), s["entry"] * (1 + pct / 100)
        away = abs(now - s["entry"]) / s["entry"] * 100 if s["entry"] else 0
        d.addWidget(W.muted(tr("Valid while price stays within {p}% of entry ({lo} - {hi}). Now {a}% away.",
                               p=pct, lo=f"{lo:.6g}", hi=f"{hi:.6g}", a=f"{away:.2f}")))
        d.addWidget(W.label(tr("Status timeline"), "Title"))
        for ev in self.e.timeline(s["id"]):
            d.addWidget(W.wrap(W.hbox(W.label(local_time(ev["created_at"]), "Small"),
                                      W.label(tr_reason(ev["reason"] or ev["to_status"])), "stretch", spacing=8)))
        if st.is_open:
            d.addWidget(W.wrap(W.hbox(W.label(tr("pending"), "Small"),
                                      W.label(tr("Waiting for TP or SL") if st.value == "in_trade" else tr("Waiting for entry"),
                                              "Muted"), "stretch", spacing=8)))
        d.addWidget(W.label(tr("Delivery"), "Title"))
        dl = self.e.deliveries(s["id"])
        orders = self.e.q("SELECT venue, status, mode, error FROM orders WHERE signal_id = ?", (s["id"],))
        d.addWidget(W.kv_grid([("Telegram", tr(dl.get("telegram", "off"))), ("Mobile app", tr(dl.get("app", "off"))),
                               ("Orders", ", ".join(f"{o['venue']} {o['mode']} {o['status']}" for o in orders) or tr("none"))]))
        d.addWidget(W.label(tr("Strategy"), "Title"))
        d.addWidget(W.label(f"{ltr(s['strategy'])} / {tr(STYLE_LABEL.get(s['style']))} / {tr(MARKET_LABEL.get(s['market'], ''))}"))
        d.addWidget(W.wrap(W.hbox(
            W.button(tr("Unpin") if s["pinned"] else tr("Pin to feed"), "pin", on_click=lambda: self.e.pin(s["id"])),
            W.button(tr("Invalidate"), "ban", "Danger", lambda: self._invalidate(s["id"])) if st.is_open else None,
            "stretch")))

    def _invalidate(self, sid):
        reason = W.ask_text(self, tr("Invalidate"), tr("Reason (shown to members)"), tr("invalidated by admin"))
        if reason is not None:
            self.e.invalidate(sid, reason or "invalidated by admin")

    def _export(self):
        fn, _ = QFileDialog.getSaveFileName(self, tr("Export CSV"), "signals.csv", "CSV (*.csv)")
        if fn:
            self.guard(self.e.export_signals_csv, Path(fn), ok=tr("Exported."))


class PublishScreen(Screen):
    """Channels, Telegram bot settings + test, compact template with live preview, delivery log."""
    topics = ("signals", "settings")

    def build(self):
        e = self.e
        g = W.Grid([2, 3, 2])
        self.root.addWidget(g, 1)
        ch = W.Card(tr("Channels"), "send")
        ch.add(W.toggle_row(tr("Telegram"), e.flag("telegram.enabled"), lambda v: e.set_setting("telegram.enabled", v), "send"),
               W.toggle_row(tr("Mobile app"), e.flag("channel.app"), lambda v: e.set_setting("channel.app", v), "smartphone"),
               W.muted(tr("Email / Discord: planned for later.")))
        tg = W.Card(tr("Telegram bot"), "bot")
        self.token = QLineEdit()
        self.token.setEchoMode(QLineEdit.Password)
        self.token.setPlaceholderText(tr("unchanged") if e.secret("telegram.token") else "123456:ABC...")
        self.chat = QLineEdit(e.setting("telegram.chat_id"))
        self.chat.setPlaceholderText("@mychannel / -100123...")
        for w in (self.token, self.chat):
            w.setLayoutDirection(Qt.LeftToRight)
        self.tg_status = W.label("", "Small", wrap_=True)
        tg.add(W.field(tr("Bot token (from @BotFather)"), self.token), W.field(tr("Chat or channel ID"), self.chat),
               W.hbox(W.button(tr("Save"), "download", on_click=self._save_tg),
                      W.button(tr("Test connection"), "play", "Primary", self._test_tg), "stretch"),
               self.tg_status,
               W.muted(tr("Add the bot to your channel as an admin. For a private chat, send /start to the bot and use "
                          "your numeric chat id.")), "stretch")
        g.add(0, ch, tg)

        tpl = W.Card(tr("Message template"), "file-text")
        self.tpl = QPlainTextEdit(e.setting("telegram.template"))
        self.tpl.setObjectName("Mono")
        self.tpl.setLayoutDirection(Qt.LeftToRight)
        self.tpl.setFixedHeight(96)
        self.tpl.textChanged.connect(self._preview)
        self.prev = W.label("", "Mono", wrap_=True)
        self.prev.setStyleSheet(f"background:{W.pal().row}; border-radius:6px; padding:8px;")
        self.prev.setLayoutDirection(Qt.LeftToRight)
        tpl.add(self.tpl, W.muted("{symbol} {side} {score} {band} {type} {tf} {strategy} {entry} {sl} {tp} {expiry_pct}"),
                W.label(tr("Preview (compact)"), "Title"), self.prev,
                W.hbox(W.button(tr("Save template"), "download", "Primary", self._save_tpl),
                       W.button(tr("Send test"), "send", on_click=self._send_test), "stretch"),
                W.muted(tr("The same compact text goes to Telegram and the app. Scores below 40 get a warning mark.")), "stretch")
        g.add(1, tpl)

        right = W.vbox()
        bands = W.Card(tr("Score bands and colors"), "gauge", W.label("1 - 100", "Muted"))
        bands.add(W.ScoreScale())
        for b in BANDS:
            bands.add(W.hbox(W.ScoreChip((b.low + b.high) // 2), W.label(f"{num(b.low)} - {num(b.high)}"),
                             W.label(W.band_text(b.low), color=b.color, bold=True), W.label(W.risk_text(b.low), "Muted"),
                             "stretch"))
        right.addWidget(bands)
        self.log = W.Card(tr("Delivery log"), "terminal")
        self.log_tbl = W.table(["Time", "Signal", "Score", "Channel", "Status"], [], row_h=24)
        self.log.add(self.log_tbl)
        right.addWidget(self.log, 1)
        g.add(2, W.wrap(right))
        self._preview()

    def refresh(self, topic):
        rows = self.e.q("SELECT d.created_at, s.symbol, s.side, s.score, d.channel, d.status FROM signal_deliveries d "
                        "JOIN signals s ON s.id = d.signal_id ORDER BY d.id DESC LIMIT 40")
        W.fill_table(self.log_tbl, [(local_time(r["created_at"]), f"{ltr(r['symbol'])} {tr(r['side'].upper())}",
                                     W.ScoreChip(r["score"]), tr(r["channel"].capitalize()),
                                     (tr(r["status"]), T.SUCCESS if r["status"] in ("sent", "delivered", "queued") else T.DANGER))
                                    for r in rows])
        self.tg_status.setText(tr("Telegram posting is ON") if self.e.flag("telegram.enabled") else tr("Telegram posting is OFF"))

    def _sample(self):
        sigs = self.e.signals(limit=1)
        if sigs:
            s = sigs[0]
            return dict(symbol=s["symbol"], side=s["side"].upper(), score=s["score"], type=STYLE_LABEL.get(s["style"]),
                        tf=s["timeframe"] or "-", strategy=s["strategy"], entry=s["entry"], sl=s["sl"], tp=s["tp"])
        return dict(symbol="XAUUSD", side="BUY", score=73, type="Scalping", tf="M15", strategy="Example",
                    entry=2650.5, sl=2640.0, tp=2670.0)

    def _text(self) -> str:
        from ...core.scoring import band_for
        d = self._sample()
        try:
            return self.tpl.toPlainText().format(**d, band=band_for(d["score"]).key.replace("_", " ").upper(), expiry_pct=0.15)
        except (KeyError, IndexError, ValueError) as ex:
            return tr("Unknown placeholder in template") + f": {ex}"

    def _preview(self):
        self.prev.setText(self._text())

    def _save_tpl(self):
        self.e.set_setting("telegram.template", self.tpl.toPlainText())
        self.toast(tr("Saved."))

    def _save_tg(self):
        if self.token.text().strip():
            self.e.set_secret("telegram.token", self.token.text().strip())
            self.token.clear()
            self.token.setPlaceholderText(tr("unchanged"))
        self.e.set_setting("telegram.chat_id", self.chat.text().strip())
        self.toast(tr("Saved."))

    def _test_tg(self):
        tg = self.e.services.get("telegram")
        if not tg:
            return
        token = self.token.text().strip() or None
        chat = self.chat.text().strip()
        self.tg_status.setText(tr("Testing..."))

        def done(msg, err):
            self.tg_status.setText(str(err) if err else msg)
            self.tg_status.setStyleSheet(f"color:{T.DANGER if err else T.SUCCESS};")
        run_async(lambda: tg.test(token, chat), done)

    def _send_test(self):
        tg = self.e.services.get("telegram")
        if not self.e.secret("telegram.token"):
            self.toast(tr("Save the bot token first."), error=True)
            return
        text = self._text()
        run_async(lambda: tg._send(text), lambda _r, err: self.toast(str(err) if err else tr("Test sent to Telegram."),
                                                                     error=bool(err)))


class TradesScreen(Screen):
    topics = ("orders", "signals")

    def build(self):
        card = W.Card(tr("Trades and orders"), "bar-chart-3", W.button(tr("Export CSV"), "download", on_click=self._export))
        self.tbl = W.table(["Time", "Symbol", "Side", "Venue", "Account", "Mode", "Volume", "Status", "Result", "Ref / error"], [])
        card.add(self.tbl, W.muted(tr("PAPER orders are recorded fills without a broker. DEMO and LIVE orders go to MT5 or "
                                      "the members' exchanges. No duplicate orders per signal and account.")))
        self.root.addWidget(card, 1)

    def refresh(self, topic):
        rows = []
        for o in self.e.orders():
            r = o["result_r"]
            rows.append((local_time(o["created_at"]), ltr(o["symbol"]), tr(o["side"].upper()), o["venue"],
                         "@" + o["username"] if o["username"] else tr("Admin"), o["mode"].upper(), o["volume"],
                         W.Badge(o["status"].upper()), (f"{r:+.2f}R" if r is not None else "-",
                                                         T.SUCCESS if r and r > 0 else T.DANGER if r else None),
                         ltr(o["broker_ref"] or o["error"] or "")))
        W.fill_table(self.tbl, rows)
        if not rows:
            self.tbl.setRowCount(0)

    def _export(self):
        import csv
        fn, _ = QFileDialog.getSaveFileName(self, tr("Export CSV"), "orders.csv", "CSV (*.csv)")
        if fn:
            rows = self.e.orders(100000)
            with open(fn, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                if rows:
                    w.writerow(rows[0].keys())
                w.writerows([tuple(r) for r in rows])
            self.toast(tr("Exported."))
