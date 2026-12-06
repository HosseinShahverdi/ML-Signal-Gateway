"""Telegram: signal channel/chat posts and the payment bot (long polling, no public URL needed).

Signal bot: token + chat id (a channel like @mychannel or a numeric id such as -100123...).
Payment bot commands: /start /help /plans /link CODE /status /pay PLAN [trc20|bep20] /renew
"""
from __future__ import annotations

import threading

from ..core.scoring import band_for
from .net import NetError, get, post

API = "https://api.telegram.org/bot{token}/{method}"


def call(token: str, method: str, payload: dict | None = None, timeout: float = 10) -> dict:
    if not token:
        raise NetError("Bot token is empty")
    r = post(API.format(token=token, method=method), payload or {}, timeout=timeout)
    if not isinstance(r, dict) or not r.get("ok"):
        raise NetError(str(r.get("description") if isinstance(r, dict) else r))
    return r["result"]


class Telegram:
    def __init__(self, engine):
        self.eng = engine
        self._poll_stop = threading.Event()
        self._poll_thread: threading.Thread | None = None

    # -------------------------------------------------------------- signals
    def test(self, token: str | None = None, chat_id: str | None = None) -> str:
        token = token or self.eng.secret("telegram.token")
        me = call(token, "getMe")
        msg = f"Bot @{me['username']} OK."
        chat = chat_id if chat_id is not None else self.eng.setting("telegram.chat_id")
        if chat:
            call(token, "sendMessage", {"chat_id": chat, "text": "PSB ML Signal Gateway: test message OK"})
            msg += f" Test message sent to {chat}."
        return msg

    def format_signal(self, sid: str) -> str:
        s = self.eng.signal(sid)
        tpl = self.eng.setting("telegram.template")
        try:
            text = tpl.format(symbol=s["symbol"], side=s["side"].upper(), score=s["score"],
                              band=band_for(s["score"]).key.replace("_", " ").upper(), type=s["style"] or "",
                              tf=s["timeframe"] or "-", strategy=s["strategy"], entry=s["entry"], sl=s["sl"], tp=s["tp"],
                              expiry_pct=s["expiry_max_pct"])
        except (KeyError, IndexError, ValueError) as e:
            text = f"{s['symbol']} {s['side'].upper()} {s['score']}/100 (template error: {e})"
        if s["score"] < 40:
            text = ("⚠️ " if s["score"] >= 20 else "⛔ ") + text
        return text

    def send_signal(self, sid: str) -> None:
        text = self.format_signal(sid)
        self._async(lambda: self._send_and_log(sid, text))

    def send_text(self, text: str) -> None:
        self._async(lambda: self._send(text))

    def _send(self, text: str) -> None:
        call(self.eng.secret("telegram.token"), "sendMessage",
             {"chat_id": self.eng.setting("telegram.chat_id"), "text": text})

    def _send_and_log(self, sid: str, text: str) -> None:
        status = "sent"
        try:
            self._send(text)
        except NetError as e:
            status = "failed"
            self.eng.live(f"Telegram failed: {e}")
        # write back on the GUI thread through the dispatcher when available
        disp = self.eng.services.get("dispatch")
        job = lambda: (self.eng.x("INSERT INTO signal_deliveries (signal_id, channel, status) VALUES (?, 'telegram', ?)",
                                  (sid, status)), {"code": 200})[1]
        disp(job) if disp else job()

    @staticmethod
    def _async(fn) -> None:
        threading.Thread(target=lambda: _safe(fn), daemon=True).start()

    # -------------------------------------------------------------- payment bot
    def start_paybot(self) -> None:
        if self._poll_thread and self._poll_thread.is_alive():
            return
        self._poll_stop.clear()
        self._poll_thread = threading.Thread(target=self._poll, name="paybot", daemon=True)
        self._poll_thread.start()

    def stop_paybot(self) -> None:
        self._poll_stop.set()

    def _poll(self) -> None:
        offset = 0
        while not self._poll_stop.is_set():
            token = self.eng.secret("telegram.paybot_token")
            if not token or not self.eng.flag("telegram.paybot_enabled"):
                self._poll_stop.wait(5)
                continue
            try:
                ups = get(API.format(token=token, method="getUpdates") + f"?timeout=25&offset={offset}", timeout=35)
            except NetError:
                self._poll_stop.wait(5)
                continue
            for u in ups.get("result", []) if isinstance(ups, dict) else []:
                offset = u["update_id"] + 1
                m = u.get("message") or {}
                text, chat = (m.get("text") or "").strip(), (m.get("chat") or {}).get("id")
                if text and chat:
                    disp = self.eng.services.get("dispatch")
                    job = lambda t=text, c=chat: {"code": 200, "reply": self.handle_command(c, t)}
                    reply = (disp(job) if disp else job()).get("reply")
                    if reply:
                        _safe(lambda: call(token, "sendMessage", {"chat_id": chat, "text": reply}))

    def handle_command(self, chat_id: int, text: str) -> str:
        """Pure command handler (GUI thread). Invoice info only; chats are not end-to-end encrypted."""
        e = self.eng
        parts = text.split()
        cmd = parts[0].split("@")[0].lower()
        link = None
        for r in e.q("SELECT * FROM telegram_links"):
            if e.dec(r["chat_id_enc"], "telegram_links.chat_id_enc") == str(chat_id):
                link = r
        if cmd in ("/start", "/help"):
            return ("PSB payments bot\n/plans - plans and prices\n/link CODE - link your account (code from the admin)\n"
                    "/status - your subscription\n/pay PLAN trc20|bep20 - new invoice\n/renew - renew current plan")
        if cmd == "/plans":
            return "\n".join(f"{p['id']}. {p['name_en']} - {p['price']:g} {p['currency']} / {p['period_days']} days"
                             f"{'' if p['state'] == 'available' else ' (' + p['state'].replace('_', ' ') + ')'}"
                             for p in e.plans()) or "No plans"
        if cmd == "/link":
            if len(parts) < 2:
                return "Send /link followed by the code from the admin."
            from ..core import security
            h = security.code_lookup_hash(parts[1])
            r = e.one("SELECT * FROM login_codes WHERE code_hash = ? AND purpose = 'new_device' AND used_at IS NULL "
                      "AND expires_at > strftime('%Y-%m-%dT%H:%M:%SZ','now')", (h,))
            if not r:
                return "Code not valid or expired."
            e.x("UPDATE login_codes SET used_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id = ?", (r["id"],))
            e.x("INSERT OR REPLACE INTO telegram_links (account_id, chat_id_enc) VALUES (?, ?)",
                (r["account_id"], e.enc(str(chat_id), "telegram_links.chat_id_enc")))
            e.audit("telegram linked", e._uname(r["account_id"]))
            return f"Linked to {e._uname(r['account_id'])}."
        if not link:
            return "Your Telegram is not linked yet. Ask the admin for a link code, then send /link CODE."
        aid = link["account_id"]
        if cmd == "/status":
            s = e.subscription(aid)
            return f"Plan {s['plan']} until {s['ends_at'][:10]}" if s else "No active subscription."
        if cmd in ("/pay", "/renew"):
            if cmd == "/renew":
                s = e.subscription(aid)
                if not s:
                    return "No plan to renew. Use /pay PLAN."
                plan_id, net = s["plan_id"], (parts[1] if len(parts) > 1 else "trc20")
            else:
                if len(parts) < 2:
                    return "Usage: /pay PLAN trc20|bep20  (see /plans)"
                p = e.one("SELECT id FROM plans WHERE id = ? OR lower(name_en) = lower(?)", (parts[1], parts[1]))
                if not p:
                    return "Unknown plan. See /plans"
                plan_id, net = p["id"], (parts[2] if len(parts) > 2 else "trc20")
            m = e.one("SELECT id FROM payment_methods WHERE upper(network) = upper(?)", (net,))
            if not m:
                return "Network must be trc20 or bep20."
            try:
                inv = e.create_invoice(aid, plan_id, m["id"], client="telegram")
            except ValueError as ex:
                return str(ex)
            return (f"Invoice {inv['ref']}\nSend exactly {inv['amount']:.4f} USDT on {net.upper()} to:\n{inv['pay_address']}\n"
                    f"Valid until {inv['expires_at'][11:16]} UTC. Your plan starts after confirmations.")
        return "Unknown command. /help"


def _safe(fn) -> None:
    try:
        fn()
    except Exception:
        pass
