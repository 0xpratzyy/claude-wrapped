#!/usr/bin/env python3
"""Save every card of a built Claude Wrapped page as a PNG, ready to share.

    python3 cards.py claude-wrapped-2026.html --out ~/Downloads/claude-wrapped-2026

How it works, all on this machine:
1. It serves the page from a one-off server on 127.0.0.1, with a random token.
2. It opens the page in its ?export=cards mode: in a hidden (headless) Chrome, Edge or Chromium
   if one is installed and works, otherwise in a normal tab of the default browser.
3. The page draws each card's last frame and posts the PNG back to that same local server,
   which writes it to --out. Nothing goes anywhere else, and nothing is installed.

Set CW_BROWSER to a browser's executable path to choose the headless browser yourself.
"""
import argparse
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

MAC_APPS = ["Google Chrome", "Chromium", "Microsoft Edge"]
LINUX_BINS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
              "microsoft-edge", "microsoft-edge-stable"]
WIN_PATHS = [r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe",
             r"Chromium\Application\chrome.exe"]
MAX_PNG = 25 * 1024 * 1024


def browsers():
    own = os.environ.get("CW_BROWSER")
    if own:
        return [own] if Path(own).exists() else []
    found = []
    if sys.platform == "darwin":
        for root in ("/Applications", str(Path.home() / "Applications")):
            for app in MAC_APPS:
                exe = Path(root) / (app + ".app") / "Contents" / "MacOS" / app
                if exe.exists():
                    found.append(str(exe))
    elif sys.platform.startswith("win"):
        for base in filter(None, [os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")]):
            for rel in WIN_PATHS:
                if (Path(base) / rel).exists():
                    found.append(str(Path(base) / rel))
    else:
        found = [shutil.which(n) for n in LINUX_BINS if shutil.which(n)]
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("html", help="the built claude-wrapped-<YEAR>.html")
    ap.add_argument("--out", help="folder for the PNGs (default: ~/Downloads/<page name>)")
    ap.add_argument("--no-headless", action="store_true", help="skip the hidden browser and open a normal tab")
    a = ap.parse_args()

    page = Path(a.html).expanduser().resolve()
    if not page.exists():
        sys.exit("No such page: %s" % page)
    out = Path(a.out).expanduser() if a.out else Path.home() / "Downloads" / page.stem
    html = page.read_bytes()
    token = secrets.token_hex(16)
    saved, done = [], threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _ok(self, body=b"ok", ctype="text/plain"):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/", "/index.html") and parse_qs(u.query).get("t") == [token]:
                return self._ok(html, "text/html; charset=utf-8")
            self.send_error(404)

        def do_POST(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if q.get("t") != [token]:
                return self.send_error(403)
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_PNG:
                return self.send_error(413)
            body = self.rfile.read(n)
            if u.path == "/card":
                name = re.sub(r"[^A-Za-z0-9._-]", "", (q.get("name") or ["card.png"])[0])
                if not name.endswith(".png") or not body.startswith(b"\x89PNG"):
                    return self.send_error(400)
                out.mkdir(parents=True, exist_ok=True)
                (out / name).write_bytes(body)
                saved.append(out / name)
                return self._ok()
            if u.path == "/done":
                self._ok()
                return done.set()
            self.send_error(404)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/?export=cards&autoplay=0&t=%s" % (srv.server_address[1], token)

    def wait(seconds, proc=None):
        start = time.time()
        while time.time() - start < seconds:
            if done.wait(0.5):
                return True
            # a headless browser that exits, or draws nothing in 25s, is skipped for the next one
            if proc is not None and not saved and (proc.poll() is not None or time.time() - start > 25):
                return False
        return done.is_set()

    ok = False
    if not a.no_headless:
        for exe in browsers():
            profile = tempfile.mkdtemp(prefix="cw-cards-")
            cmd = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
                   "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                   "--use-mock-keychain", "--password-store=basic", "--user-data-dir=" + profile,
                   "--window-size=480,900", "--force-device-scale-factor=1", url]
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                shutil.rmtree(profile, ignore_errors=True)
                continue
            ok = wait(180, proc)
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
            shutil.rmtree(profile, ignore_errors=True)
            if ok:
                break
    if not ok:
        saved.clear()
        print("Opening a browser tab to draw your cards. Close it once it says they're saved.", flush=True)
        if not webbrowser.open(url):
            srv.shutdown()
            sys.exit("Couldn't open a browser. Each card's download button in the story saves it as an image instead.")
        ok = wait(240)
    srv.shutdown()

    if not ok or not saved:
        sys.exit("No cards were saved. Each card's download button in the story saves it as an image instead.")
    for f in sorted(set(saved)):
        print(f)
    print("Saved %d cards to %s" % (len(set(saved)), out))


if __name__ == "__main__":
    main()
