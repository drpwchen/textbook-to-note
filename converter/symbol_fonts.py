"""symbol_fonts — give the glyphs of publisher symbol fonts their Unicode value before extraction.

A PDF font may name its glyphs in a private way and carry no Unicode table for them. The two
families found in medical textbooks:

  * Mathematical Pi and relatives: `/Differences [2 /H11021 /H11022]` — code 2 is drawn as `<`,
    code 3 as `>`. An extractor that does not know the name `H11021` returns the raw code, i.e. a
    control character, and `clean_text()` deletes control characters. "< 25 mmHg" became
    "25 mmHg" and "−2" became "2": the text still reads normally, so nobody notices.
  * the `Adv…` symbol fonts: `/C20` is drawn as `≤`, and standard names are reused for other
    shapes: `/onequarter` is drawn as `=`, `/thorn` as `+`, `/zero` as a prime sign (so 5′ became
    "50").

`repair_symbol_fonts(doc)` adds the missing entries to the fonts' ToUnicode tables IN MEMORY,
before any page is read. The PDF on disk is never written. Everything that reads the document
afterwards (plain text, column order, sideways table pages) sees the right characters;
`repair_plumber_fonts()` does the same for the pdfplumber table pass, which printed `(cid:2)`.

Every entry in the tables below was checked against the drawn glyph: its outline in the embedded
font, or the printed page. A name that is not listed is left alone and reported —
never guessed. `C…` and `g…` names mean different things in different fonts (`C20` is `≤` in one
and a piece of a large bracket in another), so they apply only to the font families named here.

T2N_SYMBOL_FONTS=0 switches the repair off (output as before).
"""
from __future__ import annotations

import os
import re

# Mathematical Pi names: one number, one shape, in every font of the family.
PI_GLYPHS = {
    "H11001": "+", "H11002": "−", "H11003": "×", "H11004": "÷", "H11005": "=", "H11006": "±",
    "H11008": "∝", "H11009": "∞", "H11011": "~", "H11015": "≈", "H11018": ":", "H11021": "<",
    "H11022": ">", "H11032": "′", "H11033": "″", "H11034": "°", "H11061": "≅", "H11080": "·",
    "H11088": "≤", "H11091": "≥", "H11349": "≤", "H11350": "≥", "H33355": "≤", "H33360": "≈",
    "HS11005": "≠", "HV11021": "≮", "HV11022": "≯",
    # Mathematical Pi Four: the bold set
    "H11541": "′", "H11542": "″", "H11545": "+", "H11546": "−", "H11547": "×", "H11549": "=",
    "H11548": "÷", "H11550": "±", "H11554": "·", "H11568": "◦", "H11601": "~",
    # Universal News with Commercial Pi: its own light and bold sets
    "H11501": "+", "H11502": "−", "H11503": "×", "H11505": "=", "H11506": "±",
    "H11536": "+", "H11538": "×", "H11540": "=", "H11555": "±",
    # Greek
    "H9001": "Α", "H9002": "Β", "H9004": "Δ", "H9010": "Κ", "H9016": "Π", "H9018": "Σ",
    "H9021": "Φ", "H9022": "Χ", "H9024": "Ω", "H9052": "Θ",
    "H9251": "α", "H9252": "β", "H9253": "γ", "H9254": "δ", "H9255": "ε", "H9256": "ζ",
    "H9258": "θ", "H9260": "κ", "H9261": "λ", "H9262": "μ", "H9266": "π", "H9267": "ρ",
    "H9268": "σ", "H9270": "τ", "H9273": "χ", "H9274": "ψ", "H9275": "ω", "H9277": "ϑ",
    "H9280": "ϵ",
    # signs and shapes
    "H17004": "◆", "H17005": "△", "H17009": "▲", "H17033": "●", "H17034": "○", "H17039": "■",
    "H17040": "□", "H17073": "▲", "H17075": "▶", "H18546": "■", "H11623": "□",
    "H20038": "♀", "H20040": "♂", "H20648": "‖", "H20841": "|", "H20857": "√", "H20858": "∑",
    "H20906": "√", "H20848": "∫", "H20870": "|", "H17010": "↓", "H17011": "←", "H17012": "→",
    "H17015": "©", "H23043": "™", "L50537": "○",
}

_ADV_SYMBOL = {
    "C0": "−", "C1": "·", "C2": "×", "C3": "*", "C4": "÷", "C6": "±", "C14": "°", "C15": "•",
    "C20": "≤", "C21": "≥", "C24": "~", "C25": "≈", "C138": "]",
    "onequarter": "=", "thorn": "+", "Thorn": ")", "eth": "(", "onehalf": "[", "zero": "′",
    "j": "|", "k": "‖", "x": "§", "y": "†", "z": "‡", "braceleft": "¶", "exclam": "→",
    "quotedbl": "↑", "numbersign": "↓", "dollar": "↔",
}

# `g<number>`: the glyph's position in the full SymbolMT font, which every subset keeps
_SYMBOL_MT = {
    "g11": "(", "g12": ")", "g14": "+", "g15": ",", "g16": "−", "g18": "/", "g30": ";", "g32": "=",
    "g35": "≅", "g39": "Δ", "g62": "[", "g64": "]", "g68": "α", "g69": "β", "g71": "δ", "g74": "γ",
    "g78": "κ", "g80": "μ", "g100": "≤", "g110": "↑", "g111": "→", "g112": "↓", "g113": "°",
    "g116": "≥", "g117": "×",
}
# the letter pairs Calibri draws as one glyph ("mul·ple" for "multiple")
_CALIBRI = {"g332": "ft", "g415": "ti", "g425": "tt", "g427": "tti"}

# font family (a suffix of the BaseFont name; subset prefixes and scrambled prefixes vary) → names
FAMILY_GLYPHS = {
    "AdvP4C4E74": _ADV_SYMBOL,
    "AdvMT_SY": _ADV_SYMBOL,
    "AdvMacMthSyN": _ADV_SYMBOL,
    "AdvP49A5A": {"C181": "μ"},
    "AdvSymb": {"C176": "°", "C211": "©"},
    "AdvPSSym": {"C211": "©"},
    "AdvP4C9542": {"C176": "γ", "fi": "α"},
    "SymbolMT": _SYMBOL_MT,
    "Calibri": _CALIBRI,
    "Calibri-Bold": _CALIBRI,
}

# the codes of the re-used standard names in WinAnsiEncoding, for a font of those families that
# names no glyphs itself
_WIN_ANSI = {33: "exclam", 34: "quotedbl", 35: "numbersign", 36: "dollar", 48: "zero", 106: "j",
             107: "k", 120: "x", 121: "y", 122: "z", 123: "braceleft", 188: "onequarter",
             189: "onehalf", 222: "Thorn", 240: "eth", 254: "thorn"}

_SIMPLE = {"/Type1", "/TrueType", "/MMType1", "/Type3"}
_PRIVATE_NAME_RE = re.compile(r"^(?:H|HS|HV|C|L|g)\d+$")
_TOKEN_RE = re.compile(r"/[^\s/\[\]<>()]*|\d+")
_HEX = r"<\s*([0-9A-Fa-f\s]+?)\s*>"


def symbol_fonts_enabled() -> bool:
    return os.environ.get("T2N_SYMBOL_FONTS", "1") != "0"


def parse_differences(text: str) -> dict:
    """{code: glyph name} from the source text of a /Differences array."""
    out, code = {}, 0
    for tok in _TOKEN_RE.findall(text or ""):
        if tok[0] == "/":
            out[code] = tok[1:]
            code += 1
        else:
            code = int(tok)
    return out


def glyph_char(base_font: str, name: str):
    """The character a glyph is drawn as, or None when the name says nothing certain."""
    for family, table in FAMILY_GLYPHS.items():
        if base_font.endswith(family) and name in table:
            return table[name]
    return PI_GLYPHS.get(name)


def _unusable(s) -> bool:
    """An existing ToUnicode value that carries no character: none, control, private use."""
    return not s or all(ord(c) < 32 or 0x7F <= ord(c) < 0xA0 or ord(c) == 0xFFFD
                        or 0xE000 <= ord(c) <= 0xF8FF for c in s)


def _hex_text(h: str) -> str:
    h = re.sub(r"\s+", "", h)
    if len(h) <= 2:
        return chr(int(h, 16))
    return bytes.fromhex(h + "0" * (len(h) % 2)).decode("utf-16-be", "replace")


def parse_tounicode(data: bytes) -> dict:
    """{code: text} from a ToUnicode CMap (bfchar and both bfrange forms)."""
    text = data.decode("latin-1")
    out = {}
    for block in re.findall(r"beginbfchar(.*?)endbfchar", text, re.S):
        for code, dst in re.findall(_HEX + r"\s*" + _HEX, block):
            out[int(re.sub(r"\s+", "", code), 16)] = _hex_text(dst)
    for block in re.findall(r"beginbfrange(.*?)endbfrange", text, re.S):
        for lo, hi, dst, arr in re.findall(
                _HEX + r"\s*" + _HEX + r"\s*(?:" + _HEX + r"|\[(.*?)\])", block, re.S):
            lo, hi = (int(re.sub(r"\s+", "", v), 16) for v in (lo, hi))
            if hi < lo or hi - lo > 0xFFFF:
                continue
            if dst:
                first = _hex_text(dst)
                for n in range(hi - lo + 1):
                    last = ord(first[-1]) + n
                    if last <= 0x10FFFF:
                        out[lo + n] = first[:-1] + chr(last)
            else:
                for n, h in enumerate(re.findall(_HEX, arr)[:hi - lo + 1]):
                    out[lo + n] = _hex_text(h)
    return out


def build_tounicode(mapping: dict) -> bytes:
    """A ToUnicode CMap for a one-byte font."""
    head = ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
            "1 begincodespacerange\n<00> <FF>\nendcodespacerange\n")
    body = []
    items = sorted((c, s) for c, s in mapping.items() if 0 <= c <= 255 and s)
    for i in range(0, len(items), 100):
        chunk = items[i:i + 100]
        body.append(f"{len(chunk)} beginbfchar\n")
        body += [f"<{c:02X}> <{s.encode('utf-16-be', 'replace').hex().upper()}>\n" for c, s in chunk]
        body.append("endbfchar\n")
    tail = "endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
    return (head + "".join(body) + tail).encode("ascii")


def _ref(value: str) -> int:
    return int(value.split()[0])


def _differences(doc, xref: int, cache: dict) -> dict:
    kind, value = doc.xref_get_key(xref, "Encoding")
    if kind == "xref":
        enc = _ref(value)
        if enc not in cache:
            k, v = doc.xref_get_key(enc, "Differences")
            if k == "xref":
                v = doc.xref_object(_ref(v), compressed=True)
            cache[enc] = parse_differences(v) if k in ("array", "xref") else {}
        return cache[enc]
    if kind == "dict":
        m = re.search(r"/Differences\s*\[(.*?)\]", value, re.S)
        if m:
            return parse_differences(m.group(1))
        m = re.search(r"/Differences\s+(\d+)\s+\d+\s+R", value)
        if m:
            return parse_differences(doc.xref_object(int(m.group(1)), compressed=True))
    return {}


def _win_ansi_based(doc, xref: int) -> bool:
    kind, value = doc.xref_get_key(xref, "Encoding")
    if kind == "xref":
        value = doc.xref_object(_ref(value), compressed=True)
    return "WinAnsiEncoding" in value


def repair_symbol_fonts(doc) -> dict:
    """Complete the ToUnicode tables of the symbol fonts of an open PyMuPDF document, in memory.
    Must run before the first page is read. Returns
    {"fonts": {font xref: {code: char}}, "unknown": {"font family/glyph name", ...}}."""
    res = {"fonts": {}, "unknown": set()}
    if not symbol_fonts_enabled() or not getattr(doc, "is_pdf", False):
        return res
    enc_cache, stream_for = {}, {}
    for xref in range(1, doc.xref_length()):
        try:
            # no test for /Type /Font: rewritten PDFs exist whose fonts lack the key and still render
            if doc.xref_get_key(xref, "Subtype")[1] not in _SIMPLE:
                continue
            diffs = _differences(doc, xref, enc_cache)
            k, base = doc.xref_get_key(xref, "BaseFont")
            if k == "xref":
                base = doc.xref_object(_ref(base), compressed=True)
            base = base.lstrip("/").split("+")[-1].strip()
            if any(base.endswith(f) for f, t in FAMILY_GLYPHS.items() if t is _ADV_SYMBOL) and \
                    _win_ansi_based(doc, xref):
                diffs = {**_WIN_ANSI, **diffs}
            if not diffs:
                continue
            wanted = {}
            for code, name in diffs.items():
                ch = glyph_char(base, name)
                if ch is not None:
                    wanted[code] = (ch, name)
                elif _PRIVATE_NAME_RE.match(name) and name != "g3":  # g3 is the space
                    wanted[code] = (None, name)
            if not wanted:
                continue
            existing = {}
            k, tu = doc.xref_get_key(xref, "ToUnicode")
            if k == "xref":
                existing = parse_tounicode(doc.xref_stream(_ref(tu)) or b"")
            add = {}
            for code, (ch, name) in wanted.items():
                private = bool(_PRIVATE_NAME_RE.match(name))
                if ch is None:
                    if _unusable(existing.get(code)):
                        res["unknown"].add(f"{base}/{name}")
                elif not private or _unusable(existing.get(code)):
                    # a standard name drawn as something else (`onequarter` = `=`): the PDF's own
                    # table repeats the wrong name, so it does not outrank the drawn shape
                    if existing.get(code) != ch:
                        add[code] = ch
            if not add:
                continue
            data = build_tounicode({**existing, **add})
            if data not in stream_for:
                new = doc.get_new_xref()
                doc.update_object(new, "<<>>")
                doc.update_stream(new, data, new=True)
                stream_for[data] = new
            doc.xref_set_key(xref, "ToUnicode", f"{stream_for[data]} 0 R")
            res["fonts"][xref] = add
        except Exception:  # one unreadable object must not cost the book
            continue
    return res


def repair_plumber_fonts(plumber, fonts: dict) -> int:
    """The same characters for the pdfplumber/pdfminer side of the SAME file. pdfminer caches a
    font by its object number, so completing the cached font serves every page. Returns how many
    fonts were completed."""
    done = 0
    for xref, add in fonts.items():
        try:
            from pdfminer.pdftypes import dict_value
            spec = dict_value(plumber.doc.getobj(xref))
            font = plumber.rsrcmgr.get_font(xref, spec)
            font.cid2unicode = {**font.cid2unicode, **add}
            umap = getattr(font, "unicode_map", None)
            if umap is not None and hasattr(umap, "cid2unichr"):
                umap.cid2unichr.update(add)
            done += 1
        except Exception:
            continue
    return done
