"""In-app updates from GitHub Releases.

Release format (made by .github/workflows/release.yml on every tag vX.Y.Z):
  PSB-Gateway-Windows-X.Y.Z.zip   the built Windows program (PyInstaller folder)
  PSB-Gateway-Android-X.Y.Z.apk   the Android app (Phase 2), same release
  SHA256SUMS.txt                  checksums; downloads are verified before install
The repository is private, so a GitHub token with read access is needed (Settings > Updates).
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import zipfile
from pathlib import Path

from .net import NetError, get, request

API = "https://api.github.com/repos/{repo}/releases/latest"


def parse_version(v: str) -> tuple[int, ...]:
    v = v.strip().lstrip("vV")
    out = []
    for part in v.split("."):
        num = "".join(ch for ch in part if ch.isdigit())
        out.append(int(num) if num else 0)
    return tuple(out + [0] * (3 - len(out)))


class Updater:
    def __init__(self, engine, current: str):
        self.eng, self.current = engine, current
        self.latest: dict | None = None

    def _headers(self) -> dict:
        h = {"Accept": "application/vnd.github+json"}
        tok = self.eng.secret("update.token")
        if tok:
            h["Authorization"] = f"Bearer {tok}"
        return h

    def check(self) -> dict:
        """Returns {'available': bool, 'version', 'notes', 'asset'}.

        If the admin set an update manifest URL (Settings > Updates), it is used instead of GitHub.
        Manifest JSON: {"version","url","sha256","notes","name"}.
        """
        man_url = (self.eng.setting("update.url") or "").strip()
        if man_url:
            man = get(man_url, timeout=15)
            ver = str(man.get("version", "0"))
            self.latest = {"available": parse_version(ver) > parse_version(self.current),
                           "version": ver.lstrip("v"), "notes": man.get("notes", ""),
                           "asset": {"name": man.get("name", "PSB-Gateway-Windows-%s.zip" % ver.lstrip("v")),
                                     "url": man["url"]},
                           "sums": None, "manifest_sha": man.get("sha256"), "zipball": man["url"]}
            self.eng.set_setting("update.last_check", f"{ver} available" if self.latest["available"] else "up to date", log=False)
            return self.latest
        repo = self.eng.setting("update.repo")
        try:
            rel = get(API.format(repo=repo), headers=self._headers(), timeout=10)
        except NetError as e:
            if "404" in str(e):
                raise NetError("No release found (or the repo is private and the token is missing/invalid)") from e
            raise
        ver = rel.get("tag_name", "0")
        assets = {a["name"]: a for a in rel.get("assets", [])}
        win = next((a for n, a in assets.items() if n.startswith("PSB-Gateway-Windows") and n.endswith(".zip")), None)
        sums = assets.get("SHA256SUMS.txt")
        self.latest = {"available": parse_version(ver) > parse_version(self.current), "version": ver.lstrip("v"),
                       "notes": rel.get("body") or "", "asset": win, "sums": sums, "zipball": rel.get("zipball_url")}
        self.eng.set_setting("update.last_check", f"{ver} available" if self.latest["available"] else "up to date", log=False)
        return self.latest

    def _download(self, asset_url: str, dest: Path) -> Path:
        h = dict(self._headers(), Accept="application/octet-stream")
        dest.write_bytes(request("GET", asset_url, headers=h, timeout=300, raw=True))
        return dest

    def download(self) -> Path:
        if not self.latest:
            self.check()
        info = self.latest
        folder = self.eng.dir / "updates"
        folder.mkdir(parents=True, exist_ok=True)
        if info.get("manifest_sha"):
            path = folder / info["asset"]["name"]
            path.write_bytes(request("GET", info["asset"]["url"], timeout=300, raw=True))
            got = hashlib.sha256(path.read_bytes()).hexdigest()
            if got.lower() != str(info["manifest_sha"]).lower():
                path.unlink()
                raise NetError("Checksum mismatch: the download was discarded")
            return path
        if getattr(sys, "frozen", False):
            if not info["asset"]:
                raise NetError("The release has no Windows package")
            path = self._download(info["asset"]["url"], folder / info["asset"]["name"])
            if info["sums"]:
                sums = request("GET", info["sums"]["url"], headers=dict(self._headers(), Accept="application/octet-stream"),
                               raw=True).decode()
                want = next((l.split()[0] for l in sums.splitlines() if l.strip().endswith(info["asset"]["name"])), None)
                got = hashlib.sha256(path.read_bytes()).hexdigest()
                if want and want.lower() != got:
                    path.unlink()
                    raise NetError("Checksum mismatch: the download was discarded")
            return path
        # running from source: download the source zip of the release
        return self._download(info["zipball"], folder / f"source-{info['version']}.zip")

    def install(self, package: Path) -> None:
        """Replaces the program after it exits, then restarts it."""
        app_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2]
        stage = self.eng.dir / "updates" / "stage"
        if stage.exists():
            import shutil
            shutil.rmtree(stage)
        with zipfile.ZipFile(package) as z:
            z.extractall(stage)
        inner = [p for p in stage.iterdir()]
        src = inner[0] if len(inner) == 1 and inner[0].is_dir() else stage
        pid = os.getpid()
        if sys.platform == "win32":
            restart = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" -m app'
            bat = self.eng.dir / "updates" / "apply_update.bat"
            bat.write_text(
                "@echo off\r\n"
                f":wait\r\ntasklist /FI \"PID eq {pid}\" | find \"{pid}\" >nul && (timeout /t 1 >nul & goto wait)\r\n"
                f'robocopy "{src}" "{app_dir}" /E /NFL /NDL /NJH /NJS /XD .git data >nul\r\n'
                f'cd /d "{app_dir}"\r\nstart "" {restart}\r\n', encoding="utf-8")
            subprocess.Popen(["cmd", "/c", str(bat)], creationflags=0x08000000)  # CREATE_NO_WINDOW
        else:
            sh = self.eng.dir / "updates" / "apply_update.sh"
            sh.write_text(f"#!/bin/sh\nwhile kill -0 {pid} 2>/dev/null; do sleep 1; done\n"
                          f'cp -R "{src}/." "{app_dir}/"\ncd "{app_dir}" && "{sys.executable}" -m app &\n')
            os.chmod(sh, 0o755)
            subprocess.Popen(["/bin/sh", str(sh)], start_new_session=True)
        self.eng.audit("update installed", self.latest["version"] if self.latest else "")
