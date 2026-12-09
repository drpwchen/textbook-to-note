"""Tell the user, at the end of a converter run, that a newer textbook-to-note release exists.

People install this tool with `git clone` and never look at GitHub again, so they do not learn
that a fix shipped. The converter CLIs (`convert.py`, `post_convert.py`) call `register()` first
thing in `main()`; at interpreter exit `run()` decides, in code, whether to print one line:

    textbook-to-note 有新版 0.9.1（你現在是 0.9.0），對 AI 說『幫我更新轉檔工具』

How it decides:
- The installed version is the `version = "…"` line of this checkout's `pyproject.toml`
  (else the installed package metadata). No version -> nothing.
- The latest release comes from GitHub's public, unauthenticated API (`releases/latest`), at
  most once per `CHECK_INTERVAL_S` (24 h). The time of the last attempt and the last answer are
  cached in `~/.cache/textbook-to-note/update_check.json`; between checks the cached answer is
  used with no network at all.
- One GET, `TIMEOUT_S` = 3 s, header `User-Agent: textbook-to-note-update-check`. Nothing about
  the user, the machine, the books or the run is sent. No GitHub account is needed.
- No network, a timeout, rate limiting (HTTP 403/429), no release (404), a malformed answer or an
  unwritable cache -> silently nothing. A failed attempt still records its time, so an offline
  machine waits at most TIMEOUT_S once a day, not on every run.
- The line is printed only when the latest release is strictly newer than the installed version.

`T2N_UPDATE_CHECK=0` turns all of it off: `register()` does nothing, no file is read or written,
no request is made, and the output is byte-identical to a build without this module.
Test hooks: `T2N_UPDATE_URL` (API URL), `T2N_UPDATE_CACHE` (cache file path).
"""
from __future__ import annotations

import atexit
import json
import os
import re
import sys
import time
from pathlib import Path

API_URL = "https://api.github.com/repos/drpwchen/textbook-to-note/releases/latest"
CHECK_INTERVAL_S = 24 * 3600
TIMEOUT_S = 3.0
USER_AGENT = "textbook-to-note-update-check"
MESSAGE = "textbook-to-note 有新版 {latest}（你現在是 {current}），對 AI 說『幫我更新轉檔工具』"

_registered = False


def enabled() -> bool:
    return os.environ.get("T2N_UPDATE_CHECK", "1") != "0"


def cache_path() -> Path:
    p = os.environ.get("T2N_UPDATE_CACHE")
    return Path(p) if p else Path.home() / ".cache" / "textbook-to-note" / "update_check.json"


def parse_version(s) -> tuple | None:
    """'v0.9.1' / '0.9.1' -> (0, 9, 1); anything without a leading number -> None."""
    if not isinstance(s, str):
        return None
    m = re.match(r"\s*v?(\d+(?:\.\d+)*)", s)
    return tuple(int(x) for x in m.group(1).split(".")) if m else None


def installed_version() -> str | None:
    pp = Path(__file__).resolve().parent.parent / "pyproject.toml"
    try:
        m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', pp.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    except OSError:
        pass
    try:
        from importlib.metadata import version
        return version("textbook-to-note")
    except Exception:
        return None


def fetch_latest(url: str | None = None, timeout: float = TIMEOUT_S) -> str | None:
    """tag_name of the latest release, or None on any failure."""
    import urllib.request
    req = urllib.request.Request(url or os.environ.get("T2N_UPDATE_URL") or API_URL,
                                 headers={"User-Agent": USER_AGENT,
                                          "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status != 200:
                return None
            tag = json.loads(r.read(65536).decode("utf-8")).get("tag_name")
            return tag if parse_version(tag) else None
    except Exception:
        return None


def latest_version(now: float | None = None) -> str | None:
    """Cached answer if checked within CHECK_INTERVAL_S, else one fetch (recorded either way)."""
    now = time.time() if now is None else now
    path = cache_path()
    cached = {}
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        cached = {}
    checked = cached.get("checked_at")
    if isinstance(checked, (int, float)) and 0 <= now - checked < CHECK_INTERVAL_S:
        return cached.get("latest")
    tag = fetch_latest()
    latest = tag.lstrip("v") if tag else cached.get("latest")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"checked_at": now, "latest": latest}), encoding="utf-8")
    except Exception:
        pass
    return latest


def notice(current: str | None = None, latest: str | None = None) -> str | None:
    """The one line to print, or None."""
    current = current or installed_version()
    cv, lv = parse_version(current), parse_version(latest)
    if cv is None or lv is None or lv <= cv:
        return None
    return MESSAGE.format(latest=latest, current=current)


def run() -> None:
    """Never raises; prints at most one line to stdout."""
    try:
        if not enabled():
            return
        current = installed_version()
        if parse_version(current) is None:
            return
        line = notice(current, latest_version())
        if line:
            try:
                sys.stdout.flush()
                print(line, flush=True)
            except Exception:
                pass
    except Exception:
        pass


def register() -> None:
    """Call first thing in a CLI's main(): run() at interpreter exit, once. No-op when disabled."""
    global _registered
    if _registered or not enabled():
        return
    _registered = True
    atexit.register(run)
