"""Exchange adapters (Binance, Bybit): key permission check and market orders.

Keys must allow reading and trading and must NOT allow withdrawals; keys with withdrawals on are refused.
DEMO mode uses each exchange's testnet. Secrets are decrypted only in memory for the request.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.parse

from .net import NetError, request


class AdapterError(Exception):
    pass


class Binance:
    LIVE, TEST = "https://api.binance.com", "https://testnet.binance.vision"

    def __init__(self, key: str, secret: str, testnet: bool = False):
        self.key, self.secret, self.base = key, secret, self.TEST if testnet else self.LIVE

    def _signed(self, method: str, path: str, params: dict | None = None):
        p = dict(params or {}, timestamp=int(time.time() * 1000), recvWindow=10000)
        qs = urllib.parse.urlencode(p)
        sig = hmac.new(self.secret.encode(), qs.encode(), hashlib.sha256).hexdigest()
        return request(method, f"{self.base}{path}?{qs}&signature={sig}", headers={"X-MBX-APIKEY": self.key})

    def permissions(self) -> dict:
        if self.base == self.TEST:
            acc = self._signed("GET", "/api/v3/account")
            return {"read": True, "trade": bool(acc.get("canTrade")), "withdraw": False}
        r = self._signed("GET", "/sapi/v1/account/apiRestrictions")
        return {"read": bool(r.get("enableReading")), "trade": bool(r.get("enableSpotAndMarginTrading")),
                "withdraw": bool(r.get("enableWithdrawals")), "ip_restrict": bool(r.get("ipRestrict"))}

    def market_order(self, symbol: str, side: str, quote_amount: float) -> str:
        r = self._signed("POST", "/api/v3/order", {"symbol": symbol, "side": side.upper(), "type": "MARKET",
                                                    "quoteOrderQty": f"{quote_amount:.2f}"})
        return str(r.get("orderId"))


class Bybit:
    LIVE, TEST = "https://api.bybit.com", "https://api-testnet.bybit.com"

    def __init__(self, key: str, secret: str, testnet: bool = False):
        self.key, self.secret, self.base = key, secret, self.TEST if testnet else self.LIVE

    def _req(self, method: str, path: str, params: dict | None = None):
        ts, rw = str(int(time.time() * 1000)), "10000"
        if method == "GET":
            payload = urllib.parse.urlencode(params or {})
            url = f"{self.base}{path}" + (f"?{payload}" if payload else "")
            body = None
        else:
            payload = json.dumps(params or {})
            url, body = f"{self.base}{path}", payload
        sig = hmac.new(self.secret.encode(), (ts + self.key + rw + payload).encode(), hashlib.sha256).hexdigest()
        r = request(method, url, data=body, headers={"X-BAPI-API-KEY": self.key, "X-BAPI-TIMESTAMP": ts,
                                                       "X-BAPI-RECV-WINDOW": rw, "X-BAPI-SIGN": sig,
                                                       "Content-Type": "application/json"})
        if r.get("retCode") != 0:
            raise AdapterError(r.get("retMsg", "Bybit error"))
        return r["result"]

    def permissions(self) -> dict:
        r = self._req("GET", "/v5/user/query-api")
        p = r.get("permissions", {})
        return {"read": True, "trade": bool(p.get("Spot") or p.get("ContractTrade")),
                "withdraw": bool(p.get("Wallet") and "Withdraw" in p.get("Wallet", [])),
                "ip_restrict": bool(r.get("ips") and r["ips"] != ["*"])}

    def market_order(self, symbol: str, side: str, quote_amount: float) -> str:
        r = self._req("POST", "/v5/order/create", {"category": "spot", "symbol": symbol, "side": side.capitalize(),
                                                    "orderType": "Market", "qty": f"{quote_amount:.2f}",
                                                    "marketUnit": "quoteCoin"})
        return str(r.get("orderId"))


ADAPTERS = {"binance": Binance, "bybit": Bybit}


def adapter(name: str, key: str, secret: str, testnet: bool = False):
    cls = ADAPTERS.get(name.lower())
    if not cls:
        raise AdapterError(f"No adapter for {name} yet. Upload its API docs; adapters are added per exchange.")
    return cls(key, secret, testnet)


def check_key(name: str, key: str, secret: str, testnet: bool = False) -> dict:
    try:
        perms = adapter(name, key, secret, testnet).permissions()
    except NetError as e:
        raise AdapterError(str(e)) from e
    if perms.get("withdraw"):
        raise AdapterError("This key can withdraw funds. Create a key with withdrawals OFF.")
    if not perms.get("trade"):
        raise AdapterError("This key cannot trade. Enable trading permission.")
    return perms


class ExchangeService:
    def __init__(self, engine):
        self.eng = engine

    def place_for_connection(self, conn, alert, testnet: bool) -> tuple[bool, str | None, str | None]:
        ex = self.eng.one("SELECT name FROM exchanges WHERE id = ?", (conn["exchange_id"],))
        key, secret, _ = self.eng.connection_secrets(conn)
        prof = self.eng.one("SELECT risk_pct FROM autotrade_profiles WHERE account_id = ?", (conn["account_id"],))
        quote = float(self.eng.setting("exchange.order_usdt", "20")) * (prof["risk_pct"] if prof else 1)
        symbol = alert.symbol.replace("/", "").upper()
        try:
            ref = adapter(ex["name"], key, secret, testnet).market_order(symbol, "buy" if alert.side != "sell" else "sell", quote)
            return True, ref, None
        except (NetError, AdapterError) as e:
            return False, None, str(e)[:200]
