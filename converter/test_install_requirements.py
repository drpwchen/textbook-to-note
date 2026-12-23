#!/usr/bin/env python3
"""Install requirements: Intel Macs must never be offered a release without a wheel.

cryptography 49 and later publish no x86_64 macOS wheel, so an installer that takes the newest
release compiles it from source (and fails without Rust + OpenSSL). pymupdf 2.0 and later
publish none either. Checks requirements.txt and pyproject.toml, offline.

Run: python test_install_requirements.py
"""
import re
import sys
from pathlib import Path

try:
    from packaging.requirements import Requirement
except ImportError:  # a fresh venv has pip, not packaging
    from pip._vendor.packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parent.parent
FAILED = []


def check(label, ok):
    print(("  ok   " if ok else "  FAIL ") + label)
    if not ok:
        FAILED.append(label)


def requirement_lines():
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    return [ln.split("#")[0].strip() for ln in lines if ln.split("#")[0].strip()]


def pyproject_dependencies():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    block = re.search(r"^dependencies = \[\n(.*?)^\]", text, re.S | re.M).group(1)
    return [m.group(2) for m in re.finditer(r"""^\s*(["'])(.*)\1,""", block, re.M)]


def env(sys_platform, machine):
    return {"sys_platform": sys_platform, "platform_machine": machine}


def main():
    options = [ln for ln in requirement_lines() if ln.startswith("-")]
    listed = [ln for ln in requirement_lines() if not ln.startswith("-")]
    check("requirements.txt prefers a wheel over a newer source release", "--prefer-binary" in options)
    for name, lines in (("requirements.txt", listed), ("pyproject.toml", pyproject_dependencies())):
        crypto = [r for r in map(Requirement, lines) if r.name == "cryptography"]
        check(f"{name}: one cryptography line", len(crypto) == 1)
        if len(crypto) != 1:
            continue
        req = crypto[0]
        check(f"{name}: applies on an Intel Mac",
              req.marker is not None and req.marker.evaluate(env("darwin", "x86_64")))
        for other in (env("darwin", "arm64"), env("win32", "AMD64"), env("linux", "x86_64")):
            check(f"{name}: not applied on {other['sys_platform']}/{other['platform_machine']}",
                  req.marker is not None and not req.marker.evaluate(other))
        check(f"{name}: allows 48.0.1", req.specifier.contains("48.0.1"))
        for too_new in ("49.0.0", "51.0.1"):
            check(f"{name}: excludes {too_new}", not req.specifier.contains(too_new))
    # pymupdf 2.0 and later publish no x86_64 macOS wheel either
    for name, lines in (("requirements.txt", listed), ("pyproject.toml", pyproject_dependencies())):
        for machine, label, expected in (("x86_64", "an Intel Mac", False), ("arm64", "Apple silicon", True)):
            mupdf = [r for r in map(Requirement, lines) if r.name == "pymupdf"
                     and (r.marker is None or r.marker.evaluate(env("darwin", machine)))]
            check(f"{name}: pymupdf 1.28.2 installable on {label}",
                  bool(mupdf) and all(r.specifier.contains("1.28.2") for r in mupdf))
            check(f"{name}: pymupdf 2.3 {'allowed' if expected else 'excluded'} on {label}",
                  bool(mupdf) and all(r.specifier.contains("2.3") for r in mupdf) is expected)
    check("requirements.txt and pyproject.toml list the same packages",
          {str(Requirement(x)) for x in listed} == {str(Requirement(x)) for x in pyproject_dependencies()})
    print("FAIL: %d" % len(FAILED) if FAILED else "all install-requirement checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
