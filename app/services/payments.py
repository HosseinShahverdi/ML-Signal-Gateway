"""Chain watcher for USDT invoices (unique-amount matching on the admin's receiving address).

TRC20: TronGrid public API (no key needed for low volume).
BEP20: BscScan API (free key, Settings > Payments).
An invoice is PAID when a transfer of exactly its amount arrives after it was created and has enough
confirmations. Less than the amount -> UNDERPAID (manual review). Late payments -> REVIEW.
"""
from __future__ import annotations

import datetime as dt
import threading

from .net import NetError, get

USDT_TRC20 = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"
USDT_BEP20 = "0x55d398326f99059fF775485246999027B3197955"


def _ts(s: str) -> float:
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()


class PaymentWatcher:
    def __init__(self, engine):
        self.eng = engine
        self._stop = threading.Event()
        self.last_result = "not checked yet"

    def fetch_transfers(self, network: str, address: str) -> list[dict]:
        """[{tx, amount, time, confirmations}] incoming USDT transfers."""
        if network.upper() == "TRC20":
            url = (f"https://api.trongrid.io/v1/accounts/{address}/transactions/trc20?only_to=true&limit=100"
                   f"&contract_address={USDT_TRC20}&only_confirmed=true")
            data = get(url, timeout=10)
            return [{"tx": d["transaction_id"], "amount": int(d["value"]) / 10 ** int(d["token_info"]["decimals"]),
                     "time": d["block_timestamp"] / 1000, "confirmations": 99} for d in data.get("data", [])]
        if network.upper() == "BEP20":
            key = self.eng.secret("bscscan.key")
            if not key:
                raise NetError("BscScan API key missing (Settings > Payments)")
            url = (f"https://api.bscscan.com/api?module=account&action=tokentx&contractaddress={USDT_BEP20}"
                   f"&address={address}&sort=desc&apikey={key}")
            data = get(url, timeout=10)
            return [{"tx": d["hash"], "amount": int(d["value"]) / 10 ** int(d["tokenDecimal"]), "time": int(d["timeStamp"]),
                     "confirmations": int(d["confirmations"])} for d in data.get("result", []) if isinstance(d, dict)
                    and d.get("to", "").lower() == address.lower()]
        return []

    def check(self, transfers_by_net: dict[str, list[dict]] | None = None) -> str:
        """Matches open invoices. `transfers_by_net` lets tests (and the worker thread) pass fetched data."""
        e = self.eng
        e.expire_invoices()
        inv = e.q("SELECT i.*, pm.network, pm.min_confirmations, pm.address FROM invoices i JOIN payment_methods pm "
                  "ON pm.id = i.method_id WHERE i.status IN ('awaiting','confirming','expired')")
        if not inv:
            self.last_result = "no open invoices"
            return self.last_result
        used = {r["tx_hash"] for r in e.q("SELECT tx_hash FROM invoices WHERE tx_hash IS NOT NULL")}
        paid = 0
        for i in inv:
            for t in (transfers_by_net or {}).get(i["network"].upper(), []):
                if t["tx"] in used or t["time"] < _ts(i["created_at"]) - 60:
                    continue
                diff = t["amount"] - i["amount"]
                if abs(diff) < 0.00005:
                    if t["confirmations"] < i["min_confirmations"]:
                        e.x("UPDATE invoices SET status = 'confirming', tx_hash = ?, confirmations = ? WHERE id = ?",
                            (t["tx"], t["confirmations"], i["id"]))
                    else:
                        late = i["status"] == "expired"
                        e.x("UPDATE invoices SET tx_hash = ?, confirmations = ? WHERE id = ?", (t["tx"], t["confirmations"], i["id"]))
                        e.x("UPDATE invoices SET status = ? WHERE id = ?", ("review" if late else "paid", i["id"]))
                        paid += not late
                    used.add(t["tx"])
                    break
                if -1 < diff < 0 and i["status"] == "awaiting":
                    e.x("UPDATE invoices SET status = 'underpaid', tx_hash = ? WHERE id = ?", (t["tx"], i["id"]))
                    used.add(t["tx"])
                    break
        self.last_result = f"checked {len(inv)} open invoices, {paid} paid"
        if paid:
            e.audit("payments confirmed", "", str(paid))
        e.emit("payments")
        return self.last_result

    def fetch_all(self) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = {}
        errors = []
        for m in self.eng.payment_methods():
            if m["enabled"] and m["address"] and m["network"].upper() in ("TRC20", "BEP20"):
                try:
                    out[m["network"].upper()] = self.fetch_transfers(m["network"], m["address"])
                except NetError as ex:
                    errors.append(f"{m['network']}: {ex}")
        if errors:
            self.last_result = "; ".join(errors)
        return out
