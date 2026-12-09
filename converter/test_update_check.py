"""test_update_check.py — the end-of-run "newer release" line (openspec change update-check,
T2N_UPDATE_CHECK, default on).

A local HTTP server stands in for GitHub's releases/latest; the CLI is run as a subprocess
(`python converter/convert.py`, which prints its help), so the line checked here is printed by
the program itself — no model involved.

  python converter/test_update_check.py   → exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from shared import update_check as uc  # noqa: E402

results = []
CURRENT = uc.installed_version()
HITS = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


class Fake(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((self.path, dict(self.headers)))
        if self.path == "/newer":
            body, code = json.dumps({"tag_name": "v99.0.0"}), 200
        elif self.path == "/same":
            body, code = json.dumps({"tag_name": f"v{CURRENT}"}), 200
        elif self.path == "/ratelimit":
            body, code = json.dumps({"message": "API rate limit exceeded"}), 403
        elif self.path == "/ratelimit429":
            body, code = json.dumps({"message": "Too many requests"}), 429
        elif self.path == "/raw-newer":
            body, code = '[project]\nname = "textbook-to-note"\nversion = "99.0.0"\n', 200
        elif self.path == "/raw-same":
            body, code = f'[project]\nversion = "{CURRENT}"\n', 200
        else:
            body, code = "not json", 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_port}"
tmp = Path(tempfile.mkdtemp(prefix="t2n_upd_"))


def cli(env_extra: dict, cache: Path | None = None) -> tuple[bytes, float]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("T2N_UPDATE")}
    env["PYTHONIOENCODING"] = "utf-8"
    # never reach the real raw.githubusercontent.com: a dead fallback unless a case sets one
    env["T2N_UPDATE_RAW_URL"] = "http://127.0.0.1:9/pyproject.toml"
    if cache is not None:
        env["T2N_UPDATE_CACHE"] = str(cache)
    env.update(env_extra)
    t0 = time.time()
    out = subprocess.run([sys.executable, "-B", str(HERE / "convert.py")], env=env,
                         capture_output=True, timeout=60).stdout
    return out, time.time() - t0


baseline, _ = cli({"T2N_UPDATE_CHECK": "0"}, tmp / "never.json")
line = uc.MESSAGE.format(latest="99.0.0", current=CURRENT)

# --- pure functions -----------------------------------------------------------------------
check("parse_version v-prefix", uc.parse_version("v0.10.2") == (0, 10, 2))
check("parse_version garbage -> None", uc.parse_version("latest") is None and uc.parse_version(None) is None)
check("notice when newer (one bilingual line)", uc.notice("0.8.3", "0.9.0") ==
      "textbook-to-note 有新版 0.9.0（你現在是 0.8.3），對 AI 說『幫我更新轉檔工具』"
      " · New version 0.9.0 (you have 0.8.3): ask your AI agent to update textbook-to-note")
check("no notice when equal", uc.notice("0.9.0", "0.9.0") is None)
check("no notice when older", uc.notice("0.10.0", "0.9.9") is None)
check("no notice without latest", uc.notice("0.9.0", None) is None)

# --- Scenario: a newer release exists ------------------------------------------------------
c1 = tmp / "c1.json"
out, _ = cli({"T2N_UPDATE_URL": BASE + "/newer"}, c1)
check("newer: last line is the notice", out.decode("utf-8").rstrip("\r\n").splitlines()[-1] == line,
      out[-200:])
check("newer: output = original output + that one line",
      out == baseline + (line + os.linesep).encode("utf-8") or out == baseline + (line + "\n").encode("utf-8"),
      (len(out), len(baseline)))
check("newer: request carries only the fixed User-Agent",
      HITS and HITS[-1][1].get("User-Agent") == uc.USER_AGENT and HITS[-1][0] == "/newer", HITS[-1:])
check("newer: cache written", json.loads(c1.read_text())["latest"] == "99.0.0")

# --- Scenario: at most one request a day ---------------------------------------------------
n = len(HITS)
out, _ = cli({"T2N_UPDATE_URL": BASE + "/same"}, c1)
check("cached within 24 h: no request, notice from cache", len(HITS) == n and line in out.decode("utf-8"))
data = json.loads(c1.read_text())
data["checked_at"] -= uc.CHECK_INTERVAL_S + 1
c1.write_text(json.dumps(data))
out, _ = cli({"T2N_UPDATE_URL": BASE + "/same"}, c1)
check("older than 24 h: one new request", len(HITS) == n + 1)
check("already latest: output identical to the original", out == baseline, out[-200:])

# --- Scenario: no network ------------------------------------------------------------------
out, dt = cli({"T2N_UPDATE_URL": "http://127.0.0.1:9/releases/latest"}, tmp / "c2.json")
check("offline: output identical to the original", out == baseline)
check("offline: attempt recorded (no retry until tomorrow)",
      json.loads((tmp / "c2.json").read_text())["latest"] is None)
out, dt2 = cli({"T2N_UPDATE_URL": "http://127.0.0.1:9/releases/latest"}, tmp / "c2.json")
check("offline, second run: no wait", dt2 < uc.TIMEOUT_S, dt2)

# --- Scenario: rate limited / malformed ----------------------------------------------------
out, _ = cli({"T2N_UPDATE_URL": BASE + "/ratelimit"}, tmp / "c3.json")
check("HTTP 403, fallback unreachable: output identical", out == baseline)

# --- Scenario: rate limited, the pyproject.toml fallback answers ---------------------------
n = len(HITS)
out, _ = cli({"T2N_UPDATE_URL": BASE + "/ratelimit", "T2N_UPDATE_RAW_URL": BASE + "/raw-newer"},
             tmp / "c6.json")
check("HTTP 403 + fallback newer: output = original output + the line",
      out in (baseline + (line + os.linesep).encode("utf-8"), baseline + (line + "\n").encode("utf-8")),
      out[-200:])
check("HTTP 403: exactly one fallback request, after the API one",
      [h[0] for h in HITS[n:]] == ["/ratelimit", "/raw-newer"], [h[0] for h in HITS[n:]])
check("fallback request carries the same User-Agent",
      HITS[-1][1].get("User-Agent") == uc.USER_AGENT, HITS[-1:])
n = len(HITS)
out, _ = cli({"T2N_UPDATE_URL": BASE + "/ratelimit429", "T2N_UPDATE_RAW_URL": BASE + "/raw-newer"},
             tmp / "c7.json")
check("HTTP 429 + fallback newer: the line", line in out.decode("utf-8"), out[-200:])
out, _ = cli({"T2N_UPDATE_URL": BASE + "/ratelimit", "T2N_UPDATE_RAW_URL": BASE + "/raw-same"},
             tmp / "c8.json")
check("HTTP 403 + fallback same version: output identical", out == baseline, out[-200:])
n = len(HITS)
out, _ = cli({"T2N_UPDATE_URL": BASE + "/newer", "T2N_UPDATE_RAW_URL": BASE + "/raw-newer"},
             tmp / "c9.json")
check("API answers: no fallback request", [h[0] for h in HITS[n:]] == ["/newer"],
      [h[0] for h in HITS[n:]])
out, _ = cli({"T2N_UPDATE_URL": BASE + "/garbage", "T2N_UPDATE_RAW_URL": BASE + "/raw-newer"},
             tmp / "c10.json")
check("malformed API answer (not a rate limit): no fallback, output identical",
      out == baseline and HITS[-1][0] == "/garbage")
out, _ = cli({"T2N_UPDATE_URL": BASE + "/garbage"}, tmp / "c4.json")
check("malformed answer: output identical", out == baseline)

# --- Scenario: kill switch -----------------------------------------------------------------
n = len(HITS)
c5 = tmp / "c5.json"
out, _ = cli({"T2N_UPDATE_CHECK": "0", "T2N_UPDATE_URL": BASE + "/newer"}, c5)
check("T2N_UPDATE_CHECK=0: identical, no request, no cache file",
      out == baseline and len(HITS) == n and not c5.exists())

# --- Scenario: unwritable cache ------------------------------------------------------------
blocker = tmp / "file_not_dir"
blocker.write_text("x")
out, _ = cli({"T2N_UPDATE_URL": BASE + "/newer"}, blocker / "c.json")
check("unwritable cache: still prints, does not crash", line in out.decode("utf-8"))

srv.shutdown()
fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   {detail!r}"[:300]))
print(f"\n{len(results) - len(fails)} passed, {len(fails)} failed")
sys.exit(1 if fails else 0)
