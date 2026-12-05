"""Live signal algorithm (brief Figure C / pseudocode), as a pure, testable core.

The FastAPI hub (next phase) will call `Gateway.handle_webhook` for every POST /webhook.
Low scores never block publishing; they only block auto-execution.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass, field
from typing import Callable, Protocol

from .scoring import ScoreBreakdown, band_for, final_score, should_execute
from .status import EntryType, ExpiryRule, PriceMonitor, TrackedSignal

REQUIRED = ("strategy", "symbol", "side", "price", "sl", "tp")


@dataclass
class Alert:
    id: str
    strategy: str
    symbol: str
    side: str
    price: float
    sl: float
    tp: float
    features: dict = field(default_factory=dict)
    legs: list = field(default_factory=list)


def parse_alert(payload: dict) -> Alert:
    missing = [k for k in REQUIRED if payload.get(k) in (None, "")]
    if missing:
        raise ValueError(f"missing fields: {', '.join(missing)}")
    side = str(payload["side"]).lower()
    if side not in ("buy", "sell", "arb"):
        raise ValueError("side must be buy / sell")
    price, sl, tp = float(payload["price"]), float(payload["sl"]), float(payload["tp"])
    if side == "buy" and not (sl < price < tp):
        raise ValueError("buy needs sl < price < tp")
    if side == "sell" and not (tp < price < sl):
        raise ValueError("sell needs tp < price < sl")
    sid = str(payload.get("id") or hashlib.sha256(
        json.dumps({k: payload[k] for k in REQUIRED} | {"t": payload.get("time", "")}, sort_keys=True).encode()
    ).hexdigest()[:16])
    return Alert(sid, str(payload["strategy"]), str(payload["symbol"]).upper(), side, price, sl, tp,
                 dict(payload.get("features") or {}), list(payload.get("legs") or []))


def valid_signature(secret: str, body: bytes, provided: str | None, shared_secret_field: str | None) -> bool:
    """HMAC-SHA256 header, or the shared secret inside the JSON body."""
    if provided:
        mac = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(mac, provided)
    return shared_secret_field is not None and hmac.compare_digest(secret, shared_secret_field)


class Scorer(Protocol):
    def predict_score(self, feats: dict) -> int: ...


@dataclass
class StrategyDef:
    key: str
    active: bool = True
    market: str = "Forex"
    entry_type: EntryType = EntryType.LIMIT
    rule: ExpiryRule = field(default_factory=ExpiryRule)
    min_score: int = 55
    auto_execute: bool = True
    baseline: int = 50


@dataclass
class Result:
    code: int
    signal_id: str | None = None
    score: ScoreBreakdown | None = None
    executed: bool = False
    reason: str = ""


class Gateway:
    def __init__(self, secret: str, catalog: dict[str, StrategyDef], monitor: PriceMonitor,
                 publish: Callable[[Alert, ScoreBreakdown], None],
                 execute: Callable[[Alert, ScoreBreakdown], None] | None = None,
                 models: dict[str, Scorer] | None = None,
                 risk_flags: Callable[[Alert], dict[str, int]] | None = None,
                 limits_ok: Callable[[], bool] = lambda: True,
                 audit: Callable[[str], None] = lambda _m: None):
        self.secret, self.catalog, self.monitor = secret, catalog, monitor
        self.publish, self.execute = publish, execute
        self.models = models or {}
        self.risk_flags = risk_flags or (lambda _a: {})
        self.limits_ok, self.audit = limits_ok, audit
        self.seen: set[str] = set()
        self.kill_switch = False

    def handle_webhook(self, body: bytes, signature: str | None = None,
                       live_price: float | None = None) -> Result:
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            self.audit("webhook 400 invalid json")
            return Result(400, reason="invalid json")
        if not valid_signature(self.secret, body, signature, payload.get("secret")):
            self.audit("webhook 401 bad secret")
            return Result(401, reason="unauthorized")
        try:
            alert = parse_alert(payload)
        except (ValueError, TypeError) as e:
            self.audit(f"webhook 400 {e}")
            return Result(400, reason=str(e))
        if alert.id in self.seen:
            return Result(200, alert.id, reason="duplicate (already handled)")
        strat = self.catalog.get(alert.strategy)
        if not strat or not strat.active:
            self.audit(f"webhook 400 unknown strategy {alert.strategy}")
            return Result(400, reason="unknown or disabled strategy")
        self.seen.add(alert.id)

        model = self.models.get(alert.strategy)
        prob = None
        if model is not None:
            try:
                prob = model.predict_score(alert.features) / 100.0
            except Exception as e:  # model failure -> labelled baseline, no auto-execute
                self.audit(f"model error {e}; baseline used")
                model = None
        bd = final_score(prob, self.risk_flags(alert), baseline=strat.baseline)

        self.publish(alert, bd)  # ALWAYS, whatever the score
        self.monitor.register(TrackedSignal(alert.id, alert.symbol, "buy" if alert.side != "sell" else "sell",
                                            alert.price, alert.sl, alert.tp, strat.entry_type, strat.rule,
                                            is_arbitrage=alert.side == "arb"),
                              live_price=live_price)
        self.audit(f"publish {alert.symbol} {alert.side} score {bd.final} {band_for(bd.final).key}")

        if bd.baseline and self.models.get(alert.strategy) is not None:
            return Result(200, alert.id, bd, False, "model failed: not executed")
        if self.kill_switch:
            return Result(200, alert.id, bd, False, "kill switch on")
        ok, reason = should_execute(bd.final, strat.min_score, strat.auto_execute, self.limits_ok())
        if ok and self.execute:
            self.execute(alert, bd)
        return Result(200, alert.id, bd, ok, reason)
