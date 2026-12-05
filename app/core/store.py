"""In-app state for the admin console (UI phase): mock data from the brief's gallery plus
working actions (codes, user actions, signals, plans, news, legal, audit log).

Every admin action is appended to the audit log. The database layer (db/install.sql,
app/core/db.py) is the persistence target for the next phase.
"""
from __future__ import annotations

import datetime as dt
import itertools
import random
from dataclasses import dataclass, field
from typing import Callable

from . import security
from .scoring import band_for
from .status import EntryType, ExpiryRule, PriceMonitor, Status, TrackedSignal, r_multiple

STYLES = ["Scalping", "Short-term", "Swing", "Long-term", "Arbitrage"]
STYLE_ICON = {"Scalping": "zap", "Short-term": "gauge", "Swing": "activity",
              "Long-term": "calendar", "Arbitrage": "arrow-left-right"}
MODULES = ["XGBoost", "Random Forest", "LightGBM", "Isolation Forest", "K-Means regime",
           "Logistic Reg.", "Ensemble"]


@dataclass
class Strategy:
    key: str
    name: str
    style: str
    market: str
    model: str
    source: str = "TradingView webhook"
    visible: bool = True
    active: bool = True
    win_rate: int = 55
    risk: str = "Medium"
    desc_en: str = ""
    desc_fa: str = ""
    max_dist_pct: float = 0.15
    max_age_min: int = 120
    min_score: int = 55


@dataclass
class Signal:
    id: str
    time: str
    symbol: str
    side: str
    style: str
    tf: str
    score: int
    status: Status
    execution: str
    note: str
    strategy: str
    market: str
    entry: float
    sl: float
    tp: float
    now: float
    model_score: int = 0
    flags: dict = field(default_factory=dict)
    timeline: list = field(default_factory=list)
    pinned: bool = False
    delivered_app: str = "41 / 43"


@dataclass
class User:
    name: str
    username: str
    role: str
    plan: str
    status: str
    seen: str
    auto: str
    pc: bool
    joined: str = "2026-10-02"
    via_code: str = "A8K-3JD"
    devices: str = "1"
    exchange: str = "-"
    restrictions: dict = field(default_factory=dict)


@dataclass
class AccessCode:
    code: str
    label: str
    used: int
    max_uses: int
    expires: str
    status: str
    role: str = "Member"
    lookup_hash: str = ""


@dataclass
class Plan:
    id: int
    name_en: str
    name_fa: str
    price: float
    currency: str
    period: int
    seats: int
    sold: int
    available: bool
    shown: bool
    available_from: str
    available_until: str
    features: dict
    max_exchanges: int
    max_devices: int
    strategies: str
    desc: str


@dataclass
class Invoice:
    ref: str
    member: str
    plan: str
    amount: float
    network: str
    status: str
    time: str
    confirmations: str = "20 / 20"
    address: str = "T9yD...k3Wq"
    tx: str = "a41f...9c0e"


@dataclass
class News:
    title: str
    body: str
    audience: str
    date: str
    reads: int
    kind: str  # NEWS / NOTICE / ALERT
    pinned: bool = False


@dataclass
class LegalDoc:
    key: str
    name: str
    version: int
    status: str
    body_en: str
    body_fa: str
    title_fa: str
    accepted: str = ""


@dataclass
class Exchange:
    name: str
    markets: str
    docs: str
    adapter: str
    members: int
    enabled: bool


@dataclass
class Model:
    name: str
    strategy: str
    module: str
    auc: str
    lift: str
    status: str
    trained: str = "2026-11-15"
    rows: int = 12480
    features: int = 18


def _restr(**kw) -> dict:
    base = dict(exchange=True, autotrade=True, pc_client=False, read_only=False,
                strategies="All", max_devices=2, delay=0, risk_cap=1.0,
                access_ends="2027-01-10", hide_arb=False)
    base.update(kw)
    return base


class Store:
    def __init__(self) -> None:
        self.mode = "PAPER"          # PAPER / DEMO / LIVE / HALTED
        self.kill_switch = False
        self.member_autotrade_paused = False
        self.audit: list[tuple[str, str, str]] = []
        self.live_log: list[str] = []
        self._listeners: list[Callable[[str], None]] = []
        self._ids = itertools.count(1)
        self.monitor = PriceMonitor()
        self.monitor.subscribe(self._on_status)
        self._seed()

    # -- events --------------------------------------------------------------
    def subscribe(self, fn: Callable[[str], None]) -> None:
        self._listeners.append(fn)

    def emit(self, topic: str) -> None:
        for fn in list(self._listeners):
            try:
                fn(topic)
            except RuntimeError:
                pass  # widget deleted

    def log(self, actor: str, action: str) -> None:
        self.audit.insert(0, (dt.datetime.now().strftime("%H:%M"), actor, action))
        self.emit("audit")

    def live(self, line: str) -> None:
        self.live_log.insert(0, f"{dt.datetime.now().strftime('%H:%M:%S')} {line}")
        del self.live_log[200:]
        self.emit("log")

    # -- seed data (from the brief's screen gallery) ---------------------------
    def _seed(self) -> None:
        self.strategies = [
            Strategy("pairs_spread_v2", "Pairs Spread v2", "Arbitrage", "Forex", "XGB v3", win_rate=58,
                     desc_en="Statistical arbitrage on a gold/forex pair. Both legs shown.",
                     desc_fa="آربیتراژ آماری روی یک جفت طلا/فارکس. هر دو لگ نمایش داده می‌شود."),
            Strategy("us30_pullback", "US30 Pullback", "Scalping", "Forex", "RF v1", win_rate=54, risk="High"),
            Strategy("gold_half_trend", "Gold Half-Trend", "Swing", "Forex", "no model", win_rate=51),
            Strategy("btc_momentum", "BTC Momentum", "Short-term", "Crypto", "XGB v1", win_rate=57, risk="High"),
            Strategy("eth_btc_arb", "ETH/BTC Arb", "Arbitrage", "Crypto", "stat", win_rate=63, risk="Low",
                     source="Python plugin"),
        ]
        rows = [
            ("14:02:11", "XAUUSD", "BUY", "Scalping", "M15", 73, Status.IN_TRADE, "Executed", "Open +0.6R", "Pairs Spread v2", "Forex", 2650.5, 2640.0, 2670.0, 2651.4),
            ("13:47:03", "US30", "SELL", "Scalping", "M5", 41, Status.WAITING, "Sent only", "Entry 41310 pending", "US30 Pullback", "Forex", 41310, 41400, 41150, 41290),
            ("13:15:40", "XAUUSD", "SELL", "Scalping", "M15", 66, Status.TP_HIT, "Executed", "+1.4R", "Pairs Spread v2", "Forex", 2661.2, 2670.4, 2644.0, 2648.0),
            ("12:58:22", "BTCUSDT", "BUY", "Swing", "H4", 28, Status.WAITING, "Sent only", "Below min score", "BTC Momentum", "Crypto", 91200, 88900, 96000, 91150),
            ("12:30:05", "ETH/BTC", "ARB", "Arbitrage", "stat", 88, Status.IN_TRADE, "Executed", "6 users", "ETH/BTC Arb", "Crypto", 0.03812, 0.03790, 0.03828, 0.03815),
            ("12:11:09", "XAUUSD", "BUY", "Scalping", "M15", 81, Status.SL_HIT, "Executed", "-1.0R", "Pairs Spread v2", "Forex", 2644.0, 2634.0, 2664.0, 2633.0),
            ("11:52:17", "US30", "BUY", "Scalping", "M5", 58, Status.EXPIRED, "Sent only", "0.21% from entry", "US30 Pullback", "Forex", 41120, 41040, 41260, 41206),
            ("10:41:09", "SOLUSDT", "BUY", "Short-term", "H1", 57, Status.TP_HIT, "Executed", "3 users", "BTC Momentum", "Crypto", 182.4, 178.0, 190.0, 190.2),
            ("10:20:44", "XAUUSD", "SELL", "Scalping", "M15", 69, Status.TP_HIT, "Executed", "+0.9R", "Pairs Spread v2", "Forex", 2655.0, 2662.0, 2648.7, 2648.0),
            ("10:05:31", "US30", "BUY", "Swing", "H4", 64, Status.TP_HIT, "Executed", "+2.0R", "US30 Pullback", "Forex", 40950, 40850, 41150, 41160),
            ("09:40:02", "BTCUSDT", "SELL", "Swing", "H4", 19, Status.EXPIRED, "Sent only", "price moved away", "BTC Momentum", "Crypto", 92400, 94000, 89000, 91800),
            ("09:33:58", "XAUUSD", "BUY", "Scalping", "M15", 52, Status.SL_HIT, "Executed", "-1.0R", "Pairs Spread v2", "Forex", 2639.0, 2631.0, 2655.0, 2630.0),
            ("09:10:15", "EURUSD", "SELL", "Scalping", "M15", 71, Status.TP_HIT, "Executed", "+1.1R", "Pairs Spread v2", "Forex", 1.0612, 1.0632, 1.0590, 1.0589),
            ("08:55:40", "XAUUSD", "BUY", "Scalping", "M15", 47, Status.CANCELLED, "Sent only", "invalidated by admin", "Gold Half-Trend", "Forex", 2630.0, 2622.0, 2646.0, 2633.0),
            ("08:30:22", "US30", "BUY", "Swing", "H4", 76, Status.TP_HIT, "Executed", "+1.6R", "US30 Pullback", "Forex", 40700, 40600, 40860, 40870),
        ]
        self.signals: list[Signal] = []
        for r in rows:
            sid = f"sig_{next(self._ids):04d}"
            s = Signal(sid, *r, model_score=max(1, r[5] - 1), flags={"Spread flag (high)": 1, "News window": 0})
            s.timeline = [(r[0], "Published, waiting for entry")]
            if s.status != Status.WAITING:
                s.timeline.append((r[0][:5], {Status.IN_TRADE: "Price reached entry",
                                               Status.TP_HIT: "Take profit touched",
                                               Status.SL_HIT: "Stop loss touched",
                                               Status.EXPIRED: "Expired: price moved away",
                                               Status.CANCELLED: "Invalidated by admin"}[s.status]))
            self.signals.append(s)
            if s.status.is_open:
                self.monitor.register(TrackedSignal(
                    sid, s.symbol, "buy" if s.side in ("BUY", "ARB") else "sell", s.entry, s.sl, s.tp,
                    EntryType.LIMIT, ExpiryRule(max_distance_pct=0.15 if s.market == "Forex" else 0.6,
                                                max_age_s=10**9),
                    status=s.status))

        self.users = [
            User("Reza M.", "reza_m", "Member", "Pro", "ACTIVE", "now", "MT5", False, devices="2 (Android, iOS)",
                 exchange="Binance - trade only", restrictions=_restr(strategies="Pairs, BTC Momentum")),
            User("Sara K.", "sara_k", "Member", "Basic", "ACTIVE", "5 m", "Exch", False, restrictions=_restr()),
            User("Ali T.", "ali_t", "Member", "Basic", "ACTIVE", "2 h", "-", False, restrictions=_restr()),
            User("Nima D.", "nima_d", "Member", "-", "PENDING", "-", "-", False, restrictions=_restr()),
            User("Omid R.", "omid_r", "PC trader", "Pro", "ACTIVE", "1 d", "MT5", True, restrictions=_restr(pc_client=True)),
            User("Mina H.", "mina_h", "Member", "Basic", "SUSPENDED", "3 d", "-", False, restrictions=_restr()),
            User("Kian F.", "kian_f", "Member", "-", "BANNED", "12 d", "-", False, restrictions=_restr()),
            User("Dara S.", "dara_s", "Member", "Elite", "ACTIVE", "now", "Exch", False, restrictions=_restr()),
            User("Yas B.", "yas_b", "PC trader", "Pro", "ACTIVE", "6 h", "MT5", True, restrictions=_restr(pc_client=True)),
            User("Hana P.", "hana_p", "Member", "Basic", "ACTIVE", "8 h", "-", False, restrictions=_restr()),
            User("Arash L.", "arash_l", "Member", "Elite", "ACTIVE", "now", "Exch", False, restrictions=_restr()),
            User("Admin", "admin", "Admin", "-", "ACTIVE", "now", "-", False, restrictions=_restr()),
        ]

        self.codes = [AccessCode(c, l, u, m, e, s, lookup_hash=security.code_lookup_hash(c)) for c, l, u, m, e, s in [
            ("7KQ-4M9-X2P", "Friends batch 3", 0, 1, "7 d", "NEW"),
            ("A8K-3JD-P5W", "Friends batch 2", 1, 1, "used", "USED"),
            ("Q2L-9XB-T7N", "VIP group", 8, 20, "12 d", "ACTIVE"),
            ("M4D-7RC-K1Z", "Test", 0, 1, "expired", "EXPIRED"),
            ("H9S-2VF-L6B", "Beta", 3, 5, "2 d", "ACTIVE"),
            ("D6T-5NJ-C8Y", "Friends batch 1", 1, 1, "used", "USED"),
            ("W3P-8GA-Z4Q", "Old", 0, 1, "-", "REVOKED"),
        ]]

        feat = lambda m, c, p, a: {"Mobile app signals": m, "Crypto auto-trade": c,
                                   "PC MT5 auto-trade": p, "Arbitrage strategies": a}
        self.plans = [
            Plan(1, "Basic", "پایه", 19.0, "USDT", 30, 100, 12, True, True, "2026-12-01", "open",
                 feat(True, False, False, False), 1, 2, "Pairs, US30", "Signals in the app with scores."),
            Plan(2, "Pro", "حرفه‌ای", 49.0, "USDT", 30, 60, 24, True, True, "2026-12-01", "open",
                 feat(True, True, True, False), 3, 2, "All except arbitrage", "Adds crypto and PC MT5 auto-trade."),
            Plan(3, "Elite", "نخبه", 99.0, "USDT", 30, 20, 0, True, False, "2026-12-01", "open",
                 feat(True, True, True, True), 5, 3, "All strategies", "Everything, including arbitrage."),
        ]

        self.invoices = [Invoice(*r) for r in [
            ("INV-1042", "reza_m", "Pro", 49.0, "TRC20", "CONFIRMING", "14:02", "12 / 20"),
            ("INV-1041", "sara_k", "Basic", 19.0, "BEP20", "PAID", "13:20"),
            ("INV-1040", "dara_s", "Elite", 99.0, "TRC20", "PAID", "11:05"),
            ("INV-1039", "nima_d", "Basic", 19.0, "TRC20", "AWAITING", "10:40", "0 / 20"),
            ("INV-1038", "omid_r", "Pro", 49.0, "BEP20", "PAID", "Yesterday"),
            ("INV-1037", "ali_t", "Basic", 19.0, "TRC20", "EXPIRED", "Yesterday", "0 / 20"),
            ("INV-1036", "arash_l", "Elite", 99.0, "TRC20", "UNDERPAID", "Yesterday", "20 / 20"),
            ("INV-1035", "hana_p", "Basic", 19.0, "BEP20", "PAID", "2 d"),
            ("INV-1034", "yas_b", "Pro", 49.0, "TRC20", "PAID", "2 d"),
            ("INV-1033", "mina_h", "Basic", 19.0, "TRC20", "REVIEW", "3 d"),
        ]]
        self.payment_methods = {"USDT - TRON (TRC20)": True, "USDT - BNB Chain (BEP20)": True,
                                "BTC": False, "TON": False}

        self.news = [
            News("Market update", "Gold volatility is high around the Fed speech.", "All", "Today", 31, "NEWS", True),
            News("Maintenance 02:00 UTC", "The app may be unavailable for 10 minutes.", "All", "Nov 15", 40, "NOTICE"),
            News("New strategy: ETH/BTC Arb", "Arbitrage signals for crypto are now live.", "Crypto", "Nov 12", 22, "NEWS"),
            News("Exchange API change", "Binance updated key rules. Re-check your key.", "Crypto", "Nov 10", 19, "ALERT"),
            News("Plans are now open", "Choose a plan in Account > Subscription.", "All", "Nov 01", 43, "NEWS"),
            News("Terms updated (v3)", "Please review and accept the new terms.", "All", "Oct 28", 41, "NOTICE"),
        ]
        self.switches = {"Crypto exchange panel": True, "Auto-trade for members (global)": True,
                         "PC client sign-in": True, "Arbitrage signals visible": True,
                         "Warning popup for scores below 40": True, "New sign-ups allowed": True,
                         "Plans and payments visible": True, "Maintenance mode": False}

        tos_en = ("1. About the service\nSignals are published for information only.\n"
                  "They are not personal financial advice.\n\n2. Risk\nTrading carries a high risk of loss.\n"
                  "A higher score is not a guarantee.\n\n3. Auto-trade and exchange keys\n"
                  "You connect your own exchange account.\nUse trade-only keys; withdrawals off.\n"
                  "We never ask for seed phrases.\nYou can pause or disconnect any time.\n\n"
                  "4. Subscriptions and payments\nPaid in crypto. Fees and periods are\nshown before you pay.\n\n"
                  "5. Accounts and access\nAccess needs a valid code from the admin.")
        tos_fa = ("۱. درباره سرویس\nسیگنال‌ها فقط برای اطلاع منتشر می‌شوند.\nاین موارد مشاوره مالی نیستند.\n\n"
                  "۲. ریسک\nمعامله همراه با ریسک زیاد است.\nامتیاز بالا ضمانت سود نیست.\n\n"
                  "۳. ترید خودکار و کلیدهای صرافی\nشما حساب صرافی خود را متصل می‌کنید.\n"
                  "فقط از کلید معاملاتی استفاده کنید؛ برداشت خاموش.\nما هرگز عبارت بازیابی نمی‌خواهیم.")
        self.legal = [
            LegalDoc("tos", "Terms of Service", 3, "PUBLISHED", tos_en, tos_fa, "شرایط استفاده", "41 / 43"),
            LegalDoc("privacy", "Privacy Policy", 2, "PUBLISHED", "Privacy policy text.", "متن حریم خصوصی.", "حریم خصوصی", "43 / 43"),
            LegalDoc("risk", "Risk Disclaimer", 2, "PUBLISHED", "Risk disclaimer text.", "متن سلب مسئولیت ریسک.", "سلب مسئولیت ریسک", "42 / 43"),
            LegalDoc("payment", "Payment Terms", 1, "DRAFT", "Payment terms text.", "متن شرایط پرداخت.", "شرایط پرداخت", ""),
        ]

        self.exchanges = [Exchange(*r) for r in [
            ("Binance", "Spot, Futures", "v3 uploaded", "Ready", 14, True),
            ("Bybit", "Spot, Futures", "v2 uploaded", "Ready", 9, True),
            ("OKX", "Spot, Futures", "uploaded", "In dev", 0, False),
            ("KuCoin", "Spot, Futures", "missing", "-", 0, False),
            ("Bitget", "Spot, Futures", "missing", "-", 0, False),
            ("Gate.io", "Spot", "missing", "-", 0, False),
            ("MEXC", "Spot", "missing", "-", 0, False),
        ]]

        self.models = [Model(*r) for r in [
            ("pairs_xgb_v3", "Pairs Spread v2", "XGBoost", "0.71", "+13%", "ACTIVE"),
            ("pairs_xgb_v2", "Pairs Spread v2", "XGBoost", "0.68", "+9%", "ARCHIVED"),
            ("pairs_rf_v1", "Pairs Spread v2", "Rand. Forest", "0.66", "+7%", "SHADOW"),
            ("us30_rf_v1", "US30 Pullback", "Rand. Forest", "0.64", "+6%", "SHADOW"),
            ("us30_iso_v1", "US30 Pullback", "Isolation F.", "n/a", "+4%", "ARCHIVED"),
            ("gold_km_v1", "Gold Half-Trend", "K-Means", "n/a", "+5%", "ARCHIVED"),
            ("btc_xgb_v1", "BTC Momentum", "XGBoost", "0.67", "+8%", "ACTIVE"),
            ("ens_gold_v1", "Gold Half-Trend", "Ensemble", "0.69", "+11%", "SHADOW"),
        ]]

        self.datasets = [("xauusd_m15_signals.xlsx", 12480), ("us30_m5_signals.xlsx", 8904),
                         ("btc_h1_signals.csv", 5210)]

        self.limits = {"Min score to auto-execute": 55, "Max open trades": 5, "Max daily loss": 3.0,
                       "Drawdown halt": 8.0, "Max risk per trade": 1.0, "Spread flag above (pts)": 35}

        self.audit = [
            ("14:20", "admin", "ban @kian_f reason: chargeback"),
            ("14:11", "admin", "reset password @sara_k"),
            ("13:58", "system", "invoice INV-1041 paid"),
            ("13:40", "admin", "publish news 'Market update'"),
            ("13:12", "admin", "invalidate signal sig_81c4"),
            ("12:55", "system", "key check ok: binance #14"),
            ("12:30", "admin", "edit plan 2 price"),
            ("11:02", "admin", "create code 7KQ-4M9-X2P"),
        ]
        self.live_log = [
            "14:02:11 XAUUSD BUY score 73 published -> waiting",
            "14:03:40 XAUUSD BUY price reached 2650.5 -> in trade",
            "14:02:11 executed on MT5 (paper fill)",
            "13:47:03 US30 SELL score 41 published -> waiting",
            "13:47:03 not executed: below min score 55",
            "13:15:40 XAUUSD SELL TP hit +1.4R",
            "12:58:22 BTCUSDT BUY score 28 published",
            "12:30:05 ETH/BTC ARB score 88 published (expires 60 s)",
            "12:30:06 executed for 6 users (own keys)",
            "12:11:09 XAUUSD BUY SL hit -1.0R",
            "11:55:00 US30 BUY expired: price moved 0.21% away",
        ]

        self.roles = ["Admin", "Member", "PC trader", "Custom"]
        self.permissions = [
            ("SIGNALS", [("View signals", [1, 1, 1, 1]), ("Publish / invalidate / pin", [1, 0, 0, 0])]),
            ("STRATEGIES", [("View strategy list", [1, 1, 1, 1]), ("Create / edit strategies", [1, 0, 0, 0]),
                            ("Upload Python plugin", [1, 0, 0, 0])]),
            ("MODELS", [("Train / manage models", [1, 0, 0, 0])]),
            ("AUTO-TRADE", [("MT5 auto-trade (PC client)", [1, 0, 1, 0]), ("Exchange auto-trade (app)", [1, 1, 1, 1])]),
            ("USERS AND MONEY", [("Manage users / ban", [1, 0, 0, 0]), ("Access codes", [1, 0, 0, 0]),
                                 ("Plans and payments", [1, 0, 0, 0]), ("View own subscription", [1, 1, 1, 1])]),
            ("SYSTEM", [("Risk limits and settings", [1, 0, 0, 0]), ("Terms and news", [1, 0, 0, 0]),
                        ("Kill switch", [1, 0, 0, 0])]),
        ]
        self.settings = {"theme": "dark", "lang": "en", "direction": "Auto", "density": "Compact",
                         "persian_digits": False, "jalali": False}

    # -- signal actions --------------------------------------------------------
    def find_signal(self, sid: str) -> Signal | None:
        return next((s for s in self.signals if s.id == sid), None)

    def _on_status(self, ts: TrackedSignal, old: Status, new: Status, reason: str) -> None:
        s = self.find_signal(ts.id)
        if not s:
            return
        s.status = new
        now = dt.datetime.now().strftime("%H:%M:%S")
        s.timeline.append((now, reason[:1].upper() + reason[1:]))
        if new in (Status.TP_HIT, Status.SL_HIT):
            r = r_multiple(ts)
            s.note = f"{r:+.1f}R" if r is not None else s.note
        elif new == Status.EXPIRED:
            s.note = reason
        self.live(f"{s.symbol} {s.side} {new.value.replace('_', ' ')}: {reason}")
        self.emit("signals")

    def invalidate(self, sid: str) -> None:
        s = self.find_signal(sid)
        if not s or not s.status.is_open:
            return
        if self.monitor.get(sid):
            self.monitor.cancel(sid)
        else:
            s.status = Status.CANCELLED
        s.note = "invalidated by admin"
        self.log("admin", f"invalidate signal {sid}")

    def toggle_pin(self, sid: str) -> None:
        s = self.find_signal(sid)
        if s:
            s.pinned = not s.pinned
            self.log("admin", f"{'pin' if s.pinned else 'unpin'} signal {sid}")
            self.emit("signals")

    def tick(self) -> None:
        """Demo price feed (PAPER mode): random walk on open signals' symbols."""
        for ts in list(self.monitor.open_signals()):
            s = self.find_signal(ts.id)
            if not s:
                continue
            step = (abs(ts.tp - ts.entry) or 1) * random.uniform(-0.08, 0.09)
            s.now = round(s.now + step * (1 if ts.is_buy else -1), 5)
            self.monitor.on_price(ts.symbol, s.now, s.now)
        self.emit("prices")

    # -- users -------------------------------------------------------------------
    def user(self, username: str) -> User | None:
        return next((u for u in self.users if u.username == username), None)

    def user_action(self, username: str, action: str, arg: str = "") -> str:
        u = self.user(username)
        if not u:
            return ""
        msg = ""
        if action == "rename" and arg:
            u.name = arg
            msg = f"rename @{username} -> {arg}"
        elif action == "reset":
            code = security.new_login_code()
            msg = f"reset password @{username}"
            self.log("admin", msg)
            self.emit("users")
            return code
        elif action == "kick":
            msg = f"kick @{username} (sessions ended)"
        elif action == "suspend":
            u.status = "ACTIVE" if u.status == "SUSPENDED" else "SUSPENDED"
            msg = f"{'suspend' if u.status == 'SUSPENDED' else 'unsuspend'} @{username}"
        elif action == "ban":
            u.status = "ACTIVE" if u.status == "BANNED" else "BANNED"
            if u.status == "BANNED":
                u.auto = "-"
            msg = f"{'ban' if u.status == 'BANNED' else 'unban'} @{username}" + (f" reason: {arg}" if arg else "")
        elif action == "revoke_keys":
            u.exchange = "-"
            msg = f"revoke exchange keys @{username}"
        elif action == "delete":
            self.users.remove(u)
            msg = f"delete account @{username} and keys"
        elif action == "message":
            msg = f"message @{username} (encrypted)"
        if msg:
            self.log("admin", msg)
            self.emit("users")
        return ""

    def set_restriction(self, username: str, key: str, value) -> None:
        u = self.user(username)
        if u:
            u.restrictions[key] = value
            self.log("admin", f"restriction @{username} {key}={value}")

    def create_pc_user(self, username: str, plan: str, ends: str, panels: list[str]) -> str:
        code = security.new_login_code()
        self.users.append(User(username, username, "PC trader", plan, "ACTIVE", "-", "MT5", True,
                               restrictions=_restr(pc_client=True, access_ends=ends)))
        self.log("admin", f"create PC access @{username} panels={','.join(panels)}")
        self.emit("users")
        return code

    # -- codes -------------------------------------------------------------------
    def generate_code(self, label: str, role: str, uses: int, expires_days: int) -> AccessCode:
        c = security.new_access_code()
        ac = AccessCode(c, label or "Untitled", 0, uses, f"{expires_days} d", "NEW", role,
                        security.code_lookup_hash(c))
        self.codes.insert(0, ac)
        self.log("admin", f"create code {c}")
        self.emit("codes")
        return ac

    def revoke_code(self, code: str) -> None:
        for c in self.codes:
            if c.code == code and c.status in ("NEW", "ACTIVE"):
                c.status = "REVOKED"
                self.log("admin", f"revoke code {code}")
                self.emit("codes")

    # -- plans / payments ------------------------------------------------------
    def save_plan(self, plan: Plan) -> None:
        self.log("admin", f"edit plan {plan.id} ({plan.name_en} {plan.price} {plan.currency})")
        self.emit("plans")

    def invoice_action(self, ref: str, action: str) -> None:
        for inv in self.invoices:
            if inv.ref == ref:
                inv.status = "PAID" if action == "paid" else "CANCELLED"
                self.log("admin", f"invoice {ref} {'marked paid (manual)' if action == 'paid' else 'cancelled'}")
                self.emit("payments")

    # -- news / legal --------------------------------------------------------------
    def publish_news(self, n: News) -> None:
        self.news.insert(0, n)
        self.log("admin", f"publish news '{n.title}'")
        self.emit("news")

    def publish_legal(self, key: str, reaccept: bool) -> None:
        for d in self.legal:
            if d.key == key:
                d.version += 1 if d.status == "PUBLISHED" else 0
                d.status = "PUBLISHED"
                self.log("admin", f"publish {d.name} v{d.version}" + (" (re-accept)" if reaccept else ""))
                self.emit("legal")

    # -- mode / safety -------------------------------------------------------------
    def set_kill(self, on: bool) -> None:
        self.kill_switch = on
        if on:
            self.mode = "HALTED"
        self.log("admin", "kill switch ON (new orders halted)" if on else "kill switch OFF")
        self.emit("mode")

    def set_mode(self, mode: str) -> None:
        # resume from HALTED always goes back to PAPER
        self.mode = "PAPER" if self.mode == "HALTED" and mode != "PAPER" else mode
        if self.mode != "HALTED":
            self.kill_switch = False
        self.log("admin", f"mode -> {self.mode}")
        self.emit("mode")

    # -- stats -------------------------------------------------------------------
    def band_stats(self) -> list[tuple[str, int, int]]:
        return [("80-100", 74, 212), ("60-79", 61, 498), ("40-59", 49, 611),
                ("20-39", 38, 402), ("1-19", 27, 187)]

    def kpis(self) -> dict:
        today = self.signals
        return {"signals": len(today),
                "avg": round(sum(s.score for s in today) / max(1, len(today))),
                "open": sum(1 for s in today if s.status.is_open)}


def band_label(score: int) -> str:
    return band_for(score).key
