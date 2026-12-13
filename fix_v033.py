import re, io, os
def rd(p): return io.open(p, encoding="utf-8").read()
def wr(p, t): io.open(p, "w", encoding="utf-8", newline="\n").write(t)
def rep(p, old, new, required=True):
    t = rd(p)
    if old in t:
        wr(p, t.replace(old, new, 1)); print("patched", p); return True
    if required: raise SystemExit("anchor not found in %s" % p)
    print("skip (already applied)", p); return False

# 1) shell: remove function-local QLabel imports (root cause of UnboundLocalError)
p = "app/ui/shell.py"; t = rd(p)
t2 = re.sub(r"\n[ ]+from PySide6\.QtWidgets import QLabel\n", "\n", t)
if t2 != t: wr(p, t2); print("removed local QLabel imports")
# 2) shell: tolerant mode lookup
rep(p, '        m = self.eng.mode\n        color = {"PAPER": W.pal().muted, "DEMO": T.INFO, "LIVE": T.SUCCESS, "HALTED": T.DANGER}[m]',
       '        m = str(self.eng.mode).upper()\n        color = {"PAPER": W.pal().muted, "DEMO": T.INFO, "LIVE": T.SUCCESS, "HALTED": T.DANGER}.get(m, W.pal().muted)')
rep(p, '        nxt = {"PAPER": "DEMO", "DEMO": "LIVE", "LIVE": "PAPER", "HALTED": "PAPER"}[self.eng.mode]',
       '        nxt = {"PAPER": "DEMO", "DEMO": "LIVE", "LIVE": "PAPER", "HALTED": "PAPER"}.get(str(self.eng.mode).upper(), "DEMO")')
# 3) shell: guards using MODULE-level QLabel (only if not already guarded)
t = rd(p)
if "try:\n            self.go(self.current)" not in t:
    rep(p, "        self.eng.subscribe(self._on_change)\n        self.go(self.current)",
           "        self.eng.subscribe(self._on_change)\n        try:\n            self.go(self.current)\n        except Exception as e:\n            import logging\n            logging.getLogger(\"psb\").exception(\"initial screen failed\")\n            lab = QLabel(tr(\"Startup error: {e}\", e=e))\n            lab.setWordWrap(True)\n            self.stack.addWidget(lab)\n            self.stack.setCurrentWidget(lab)")
t = rd(p)
if "            try:\n                w = build_screen(key, self.eng, self)" not in t:
    rep(p, "        if key not in self._screens:\n            w = build_screen(key, self.eng, self)\n            self._screens[key] = w\n            self.stack.addWidget(w)\n        elif ctx:\n            self._screens[key].refresh(\"context\")",
           "        if key not in self._screens:\n            try:\n                w = build_screen(key, self.eng, self)\n            except Exception as e:\n                import logging\n                logging.getLogger(\"psb\").exception(\"screen build failed: %s\", key)\n                w = QLabel(tr(\"This panel could not be loaded: {e}\", e=e))\n                w.setWordWrap(True)\n            self._screens[key] = w\n            self.stack.addWidget(w)\n        elif ctx:\n            try:\n                self._screens[key].refresh(\"context\")\n            except Exception:\n                import logging\n                logging.getLogger(\"psb\").exception(\"screen refresh failed: %s\", key)")
# 4) remote_engine: uppercase mode
rep("app/core/remote_engine.py", '    def mode(self): return self.setting("mode", "paper")',
    '    def mode(self): return str(self.setting("mode", "paper")).upper()')
# 5) connection: ignore bundled placeholder so first-run dialog appears
rep("app/core/connection.py", 'def api_url() -> str:\n    return (os.environ.get("PSB_API_URL") or load().get("api_url") or "").strip()',
    'def api_url() -> str:\n    u = (os.environ.get("PSB_API_URL") or load().get("api_url") or "").strip()\n    if not u or "YOUR-DOMAIN" in u or "YOUR-HOST" in u or "your-host" in u:\n        return ""\n    return u')
# 6) remote: CentralClient adapter (online client data from central API, not LocalClient)
p = "app/services/remote.py"; t = rd(p)
if "class CentralClient" not in t:
    wr(p, t + '''

class CentralClient:
    """RemoteClient-compatible adapter over the central PHP API (always-online mode)."""
    def __init__(self, eng): self.eng = eng
    def me(self):
        s = self.eng.session
        return {"account": {"username": s.username, "role": s.role},
                "permissions": sorted(s.permissions), "mode": self.eng.mode,
                "autotrade": {}, "restrictions": {}, "plan": None,
                "strategies": [{"id": x.get("id"), "name": x.get("name"),
                                "market": x.get("market"), "allowed": True}
                               for x in self.eng.strategies()]}
    def signals(self): return self.eng.signals()
    def orders(self): return self.eng.orders()
    def save_autotrade(self, data): self.eng.set_setting("client.autotrade", json.dumps(data), log=False)
    def report_order(self, data): return None
    def change_password(self, new, old=None): self.eng.change_password(new, old)
    def logout(self): self.eng.logout()
'''); print("added CentralClient")
# 7) main: wire svc.client for non-admin before building the window
rep("app/main.py", "            svc = Services(eng, admin=False)\n            svc.start()\n            win = MainWindow(eng, svc)",
    "            svc = Services(eng, admin=False)\n            svc.start()\n            if eng.session and not eng.session.is_admin:\n                from .services.remote import ClientData, CentralClient\n                svc.client = ClientData(eng, CentralClient(eng), svc.mt5)\n                svc.client.start()\n            win = MainWindow(eng, svc)")
print("FIX COMPLETE")